"""Colore 21, 22 o 23 in Gioco SDR a Contrasto 40 e Luminosità 30 (ADR 0060). Dice "vicino al Film di questa TV", mai "colore giusto".

Uso, anche a metà serata: python tools/v0/colore_gioco.py out/colore-40-30 out/colore-40-30-ritorno

Il numero che decide è la media dei quattro dE2000 "tutti" dello script del consigliere (ricontrollo22.py): due modi di passare dai dati
del telefono ai colori, contro Film e contro la teoria. Formule uguali alle sue. dE2000 è STIMATO: nessun colorimetro."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import m5b_saturazione as s
import numpy as np

FILM_GAMMA, THEORY_GAMMA = 2.36, 2.2  # Film a 40 / 30, ADR 0056
MARGIN = 0.06  # sotto, due valori sono pari (autore)
XYZ = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
CODES = {q["file"]: {(g["color"], g["saturationPct"]): g for g in q["segments"] if g["role"] == "satColor"} for q in (s.SEQ, s.SEQ_H264)}
GROUPS = {"medi": (50,), "pieni": (100,), "tutti": (50, 100)}
SHOTS = ("film-1", "gioco-21", "gioco-22", "gioco-23", "ritorno")


def lab(rgb):
    t = XYZ @ rgb / (XYZ @ np.ones(3))
    x, y, z = np.where(t > 216 / 24389, np.cbrt(np.maximum(t, 0)), (24389 / 27 * t + 16) / 116)
    return np.array([116 * y - 16, 500 * (x - y), 200 * (y - z)])


def de2000(one, two):
    (l1, a1, b1), (l2, a2, b2) = one, two
    mean = (np.hypot(a1, b1) + np.hypot(a2, b2)) / 2
    g = 1.5 - 0.5 * np.sqrt(mean**7 / (mean**7 + 25**7))
    c1, c2 = np.hypot(a1 * g, b1), np.hypot(a2 * g, b2)
    h1, h2 = np.degrees(np.arctan2(b1, a1 * g)) % 360, np.degrees(np.arctan2(b2, a2 * g)) % 360
    dh = 2 * np.sqrt(c1 * c2) * np.sin(np.radians((h2 - h1 + 180) % 360 - 180) / 2)
    lm, cm = (l1 + l2) / 2, (c1 + c2) / 2
    hm = (h1 + h2) / 2 if abs(h1 - h2) <= 180 else (h1 + h2 + 360) / 2
    t = (1 - 0.17 * np.cos(np.radians(hm - 30)) + 0.24 * np.cos(np.radians(2 * hm)) + 0.32 * np.cos(np.radians(3 * hm + 6))
         - 0.2 * np.cos(np.radians(4 * hm - 63)))
    li = (l2 - l1) / (1 + 0.015 * (lm - 50) ** 2 / np.sqrt(20 + (lm - 50) ** 2))
    ch, hu = (c2 - c1) / (1 + 0.045 * cm), dh / (1 + 0.015 * cm * t)
    rt = -2 * np.sqrt(cm**7 / (cm**7 + 25**7)) * np.sin(np.radians(60 * np.exp(-(((hm - 275) / 25) ** 2))))
    return float(np.sqrt(li**2 + ch**2 + hu**2 + rt * ch * hu))


def light(patch, gamma):
    """Luce di R, G e B di una patch del video, divisa per il bianco al 75%."""
    y, cb, cr = ((patch[n] - z) / d for n, z, d in (("code", 64, 876), ("cb", 512, 896), ("cr", 512, 896)))
    return (np.clip([y + 1.5748 * cr, y - 0.1873 * cb - 0.4681 * cr, y + 1.8556 * cb], 0, 1) / 0.75) ** gamma


def table(film, game, film_gamma=FILM_GAMMA):
    """{(matrice, riferimento, gruppo): (dE2000 medio, saturazione media in % rispetto al riferimento)}."""
    x, got, target, codes = s.xs(film), s.xs(game), s.film_target(film, game["q"]), CODES[film["video"]]
    primaries = np.array([x[h, 100] for h in ("rosso", "verde", "blu")]).T
    known = np.array([light(codes[k], film_gamma) for k in x] + [np.ones(3)] * 3)  # il bianco pesa tre volte
    fit = np.linalg.lstsq(known, np.array([*x.values()] + [np.ones(3)] * 3), rcond=None)[0].T
    amp, out = 0.75**2.2, {}
    for name, matrix in (("primari", primaries), ("minimi quadrati", fit)):
        back = np.linalg.inv(matrix)
        seen = {k: lab(np.maximum(back @ v, 0) * amp) for k, v in got.items()}
        for ref, want in (("Film", {k: lab(np.maximum(back @ v, 0) * amp) for k, v in target.items()}),
                          ("teoria", {k: lab(light(codes[k], THEORY_GAMMA) * amp) for k in x})):
            for group, sats in GROUPS.items():
                keys = [k for k in x if k[1] in sats]
                out[name, ref, group] = (float(np.mean([de2000(want[k], seen[k]) for k in keys])),
                                         float(np.mean([np.hypot(*seen[k][1:]) / np.hypot(*want[k][1:]) - 1 for k in keys]) * 100))
    return out


def number(rows, group="tutti"):
    return float(np.mean([de for (_, _, g), (de, _) in rows.items() if g == group]))


def verdict(first, back, others):
    """(valori vincenti o pari, margine, {Colore: numero}). first e back sono le due catture a 21, others {22: …, 23: …}."""
    numbers = {21: (first + back) / 2, **others}
    margin = max(MARGIN, abs(first - back))
    best = min(numbers.values())
    return [c for c, n in numbers.items() if n - best <= margin], margin, numbers


def valid(first, back):
    """(prova valida?, testo) dalle due catture a 21."""
    e, _ = s.distance(s.xs(first), s.xs(back), s.xs(first))
    r, _, b = (back["white"] / back["white"][1]) / (first["white"] / first["white"][1]) - 1
    return bool(e <= s.S2_E and max(abs(r), abs(b)) <= s.S4_MAX), (f"E {e:.4f} (max {s.S2_E}), bianco R/G {r:+.2%} e B/G {b:+.2%} "
                                                                  f"(max {s.S4_MAX:.0%})")


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", type=Path)
    ap.add_argument("back", type=Path)
    args = ap.parse_args(argv)
    paths = {n: args.back / "gioco-21" if n == "ritorno" else args.folder / n for n in SHOTS}
    caps = {n: s.analyze(p, s.sdr_seq(p) or s.SEQ) for n, p in paths.items() if (p / "frames.csv").exists()}
    assert len({c["video"] for c in caps.values() if "video" in c}) <= 1, "HEVC e H.264 insieme: non si confrontano (ADR 0057)"
    for n, c in caps.items():
        c["redo"] = c["redo"] or (f"colori scartati: {', '.join(map(s.label, c['bad']))}" if c["bad"] else None)
        if "patches" in c:
            s.print_capture(n, c)
        print(f"{n}: {'buona' if c['redo'] is None else 'DA RIFARE, ' + c['redo']}")
    good = {n: c for n, c in caps.items() if c["redo"] is None}
    s.print_whites({}, good)
    if "film-1" not in good:
        return print("Manca film-1")
    film, numbers = good["film-1"], {}
    for n, c in good.items():
        if n == "film-1":
            continue
        rows, e = table(film, c), s.distance(s.xs(c), s.film_target(film, c["q"]), s.xs(film))[0]
        numbers[n] = number(rows)
        print(f"\n{n}: numero che decide {numbers[n]:.3f}; INFO: medi {number(rows, 'medi'):.3f}, pieni {number(rows, 'pieni'):.3f}, E da Film {e:.4f}")
        for (matrix, ref, group), (de, sat) in rows.items():
            print(f"   {matrix:>15} / {ref:6} {group:5} dE2000 {de:.2f}, saturazione {sat:+.1f}%")
    if missing := [n for n in SHOTS if n not in good]:
        return print(f"\nMancano: {', '.join(missing)}")
    ok, text = valid(good["gioco-21"], good["ritorno"])
    print(f"\nPROVA {'VALIDA' if ok else 'NON VALIDA'}: {text}")
    near, margin, values = verdict(numbers["gioco-21"], numbers["ritorno"], {22: numbers["gioco-22"], 23: numbers["gioco-23"]})
    print(f"Numeri: {', '.join(f'{c} {v:.3f}' for c, v in values.items())}; margine {margin:.3f}")
    print("ESITO: " + ("NESSUN VERDETTO" if not ok else f"vince Colore {near[0]}" if len(near) == 1 else
                       f"PARI tra {', '.join(map(str, near))}: sceglie l'autore a occhio"))
    return None


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
