"""HDR10+ in Film HDR dalla USB della TV: con i metadati dinamici la curva cambia? È più vicina alla PQ? (ADR 0051)

Uso, anche a metà serata: python tools/v0/hdr10plus_film.py out/hdr10plus-film [--mostrato si|no]

Cartelle: inclinazione (video 12 in Film SDR), a1, b, a2. Una cattura da rifare si sposta altrove. A e B hanno le stesse
immagini: li distingue solo video.txt, il nome letto sullo schermo. --mostrato: con B la TV ha scritto HDR10+?
I rapporti sono MISURATI; i nits scritti sono i nominali dei gradini."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import gamma_info
import picco_fase2 as two
import picco_gioco_hdr as one

SEQ_A, SEQ_B = json.loads((Path(__file__).parent / "hdr10plus.json").read_text(encoding="utf-8"))["sequences"]
CAPTURES = {"a1": SEQ_A, "b": SEQ_B, "a2": SEQ_A}
# Regole dell'autore (ADR 0051), scritte prima delle catture. Si giudica il verde, da 50 nits in su.
REPEAT_MAX, CHANGE_MIN, BETTER_MIN = 0.02, 0.04, 0.02  # inclinazione: two.TILT_MAX, 0,04
LOW, HIGH = two.JUDGED_FROM, 1000
NOT_SHOWN = {None: "Manca --mostrato: scrivere se con B la TV ha mostrato HDR10+.",
             "no": "Con B la TV NON ha mostrato HDR10+: un risultato uguale non dimostra che HDR10+ non serva.",
             "si": "Con B la TV ha mostrato HDR10+."}


def shape(levels):
    return two.error(levels, LOW, HIGH)


def verdicts(caps, shown=None):
    """[(prova, esito, testo)] dalle catture {cartella: gradini}. B si confronta con la media delle due A."""
    if missing := [n for n in CAPTURES if n not in caps]:
        return [("CATTURE", "MANCA", ", ".join(missing))]
    bad = [n for n, x in caps.items() if not np.isfinite([s for k, s in x.items() if k >= LOW]).all()]
    if bad:
        return [("CATTURE", "DA RIFARE", f"gradini non leggibili in {', '.join(bad)}")]
    diff = {n: d for n, d in one.change(caps["a1"], caps["a2"]).items() if n >= LOW}
    ok = max(map(abs, diff.values())) <= REPEAT_MAX
    out = [("A PRIMA E DOPO", "PASS" if ok else "FAIL", f"massimo {one.largest(diff)} (limite {REPEAT_MAX:.0%})")]
    if not ok:
        return [*out, ("HDR10+", "NESSUN VERDETTO", "le due A sono diverse")]
    base = {n: (caps["a1"][n] + caps["a2"][n]) / 2 for n in caps["a1"]}
    diff = {n: d for n, d in one.change(base, caps["b"]).items() if n >= LOW}
    low, high = ({n: d for n, d in diff.items() if (n <= one.JUDGED_TO) == side} for side in (True, False))
    changed = max(map(abs, low.values())) > CHANGE_MIN
    ea, eb = shape(base), shape(caps["b"])
    better = "B, HDR10+" if ea - eb > BETTER_MIN else "A, SOLO HDR10" if eb - ea > BETTER_MIN else "PARI"
    return [*out, ("B CONTRO A", "CAMBIA" if changed else "NON CAMBIA",
                   f"da {LOW} a {HIGH} nits: {one.largest(low)} (limite {CHANGE_MIN:.0%}). INFO, oltre: {one.largest(high)}"),
            ("PIÙ VICINO ALLA PQ", better, f"errore da {LOW} a {HIGH}: A {ea:.1%}, B {eb:.1%} (serve oltre {BETTER_MIN:.0%} di differenza)"),
            ("HDR10+ SULLA TV", {None: "MANCA", "no": "NO", "si": "SÌ"}[shown], NOT_SHOWN[shown])]


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", type=Path)
    ap.add_argument("--mostrato", choices=("si", "no"), help="con B la TV ha scritto HDR10+?")
    args = ap.parse_args(argv)
    found = {f.name for f in args.folder.iterdir() if f.is_dir()}
    assert found <= {"inclinazione", *CAPTURES}, f"cartelle non previste: {sorted(found - {'inclinazione', *CAPTURES})}"
    lines = [("INCLINAZIONE", "MANCA", "serve la cattura del video 12 in Film SDR")]
    if "inclinazione" in found:
        try:
            lines = [two.tilt(gamma_info.quad_gammas(gamma_info.load(args.folder / "inclinazione", 12)))]
        except (AssertionError, FileNotFoundError) as e:
            lines = [("INCLINAZIONE", "DA RIFARE", str(e))]
    caps = {}
    for name, seq in CAPTURES.items():
        if name in found:
            try:
                caps[name] = two.read_steps(args.folder / name, seq)
            except (AssertionError, FileNotFoundError) as e:
                print(f"{name}: DA RIFARE, {e}")
    for name, levels in caps.items():
        white, stop = levels[203.703], one.top({n: s for n, s in levels.items() if n >= LOW})
        print(f"\n{name}: {CAPTURES[name]['file']}\n  gradino | luce / 203 (MISURATO) | contro a1")
        for n, s in levels.items():
            against = f"{s / caps['a1'][n] - 1:+.1%}" if "a1" in caps else "-"
            print(f"  {n:7.0f} | {s / white:7.3f} | {against}{' INFO' if n < LOW or n > one.JUDGED_TO else ''}")
        print(f"  errore da {LOW} a {HIGH}: {shape(levels):.2%}; la luce "
              + ("sale fino all'ultimo gradino, o un gradino non è leggibile" if stop is None else f"si ferma a {stop:.0f} nits"))
    print()
    for name, result, text in [*lines, *verdicts(caps, args.mostrato)]:
        print(f"{name}: {result} {text}")


if __name__ == "__main__":
    main(sys.argv[1:])
