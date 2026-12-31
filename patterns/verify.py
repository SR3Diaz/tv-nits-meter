"""Controlla i video generati contro il manifest (design, file 13).

Uso: python patterns/verify.py --manifest patterns/manifest.json out/ [--ffmpeg <percorso>] [--ffprobe <percorso>]
Per ogni video: tag colore, metadati HDR del primo frame, numero di frame, e i codici esatti a metà di ogni tratto acceso.
Uscita: 0 tutto giusto, 1 con l'elenco degli errori.
"""

import argparse
import hashlib
import json
import re
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

import gen
import numpy as np

MD = re.compile(r"G\((\d+),(\d+)\)B\((\d+),(\d+)\)R\((\d+),(\d+)\)WP\((\d+),(\d+)\)L\((\d+),(\d+)\)")
MD_KEYS = ("green_x", "green_y", "blue_x", "blue_y", "red_x", "red_y", "white_point_x", "white_point_y",
           "max_luminance", "min_luminance")
MASTERING = "Mastering display metadata"
LIGHT_LEVEL = "Content light level metadata"
HDR10PLUS = "HDR Dynamic Metadata SMPTE2094-40 (HDR10+)"


def parse_master_display(text):
    """Stringa x265 master-display -> numeri interi (primari in unità di 0,00002, luminanza di 0,0001 cd/m²)."""
    return dict(zip(MD_KEYS, map(int, MD.fullmatch(text).groups())))


def check_stream(stream, side_data, m, seq):
    """Confronta tag dello stream e dati laterali del primo frame con il manifest. Restituisce gli errori."""
    pq = seq["transfer"] == "pq"
    frames = sum(r["frames"] for r in gen.timeline(m, seq))
    h264 = {"profile": "High", "level": 40} if seq.get("codec") == "h264" else {}
    want = {"codec_name": seq.get("codec", "hevc"), "pix_fmt": gen.pix_fmt(seq), **h264, "width": m["width"], "height": m["height"],
            "r_frame_rate": f"{m['fps']}/1", "nb_frames": str(frames), "color_range": "tv",
            "color_space": "bt2020nc" if pq else "bt709", "color_transfer": "smpte2084" if pq else "bt709",
            "color_primaries": "bt2020" if pq else "bt709"}
    errors = [f"{k}: {stream.get(k)!r} invece di {v!r}" for k, v in want.items() if stream.get(k) != v]
    side = {d["side_data_type"]: d for d in side_data}
    if not pq:
        errors += [f"{t} presente in un video SDR" for t in (MASTERING, LIGHT_LEVEL) if t in side]
        return errors
    if not seq["masterDisplay"]:
        if MASTERING in side:
            errors.append(f"{MASTERING} presente in un video senza mastering")
    elif MASTERING not in side:
        errors.append(f"{MASTERING} mancante")
    else:
        for key, value in parse_master_display(seq["masterDisplay"]).items():
            unit = 10000 if key.endswith("luminance") else 50000
            got = Fraction(side[MASTERING].get(key, "-1"))
            if got != Fraction(value, unit):
                errors.append(f"{key}: {side[MASTERING].get(key)} invece di {value}/{unit}")
    if LIGHT_LEVEL not in side:
        errors.append(f"{LIGHT_LEVEL} mancante")
    else:
        for key, value in (("max_content", seq["maxCll"]), ("max_average", seq["maxFall"])):
            if side[LIGHT_LEVEL].get(key) != value:
                errors.append(f"{key}: {side[LIGHT_LEVEL].get(key)} invece di {value}")
    return errors


def check_frame(data, m, run):
    """Un frame decodificato: codice esatto al centro della finestra, nero (o lo sfondo) in un angolo, Cb e Cr neutri.
    Patch colorata (ADR 0029): Cb e Cr esatti al centro e neutri nell'angolo."""
    w, h = m["width"], m["height"]
    if len(data) != w * h * 3:  # 1,5 campioni per pixel, 2 byte ciascuno
        return [f"{run['label']}: frame di {len(data)} byte invece di {w * h * 3}"]
    buf = np.frombuffer(data, "<u2")
    y = buf[: w * h].reshape(h, w)
    errors = []
    if y[h // 2, w // 2] != run["code"]:
        errors.append(f"{run['label']}: Y al centro {y[h // 2, w // 2]} invece di {run['code']}")
    corner = m["blackCode"] if run.get("surround") is None else run["surround"]
    if run["pct"] < 100 and y[0, 0] != corner:
        errors.append(f"{run['label']}: Y nell'angolo {y[0, 0]} invece di {corner}")
    if "chroma" in run:
        planes = buf[w * h:].reshape(2, h // 2, w // 2)
        got = tuple(int(c) for c in planes[:, h // 4, w // 4])
        if got != tuple(run["chroma"]):
            errors.append(f"{run['label']}: Cb e Cr al centro {got} invece di {run['chroma']}")
        if not (planes[:, 0, 0] == gen.NEUTRAL).all():
            errors.append(f"{run['label']}: Cb o Cr nell'angolo diversi da {gen.NEUTRAL}")
    elif not (buf[w * h:] == gen.NEUTRAL).all():
        errors.append(f"{run['label']}: Cb o Cr diversi da {gen.NEUTRAL}")
    return errors


def check_hashes(got, m, seq):
    """MD5 di tutti i frame decodificati contro i frame del manifest."""
    key = lambda r: (r["code"], r["pct"], r["surround"], r.get("chroma"), r.get("rects", ()))
    md5 = {k: hashlib.md5(gen.to_format(gen.frame_bytes(m, *k), seq)).hexdigest() for k in {key(r) for r in gen.timeline(m, seq)}}
    want = [md5[key(r)] for r in gen.timeline(m, seq) for _ in range(r["frames"])]
    if len(got) != len(want):
        return [f"{len(got)} frame decodificati invece di {len(want)}"]
    wrong = [i for i, (a, b) in enumerate(zip(got, want)) if a != b]
    return [f"{len(wrong)} frame diversi dal manifest, il primo è il {wrong[0]}"] if wrong else []


def hdr10plus_values(pairs):
    """Campi HDR10+ di un fotogramma come li scrive ffprobe, con le chiavi ripetute: (versione, finestre, display di
    riferimento, massimi R G B, media, percentuali, percentili, pixel luminosi, altre chiavi), luce in unità di 0,1 nits."""
    get = lambda key: [v for k, v in pairs if k == key]
    light = lambda key: [int(100000 * Fraction(v)) for v in get(key)]
    known = {"side_data_type", "application version", "num_windows", "targeted_system_display_maximum_luminance", "maxscl", "average_maxrgb",
             "num_distribution_maxrgb_percentiles", "distribution_maxrgb_percentage", "distribution_maxrgb_percentile", "fraction_bright_pixels"}
    return (get("application version"), get("num_windows"), [Fraction(v) for v in get("targeted_system_display_maximum_luminance")],
            light("maxscl"), light("average_maxrgb"), get("distribution_maxrgb_percentage"), light("distribution_maxrgb_percentile"),
            [Fraction(v) for v in get("fraction_bright_pixels")], sorted({k for k, _ in pairs} - known))


def check_hdr10plus(frames, m, seq):
    """Dati laterali di ogni fotogramma, come liste di coppie: HDR10+ con i valori del suo tratto, o su nessuno se il
    manifest dice false."""
    want = []
    for run in gen.timeline(m, seq):
        if seq["hdr10plus"]:
            top, average, values = gen.hdr10plus(m, run)
            one = [([1], [1], [0], [top] * 3, [average], list(gen.HDR10PLUS_INDEX), values, [0], [])]
        else:
            one = []
        want += [one] * run["frames"]
    if len(frames) != len(want):
        return [f"HDR10+: {len(frames)} fotogrammi letti invece di {len(want)}"]
    got = [[hdr10plus_values(d) for d in side if ("side_data_type", HDR10PLUS) in d] for side in frames]
    wrong = [i for i, (a, b) in enumerate(zip(got, want)) if a != b]
    return [f"HDR10+: {len(wrong)} fotogrammi diversi dal manifest, il primo è il {wrong[0]}: {got[wrong[0]]}"] if wrong else []


def every_side_data(ffprobe, path):
    """Dati laterali di tutti i fotogrammi, nell'ordine in cui si vedono, come liste di coppie (chiave, valore)."""
    out = subprocess.run([ffprobe, "-v", "error", "-select_streams", "v:0", "-show_frames", "-show_entries", "frame=side_data_list",
                          "-of", "json", str(path)], capture_output=True, check=True).stdout
    frames = dict(json.loads(out, object_pairs_hook=list))["frames"]
    return [dict(f).get("side_data_list", []) for f in frames]


def run_json(cmd):
    return json.loads(subprocess.run(cmd, capture_output=True, check=True).stdout)


def verify_file(path, m, seq, ffmpeg, ffprobe):
    m = gen.settings(m, seq)
    probe = run_json([ffprobe, "-v", "error", "-select_streams", "v:0", "-show_streams", "-of", "json", str(path)])
    first = run_json([ffprobe, "-v", "error", "-select_streams", "v:0", "-show_frames", "-read_intervals", "%+#1",
                      "-show_entries", "frame=side_data_list", "-of", "json", str(path)])
    errors = check_stream(probe["streams"][0], first["frames"][0].get("side_data_list", []), m, seq)
    if "hdr10plus" in seq:
        errors += check_hdr10plus(every_side_data(ffprobe, path), m, seq)
    # barre lampeggianti (ADR 0030), H.264 con perdita (ADR 0042) e coppia HDR10+ (ADR 0051): ogni frame, per intero
    if {"rects", "codec", "hdr10plus"} & seq.keys():
        out = subprocess.run([ffmpeg, "-v", "error", "-i", str(path), "-pix_fmt", gen.pix_fmt(seq), "-f", "framemd5", "-"],
                             capture_output=True, check=True, text=True).stdout
        return errors + check_hashes([x.split(",")[-1].strip() for x in out.splitlines() if not x.startswith("#")], m, seq)
    for run in gen.timeline(m, seq):
        if run["code"] is None:
            continue
        t = (run["start"] + run["frames"] // 2) / m["fps"]  # metà del tratto
        data = subprocess.run([ffmpeg, "-v", "error", "-ss", f"{t:.6f}", "-i", str(path), "-frames:v", "1",
                               "-f", "rawvideo", "-pix_fmt", "yuv420p10le", "-"], capture_output=True, check=True).stdout
        errors += check_frame(data, m, run)
    return errors


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--manifest", required=True, type=Path)
    ap.add_argument("folder", type=Path)
    ap.add_argument("--ffmpeg", default="ffmpeg")
    ap.add_argument("--ffprobe", default="ffprobe")
    ap.add_argument("--only", help="controlla solo il video con questo nome di file")
    args = ap.parse_args(argv)
    m = json.loads(args.manifest.read_text(encoding="utf-8"))
    bad = False
    chosen = [s for s in m["sequences"] if args.only in (None, s["file"])]
    if not chosen:
        ap.error(f"{args.only} non è nel manifest")
    for seq in chosen:
        path = args.folder / seq["file"]
        errors = verify_file(path, m, seq, args.ffmpeg, args.ffprobe) if path.exists() else ["file mancante"]
        print(f"{seq['file']}: {'OK' if not errors else 'ERRORI'}")
        for e in errors:
            print(f"  {e}")
        bad = bad or bool(errors)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
