"""Curva, bianco e Colore di Gioco HDR (ADR 0031): quale ST.2084 avvicina i grigi alla curva PQ senza schiacciare le ombre.

Uso, anche a metà serata: python tools/v0/m5b_curva_hdr.py out/m5b-curva-gioco

Cartelle: bianco-film-sdr e bianco-film-hdr, st-0 … st-3 (ST.2084 a 0, −1, −2, −3), bianco-1 … bianco-6 (guadagno),
grigi-finale (grigi-finale-2 se si ripete), colore-25 (poi 23 o 27). Una cattura da rifare si sposta in un'altra cartella.
I rapporti sono MISURATI; qui non ci sono nits assoluti. Che ST.2084 e la modalità fossero giusti lo sa solo chi guarda il menu."""
import argparse
import itertools
import json
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import analyze_dng as a
import m5b_passo2 as m
import m5b_saturazione as p
import m5b_saturazione_hdr as h
import m5b_somma_hdr as sums

SEQ = json.loads((Path(__file__).parent / "grigi-hdr.json").read_text(encoding="utf-8"))["sequences"][0]
WHITE = next(s["nits"] for s in SEQ["segments"] if s["role"] == "greyWhite")
IDEAL = {round(s["nits"]): s["nits"] / WHITE for s in SEQ["segments"] if s["role"] == "greyStep"}  # grigio / bianco
JUDGED, SHADOWS = (5, 10, 20, 44, 75, 100, 150), (5, 10, 20)
# Regola dell'ADR 0031, scritta prima delle catture. Gli scarti sono frazioni: 0.03 = 3 punti.
WHITE_SPREAD, GREY44 = 0.02, (0.264, 0.284)
STEADY_MAX = dict.fromkeys(IDEAL, 0.02)  # luce ferma; proposta in attesa dell'autore: 0.04 per 20, 10 e 5 nits
STEADY_WHITE = 0.02
GLARE_MAX = 0.05
G1_GAIN, G2_DARK, G3_WORSE, G4_REPEAT = 0.03, 0.10, 0.05, 0.02
TIE, LIGHTER, WHITE_DROP, WHITE_MAX = 0.01, 0.01, 0.05, 0.01
TAIL_S = 4.0  # coda su nero (INFO): Gioco sale piano, si leggono gli ultimi 4 s


def steady(c, t, i0, i1, iso_min):
    """Seconda metà contro prima metà sul verde, negli stessi frame usati per la misura."""
    s, _ = a.frame_signal(c)
    e, ok = c["exposure_ns"], a.valid_frames(c, iso_min)
    idx = np.arange(i0, i1 - 1)
    idx = idx[t[idx] >= t[i0] + a.SETTLE_S]
    full = a.full_steps(ok[idx], e[idx])
    used = idx[ok[idx] & np.isin(e[idx], full)] if full else idx[e[idx] == m.LONG_NS]
    return m.halves(t, s, used)


def analyze(folder):
    """Una scala di grigi: x = grigio / bianco dei due vicini (R, G, B), scarto dalla curva PQ sul verde, spostamenti.
    "redo" dice perché la cattura va rifatta; "moving" elenca le patch con la luce non ferma."""
    head, c, t, tracts = p.load(folder, SEQ)
    iso, segments = float(head["iso_min"]), SEQ["segments"]
    if tracts is None:
        return {"redo": "preambolo non letto", "moving": []}
    synced = p.in_sync(tracts, segments)
    if len(synced) < len(segments) or not all(synced):
        return {"redo": f"SINCRONIA_PERSA, durate (s): {[round(d, 1) for _, _, d in tracts]}", "moving": []}
    read = []
    for g, (i0, i1, _) in zip(segments, tracts):
        if g["role"].startswith("dark"):
            i0 = int(np.searchsorted(t, t[i1 - 1] - TAIL_S - a.SETTLE_S))
        drift = np.nan if g["role"] == "greyBlack" else steady(c, t, i0, i1, iso)
        read.append((g, {**p.read_patch(c, t, i0, i1, iso), "drift": drift}))
    whites = [r for g, r in read if g["role"] == "greyWhite"]
    steps = {round(g["nits"]): r for g, r in read if g["role"] == "greyStep"}
    one = {g["role"]: r for g, r in read if g["role"] in ("greyBlack", "darkGrey", "darkWhite")}
    ws = np.array([r["s"] for r in whites])
    if not all(r["ok"] for r in [*whites, *steps.values()]):
        return {"redo": "una patch non è leggibile o non è lineare entro il 2%", "moving": []}
    at = lambda r: np.array([np.interp(r["t"], [w["t"] for w in whites], ws[:, k]) for k in range(3)])
    x = {n: r["s"] / at(r) for n, r in steps.items()}
    spread = float(np.max(np.ptp(ws, axis=0) / ws.mean(axis=0)))
    redo = f"i bianchi variano del {spread:.1%} (max {WHITE_SPREAD:.0%})" if spread > WHITE_SPREAD else None
    if any(x[n][1] >= x[k][1] for k, n in itertools.pairwise(IDEAL)):  # dal più chiaro al più scuro
        redo = "grigi non al loro posto: il lettore ha saltato?"
    moving = [f"{n} nits {r['drift']:+.1%}" for n, r in steps.items() if abs(r["drift"]) > STEADY_MAX[n]]
    worst = max((r["drift"] for r in whites), key=abs)
    if abs(worst) > STEADY_WHITE:
        moving.append(f"bianco {worst:+.1%}")
    return {"redo": redo, "moving": moving, "x": x, "dev": {n: float(v[1] / IDEAL[n] - 1) for n, v in x.items()},
            "lost": [n for n, r in steps.items() if "g" in r["weak"]], "drift": {n: r["drift"] for n, r in steps.items()},
            "black": float(one["greyBlack"]["s"][1] / at(one["greyBlack"])[1]), "white": ws.mean(axis=0),
            "dark": float(one["darkGrey"]["s"][1] / one["darkWhite"]["s"][1] / IDEAL[44] - 1),
            "dark_drift": max(one["darkGrey"]["drift"], one["darkWhite"]["drift"], key=abs)}


def rms(cap, keys):
    return float(np.sqrt(np.mean([cap["dev"][n] ** 2 for n in keys])))


def crushed(cap, drop):
    """Ombre schiacciate (G2): più scure del giusto di oltre il 10%, o sotto la zona leggibile."""
    return [n for n in SHADOWS if n not in drop and (cap["dev"][n] < -G2_DARK or n in cap["lost"])]


def choose(st):
    """(righe, scelto, grigi esclusi) da {0: cattura a 0, 1: a −1, …}. Scelto è None finché manca qualcosa o ci si ferma."""
    out = []
    for n, c in st.items():
        why = c["redo"] or (f"luce non ferma: {', '.join(c['moving'])}" if c["moving"] else "")
        out.append((f"ST {-n}", "DA RIFARE" if why else "VALE", why))
    wrong = [-n for n, c in st.items() if c["redo"] or c["moving"]]
    if len(st) > 1 and all(c["moving"] for c in st.values()):
        return [*out, ("SCELTA", "FERMA", "nessuna cattura si assesta: il video ha segmenti troppo corti")], None, ()
    if wrong or 0 not in st:
        return [*out, ("SCELTA", "MANCA", f"prima rifare ST.2084 a {wrong}" if wrong else "prima misurare ST.2084 a 0")], None, ()
    glare = max(c["black"] for c in st.values())
    part = {n: glare / IDEAL[n] for n in (5, 10)}
    drop = (5,) if part[5] > GLARE_MAX else ()
    out.append(("BUIO", "INFO", f"patch nera {glare:.3%} del bianco: {part[5]:.1%} dei 5 nits, {part[10]:.1%} dei 10 (max {GLARE_MAX:.0%})"
                + ("; il 5 nits è solo INFO" if drop else "")))
    if part[10] > GLARE_MAX:
        return [*out, ("SCELTA", "FERMA", "troppa luce parassita anche per i 10 nits")], None, drop
    grey = st[0]["x"][44][1]
    if not GREY44[0] <= grey <= GREY44[1]:
        return [*out, ("SCELTA", "FERMA", f"a ST.2084 0 il 44 è a {grey:.3f}, non tra {GREY44[0]} e {GREY44[1]} come nel video 0k")], None, drop
    keys = [n for n in JUDGED if n not in drop]
    if 1 in st and (up := np.mean([st[1]["dev"][n] - st[0]["dev"][n] for n in keys])) > LIGHTER:
        return [*out, ("SCELTA", "FERMA", f"a −1 i grigi sono più chiari ({up * 100:+.1f} punti): il cursore va al contrario")], None, drop
    run = list(itertools.takewhile(lambda n: n in st, range(4)))
    falling = lambda k: all(st[j + 1]["dev"][n] < st[j]["dev"][n] for j in range(k) for n in SHADOWS if n not in drop)
    stop = next((k for k in run[1:] if crushed(st[k], drop) and falling(k)), None)
    if len(run) < 4 and stop is None:
        return [*out, ("SCELTA", "MANCA", f"prima misurare ST.2084 a {-len(run)}")], None, drop
    if stop is not None and stop < 3:
        out.append(("STOP", "INFO", f"a {-stop} le ombre sono già schiacciate e scendono a ogni scatto: più giù non si misura"))
    score = {n: rms(c, keys) for n, c in st.items()}
    good = []
    for n, c in st.items():
        if n == 0:
            out.append(("G1", "INFO", f"a 0 lo scarto medio è {score[0] * 100:.1f} punti"))
            continue
        worse = [k for k in IDEAL if k not in drop and abs(c["dev"][k]) - abs(st[0]["dev"][k]) > G3_WORSE]
        dark = crushed(c, drop)
        tests = {"G1": score[0] - score[n] >= G1_GAIN, "G2": not dark, "G3": not worse}
        out.append((f"ST {-n}", "PASSA" if all(tests.values()) else "NO", (f"scarto medio {score[n] * 100:.1f} punti; "
                    + ", ".join(f"{k} {'PASS' if v else 'FAIL'}" for k, v in tests.items())
                    + (f"; ombre schiacciate a {dark} nits" if dark else "") + (f"; peggiorano {worse} nits" if worse else ""))))
        if all(tests.values()):
            good.append(n)
    best = min((score[n] for n in good), default=None)
    chosen = 0 if best is None else min(n for n in good if score[n] - best < TIE)
    out.append(("SCELTA", "OK", f"ST.2084 a {-chosen}" + (": nessun valore migliora i grigi, si torna a 0" if best is None else "")
                + "; da confermare con grigi-finale"))
    light = st[chosen]["white"][1] / st[0]["white"][1] - 1
    out.append(("LUCE", "DECIDE L'AUTORE" if abs(light) > WHITE_DROP else "INFO", f"bianco {light:+.1%} rispetto a ST.2084 0 (max {WHITE_DROP:.0%})"))
    gap = abs(st[chosen]["dark"]) - abs(st[0]["dark"])
    out.append(("SCENA SCURA", "AVVISO" if gap > G3_WORSE else "INFO", (f"44 nits su nero: scarto {st[chosen]['dark'] * 100:+.1f} punti, "
                f"a ST.2084 0 {st[0]['dark'] * 100:+.1f}; negli ultimi secondi si sposta del {st[chosen]['dark_drift']:+.1%}")))
    return out, chosen, drop


def off_white(w, ref):
    """Differenza di R/G e B/G dal riferimento."""
    return ((w / w[1]) / (ref / ref[1]) - 1)[[0, 2]]


def check_white(ref, start, tries):
    """Bianco contro Film HDR: start è quello della cattura scelta, tries i tentativi {numero: bianco} di guadagno."""
    if ref is None:
        return "BIANCO", "MANCA", "serve bianco-film-hdr"
    text = lambda w: "R/G {:+.2%} B/G {:+.2%}".format(*off_white(w, ref))
    far = {n: float(np.abs(off_white(w, ref)).max()) for n, w in tries.items()}
    if not tries:
        if np.abs(off_white(start, ref)).max() <= WHITE_MAX:
            return "BIANCO", "PASS", f"{text(start)} da Film HDR (max {WHITE_MAX:.0%}): il guadagno non si tocca"
        return "BIANCO", "MANCA", f"{text(start)} da Film HDR (max {WHITE_MAX:.0%}): solo guadagno, poi bianco-1"
    best = min(far, key=far.get)
    got = f"bianco-{best} {text(tries[best])}, luce {tries[best][1] / start[1] - 1:+.1%}"
    if far[best] <= WHITE_MAX:
        return "BIANCO", "PASS", f"{got}: uguale a Film HDR entro l'{WHITE_MAX:.0%}"
    return ("BIANCO", "IL PIÙ VICINO", got) if len(tries) >= 6 else ("BIANCO", "MANCA", f"{got}: ritocca il guadagno, poi bianco-{max(tries) + 1}")


def check_final(cap, final, drop):
    """G4: la scala finale torna sulla cattura del valore scelto."""
    if why := final["redo"] or ", ".join(final["moving"]):
        return "G4", "DA RIFARE", why
    d = {n: final["dev"][n] - cap["dev"][n] for n in IDEAL if n not in drop}
    n = max(d, key=lambda k: abs(d[k]))
    return "G4", "PASS" if abs(d[n]) <= G4_REPEAT else "FAIL", f"grigio più lontano {n} nits, {d[n] * 100:+.1f} punti (max {G4_REPEAT * 100:.0f})"


def check_color(caps, matrix):
    """Sezione 6: somma dei primari e luce di ognuno a 25, criterio dell'ADR 0030, sezione 3d."""
    c = caps[25]
    if c["redo"]:
        return "COLORE", "DA RIFARE", c["redo"]
    if lost := [p.label((hue, 100)) for hue in sums.PRIMARIES if (hue, 100) in c["bad"]]:
        return "COLORE", "DA RIFARE", f"scartate {', '.join(lost)}"
    total, light = float(np.mean(sums.total(c))), sums.lights(c, matrix)
    worst = max(sums.PRIMARIES, key=lambda hue: abs(light[hue] - 1))
    text = f"somma a 25 {total:.3f} (entro {sums.NEAR_MAX} da 1), primario più lontano {worst} {light[worst]:.2f} (entro {sums.LIGHT_MAX})"
    if abs(total - 1) > sums.NEAR_MAX:
        n = 23 if total > 1 else 27
        return "COLORE", "DECIDE L'AUTORE" if n in caps else "MANCA", f"{text}{'' if n in caps else f': prima misurare Colore {n}'}"
    if abs(light[worst] - 1) > sums.LIGHT_MAX:
        return "COLORE", "DECIDE L'AUTORE", text
    return "COLORE", "RESTA 25", f"{text}: coerente con il proprio bianco, margine di almeno uno scatto"


def show(name, c):
    if c["redo"]:
        print(f"\n{name}: DA RIFARE {c['redo']}")
        return
    w = c["white"]
    print(f"\n{name}: bianco R/G {w[0] / w[1]:.4f} B/G {w[2] / w[1]:.4f}, luce {w[1]:.0f}; patch nera {c['black']:.3%}; 44 su nero {c['dark'] * 100:+.1f} punti")
    for n, v in c["x"].items():
        hue = "" if n < 10 else "  colore R/G {:+.1%} B/G {:+.1%} dal suo bianco".format(*(v / v[1] - 1)[[0, 2]])
        print(f"   {n:>4} nits: {v[1]:.4f} del bianco, atteso {IDEAL[n]:.4f}, scarto {c['dev'][n] * 100:+6.1f} punti, si sposta del "
              f"{c['drift'][n]:+.2%}{' SOTTO LA ZONA LEGGIBILE' if n in c['lost'] else ''}{hue}")


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", type=Path)
    args = ap.parse_args(argv)
    names = sorted(f.parent.name for f in args.folder.glob("*/frames.csv"))
    unknown = [n for n in names if not re.fullmatch(r"bianco-film-(sdr|hdr)|st-[0-3]|bianco-[1-6]|grigi-finale(-2)?|colore-2[357]", n)]
    assert names and not unknown, f"{args.folder}: {f'cartelle non riconosciute {unknown}' if unknown else 'nessuna cattura'}"
    white = {n: p.white_only(args.folder / n, p.SEQ if n == "bianco-film-sdr" else SEQ, paused=False) for n in names if n.startswith("bianco-")}
    scales = {n: analyze(args.folder / n) for n in names if n.startswith(("st-", "grigi-"))}
    for n, c in scales.items():
        show(n, c)
    film, lines = white.get("bianco-film-hdr"), []
    if film is not None and "bianco-film-sdr" in white:
        lines.append(("FILM", "INFO", "bianco SDR contro HDR: R/G {:+.1%} B/G {:+.1%}".format(*off_white(white["bianco-film-sdr"], film))))
    more, chosen, drop = choose({int(n[3:]): c for n, c in scales.items() if n.startswith("st-")})
    lines += more
    if chosen is not None:
        cap = scales[f"st-{chosen}"]
        lines.append(check_white(film, cap["white"], {int(n[7:]): w for n, w in white.items() if n[7:].isdigit()}))
        lines += [check_final(cap, scales[n], drop) for n in scales if n.startswith("grigi-")]
    colors = {int(n[7:]): p.analyze(args.folder / n, h.SEQ) for n in names if n.startswith("colore-")}
    if 25 in colors:
        lines.append(check_color(colors, matrix := sums.sdr_film()))
        for n, c in colors.items():
            if not c["redo"]:
                print(f"\nColore {n}: " + "; ".join(f"patch al {s}% somma {np.mean(sums.total(c, s)):.3f}, luce / attesa "
                      + " ".join(f"{hue} {v:.2f}" for hue, v in sums.lights(c, matrix, s).items()) for s in (100, 50)))
    print("\nProve (ADR 0031)")
    for name, result, text in lines:
        print(f"   {name}: {result} {text}")


if __name__ == "__main__":
    main(sys.argv[1:])
