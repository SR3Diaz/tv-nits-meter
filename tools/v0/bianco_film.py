"""Il guadagno di Gioco SDR (R0 V-11 B-13) copiava un Film regolato a mano? Tre catture della stessa sera (ADR 0045).

Uso: python tools/v0/bianco_film.py out/bianco-film

Cartelle: gioco (valori di riferimento), film (guadagno e offset a 0), gioco-guadagno-0. Tutti i numeri sono MISURATI;
dice "uguale a Film", mai "colore giusto". Le regole sono nell'ADR 0045; la decisione è dell'autore."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import m5b_saturazione as s
import numpy as np

NAMES = ("gioco", "film", "gioco-guadagno-0")
# Sera del 2026-12-19: Film, e Gioco con gli stessi valori di "gioco" (Colore 21, Luminosità 38).
OLD_FILM, OLD_GAME = Path("out/m5b-saturazione/film-1"), Path("out/m5b-saturazione-spazio/gioco-21-l38")


def tint(cap):
    """(R/G, B/G) del bianco al 75%."""
    return cap["white"][[0, 2]] / cap["white"][1]


def verdicts(caps, old_film, old_game):
    """Righe (prova, esito, testo). caps: {nome: cattura} con tutte e tre le catture buone."""
    def text(d):
        return f"R/G {d[0]:+.2%}, B/G {d[1]:+.2%}"

    def same(d):
        return bool(np.abs(d).max() <= s.S4_MAX)

    game, film, zero = (caps[n] for n in NAMES)
    moved = tint(game) / tint(old_game) - 1  # Gioco non è cambiato: quello che resta è la posizione del telefono
    raw = tint(film) / tint(old_film) - 1
    shift = (1 + raw) / (1 + moved) - 1
    from_film = tint(zero) / tint(film) - 1
    out = [("POSIZIONE", "INFO", f"Gioco oggi contro il 19 dicembre: {text(moved)}"),
           ("FILM", "UGUALE" if same(shift) else "DIVERSO",
            f"bianco di Film contro il 19 dicembre: {text(shift)} (max {s.S4_MAX:.0%}); senza togliere la posizione {text(raw)}")]
    if same(shift) != same(raw):
        out.append(("FILM", "ATTENZIONE", "l'esito dipende dalla correzione della posizione"))
    out += [("BIANCO", "INFO", f"Gioco con R0 V-11 B-13 contro Film di oggi: {text(tint(game) / tint(film) - 1)}"),
            ("BIANCO", "INFO", f"Gioco con guadagno 0/0/0 contro Film di oggi: {text(from_film)} (max {s.S4_MAX:.0%})")]
    keys = [k for k in film["patches"] if all(k not in c["bad"] for c in (*caps.values(), old_film, old_game))]
    for name, g, f in (("19 dicembre", old_game, old_film), ("oggi, R0 V-11 B-13", game, film), ("oggi, 0/0/0", zero, film)):
        e, each = s.distance(s.xs(g), s.film_target(f, g["q"]), keys)
        worst = max(each, key=each.get)
        out.append(("COLORI", "INFO", f"distanza da Film, {name}: E {e:.4f}, peggiore {s.label(worst)} {each[worst]:.4f}"))
    if same(shift):
        choice = "R0 V-11 B-13 resta"
    elif same(from_film):
        choice = "il guadagno va rifatto sul Film di oggi: si propone 0/0/0"
    else:
        choice = "il guadagno va rifatto sul Film di oggi, e 0/0/0 non basta"
    return [*out, ("PROPOSTA", "DECIDE L'AUTORE", choice)]


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", type=Path)
    args = ap.parse_args(argv)
    found = [n for n in NAMES if (args.folder / n / "frames.csv").exists()]
    caps = {n: s.analyze(args.folder / n) for n in found}
    old = [s.analyze(p) for p in (OLD_FILM, OLD_GAME)]
    for n, c in caps.items():
        if c["redo"]:
            print(f"   {n}: DA RIFARE, {c['redo']}")
        else:
            r, b = tint(c)
            print(f"   {n}: R/G {r:.4f}, B/G {b:.4f}, linearità al massimo {c['a1']:.2%}")
    if len(found) < len(NAMES) or any(c["redo"] for c in caps.values()):
        print(f"   nessun esito: servono tre catture buone ({', '.join(NAMES)})")
        return
    for name, result, text in verdicts(caps, *old):
        print(f"   {name}: {result} {text}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
