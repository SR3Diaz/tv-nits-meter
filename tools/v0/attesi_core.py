"""Numeri degli script per ogni cattura vera del video 12, da confrontare con core (gradlew :core:realCaptures).

Uso: python tools/v0/attesi_core.py out        (scrive out/attesi-core.csv: cattura, grandezza, valore)
I CSV scritti dall'app si saltano e si elencano: core li ha già letti, e realCaptures legge solo quelli della v0.
Con --uguale <altro attesi-core.csv> controlla che i numeri siano gli stessi: per rileggere i CSV scritti dall'app."""
import argparse
import itertools
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import gamma_info as g
import seconda_tv


def values(cap):
    """{grandezza: valore}, solo quelle con un numero."""
    out = {"media": g.mean_gamma(cap["patches"])[0], "nero/bianco": g.black_white(cap), "riempimento": max(seconda_tv.fills(cap))}
    for p in cap["patches"]:
        if p["seg"]["role"] == "gammaGrey":
            out[f"rapporto {p['seg']['code']}"], out[f"gamma {p['seg']['code']}"] = p["ratio"], p["gamma"]
    for i, q in enumerate(g.quad_gammas(cap) or [], start=1):
        out[f"quadrante {i}"] = q
    for code, change in g.settling(cap).items():
        if np.isfinite(out.get(f"gamma {code}", np.nan)):
            out[f"assestamento {code}"] = change
    for ref in g.REFERENCES:
        for code, three in g.gaps(cap, ref).items():
            for name, x in zip(("", " min", " max"), three, strict=True):
                out[f"scarto {ref} {code}{name}"] = x
    return {k: float(v) for k, v in out.items() if np.isfinite(v)}


def from_app(folder):
    """CSV scritto dall'app (Csv.kt): prima delle colonne ha la riga "# block=frames", che la v0 non scrive."""
    with (folder / "frames.csv").open(encoding="utf-8") as f:
        return "# block=frames\n" in itertools.takewhile(lambda line: line.startswith("#"), f)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("root", type=Path)
    ap.add_argument("--uguale", type=Path)
    args = ap.parse_args(argv)
    root = args.root
    rows = ["cattura,grandezza,valore"]
    folders = sorted(p.parent for p in root.rglob("frames.csv"))
    if args.uguale is None:
        app = [f for f in folders if from_app(f)]
        print(f"{len(app)} CSV dell'app saltati: {', '.join(f.relative_to(root).as_posix() for f in app) or 'nessuno'}")
        folders = [f for f in folders if f not in app]
    for folder in folders:
        try:
            if g.video_id(folder) != 12:
                continue
            cap = g.load(folder, 12)
        except (AssertionError, ValueError) as why:
            print(f"{folder}: saltata, {why}")
            continue
        if cap["lost"] is not None:
            print(f"{folder}: saltata, sincronia persa")
            continue
        rows += [f"{folder.relative_to(root).as_posix()},{k},{v!r}" for k, v in values(cap).items()]
    (root / "attesi-core.csv").write_text("\n".join(rows) + "\n", encoding="utf-8", newline="")
    print(f"{len({r.split(',')[0] for r in rows[1:]})} catture, {len(rows) - 1} numeri")
    if args.uguale is None:
        return 0
    one, two = ({x.rsplit(",", 1)[0]: float(x.rsplit(",", 1)[1]) for x in y} for y in
                (rows[1:], args.uguale.read_text(encoding="utf-8").splitlines()[1:]))
    bad = sorted(k for k in one.keys() | two.keys() if abs(one.get(k, np.inf) - two.get(k, -np.inf)) > 1e-9)
    print(f"{len(one)} numeri riletti, {len(bad)} diversi", *bad, sep="\n")
    return 1 if bad or not one else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
