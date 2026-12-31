"""Gioco HDR: perché le ombre salgono appena lo sfondo non è nero? Solo INFO, un indizio (ADR 0062).

Uso, anche a metà serata: python tools/v0/sfondi.py out/sfondi

Cartelle: quelle di FOLDERS, tutte con f3-sfondi-1000-nits.mp4. Finché ne manca una dice solo quali sono buone.
La luce è MISURATA, i nits di segnale e di sfondo sono i nominali del manifest."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import picco_fase2 as two

SEQ = json.loads((two.HERE / "sfondi-hdr.json").read_text(encoding="utf-8"))["sequences"][0]
HIGH = "alto-st-2", "alto-st-3", "alto-st-3-c43"  # local dimming Alto: ST.2084 -2 e -3 a Contrasto 50, poi -3 a Contrasto 43
FOLDERS = "basso", *HIGH
LEVELS = WHITE, DARK, MID = 203.703, 10.067, 50.188  # nell'ordine del video; decide DARK
AROUND = [s["surroundNits"] for s in SEQ["segments"][1::3]]  # sfondo degli undici blocchi: sale fino a 5 nits e ridiscende
TOP = len(AROUND) // 2
# Regole dell'autore (ADR 0062), scritte prima delle catture. Si giudica il verde.
SAME_MAX, EFFECT_MIN, SNAP_AT, SNAP_MIN, GROW_AT, GROW_MAX = 0.05, 0.20, 0.1017, 0.70, 0.5014, 0.50
SAME_EFFECT = 0.10  # tra le tre in Alto, solo INFO


def read(folder):
    """(luce, seconda metà / prima metà - 1), tutte e due {nits di segnale: undici blocchi nell'ordine del video}. nan se non leggibile."""
    iso, c, t, tracts = two.read_tracts(folder, SEQ)
    light, drift = {n: [] for n in LEVELS}, {n: [] for n in LEVELS}
    for seg, i0, i1 in tracts:
        r = two.p.read_patch(c, t, i0, i1, iso)
        light[seg["nits"]].append(r["s"][1] if r["ok"] else np.nan)
        idx = np.arange(i0, i1 - 1)
        half = np.array_split(idx[t[idx] >= t[i0] + two.a.SETTLE_S], 2)  # come read_patch, senza il primo secondo
        first, second = (two.p.read_channel(c, x, iso)[0] for x in half)
        drift[seg["nits"]].append(second / first - 1)
    return {n: np.array(x) for n, x in light.items()}, {n: np.array(x) for n, x in drift.items()}


def ratios(light):
    """{nits di segnale: R degli undici blocchi}: luce / media del primo e dell'ultimo blocco nero."""
    return {n: x / np.mean([x[0], x[-1]]) for n, x in light.items()}


def shares(light):
    """(effetto a 10 nits di segnale, {sfondo: quota dell'effetto, media di salita e discesa})."""
    r = ratios(light)[DARK] - 1
    return r[TOP], {AROUND[i]: (r[i] + r[-1 - i]) / 2 / r[TOP] for i in range(1, TOP)}


def verdicts(light):
    """[(prova, esito, testo)] di una cattura."""
    if lost := [f"{n:.0f} nits, blocco {i + 1}" for n in LEVELS for i in np.flatnonzero(~np.isfinite(light[n]))]:
        return [("LETTURA", "DA RIFARE", "non leggibili: " + "; ".join(lost))]
    ends = {n: light[n][-1] / light[n][0] - 1 for n in sorted(LEVELS)}
    ok = max(map(abs, ends.values())) <= SAME_MAX
    out = [("NERO ALL'INIZIO E ALLA FINE", "PASS" if ok else "FAIL", ", ".join(f"{n:.0f} nits {d:+.1%}" for n, d in ends.items()) + f" (limite {SAME_MAX:.0%})")]
    if not ok:
        return [*out, ("SFONDO", "NESSUN VERDETTO", "la cattura non è valida")]
    effect, share = shares(light)
    out.append(("EFFETTO", "SÌ" if effect >= EFFECT_MIN else "NON RIPRODOTTO", f"da nero a 5 nits, a 10 nits di segnale {effect:+.1%} (serve almeno {EFFECT_MIN:+.0%})"))
    if effect < EFFECT_MIN:
        return [*out, ("SFONDO", "NESSUN VERDETTO", "effetto non riprodotto")]
    snap, grow = share[SNAP_AT] >= SNAP_MIN, share[GROW_AT] <= GROW_MAX
    result = "INTERMEDIO" if snap == grow else "SCATTA APPENA NON È NERO" if snap else "CRESCE CON LO SFONDO"
    return [*out, ("SFONDO", result, f"quota a 0,1 nits {share[SNAP_AT]:.0%} (scatta da {SNAP_MIN:.0%}), a 0,5 nits {share[GROW_AT]:.0%} (cresce fino a {GROW_MAX:.0%})")]


def compare(lights):
    """Le tre catture in Alto: ST.2084 e Contrasto cambiano l'effetto dello sfondo? Solo INFO. Serve che siano tutte e tre valide."""
    name = "CONFRONTO IN ALTO"
    if lost := [n for n in HIGH if n not in lights or verdicts(lights[n])[0][1] != "PASS"]:
        return name, "NON SI FA", f"non valide: {', '.join(lost)}"
    a, b, c = (shares(lights[n])[0] for n in HIGH)
    text = (f"effetto a 10 nits {a:+.1%}, {b:+.1%}, {c:+.1%}: ST.2084 da -2 a -3 {(b - a) * 100:+.1f} punti, "
            f"Contrasto da 50 a 43 {(c - b) * 100:+.1f} punti (limite {SAME_EFFECT * 100:.0f} tra la più alta e la più bassa)")
    if max(a, b, c) - min(a, b, c) <= SAME_EFFECT:
        return name, "INFO, ST.2084 e Contrasto non cambiano l'effetto dello sfondo", text
    who = [n for n, d in (("ST.2084", b - a), ("Contrasto", c - b)) if abs(d) > SAME_EFFECT]
    return name, f"INFO, l'effetto cambia con {' e '.join(who) or 'ST.2084 e Contrasto insieme'}", text


def table(light, drift):
    """Una riga per blocco, poi salita contro discesa."""
    r, order = ratios(light), sorted(LEVELS)
    black = {n: np.mean([light[n][0], light[n][-1]]) for n in LEVELS}
    effect, _ = shares(light)
    out = ["  blocco | sfondo | luce a 10, 50, 203 nits, DN/s | R - 1 a 10, 50, 203 | in più a 10, 50, 203, DN/s | quota a 10 nits | seconda metà contro prima, 10, 50, 203"]
    out += [f"  {i + 1:6} | {bg:6.2f} | " + " ".join(f"{light[n][i]:7.0f}" for n in order) + " | " + " ".join(f"{r[n][i] - 1:+7.1%}" for n in order) + " | "
            + " ".join(f"{light[n][i] - black[n]:+6.0f}" for n in order) + f" | {(r[DARK][i] - 1) / effect:6.0%} | " + " ".join(f"{drift[n][i]:+6.1%}" for n in order)
            for i, bg in enumerate(AROUND)]
    return [*out, "  discesa contro salita, stesso sfondo, a 10, 50 e 203 nits:",
            *(f"  {AROUND[i]:6.2f} | " + " ".join(f"{light[n][-1 - i] / light[n][i] - 1:+6.1%}" for n in order) for i in range(TOP)),
            "  quota a 10 nits, media di salita e discesa: " + ", ".join(f"{bg:.2f} nits {x:.0%}" for bg, x in shares(light)[1].items())]


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", type=Path)
    root = ap.parse_args(argv).folder
    found = {f.name for f in root.iterdir() if f.is_dir()}
    assert found <= {*FOLDERS}, f"cartelle non previste: {sorted(found - {*FOLDERS})}"
    lights = {}
    for name in FOLDERS:
        if name not in found:
            print(f"{name}: MANCA")
            continue
        try:
            light, drift = read(root / name)
        except (AssertionError, FileNotFoundError) as e:
            print(f"{name}: DA RIFARE, {e}")
            continue
        lines = verdicts(light)
        if lines[0][1] == "DA RIFARE":
            print(f"{name}: DA RIFARE, {lines[0][2]}")
        elif len(found) < len(FOLDERS):  # i numeri si leggono dopo l'ultima cattura
            print(f"{name}: buona")
        else:
            lights[name] = light
            print("\n".join([f"\n{name.upper()}, luce MISURATA", *table(light, drift)]))
            for test, result, text in lines:
                print(f"{name.upper()}, {test}: {result} {text}")
    if len(found) == len(FOLDERS):
        print("\n{}: {}. {}".format(*compare(lights)))


if __name__ == "__main__":
    main(sys.argv[1:])
