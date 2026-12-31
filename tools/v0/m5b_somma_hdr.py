"""Colore in Gioco HDR senza Film HDR: rosso, verde e blu pieni sommati devono dare il bianco (ADR 0030, sezione 3d).

Uso, anche a metà: python tools/v0/m5b_somma_hdr.py out/m5b-saturazione-hdr-gioco --prima out/m5b-saturazione-hdr-prove/gioco-0k

Cartelle: gioco-23, gioco-27, gioco-25 (ripetuta). --prima è la cattura a 25 già fatta. I rapporti sono MISURATI; la luce
attesa di ogni colore è STIMATA, perché il telefono è tarato sui colori di Film SDR. Dice "coerente con il proprio
bianco", mai "colore giusto"."""
import argparse
import csv
import itertools
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import m5b_saturazione as p
import m5b_saturazione_hdr as h

# Regola scritta prima delle catture a 23, 27 e 25 ripetuta, ma dopo aver visto la prima a 25.
STEP_MIN, REPEAT_MAX, NEAR_MAX, LIGHT_MAX = 0.04, 0.02, 0.03, 0.08
PRIMARIES = ("rosso", "verde", "blu")
Y_P3, Y_709 = np.array([0.2290, 0.6917, 0.0793]), np.array([0.2126, 0.7152, 0.0722])  # luce dei primari sul bianco
LOW = 0.5 ** 2.2  # canali bassi delle patch al 50%, rispetto al bianco


def sdr_film():
    """Primari pieni di Film SDR nei canali RAW (colonne R, G, B), dal CSV del 2026-12-19. Ogni riga fa 1, cioè il bianco."""
    m = np.zeros((3, 3))
    with h.SDR_CSV.open(encoding="utf-8") as f:
        for r in csv.DictReader(x for x in f if not x.startswith("#")):
            if r["capture"] == "film-1" and r["saturation_pct"] == "100" and r["color"] in PRIMARIES:
                m["RGB".index(r["channel"]), PRIMARIES.index(r["color"])] = float(r["x_white"])
    return m / m.sum(axis=1, keepdims=True)


def total(cap, sat=100):
    """Somma di x dei tre primari, canale per canale."""
    return sum(p.xs(cap)[(hue, sat)] for hue in PRIMARIES)


def lights(cap, matrix, sat=100):
    """{colore: luce della patch / luce attesa}, tutte e due rispetto al bianco."""
    to_y = Y_709 @ np.linalg.inv(matrix)
    return {hue: float(to_y @ p.xs(cap)[(hue, sat)] / (Y_P3 @ [1 if ch in on else LOW if sat == 50 else 0 for ch in "rgb"]))
            for hue, on in p.HIGH.items()}


def crossing(sums):
    """Colore a cui la somma farebbe 1, in linea retta tra due valori misurati vicini; None se non passa per 1."""
    for (a, x), (b, y) in itertools.pairwise(sorted(sums.items())):
        if min(x, y) <= 1 <= max(x, y) and x != y:
            return a + (1 - x) / (y - x) * (b - a)
    return None


def verdicts(first, games, matrix):
    """Righe (nome, esito, testo). first: la prima cattura a 25; games: {23, 27, 25 ripetuta}."""
    caps = {"25 (prima)": first, **games}
    redo = [f"Colore {n}: {c['redo']}" for n, c in caps.items() if c["redo"]]
    lost = [f"Colore {n}: scartata {p.label((hue, 100))}" for n, c in caps.items() if not c["redo"]
            for hue in PRIMARIES if (hue, 100) in c["bad"]]
    out = [("S1", "FAIL" if redo or lost else "PASS", "; ".join(redo + lost))]
    if redo or lost:
        return [*out, ("ESITO", "NESSUNA SCELTA", "una cattura è da rifare (S1)")]
    if missing := [n for n in (23, 27, 25) if n not in games]:
        return [*out, ("ESITO", "MANCA", f"prima catturare Colore {', '.join(map(str, missing))}")]
    sums = {n: float(np.mean(total(games[n]))) for n in (23, 25, 27)}
    one = float(np.mean(total(first)))
    keys = [k for k in first["patches"] if all(k not in c["bad"] for c in caps.values())]
    again, _ = p.distance(p.xs(first), p.xs(games[25]), keys)
    e, _ = p.distance(p.xs(games[23]), p.xs(games[25]), keys)
    up = all(p.xs(games[25])[(hue, 100)][i] > p.xs(games[23])[(hue, 100)][i] for i, hue in enumerate(PRIMARIES))
    need = max(p.S3_E, p.S3_TIMES * again)
    s3 = e >= need and up
    out.append(("S3", "PASS" if s3 else "FAIL", (f"Colore 23 e 25: E {e:.4f} (min {need:.4f}; le due a 25 distano {again:.4f}), "
                f"primari più luminosi con 25: {'sì' if up else 'no'}")))
    steps = sums[25] - sums[23], sums[27] - sums[25]
    valid = min(steps) >= STEP_MIN and abs(sums[25] - one) <= REPEAT_MAX
    out.append(("VALIDA", "PASS" if valid else "FAIL", (f"la somma sale di {steps[0]:+.3f} e {steps[1]:+.3f} (min {STEP_MIN}); "
                f"le due a 25 differiscono di {abs(sums[25] - one):.3f} (max {REPEAT_MAX})")))
    x = crossing(sums)
    out.append(("SOMMA 1", "INFO", "fuori dai valori misurati" if x is None else f"a Colore {x:.1f}, interpolando; non cambia la scelta"))
    if not (s3 and valid):
        return [*out, ("ESITO", "NESSUNA SCELTA", "la prova non è valida")]
    light = lights(games[25], matrix)
    nearest = min(sums, key=lambda n: abs(sums[n] - 1))
    worst = max(PRIMARIES, key=lambda hue: abs(light[hue] - 1))
    ok = nearest == 25 and abs(sums[25] - 1) <= NEAR_MAX and abs(light[worst] - 1) <= LIGHT_MAX
    return [*out, ("ESITO", "25 COERENTE" if ok else "NESSUNA SCELTA", (
        f"la più vicina a 1 è Colore {nearest}; somma a 25 {sums[25]:.3f} (entro {NEAR_MAX}); primario più lontano dalla luce "
        f"attesa {worst} {light[worst]:.2f} (entro {LIGHT_MAX}). "
        + ("Coerente con il proprio bianco, margine di almeno uno scatto, forse due per la curva" if ok else "Decide l'autore")))]


def report(name, c, matrix):
    """Righe di una cattura buona: bianco, somma dei primari e luce / attesa dei dodici colori."""
    w = c["white"]
    out = [(f"{name}: bianco R/G {w[0] / w[1]:.4f} B/G {w[2] / w[1]:.4f}, luce {w[1]:.0f}; grigio 44 nits {c['q'][1]:.3f}; "
            f"A1 {c['a1']:.2%}; scartate {len(c['bad'])}")]
    for sat in (100, 50):
        s = total(c, sat)
        out.append(f"   patch al {sat}%: somma {np.mean(s):.3f} (R {s[0]:.3f} G {s[1]:.3f} B {s[2]:.3f}); luce / attesa "
                   + "  ".join(f"{hue} {v:.2f}" for hue, v in lights(c, matrix, sat).items()))
    return out


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", type=Path)
    ap.add_argument("--prima", type=Path, required=True)
    args = ap.parse_args(argv)
    names = {f.parent.name for f in args.folder.glob("*/frames.csv")}
    assert names <= {"gioco-23", "gioco-25", "gioco-27"}, f"{args.folder}: cartelle non riconosciute in {sorted(names)}"
    first = p.analyze(args.prima, h.SEQ)
    games = {int(n[-2:]): p.analyze(args.folder / n, h.SEQ) for n in sorted(names)}
    matrix = sdr_film()
    for n, c in {"25 (prima)": first, **games}.items():
        if not c["redo"]:
            print("\n" + "\n".join(report(f"Colore {n}", c, matrix)))
    print("\nProve (ADR 0030, sezione 3d)")
    for name, result, text in verdicts(first, games, matrix):
        print(f"   {name}: {result} {text}")


if __name__ == "__main__":
    main(sys.argv[1:])
