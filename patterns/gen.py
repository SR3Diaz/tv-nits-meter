"""Genera i video di prova dal manifest (design, sezione 7 e file 12).

Uso: python patterns/gen.py --manifest patterns/manifest.json --out out/ [--ffmpeg <percorso>]
Per ogni sequenza scrive <file> e <file>.sha256 nella cartella di uscita.
"""

import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

NEUTRAL = 512  # Cb e Cr senza colore, 10 bit
HDR10PLUS_INDEX = (1, 5, 10, 25, 50, 75, 90, 95, 99)  # percentili fissi, ST 2094-40:2020, tabella 1


def settings(m, seq):
    """Il manifest con la risoluzione della sequenza, se ne ha una sua (video 12 versione 2, ADR 0042). A 8 bit anche gli
    impulsi del preambolo vanno al codice più vicino: devono solo essere accesi, non danno numeri."""
    own = {k: seq[k] for k in ("width", "height") if k in seq}
    if pix_fmt(seq) == "yuv420p":
        own["preamble"] = {**m["preamble"], "code": 4 * round(m["preamble"]["code"] / 4)}
    return {**m, **own}


def pix_fmt(seq):
    return "yuv420p" if seq.get("codec") == "h264" else "yuv420p10le"


def to_format(data, seq):
    """Un frame di frame_bytes nel formato della sequenza. A 8 bit i codici si dividono per 4 e devono tornare esatti."""
    if pix_fmt(seq) == "yuv420p10le":
        return data
    codes = np.frombuffer(data, "<u2")
    if (codes % 4).any():
        raise ValueError(f"{seq['file']}: codici non multipli di 4 in un video a 8 bit")
    return (codes // 4).astype("u1").tobytes()


def window_box(width, height, pct):
    """Finestra centrata con le proporzioni dello schermo e area pct%: (x0, y0, larghezza, altezza), lati pari."""
    side = math.sqrt(pct / 100)
    w, h = 2 * round(width * side / 2), 2 * round(height * side / 2)
    return (width - w) // 2, (height - h) // 2, w, h


def timeline(m, seq):
    """Tratti consecutivi del video: label, primo frame, numero di frame, codice (None = nero), finestra e sfondo
    (None = nero). Con lo sfondo (ADR 0026) i segmenti sono attaccati, senza nero in mezzo, e il nero resta solo alla fine.
    Una patch colorata (ADR 0029) ha anche "chroma", cioè (Cb, Cr) della finestra.

    Ogni tratto si arrotonda da solo al frame più vicino: tutti gli impulsi dello stesso bit hanno la stessa durata
    (a 24 fps 0,4 s diventano 10 frame e 0,8 s 19), a costo di qualche frame in più sulla durata totale.

    Una sequenza con "rects" (ADR 0030) è un disegno senza preambolo: ogni flashFrames i rettangoli con "alt" cambiano colore.
    """
    if "rects" in seq:
        pics = [tuple((*r["box"], *r.get(k, r["ycc"])) for r in seq["rects"]) for k in ("ycc", "alt")]
        n = seq["flashFrames"]
        return [{"label": f"rects{i % 2}", "start": i * n, "frames": n, "code": None, "pct": 0, "surround": None,
                 "rects": pics[i % 2]} for i in range(seq["durationS"] * m["fps"] // n)]
    p = m["preamble"]
    events = [("lead", m["leadS"], None, 0, None), ("preamble-start", p["startS"], p["code"], p["windowPct"], None),
              ("preamble-pause", p["pauseS"], None, 0, None)]
    value = (seq["id"] << p["versionBits"]) | seq["version"]
    for i in reversed(range(p["idBits"] + p["versionBits"])):
        bit = (value >> i) & 1
        events += [(f"preamble-bit{bit}", p["bit1S"] if bit else p["bit0S"], p["code"], p["windowPct"], None),
                   ("preamble-pause", p["pauseS"], None, 0, None)]
    gap = ("gap", m["gapS"], None, 0, None)
    events.append(gap)
    for i, s in enumerate(seq["segments"]):
        events.append((f"segment{i}:{s['role']}:{s['windowPct']}", s["durationS"], s["code"], s["windowPct"],
                       s.get("surroundCode"), *([(s["cb"], s["cr"])] if "cb" in s else [])))
        if "surround" not in seq:
            events.append(gap)
    if "surround" in seq:
        events.append(gap)
    runs, start = [], 0
    for label, seconds, code, pct, surround, *chroma in events:
        frames = round(seconds * m["fps"])
        runs.append({"label": label, "start": start, "frames": frames, "code": code, "pct": pct, "surround": surround,
                     **({"chroma": chroma[0]} if chroma else {})})
        start += frames
    return runs


def frame_bytes(m, code, pct, surround=None, chroma=None, rects=()):
    """Un frame yuv420p10le: piano Y al codice dentro la finestra e allo sfondo fuori (None = nero). Cb e Cr neutri, o ai
    codici chroma dentro la finestra: mezza risoluzione, quindi il colore può uscire di un pixel dal bordo.
    rects: (x, y, larghezza, altezza, Y, Cb, Cr) con lati pari, disegnati in ordine uno sopra l'altro."""
    w, h = m["width"], m["height"]
    y = np.full((h, w), m["blackCode"] if surround is None else surround, "<u2")
    if code is not None:
        x0, y0, ww, hh = window_box(w, h, pct)
        y[y0:y0 + hh, x0:x0 + ww] = code
    planes = np.full((2, h // 2, w // 2), NEUTRAL, "<u2")
    if chroma is not None:
        x0, y0, ww, hh = window_box(w, h, pct)
        planes[:, y0 // 2:(y0 + hh + 1) // 2, x0 // 2:(x0 + ww + 1) // 2] = np.reshape(chroma, (2, 1, 1))
    for x0, y0, ww, hh, luma, *cbcr in rects:
        y[y0:y0 + hh, x0:x0 + ww] = luma
        planes[:, y0 // 2:(y0 + hh) // 2, x0 // 2:(x0 + ww) // 2] = np.reshape(cbcr, (2, 1, 1))
    return y.tobytes() + planes.tobytes()


def pq_nits(code):
    """Nits di un codice Y a 10 bit, range limitato (SMPTE ST 2084)."""
    x = ((code - 64) / 876) ** (32 / 2523)
    return 10000 * (max(x - 3424 / 4096, 0) / (2413 / 128 - 2392 / 128 * x)) ** (16384 / 2610)


def hdr10plus(m, run):
    """Valori HDR10+ veri di un tratto, cioè di una scena, in unità di 0,1 nits (SMPTE ST 2094-40:2020, versione 1):
    (massimo di R, G e B, media, percentili). Solo finestra grigia su nero o su sfondo grigio. I percentili 5 e 10 non sono
    luce: lo standard (sezione 8.5.4) li vuole fissi a 0 e 255. Per il 99 si usa il 99,98."""
    if any(run.get(k) for k in ("chroma", "rects")):
        raise ValueError(f"{run['label']}: HDR10+ previsto solo per una finestra grigia su nero o su grigio")
    light, around = (0.0 if code is None else 10 * pq_nits(code) for code in (run["code"], run.get("surround")))
    _, _, w, h = window_box(m["width"], m["height"], run["pct"])
    area = w * h / (m["width"] * m["height"])
    (low, share), (high, _) = sorted([(light, area), (around, 1 - area)])  # prima i pixel più scuri
    values = [round(high) if 100 * share < p else round(low) for p in (1, 5, 10, 25, 50, 75, 90, 95, 99.98)]
    values[1:3] = 0, 255
    return round(high), round(light * area + around * (1 - area)), values


def hdr10plus_json(m, seq):
    """File per dhdr10-info di x265, un elemento per fotogramma. Solo statistiche (profilo A): niente curva di Bezier,
    quindi il display di riferimento è 0 e la curva la sceglie la TV."""
    scenes = []
    for i, run in enumerate(timeline(m, seq)):
        top, average, values = hdr10plus(m, run)
        scenes += [{"LuminanceParameters": {"AverageRGB": average, "MaxScl": [top] * 3, "LuminanceDistributions": {
            "DistributionIndex": list(HDR10PLUS_INDEX), "DistributionValues": values}},
            "NumberOfWindows": 1, "TargetedSystemDisplayMaximumLuminance": 0, "SceneFrameIndex": k, "SceneId": i,
            "SequenceFrameIndex": run["start"] + k} for k in range(run["frames"])]
    return json.dumps({"JSONInfo": {"HDR10plusProfile": "A", "Version": "1.0"}, "SceneInfo": scenes})


def x265_params(m, seq, dynamic=None):
    if m["encoding"] != "lossless":
        raise ValueError(f"codifica {m['encoding']!r} non prevista: il ripiego si sceglie con un ADR")
    if seq["transfer"] == "pq":
        # senza master-display x265 non scrive il SEI del mastering; MaxCLL e MaxFALL a 0 si scrivono solo con hdr10=1
        mastering = [f"master-display={seq['masterDisplay']}"] if seq["masterDisplay"] else []
        zero_cll = [] if seq["maxCll"] or seq["maxFall"] else ["hdr10=1"]
        parts = ["colorprim=bt2020", "transfer=smpte2084", "colormatrix=bt2020nc",
                 *mastering, *zero_cll, f"max-cll={seq['maxCll']},{seq['maxFall']}",
                 *([f"dhdr10-info={dynamic}"] if dynamic else [])]
    else:
        parts = ["colorprim=bt709", "transfer=bt709", "colormatrix=bt709"]
    return ":".join(parts + ["range=limited", "repeat-headers=1", "lossless=1", "log-level=error"])


def ffmpeg_cmd(ffmpeg, m, seq, out_path, dynamic=None):
    tags = ["bt2020", "smpte2084", "bt2020nc"] if seq["transfer"] == "pq" else ["bt709", "bt709", "bt709"]
    # Senza la matrice in ingresso ffmpeg converte Cb e Cr a quella di uscita e le patch colorate cambiano codice. I grigi
    # restano uguali, e nei video 1–12 il filtro cambierebbe solo i byte del file: si mette solo dove c'è un colore.
    mark = f"setparams=range=tv:color_primaries={tags[0]}:color_trc={tags[1]}:colorspace={tags[2]}"
    color = ["-vf", mark] if seq.get("codec") == "h264" or "rects" in seq or any("cb" in s for s in seq["segments"]) else []
    # crf 1: con 12 il bordo della finestra usciva sbagliato di un codice in 346 frame su 3821 (ADR 0042)
    codec = (["-c:v", "libx264", "-preset", "slow", "-crf", "1", "-profile:v", "high", "-level:v", "4.0", "-pix_fmt", "yuv420p",
              "-tag:v", "avc1"] if seq.get("codec") == "h264" else
             ["-c:v", "libx265", "-preset", "fast", "-pix_fmt", "yuv420p10le", "-x265-params", x265_params(m, seq, dynamic), "-tag:v", "hvc1"])
    return [ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
            "-f", "rawvideo", "-pix_fmt", pix_fmt(seq), "-s", f"{m['width']}x{m['height']}", "-r", str(m["fps"]), "-i", "-", *color,
            *codec, "-color_primaries", tags[0], "-color_trc", tags[1], "-colorspace", tags[2], "-color_range", "tv",
            "-f", "mp4", str(out_path)]


def encode(ffmpeg, m, seq, out_dir):
    m = settings(m, seq)
    final = out_dir / seq["file"]
    tmp = final.with_name(final.name + ".part")  # il file finale compare solo a codifica riuscita
    dynamic = None
    if seq.get("hdr10plus"):
        info = final.with_name(final.name + ".hdr10plus.json")
        info.write_text(hdr10plus_json(m, seq), encoding="utf-8")
        dynamic = Path(os.path.relpath(info)).as_posix()  # relativo: i ":" di "C:" separano i parametri di x265
    proc = subprocess.Popen(ffmpeg_cmd(ffmpeg, m, seq, tmp, dynamic), stdin=subprocess.PIPE)
    cache = {}  # i frame uguali (stesso codice, finestra, sfondo e colore) si calcolano una volta sola
    try:
        for run in timeline(m, seq):
            key = (run["code"], run["pct"], run["surround"], run.get("chroma"), run.get("rects", ()))
            if key not in cache:
                cache[key] = to_format(frame_bytes(m, *key), seq)
            for _ in range(run["frames"]):
                proc.stdin.write(cache[key])
        proc.stdin.close()
    except BrokenPipeError as e:
        proc.wait()
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"ffmpeg si è fermato prima della fine (uscita {proc.returncode}) su {seq['file']}") from e
    if proc.wait() != 0:
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"ffmpeg è uscito con {proc.returncode} su {seq['file']}")
    os.replace(tmp, final)
    digest = hashlib.sha256()
    with final.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            digest.update(block)
    final.with_name(final.name + ".sha256").write_text(f"{digest.hexdigest()}  {final.name}\n", encoding="utf-8", newline="\n")
    return final


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--manifest", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--ffmpeg", default="ffmpeg", help="percorso di ffmpeg, se non è nel PATH")
    ap.add_argument("--only", help="genera solo il video con questo nome di file")
    args = ap.parse_args(argv)
    m = json.loads(args.manifest.read_text(encoding="utf-8"))
    args.out.mkdir(parents=True, exist_ok=True)
    chosen = [s for s in m["sequences"] if args.only in (None, s["file"])]
    if not chosen:
        ap.error(f"{args.only} non è nel manifest")
    for seq in chosen:
        frames = sum(r["frames"] for r in timeline(m, seq))
        print(f"{seq['file']}: {frames} frame ({frames / m['fps']:.1f} s)...", flush=True)
        encode(args.ffmpeg, m, seq, args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
