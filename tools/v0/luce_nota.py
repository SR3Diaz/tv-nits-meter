"""Prova 1: una luce conosciuta sul monitor. Regole e previsioni: docs/validation/monitor-luce-nota.md.

Uso: python tools/v0/luce_nota.py immagini out/luce-nota/immagini     scrive le immagini
     python tools/v0/luce_nota.py schermo out/luce-nota/immagini      le mostra una per una e controlla ogni pixel, senza telefono
     python tools/v0/luce_nota.py cattura out/luce-nota/immagini out/luce-nota/prova     mostra, controlla, cattura
     python tools/v0/luce_nota.py giudica out/luce-nota/prova         uscita: 0 PASS, 1 FAIL, 2 NON GIUDICABILE

Le immagini hanno solo pixel 0 e 255, quindi la luce si conosce contando i pixel accesi: gamma dello schermo e
correzioni di Windows non contano."""
import argparse
import functools
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import analyze_dng as a
import cattura

SIZE = (1080, 1920)
QUARTERS = [f"quarto-{k}" for k in (1, 2, 3, 4)]
ORDER = ["bianco-inizio", *QUARTERS, "meta", "meta-altra", "sedicesimo", "nero", "bianco-fine"]
LIMIT = {**dict.fromkeys(QUARTERS, 0.02), "meta": 0.02, "sedicesimo": 0.03}
WHITE_MAX = SUM_MAX = 0.01
SECONDS = 15


@functools.cache
def picture(name):
    y, x = np.indices(SIZE)
    lit = {"bianco-inizio": y >= 0, "bianco-fine": y >= 0, "nero": y < 0, "meta": (x + y) % 2 == 0, "meta-altra": (x + y) % 2 == 1,
           "sedicesimo": (x % 4 == 0) & (y % 4 == 0), **{q: (x % 2 == k % 2) & (y % 2 == k // 2) for k, q in enumerate(QUARTERS)}}[name]
    return lit.astype(np.uint8) * 255


def show(file):
    """Mostra un'immagine a tutto schermo e confronta lo schermo con l'immagine, pixel per pixel. Il processo di ffplay."""
    # disegno software: con Direct3D i programmi come RTSS scrivono temperature e fps sopra l'immagine
    player = subprocess.Popen(["ffplay", "-v", "error", "-fs", "-an", "-loop", "0", str(file)], env={**os.environ, "SDL_RENDER_DRIVER": "software"})
    try:
        time.sleep(2.5)
        grab = subprocess.run(["ffmpeg", "-v", "error", "-f", "gdigrab", "-draw_mouse", "0", "-video_size", f"{SIZE[1]}x{SIZE[0]}", "-i", "desktop",
                               "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        wrong = int((np.frombuffer(grab, np.uint8).reshape(*SIZE, 3) != picture(file.stem)[..., None]).any(axis=2).sum())
        if wrong:
            sys.exit(f"{file.stem}: {wrong} pixel dello schermo diversi dall'immagine")
    except BaseException:  # mai lasciare l'immagine a tutto schermo
        player.terminate()
        raise
    return player


def level(head, c, name):
    """S della zona e dei quattro quadranti, con la regola dell'app: dal secondo 1, frame validi dei gradini pieni. Per il
    nero, che sta fuori dalla zona valida, il tempo lungo. E i tempi usati, in ms."""
    e = c["exposure_ns"]
    settled = (c["timestamp_ns"] - c["timestamp_ns"][0]) / 1e9 >= a.SETTLE_S
    valid = a.valid_frames(c, float(head["iso_min"]))
    steps = [e.max()] if name == "nero" else a.full_steps(valid[settled], e[settled])
    used = settled & np.isin(e, steps) & (valid | (name == "nero"))
    green = np.stack([(c["mean_g1"] + c["mean_g2"]) / 2, *(c[f"quad{k}"] for k in (1, 2, 3, 4))])
    s = (green - c["black_g"]) / (e / 1e9)
    return (s[:, used].mean(axis=1) if used.any() else np.full(5, np.nan)), [int(x / 1e6) for x in steps]


def judge(levels):
    """(esito, righe [nome, misurato, atteso, scarto, scarto minimo e massimo nei quadranti]). Vale il numero della zona intera."""
    white = (levels["bianco-inizio"] + levels["bianco-fine"]) / 2
    black = levels["nero"] / white
    rows = []
    for name in [*QUARTERS, "meta", "meta-altra", "sedicesimo"]:
        lit = picture(name).mean() / 255
        want = lit + (1 - lit) * black
        gap = levels[name] / white / want - 1
        rows.append((name, levels[name][0] / white[0], want[0], gap[0], gap[1:].min(), gap[1:].max()))
    drift = levels["bianco-fine"][0] / levels["bianco-inizio"][0] - 1
    total = (sum(levels[q] for q in QUARTERS) - 3 * levels["nero"])[0] / white[0] - 1
    halves = (levels["meta"] + levels["meta-altra"] - levels["nero"])[0] / white[0] - 1
    print(f"nero / bianco {black[0]:.3%}\nbianco, fine contro inizio {drift:+.2%} (limite {WHITE_MAX:.0%})\n"
          f"quattro posizioni di 1 su 4, sommate, contro il bianco {total:+.2%} (limite {SUM_MAX:.0%})\n"
          f"due metà sommate, contro il bianco {halves:+.2%} (solo informazione)")
    gaps = {r[0]: r[3] for r in rows}
    if not (abs(drift) <= WHITE_MAX and abs(total) <= SUM_MAX and np.isfinite(list(gaps.values())).all()):
        return "NON GIUDICABILE", rows
    return ("PASS" if all(abs(gaps[n]) <= limit for n, limit in LIMIT.items()) else "FAIL"), rows


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("step", choices=["immagini", "schermo", "cattura", "giudica"])
    ap.add_argument("folder", type=Path)
    ap.add_argument("out", type=Path, nargs="?")
    args = ap.parse_args(argv)
    if args.step == "immagini":
        args.folder.mkdir(parents=True, exist_ok=True)
        for name in ORDER:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{SIZE[1]}x{SIZE[0]}", "-i", "-",
                            str(args.folder / f"{name}.png")], input=picture(name).tobytes(), check=True)
        return 0
    if args.step == "giudica":
        levels = {}
        for name in ORDER:
            levels[name], steps = level(*a.read_capture(args.folder / name), name)
            print(f"{name:14} {levels[name][0]:9.1f} DN/s  tempi {steps}")
        result, rows = judge(levels)
        for name, got, want, gap, low, high in rows:
            print(f"{name:14} misurato {got:.4f}  atteso {want:.4f}  scarto {gap:+.2%} (limite {LIMIT.get(name, np.nan):.0%})  quadranti da {low:+.2%} a {high:+.2%}")
        print("ESITO:", result)
        return {"PASS": 0, "FAIL": 1}.get(result, 2)
    if args.step == "cattura" and not args.out:
        ap.error("manca la cartella delle catture")
    for name in ORDER:
        player = show(args.folder / f"{name}.png")
        try:
            print(f"{name}: schermo uguale all'immagine", flush=True)
            if args.step == "cattura" and cattura.main([str(args.out / name), str(SECONDS), "--video", f"{name}.png"]):
                return 1
        finally:
            player.terminate()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
