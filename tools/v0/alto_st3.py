"""Gioco HDR, local dimming Alto: ST.2084 -3 contro -2, e -3 con Contrasto 43. Solo INFO (ADR 0061).

Uso, anche a metà serata: python tools/v0/alto_st3.py out/alto-st-3

Cartelle: inclinazione (video 12 in SDR), poi quelle di ORDER, in quell'ordine. Finché ne manca una dice solo quali sono buone:
i numeri si leggono alla fine. I rapporti sono MISURATI, i nits sono i nominali."""
import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import picco_alto as alto
import picco_fase2 as two
import picco_gioco_hdr as one
import st_basso as st

FIVE = BASE, FIVE_3, FIVE_43, BACK = "cinque-1000-st-2", "cinque-1000-st-3", "cinque-1000-st-3-c43", "cinque-1000-st-2-ritorno"
BLACK = BLACK_2, BLACK_3, BLACK_43 = "nero-1000-st-2", "nero-1000-st-3", "nero-1000-st-3-c43"
ORDER = BASE, BLACK_2, FIVE_3, BLACK_3, BLACK_43, FIVE_43, BACK
# Regole dell'autore (ADR 0061), scritte prima delle catture. 2 punti, 20% e 2% sono quelli dell'ADR 0053. Si giudica il verde.
DISTINCT_MIN = 4
MUST_READ = 204  # fin qui un gradino non leggibile non può essere saturazione: la cattura è da rifare


def spoiled(levels):
    return [n for n, s in levels.items() if n <= MUST_READ and not np.isfinite(s)]


def common(caps, names):
    """Gradini fino a 1000 nits leggibili in tutte le catture di uno sfondo."""
    return [n for n in caps[names[0]] if n <= alto.TOP * two.NEAR and all(np.isfinite(caps[k][n]) for k in names)]


def saturated(folder, seq):
    """Gradini saturi anche alla posa più corta. Solo per i video con lo sfondo acceso: su nero i tratti si trovano in un altro modo."""
    _, c, _, tracts = two.p.load(folder, seq, True)
    short = c["exposure_ns"] == c["exposure_ns"].min()
    return sorted({s["nits"] for s, (i0, i1, _) in zip(seq["segments"], tracts)
                   if s["role"] != "peakSettle" and np.median(c["sat_frac"][i0:i1][short[i0:i1]]) > two.a.SAT_MAX})


def verdicts(caps):
    """[(prova, esito, testo)] dalle catture {cartella: gradini}."""
    if bad := [f"{n} ({', '.join(f'{x:.0f}' for x in lost)} nits)" for n in caps if (lost := spoiled(caps[n]))]:
        return [("CATTURE", "DA RIFARE", f"gradini non leggibili in {', '.join(bad)}")]
    if missing := [n for n in ORDER if n not in caps]:
        return [("CATTURE", "MANCA", ", ".join(missing))]
    diff = {n: d for n, d in one.change(caps[BASE], caps[BACK]).items() if np.isfinite(d)}
    ok = max(map(abs, diff.values())) <= two.REPEAT_MAX
    out = [("RITORNO A -2", "PASS" if ok else "FAIL", f"massimo {one.largest(diff)} (limite {two.REPEAT_MAX:.0%}), {len(diff)} gradini leggibili in tutte e due")]
    if not ok:
        return [*out, ("ST.2084 -3", "NESSUN VERDETTO", "la serata non vale")]
    steps = {n: common(caps, names) for names in (FIVE, BLACK) for n in names}
    cut = {n: {k: caps[n][k] for k in steps[n]} for n in ORDER}
    out += [(f"GRADINI USATI SU {title}", "INFO", ", ".join(f"{n:.0f}" for n in steps[name])) for title, name in (("5 NITS", BASE), ("NERO", BLACK_2))]
    e2, e3, e43 = (st.error(cut[n]) for n in (BASE, FIVE_3, FIVE_43))
    dark, text = st.too_dark(cut[BLACK_3], -3)
    better = e2 - e3 >= st.BETTER_MIN
    out += [("a) SU 5 NITS ERRORE PIÙ BASSO A -3", "SÌ" if better else "NO",
             f"{e2:.2%} a -2, {e3:.2%} a -3: {(e2 - e3) * 100:+.2f} punti in meno (servono almeno {st.BETTER_MIN * 100:.0f})"),
            ("b) SU NERO ENTRO IL LIMITE", "NO" if dark else "SÌ", text),
            ("-3 MIGLIORE DI -2", "SÌ, INFO" if better and not dark else "NO", "Contrasto 50, servono tutte e due")]
    dark, text = st.too_dark(cut[BLACK_43], "-3 con Contrasto 43")
    near, (count, lost) = e43 - e2 <= st.BETTER_MIN, alto.distinct(caps[BLACK_43])
    return [*out, ("a) SU 5 NITS ERRORE ENTRO 2 PUNTI", "SÌ" if near else "NO", f"{e43:.2%} a -3 con Contrasto 43, {e2:.2%} a -2 con Contrasto 50: {(e43 - e2) * 100:+.2f} punti"),
            ("b) SU NERO ENTRO IL LIMITE", "NO" if dark else "SÌ", text),
            ("c) GRADINI DISTINTI OLTRE 1000 SU NERO", "SÌ" if count >= DISTINCT_MIN else "NO",
             f"{count} su 5 (servono almeno {DISTINCT_MIN})" + (f", {lost} non leggibili" if lost else "")),
            ("-3 CON CONTRASTO 43 INTERESSANTE", "SÌ, INFO" if near and not dark and count >= DISTINCT_MIN else "NO", "servono tutte e tre")]


def table(caps, names, sat):
    """Una riga per gradino e una colonna per cattura; la prima colonna è -2 a Contrasto 50. sat: {cattura: gradini saturi}."""
    steps = common(caps, names)
    lost = [n for n in caps[names[0]] if alto.judged(n) and n not in steps]
    pq = {k: alto.off_pq(caps[k], lost) for k in names}

    def row(title, cells):
        return f"  {title:>24} | " + " | ".join(f"{c:>24}" for c in cells)

    def cell(k, n):
        return f"{pq[k][n]:+.1%}" if np.isfinite(pq[k][n]) else "SATURO" if n in sat.get(k, ()) else "NON LEGGIBILE"

    def against(value):
        return [f"{value(caps[k]) / value(caps[names[0]]) - 1:+.1%}" for k in names]

    def white(x):
        return x[203.703]

    def top(x):
        return np.nanmax(list(x.values()))
    whole = {k: np.isfinite(list(caps[k].values())).all() for k in names}
    stops = {k: one.top({n: s for n, s in caps[k].items() if n >= alto.LOW}) for k in names}
    seen = {k: alto.distinct(caps[k]) for k in names}
    return [f"\nScarto dalla PQ, scala migliore da {alto.LOW} a {steps[-1]:.0f} nits, gli stessi gradini in tutte (MISURATO)", row("gradino", names),
            *(row(f"{n:.0f}{'' if n in steps and alto.judged(n) else ' INFO'}", [cell(k, n) for k in names]) for n in caps[names[0]]),
            row("errore", [f"{st.error({n: caps[k][n] for n in steps}):.2%}" for k in names]),
            row("luce a 203 nits, DN/s", [f"{white(caps[k]):.0f}" for k in names]), row("contro la prima", against(white)),
            row("luce massima, DN/s", [f"{'' if whole[k] else 'almeno '}{top(caps[k]):.0f}" for k in names]),
            row("contro la prima", [x if whole[k] and whole[names[0]] else "non si sa" for k, x in zip(names, against(top))]),
            row("si ferma a", [("non si sa" if not whole[k] else "sale sempre" if stops[k] is None else f"{stops[k]:.0f} nits") for k in names]),
            row("distinti oltre 1000", [f"{seen[k][0]} su 5" + (f", {seen[k][1]} non leggibili" if seen[k][1] else "") for k in names])]


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", type=Path)
    root = ap.parse_args(argv).folder
    found = {f.name for f in root.iterdir() if f.is_dir()}
    assert found <= {"inclinazione", *ORDER}, f"cartelle non previste: {sorted(found - {'inclinazione', *ORDER})}"
    tilt = st.inclination(root)
    caps = {n: x for n in ORDER if n in found and (x := alto.load(root, n, True))}
    lines = verdicts(caps)
    if len(caps) == len(ORDER) and lines[0][1] != "DA RIFARE":
        sat = {n: saturated(root / n, two.SEQUENCES["f2-cinque-1000-nits.mp4"]) for n in FIVE}
        print("\n".join([*table(caps, FIVE, sat), *table(caps, BLACK, {})]))
        print("\nSaturi su 5 nits: " + "; ".join(f"{n}: {', '.join(f'{x:.0f}' for x in s) or 'nessuno'}" for n, s in sat.items()))
        if tilt[1] != "PASS":
            lines = [("ST.2084 -3", "NESSUN VERDETTO", "prima l'inclinazione")]
    else:
        for n, x in caps.items():
            print(f"{n}: {'DA RIFARE' if spoiled(x) else 'buona'}")
    print()
    for name, result, text in (tilt, *lines):
        print(f"{name}: {result} {text}")


if __name__ == "__main__":
    main(sys.argv[1:])
