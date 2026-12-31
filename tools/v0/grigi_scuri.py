"""Grigi al 10% e al 5% (ADR 0043): prova di laboratorio, solo INFO, mai nell'app.

Uso: python tools/v0/grigi_scuri.py out/grigi-scuri/gioco-1 [altre catture]
Cattura: python tools/v0/cattura.py out/grigi-scuri/gioco-1 205 --tempi 8.333,33.333,133.333,533.333

Con la posa da 533 ms gli impulsi del preambolo non si leggono: il video ha un solo impulso lungo d'inizio e si riconosce
dalle durate. Il 5% resta sotto la zona valida anche a 533 ms: si dà solo il rapporto, senza gamma. Accanto a ogni grigio
c'è quanta della sua luce si vede anche con la patch nera (alone, riflessi, nero della TV): non si sottrae (ADR 0026)."""
import argparse
import itertools
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import analyze_dng as a
import m5b_passo2 as m

SEQ = json.loads((Path(__file__).parent / "grigi-scuri.json").read_text(encoding="utf-8"))["sequences"][0]
SAME_EDGE_S = 3.0  # il segmento più corto dura 8 s
START_S, START_TOL_S = 5.0, 1.0  # impulso d'inizio; con pose da 533 ms il bordo si vede entro circa un secondo


def analyze(folder):
    """[(segmento, S, tempi usati, S al tempo più lungo)], oppure una frase che dice perché la cattura va rifatta."""
    a.ON_S = m.ON_NITS / m.K_FILM_PASSO2
    head, c = a.read_capture(folder)
    t, tracts = a.lit_tracts(c)
    start = next((tr for tr in tracts if abs(a.duration(t, tr) - START_S) <= START_TOL_S), None)
    if start is None:
        return "impulso d'inizio non letto"
    # nel buio c'è un frame utile ogni 0,8 s e lo stesso cambio può contare due volte: vale il primo
    edges = m.find_edges(t, c, t[start[1]] + m.BLACK_SKIP_S)
    after = m.tracts_between(t, [x for k, x in enumerate(edges) if k == 0 or x[0] - edges[k - 1][0] > SAME_EDGE_S])
    segments = SEQ["segments"]
    if len(after) < len(segments) or any(abs(d / g["durationS"] - 1) > a.SYNC_TOL for (_, _, d), g in zip(after, segments)):
        return f"SINCRONIA_PERSA, durate (s): {[round(d, 1) for _, _, d in after]}"
    s, _ = a.frame_signal(c)
    e, valid = c["exposure_ns"], a.valid_frames(c, float(head["iso_min"]))
    out, linear = [], set()
    for seg, (i0, i1, _) in zip(segments, after):
        idx = np.arange(i0, i1 - 1)
        idx = idx[t[idx] >= t[i0] + a.SETTLE_S]
        full = a.full_steps(valid[idx], e[idx])
        for pair in itertools.pairwise(full):
            a1 = a.step_pairs(s[idx], valid[idx], e[idx], pair)
            if a1 is not None and abs(a1) > a.A1_MAX:
                return f"non lineare tra {pair[0] / 1e6:.0f} e {pair[1] / 1e6:.0f} ms ({a1:+.1%})"
            if a1 is not None:
                linear.add(tuple(pair))
        used = idx[valid[idx] & np.isin(e[idx], full)]
        out.append((seg, float(s[used].mean()) if len(used) else np.nan, full, float(s[idx][e[idx] == e.max()].mean())))
    if len(linear) < len(np.unique(e)) - 1:
        return "manca un controllo di linearità tra due pose vicine"
    return out


def report(patches):
    """Righe INFO: gamma dei grigi nella zona valida, solo il rapporto per gli altri, e quanta luce c'è anche nel nero."""
    whites = lambda j: np.mean([patches[j - 1][1], patches[j + 1][1]])
    dark = next(long / whites(j) for j, (seg, _, _, long) in enumerate(patches) if seg["role"] == "gammaBlack")
    out = [f"nero / bianco {dark:.3%} (STIMATO)"]
    for j, (seg, s, _, long) in enumerate(patches):
        if seg["role"] != "gammaGrey":
            continue
        v = (seg["code"] - 64) / 876
        ratio = (s if np.isfinite(s) else long) / whites(j)
        what = (f"gamma {m.gamma_point(ratio, v):.3f} (MISURATO), {ratio / v**2.2 - 1:+.1%} di luce rispetto a 2,2" if np.isfinite(s)
                else f"{ratio / v**2.2 - 1:+.1%} di luce rispetto a 2,2 (STIMATO, sotto la zona valida: niente gamma)")
        out.append(f"{v:.0%}: {what}; il nero è il {dark / ratio:.0%} della sua luce")
    return out


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folders", type=Path, nargs="+")
    bad = 0
    for folder in ap.parse_args(argv).folders:
        patches = analyze(folder)
        print(f"\n{folder}: {f'DA RIFARE, {patches}' if isinstance(patches, str) else 'letta'}")
        bad += isinstance(patches, str)
        for text in [] if isinstance(patches, str) else report(patches):
            print(f"   INFO {text}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
