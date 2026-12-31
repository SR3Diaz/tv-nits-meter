"""Gioco HDR, picco 1000: local dimming Alto contro Basso, e ST.2084 in Alto (ADR 0052).

Uso, anche a metà serata: python tools/v0/picco_alto.py out/picco-fase2-alto out/picco-fase2

Prima cartella, Alto: nero-1000, grigio-1000 e nero-2000 (INFO) a ST 0; nero-1000-st-2, grigio-1000-st-2 e le stesse con -3 se
servono; nero-1000-ritorno di nuovo in Basso a ST 0. Seconda: Basso a ST 0 (nero-1000-fine, grigio-1000, nero-2000).
I rapporti sono MISURATI, i nits sono i nominali."""
import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import picco_fase2 as two
import picco_gioco_hdr as one

HIGH = {"nero-1000": two.END, "grigio-1000": "grigio-1000", "nero-2000": "nero-2000"}  # Alto: la stessa cattura con Basso
BACK = "nero-1000-ritorno"
BOTH = "nero-1000", "grigio-1000"
ST = {f"{n}-st{v}": n for v in (-2, -3) for n in BOTH}
COLOR, COLOR_LOW, SUM_OK = "colore-25-st-2", "colore-25", (0.97, 1.03)  # ADR 0052, 2d
C43 = {f"{n}-st-2-c43": f"{n}-st-2" for n in BOTH}  # Contrasto 43 contro 50 (ADR 0052, 2e)
# Regole dell'autore (ADR 0052), scritte prima delle catture. Si giudica il verde.
BETTER_MIN, LOW, TOP, LIFTED = 0.02, two.JUDGED_FROM, 1000, 0.10


def judged(n):
    return LOW / two.NEAR <= n <= TOP * two.NEAR


def compare(high, low):
    """(errore Alto, errore Basso, gradini da 50 a 1000 non leggibili) sui gradini leggibili in tutti e due."""
    both = [n for n in high if judged(n) and np.isfinite([high[n], low[n]]).all()]
    errors = [two.error({n: x[n] for n in both}, LOW, TOP) if len(both) > 1 else np.nan for x in (high, low)]
    return *errors, [n for n in high if judged(n) and n not in both]


def distinct(levels):
    """(gradini oltre 1000 nits che si distinguono, quanti non sono leggibili): ognuno oltre il 2% sopra l'ultimo distinto."""
    last, count, lost = levels[1004.192], 0, 0
    for n, s in levels.items():
        if n > TOP * two.NEAR:
            if not np.isfinite([s, last]).all():
                lost += 1
            elif s > last * (1 + one.TOP_RISE):
                last, count = s, count + 1
    return count, lost


def off_pq(levels, without=()):
    """{nits: luce / PQ - 1} con la scala migliore da 50 a 1000 nits, esclusi i gradini di without."""
    scale = np.exp(np.nanmean([np.log(s / n) for n, s in levels.items() if judged(n) and n not in without]))
    return {n: s / n / scale - 1 for n, s in levels.items()}


def unreadable(levels):
    return [n for n, s in levels.items() if judged(n) and not np.isfinite(s)]


def pairs(caps):
    """{valore di ST.2084: (nero, grigio)} per i valori con tutte e due le catture."""
    names = {0: BOTH, **{v: tuple(f"{n}-st{v}" for n in BOTH) for v in (-2, -3)}}
    return {v: tuple(caps[n] for n in two_names) for v, two_names in names.items() if all(n in caps for n in two_names)}


def tone(shots):
    """(esito, valore di ST.2084, testo) da {ST: (nero, grigio)}. ADR 0052, 2b."""
    if 0 not in shots:
        return "MANCA", 0, "servono nero e grigio a ST 0"
    if any(map(unreadable, shots[0])):
        return "SALTATA", 0, "a ST 0 un gradino da 50 a 1000 nits non è leggibile"
    dark = {v: [off_pq(x[1])[n] for n in (50.188, 99.913)] for v, x in shots.items()}
    if min(dark[0]) <= LIFTED:
        return "RESTA", 0, f"su grigio 50 e 100 nits a {dark[0][0]:+.1%} e {dark[0][1]:+.1%}: non serve provare -2"
    errors, text = {0: [two.error(x, LOW, TOP) for x in shots[0]]}, []
    text.append(f"ST 0: nero {errors[0][0]:.2%}, grigio {errors[0][1]:.2%}")
    for v in (-2, -3):
        if v == -3:
            text.append(f"a -2, su grigio, 50 nits a {dark[-2][0]:+.1%}")
            if dark[-2][0] <= LIFTED:
                break
        if v not in shots:
            return "MANCA", v, "; ".join([*text, f"da catturare ST {v}"])
        if any(map(unreadable, shots[v])):
            text.append(f"ST {v}: un gradino da 50 a 1000 nits non è leggibile")
            break
        errors[v] = [two.error(x, LOW, TOP) for x in shots[v]]
        text.append(f"ST {v}: nero {errors[v][0]:.2%}, grigio {errors[v][1]:.2%}, media {np.mean(errors[v]):.2%} contro {np.mean(errors[0]):.2%}")
    text = "; ".join(text)
    gain = {v: [a - b for a, b in zip(errors[0], e)] for v, e in errors.items() if v}
    passed = {v: np.mean(errors[v]) for v, g in gain.items() if np.mean(g) > BETTER_MIN and min(g) >= -BETTER_MIN}
    if passed:
        return "VINCE", max(v for v, e in passed.items() if e <= min(passed.values()) + BETTER_MIN), text
    if any(max(g) > BETTER_MIN and min(g) < -BETTER_MIN for g in gain.values()):
        return "DECIDE L'AUTORE", 0, text
    return "RESTA", 0, text


def candidate(high, low):
    """(esito, testo) per Alto con ST -2: INFO, decide l'autore (ADR 0052, 2d). Errori sui gradini leggibili in tutte e tre."""
    gain, text = [], []
    for name in BOTH:
        shots = {"Alto ST -2": high[f"{name}-st-2"], "Alto ST 0": high[name], "Basso ST 0": low[HIGH[name]]}
        steps = [n for n in shots["Basso ST 0"] if judged(n) and all(np.isfinite(x[n]) for x in shots.values())]
        errors = {k: two.error({n: x[n] for n in steps}, LOW, TOP) for k, x in shots.items()}
        gain.append(errors["Basso ST 0"] - errors["Alto ST -2"])
        text.append(f"{name} da {steps[0]:.0f} a {steps[-1]:.0f} nits: " + ", ".join(f"{k} {e:.2%}" for k, e in errors.items()))
    return "SÌ, decide l'autore" if min(gain) >= -BETTER_MIN and max(gain) > BETTER_MIN else "NO", "; ".join(text)


def contrast(high):
    """Riga INFO del Contrasto 43 contro 50, in Alto a ST -2: prima il grigio, il nero solo se il grigio migliora di oltre 2 punti."""
    grey, black = "grigio-1000-st-2-c43", "nero-1000-st-2-c43"
    if grey not in high or C43[grey] not in high:
        return []
    e43, e50, _ = compare(high[grey], high[C43[grey]])
    text = f"su grigio, gradini leggibili in tutte e due: 43 {e43:.2%}, 50 {e50:.2%}"
    if e50 - e43 <= BETTER_MIN:
        return [("CONTRASTO 43", "RESTA 50", text)]
    if black not in high or C43[black] not in high:
        return [("CONTRASTO 43", "MANCA nero-1000-st-2-c43", text)]
    b43, b50, _ = compare(high[black], high[C43[black]])
    return [("CONTRASTO 43", "INFO, decide l'autore", f"{text}; su nero: 43 {b43:.2%}, 50 {b50:.2%}")]


def colour(high_root, low_root):
    """Righe INFO del Colore 25 in Alto a ST -2, accanto a quello in Basso a ST 0."""
    if not (high_root / COLOR).is_dir():
        return []
    matrix, out = two.somma.sdr_film(), []
    for title, folder_ in (("Alto ST -2", high_root / COLOR), ("Basso ST 0", low_root / COLOR_LOW)):
        c = two.p.analyze(folder_, two.h.SEQ)
        if c["redo"] or c["bad"]:
            out.append(f"COLORE 25, {title}: DA RIFARE, {c['redo'] or 'colori non leggibili: ' + str(c['bad'])}")
            continue
        total, error = two.twelve(c, matrix)
        note = "" if SUM_OK[0] <= total <= SUM_OK[1] else f" FUORI da {SUM_OK[0]}-{SUM_OK[1]}"
        out += [f"COLORE 25, {title}: INFO somma {total:.3f}{note}, errore dei dodici colori {error:.3f}", *two.somma.report(title, c, matrix)]
    return out


def verdicts(high, low):
    """[(prova, esito, testo)] dalle catture {cartella: gradini}: Alto (e il ritorno) e Basso a ST 0."""
    missing = [f"Alto {n}" for n in (*HIGH, BACK) if n not in high] + [f"Basso {n}" for n in HIGH.values() if n not in low]
    out, later = [], " (provvisorio, manca il ritorno a Basso)"
    if BACK in high and two.END in low:
        later = ""
        diff = {n: d for n, d in one.change(low[two.END], high[BACK]).items() if n >= LOW}
        readable = np.isfinite(list(diff.values())).all()
        ok = readable and max(map(abs, diff.values())) <= two.REPEAT_MAX
        out.append(("RITORNO A BASSO", "PASS" if ok else "FAIL",
                    f"massimo {one.largest(diff)} (limite {two.REPEAT_MAX:.0%})" if readable else "un gradino non è leggibile"))
        if not ok:
            return [*out, ("ST.2084 E ALTO", "NESSUN VERDETTO", "il local dimming può essere rimasto bloccato, o qualcosa si è spostato")]
    shots = pairs(high)
    result, st, text = tone(shots)
    author = result == "DECIDE L'AUTORE"
    out.append(("ST.2084 IN ALTO", result if author else f"{result} {st}", text + later))
    if all(n in high for n in (*BOTH, *(f"{n}-st-2" for n in BOTH))) and all(HIGH[n] in low for n in BOTH):
        ok, text = candidate(high, low)
        out.append(("CANDIDATO ALTO CON ST -2", ok, text + later))
    out += [(n, r, t + later) for n, r, t in contrast(high)]
    if missing or result == "MANCA":
        return [*out, ("CATTURE", "MANCA", ", ".join(missing) or "vedi ST.2084")]
    gain, info = [], False
    for i, name in enumerate(BOTH):
        eh, el, lost = compare(shots[st][i], low[HIGH[name]])
        gain.append(el - eh)
        info |= bool(lost)
        out.append((name, "INFO" if lost else "CONFRONTO", f"errore da {LOW} a {TOP}: Alto a ST {st} {eh:.2%}, Basso a ST 0 {el:.2%}"
                    + (f"; non leggibili e tolti da tutti e due: {', '.join(f'{n:.0f}' for n in lost)} nits" if lost else "")))
    better = max(gain) > BETTER_MIN and min(gain) >= -BETTER_MIN
    result = "ALTO PIÙ VICINO" if better else "RESTA BASSO"
    return [*out, ("ALTO CONTRO BASSO", "INFO, NESSUN VERDETTO" if info else result,
                   (f"mancano gradini da {LOW} a {TOP}; sui leggibili sarebbe: {result}. " if info else "")
                   + ("su ST decide l'autore: confronto a ST 0. " if author else "")
                   + f"punti in meno con Alto: nero {gain[0] * 100:+.1f}, grigio {gain[1] * 100:+.1f} (serve oltre {BETTER_MIN:.0%})"
                   + (f". Il risultato è della coppia Alto e ST {st}" if st else ""))]


def load(root, name, clipped):
    try:
        return two.read(root / name, name, clipped)
    except (AssertionError, FileNotFoundError) as e:
        print(f"{root.name}/{name}: DA RIFARE, {e}")


def table(name, other, high, low, ref="Basso a ST 0"):
    print(f"\n{name} contro {other}, {ref}\n  gradino | luce / 203 | riferimento / 203 | luce / riferimento, assoluta (MISURATI) | luce / PQ | riferimento / PQ, scala migliore da 50 a 1000")
    lost = compare(high, low)[2]  # la scala si fa sugli stessi gradini per tutti e due
    pq = off_pq(high, lost), off_pq(low, lost)
    for n in high:
        cells = [f"{x[n] / x[203.703]:.3f}" if np.isfinite(x[n]) else "NON LEGGIBILE" for x in (high, low)]
        print(f"  {n:7.0f} | {cells[0]} | {cells[1]} | {high[n] / low[n] - 1:+.1%} | {pq[0][n]:+.1%} | {pq[1][n]:+.1%}{'' if judged(n) else ' INFO'}")
    for title, x in ((name, high), (f"{other}, {ref}", low)):
        count, lost = distinct(x)
        stop = one.top({n: s for n, s in x.items() if n >= LOW})
        some = not np.isfinite(list(x.values())).all()
        print(f"  {title}: errore da {LOW} a {TOP} {two.error({n: s for n, s in x.items() if np.isfinite(s)}, LOW, TOP):.2%}; luce massima {'almeno ' if some else ''}{np.nanmax(list(x.values())) / np.nanmax(list(low.values())):.3f} volte il riferimento; "
              + ("dove si ferma non si sa" if some else "sale fino all'ultimo gradino" if stop is None else f"si ferma a {stop:.0f} nits")
              + f"; oltre 1000 nits si distinguono {count} gradini su 5" + (f", {lost} non leggibili" if lost else ""))


def folder(root, known, other, clipped):
    """Le catture di una cartella; vuota se non c'è ancora."""
    found = {f.name for f in root.iterdir() if f.is_dir()} if root.is_dir() else set()
    assert found <= {*known, *other}, f"{root}: cartelle non previste: {sorted(found - {*known, *other})}"
    return {n: x for n in known if n in found and (x := load(root, n, clipped))}


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("alto", "basso"):
        ap.add_argument(name, type=Path)
    args = ap.parse_args(argv)
    high = folder(args.alto, [*HIGH, *ST, *C43, BACK], [COLOR], True)
    low = {n: x for n in HIGH.values() if (args.basso / n).is_dir() and (x := load(args.basso, n, False))}
    against = {**HIGH, **{n: HIGH[x] for n, x in ST.items()}, BACK: two.END}
    for name, x in high.items():
        if name in C43:
            if C43[name] in high:
                table(f"Alto, {name}", C43[name], x, high[C43[name]], "Contrasto 50")
        elif against[name] in low:
            table(f"{'Basso' if name == BACK else 'Alto'}, {name}", against[name], x, low[against[name]])
    print()
    for name, result, text in verdicts(high, low):
        print(f"{name}: {result} {text}")
    print("\n".join(["", *colour(args.alto, args.basso)]))


if __name__ == "__main__":
    main(sys.argv[1:])
