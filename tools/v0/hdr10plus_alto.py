"""HDR10+ in Film HDR: local dimming Alto contro Basso (ADR 0051, sezione 5).

Uso, anche a metà: python tools/v0/hdr10plus_alto.py out/hdr10plus-film-alto out/hdr10plus-film --mostrato si|no

Cartelle della prima: b-alto, a-alto (INFO), b-basso (il controllo). La seconda è la prova con Basso: b e a2."""
import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import hdr10plus_film as film
import picco_alto as alto
import picco_gioco_hdr as one

VIDEOS = {"b-alto": film.SEQ_B, "a-alto": film.SEQ_A, "b-basso": film.SEQ_B}
OLD = {"b": film.SEQ_B, "a2": film.SEQ_A}


def verdicts(new, old, shown=None):
    """[(prova, esito, testo)]: Basso è la cattura b, la stessa del controllo (regole dell'autore)."""
    missing = [n for n in ("b-alto", "b-basso") if n not in new] + ["b"] * ("b" not in old)
    lost = alto.unreadable(new["b-alto"]) if "b-alto" in new else []
    stop = [("GRADINI NON LEGGIBILI IN ALTO", "FERMARSI", ", ".join(f"{n:.0f}" for n in lost) + " nits: prima si decide come rifarli")] if lost else []
    if missing:
        return [*stop, ("CATTURE", "MANCA", ", ".join(missing))]
    diff = {n: d for n, d in one.change(old["b"], new["b-basso"]).items() if n >= alto.LOW}
    ok = np.isfinite(list(diff.values())).all() and max(map(abs, diff.values())) <= film.REPEAT_MAX
    out = [*stop, ("CONTROLLO, B IN BASSO", "PASS" if ok else "FAIL", f"massimo {one.largest(diff)} (limite {film.REPEAT_MAX:.0%})"),
           ("HDR10+ IN ALTO", {None: "MANCA", "no": "NO", "si": "SÌ"}[shown], "lo dice l'autore, dallo schermo")]
    if not ok:
        return [*out, ("ALTO CONTRO BASSO", "NESSUN VERDETTO", "la TV non è tornata uguale")]
    high, low, _ = alto.compare(new["b-alto"], old["b"])
    result = "ALTO PIÙ VICINO" if low - high > film.BETTER_MIN else "BASSO PIÙ VICINO" if high - low > film.BETTER_MIN else "PARI, decide l'autore"
    return [*out, ("ALTO CONTRO BASSO", "INFO, NESSUN VERDETTO" if lost else result,
                   f"errore di B da {alto.LOW} a {alto.TOP}: Alto {high:.2%}, Basso {low:.2%} (serve oltre {film.BETTER_MIN:.0%})")]


def load(root, videos, clipped):
    out = {}
    for name, seq in videos.items():
        if (root / name).is_dir():
            try:
                out[name] = film.two.read_steps(root / name, seq, clipped)
            except (AssertionError, FileNotFoundError) as e:
                print(f"{root.name}/{name}: DA RIFARE, {e}")
    return out


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("alto", type=Path)
    ap.add_argument("basso", type=Path)
    ap.add_argument("--mostrato", choices=("si", "no"), help="con B in Alto la TV ha scritto HDR10+?")
    args = ap.parse_args(argv)
    found = {f.name for f in args.alto.iterdir() if f.is_dir()}
    assert found <= VIDEOS.keys(), f"cartelle non previste: {sorted(found - VIDEOS.keys())}"
    new, old = load(args.alto, VIDEOS, True), load(args.basso, OLD, False)
    for name, other in (("b-alto", "b"), ("a-alto", "a2")):
        if name in new and other in old:
            alto.table(name, other, new[name], old[other])
    print()
    for name, result, text in verdicts(new, old, args.mostrato):
        print(f"{name}: {result} {text}")


if __name__ == "__main__":
    main(sys.argv[1:])
