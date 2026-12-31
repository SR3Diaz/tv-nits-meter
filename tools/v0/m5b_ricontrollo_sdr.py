"""Ricontrollo dei valori SDR nuovi del QN90A: gamma, saturazione e bianco di Film e Gioco (ADR 0033).

Uso, anche a metà serata: python tools/v0/m5b_ricontrollo_sdr.py out/m5b-ricontrollo-sdr --prima out/m5b-saturazione/film-1

Cartelle, in ordine: film-1, gamma-film, gioco-20, gamma-gioco, film-2. --prima è Film con i valori vecchi. È una
verifica: non sceglie nessun valore. I rapporti sono MISURATI; dice "vicino a Film", mai "colore giusto"."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import m5b_saturazione as s

NAMES = ("film-1", "gamma-film", "gioco-20", "gamma-gioco", "film-2")
# Film con i valori vecchi (43 / 20 / ombre 0 / BT.1886 0): docs/validation/m5b.md, "Regolazione dell'autore".
FILM_REF = 2.409
FILM_REF_GREYS = dict(zip(s.GAMMA_REF_GREYS, (2.320, 2.389, 2.394, 2.383, 2.422, 2.404, 2.451, 2.388)))


def gamma_lines(name, gamma, ref, greys, target):
    """Verdetto con i limiti di S6, più la luce di ogni grigio rispetto alla gamma obiettivo (INFO)."""
    light = "  ".join(f"{(k - 64) / 876:.0%} {((k - 64) / 876) ** (g - target) - 1:+.1%}" for k, g in gamma.items())
    return [s.check_gamma(gamma, name, ref, greys), (name, "INFO", f"luce rispetto a una gamma {target}: {light}")]


def verdicts(caps, gammas, before):
    """Righe (prova, esito, testo). caps: catture della saturazione; gammas: {nome: gamma}; before: Film di prima."""
    out, state = s.common(caps)
    out = [x for x in out if x[0] != "S3"]  # S3 confronta Colore 23 e 25: qui il Colore non si cerca
    if state is not None:
        film, games, _, dist, _, _ = state
        for n, (e, _) in dist.items():
            out.append(("S5", "PASS" if e <= s.S5_MIN else "FAIL", f"Gioco con Colore {n} contro Film: E {e:.4f} (max {s.S5_MIN})"))
            light = games[n]["white"][1] / film["white"][1]
            out.append(("BIANCO", "INFO", f"luce del bianco al 75% di Gioco: {light:.1%} di quella di Film"))
    film = caps.get("film-1")
    if film and not film["redo"]:
        both = [k for k in before["patches"] if k not in {*before["bad"], *film["bad"]}]
        e, each = s.distance(s.xs(film), s.film_target(before, film["q"]), both)
        worst = max(each, key=each.get)
        out.append(("F1", "PASS" if e <= s.S5_MIN else "FAIL", f"Film contro Film di prima: E {e:.4f} (max {s.S5_MIN}), peggiore {s.label(worst)} {each[worst]:.4f}"))
    for n, args in (("gamma-film", (FILM_REF, FILM_REF_GREYS, 2.4)), ("gamma-gioco", (s.GAMMA_REF, s.GAMMA_REF_GREYS, 2.2))):
        out += gamma_lines(n, gammas[n], *args) if n in gammas else [(n, "MANCA", "")]
    return out


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", type=Path)
    ap.add_argument("--prima", type=Path, required=True)
    args = ap.parse_args(argv)
    found = {p.parent.name for p in args.folder.glob("*/frames.csv")}
    assert found and found <= set(NAMES), f"{args.folder}: cartelle non riconosciute o nessuna cattura {sorted(found - set(NAMES))}"
    before = s.analyze(args.prima)
    assert not before["redo"], f"{args.prima}: {before['redo']}"
    caps = {n: s.analyze(args.folder / n) for n in NAMES if n in found and not n.startswith("gamma")}
    gammas = {n: s.read_gamma(args.folder / n) for n in NAMES if n in found and n.startswith("gamma")}
    s.print_whites({}, caps)
    for n, g in gammas.items():
        volts = [(k - 64) / 876 for k in g]
        print(f"{n}: " + "  ".join(f"{v:.0%} {x:.3f}" for v, x in zip(volts, g.values())))
    for name, result, text in verdicts(caps, gammas, before):
        print(f"   {name}: {result} {text}")
    if missing := [n for n in NAMES if n not in found]:
        print(f"   ancora da fare, in ordine: {', '.join(missing)}")


if __name__ == "__main__":
    main(sys.argv[1:])
