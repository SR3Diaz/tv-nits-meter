"""Gioco SDR: Dettaglio ombre 0 contro -1, due volte ciascuno (ADR 0063). Solo ricerca: nessun valore cambia da solo.

Uso, anche a metà: python tools/v0/ombre_ripetizione.py out/ombre-ripetizione

Cartelle, in ordine: ombre0-a, ombre-1-a, ombre0-b, ombre-1-b (video 12). Finché non ci sono tutte e quattro dice solo se
una cattura è buona: i numeri che decidono si leggono dopo la quarta. I rapporti e le gamme sono MISURATI."""
import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import gamma_info
import prove_finali as p

# Regole dell'autore, scritte prima delle catture (ADR 0063).
SAME, WHITE, FLATTER, NEARER = 0.02, 0.01, 0.015, 1.0
FOLDERS = "ombre0-a", "ombre-1-a", "ombre0-b", "ombre-1-b"
EPS = 1e-9  # 2,22 - 2,20 in virgola mobile supera 0,02


def light_errors(greys):
    """{percento: errore percentuale di luce rispetto a V^2,2}."""
    return {k: 100 * ((k / 100) ** (gamma - 2.2) - 1) for k, gamma in greys.items()}


def distance(greys):
    return float(np.sqrt(np.mean(np.square(list(light_errors(greys).values())))))


def winner(gains, least):
    """gains: quanto -1 è meglio di 0 nelle due coppie."""
    return "VINCE -1" if min(gains) >= least - EPS else "VINCE 0" if max(gains) <= EPS - least else "PARI"


def verdicts(shots):
    """[(prova, esito, testo)]; shots: {cartella: (grigi, luce del bianco)} con tutte e quattro."""
    out = []
    for one, two in (("ombre0-a", "ombre0-b"), ("ombre-1-a", "ombre-1-b")):
        moved = {k: shots[two][0][k] - x for k, x in p.judged(shots[one][0]).items()}
        worst = max(moved, key=lambda k: abs(moved[k]))
        out.append((f"RIPETIZIONE {one[:-2]}", "PASS" if abs(moved[worst]) <= SAME + EPS else "FAIL", f"massimo {moved[worst]:+.3f} al {worst}% (limite {SAME}, dal 20 all'80%)"))
    whites = [shots[n][1] for n in FOLDERS]
    apart = max(whites) / min(whites) - 1
    out.append(("BIANCO", "PASS" if apart <= WHITE + EPS else "FAIL", f"{apart:.2%} tra il più alto e il più basso (limite {WHITE:.0%})"))
    if any(result == "FAIL" for _, result, _ in out):
        return [*out, ("PIATTEZZA", "NESSUN VERDETTO", ""), ("VICINANZA A 2,2", "NESSUN VERDETTO", "")]
    for title, of, least in (("PIATTEZZA", p.spread, FLATTER), ("VICINANZA A 2,2", distance, NEARER)):
        gains = [of(shots[f"ombre0-{x}"][0]) - of(shots[f"ombre-1-{x}"][0]) for x in "ab"]
        out.append((title, winner(gains, least), f"-1 meglio di 0 di {gains[0]:+.3f} (a) e {gains[1]:+.3f} (b), servono {least} in tutte e due"))
    return out


def read(folder):
    """(grigi, bianco, nero / bianco), oppure una frase che dice perché va rifatta."""
    try:
        greys, white = p.grey_gammas(folder)
        dark = gamma_info.black_white(gamma_info.load(folder, 12))
    except (AssertionError, FileNotFoundError) as e:
        return str(e) or "non si legge"
    if len(greys) != 8 or not np.isfinite([*greys.values(), white]).all():
        return "un grigio o il bianco non ha un numero"
    return greys, white, dark


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", type=Path)
    root = ap.parse_args(argv).folder
    shots = {n: read(root / n) for n in FOLDERS if (root / n).is_dir()}
    for name in FOLDERS:
        x = shots.get(name, "manca")
        print(f"{name}: " + ("MANCA" if x == "manca" else f"DA RIFARE, {x}" if isinstance(x, str) else "buona"))
    if len(shots) < 4 or any(isinstance(x, str) for x in shots.values()):
        print("I numeri si leggono quando ci sono tutte e quattro.")
        return
    for name, (greys, white, dark) in shots.items():
        print(f"\n{name}: bianco {white:.0f} DN/s, nero / bianco {dark:.3%} (INFO), massimo - minimo {p.spread(greys):.3f}, errore da 2,2 {distance(greys):.2f}% "
              f"(senza il 90%, INFO: {distance(p.judged(greys)):.2f}%)")
        print("  gamma: " + "  ".join(f"{k}% {x:.3f}" for k, x in greys.items()))
        print("  luce da 2,2: " + "  ".join(f"{k}% {x:+.1f}%" for k, x in light_errors(greys).items()))
    print()
    for name, result, text in verdicts({n: x[:2] for n, x in shots.items()}):
        print(f"{name}: {result} {text}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
