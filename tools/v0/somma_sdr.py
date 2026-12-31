"""Somma di rosso, verde e blu pieni divisa per il bianco (ADR 0030, sezione 3d) sulle catture SDR del video della saturazione:
la tabella di docs/proposta-equilibrio-colore.md. 1 = in equilibrio con il bianco.

I quadranti del CSV sono solo sul verde: la loro differenza vale per quel canale.

    python tools/v0/somma_sdr.py out/m5b-saturazione/gioco-20 out/m5b-saturazione/gioco-21 ...

Sulla LG (ADR 0057, solo INFO), con i valori di Colore nel menu di colore-a, colore-b e, se c'è, colore-c:

    python tools/v0/somma_sdr.py out/lg-colore/* out/calibrazione-sdr/colore/film-1 out/calibrazione-sdr/colore/film-2 --valori 50,45
"""
import argparse
import sys
from pathlib import Path

import m5b_saturazione as s
import numpy as np

FULL = [(c, 100) for c in ("rosso", "verde", "blu")]
LG = ("colore-a", "colore-b", "colore-c")  # poi colore-a2, il ritorno
RETURN_MAX = 0.010  # la somma media torna entro questo (autore, ADR 0057)
STEP = 5  # scatti di Colore tra colore-a e colore-b, su una scala 0-100


def full_sum(folder):
    """(somma sui canali R, G, B; somma sul verde nei quattro quadranti; la cattura letta). Vale per i due video, HEVC e H.264."""
    seq = s.sdr_seq(folder) or s.SEQ
    r = s.analyze(folder, seq)
    assert r["redo"] is None, f"{folder}: {r['redo']}"
    head, c, t, tracts = s.load(folder, seq)
    quads = []
    for k in range(1, 5):
        v = {**c, "mean_g1": c[f"quad{k}"], "mean_g2": c[f"quad{k}"]}
        x = {}
        for g, (i0, i1, _) in zip(seq["segments"], tracts):
            idx = np.arange(i0, i1 - 1)
            idx = idx[t[idx] >= t[i0] + s.a.SETTLE_S]
            x.setdefault((g.get("color"), g.get("saturationPct")) if g["role"] == "satColor" else g["role"], []).append(
                (t[idx].mean(), s.read_channel(v, idx, float(head["iso_min"]))[0]))
        wt, ws = zip(*x["satWhite"])
        quads.append(sum(y / np.interp(at, wt, ws) for p in FULL for at, y in x[p]))
    return sum(r["patches"][p]["x"] for p in FULL), np.array(quads), r


def crossing(settings, sums):
    """Valore del menu in cui la retta tra i due punti più vicini a 1 fa 1. Fuori dai valori misurati è un prolungamento."""
    i = np.argsort(np.abs(np.asarray(sums) - 1))[:2]
    (x0, x1), (y0, y1) = np.asarray(settings, float)[i], np.asarray(sums)[i]
    return float(x0 + (1 - y0) * (x1 - x0) / (y1 - y0))


def lg_step(settings, sums):
    """Regole dell'ADR 0057: cosa catturare adesso o, dopo il ritorno, il candidato. settings e sums: {cattura: Colore} e {cattura: somma media}."""
    a, b, c = LG
    start, first = settings[a], sums[a]
    if "colore-a2" in sums:
        back = f"ritorno {sums['colore-a2'] - first:+.4f} (massimo {RETURN_MAX})"
        if abs(sums["colore-a2"] - first) > RETURN_MAX:
            return f"NESSUN VERDETTO: {back}"
        best = min(settings, key=lambda n: abs(sums[n] - 1))
        return f"ritorno valido, {back}; INFO, candidato: Colore {settings[best]}, somma media {sums[best]:.3f}. Decide l'autore"
    if b not in sums:
        return f"adesso colore-b, Colore {start - STEP if first > 1 else start + STEP}"
    if c not in sums and abs(sums[b] - first) > RETURN_MAX:  # sotto, la retta tra i due punti non dice niente
        third = round(crossing([start, settings[b]], [first, sums[b]]))
        if third not in settings.values() and 0 <= third <= 100:
            return f"adesso colore-c, Colore {third}"
    return f"adesso colore-a2, Colore {start} (ritorno)"


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folders", nargs="+", type=Path)
    ap.add_argument("--valori", help="valori di Colore nel menu di colore-a, colore-b e colore-c, per esempio 50,45 (LG)")
    args = ap.parse_args(argv)
    caps = [(f.name, *full_sum(f)) for f in args.folders]  # una lista: due cartelle possono avere lo stesso nome
    print("cattura | rosso | verde | blu | media | quadranti (verde) | video")
    for n, x, q, r in caps:
        print(" | ".join([n, *(f"{v:.3f}" for v in (*x, x.mean())), f"{q.min():.3f}–{q.max():.3f}", r["video"]]))
    print("\npatch al 50% (R / G / B rispetto al bianco): dipendono anche dalla gamma, non decidono")
    for n, _, _, r in caps:
        print(" | ".join([n, *(f"{k[0]} {' / '.join(f'{v:.3f}' for v in p['x'])}" for k, p in r["patches"].items() if k[1] == 50)]))
    if args.valori:
        lg = {n: (float(x.mean()), r["video"]) for n, x, _, r in caps if n.startswith("colore-")}
        settings = dict(zip(LG, map(int, args.valori.split(","))))
        assert set(lg) - {"colore-a2"} == set(settings), f"valori {settings} e catture {sorted(lg)} non corrispondono"
        assert len({video for _, video in lg.values()}) == 1, "HEVC e H.264 insieme: il confronto sul colore è NON VERIFICATO (ADR 0057)"
        print(f"\nLG: {lg_step(settings, {n: mean for n, (mean, _) in lg.items()})}")


if __name__ == "__main__":
    main(sys.argv[1:])
