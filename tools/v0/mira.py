"""Controllo rapido della mira del telefono, solo un aiuto: non dà nessun PASS, decide il video 12 intero (ADR 0053).

Uso: python tools/v0/mira.py out/st-basso-mira

Cartelle 1, 2, 3 … nell'ordine dei tentativi: circa 15 secondi su un bianco fermo in Gioco SDR (cattura.py). Stampa i quattro
quadranti divisi per la loro media, nell'ordine del sensore, e lo scarto dalla forma buona. Il verso in cui pende il telefono non
si sa: nelle catture storte non era stato scritto. MISURATO."""
import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import analyze_dng as a
import m5b_passo2 as m
import m5b_saturazione as p

GOOD = (1.020, 1.000, 1.003, 0.975)  # alto sx, alto dx, basso sx, basso dx: solo questo telefono e questo montaggio (autore)
OFF_MAX = 0.01
SAME = 0.002  # sotto, tra due tentativi non si distingue: in una cattura ferma i bianchi variano fino a 0,0026


def shape(folder):
    """Quadranti divisi per la loro media su un bianco fermo; errore se la luce cambia o non è leggibile."""
    p.white_only(folder)
    head, c = a.read_capture(folder)
    t = (c["timestamp_ns"] - c["timestamp_ns"][0]) / 1e9
    # la media: è quella con cui è stata scritta GOOD
    quads = m.quad_shape(c, np.flatnonzero(a.valid_frames(c, float(head["iso_min"])) & (t >= a.SETTLE_S)), np.mean)
    assert quads is not None, f"{folder}: mancano i quadranti"
    return quads


def off(quads):
    return float(np.max(np.abs(quads - GOOD)))


def trend(now, before):
    if abs(now - before) < SAME:
        return "come prima"
    return "migliora" if now < before else "peggiora"


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", type=Path)
    before = None
    for folder in sorted((f for f in ap.parse_args(argv).folder.iterdir() if f.is_dir()), key=lambda f: int(f.name)):
        try:
            quads = shape(folder)
        except (AssertionError, FileNotFoundError) as e:
            print(f"{folder.name}: DA RIFARE, {e}")
            continue
        now = off(quads)
        print(f"{folder.name}: quadranti {'  '.join(f'{q:.3f}' for q in quads)}; scarto {'  '.join(f'{d:+.3f}' for d in quads - GOOD)}; "
              f"massimo {now:.3f}, {'LONTANO dalla' if now > OFF_MAX else 'vicino alla'} forma buona (limite {OFF_MAX})"
              + (f"; {trend(now, before)}" if before is not None else ""))
        before = now
    print("Solo un aiuto per la mira: decide il video 12 intero, limite 0,04.")


if __name__ == "__main__":
    main(sys.argv[1:])
