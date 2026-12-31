"""Prova della gamma senza calibrazione su una seconda TV, con il video 12 (ADR 0032).

Uso, anche a metà prova: python tools/v0/seconda_tv.py out/lg

Cartelle, in ordine: oggi-1, tempi-100 (10, 40 e 120 ms), arbitro (8,33, 50 e 100 ms), oggi-2, comando (un comando cambiato
di una posizione), storta (telefono spostato apposta). Tutti i numeri sono rapporti MISURATI: qui non ci sono nits."""
import argparse
import itertools
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import analyze_dng as a
import gamma_info
import m5b_passo2 as m

NAMES = ("oggi-1", "tempi-100", "arbitro", "oggi-2", "comando", "storta")
ARBITER_NS = (50_000_000, 100_000_000)  # periodi interi sia a 100 sia a 120 Hz; gli 8,33 ms servono solo ai fronti
# Criteri dell'ADR 0032, scritti prima delle catture, con limiti che c'erano già.
B1_MAX, B2_TIMES, FILL_MAX = 0.02, 2.0, 0.03
MUST_READ = 7  # grigi dal 90% al 30%
MIN_GREYS = 4  # grigi in comune per giudicare i tempi senza il bianco


def full_steps(p, only=None):
    """Gradini pieni di una patch: {tempo in ns: gradino}. only: solo questi tempi (entro l'1%)."""
    return {t: s for t, s in p["steps"].items() if s["n"] >= a.FULL_STEP * s["of"] and s["n"]
            and (only is None or any(abs(t / o - 1) < 0.01 for o in only))}


def load(folder, only=None):
    """Patch del video 12 con rapporti e gamma. "redo" dice perché la cattura va rifatta, None se è buona."""
    try:
        cap = m.analyze(folder, 12, m.ON_NITS / m.K_FILM_PASSO2)
    except AssertionError as why:
        return {"redo": str(why), "patches": []}
    for p in cap["patches"]:
        steps = full_steps(p, only)
        p["cv"] = max((s["cv"] or 0.0 for s in steps.values()), default=0.0)
        p["a1"] = max((abs(y["s"] / x["s"] - 1) for x, y in itertools.pairwise(steps[t] for t in sorted(steps))), default=0.0)
        if only is not None:
            p["s"] = float(np.average([s["s"] for s in steps.values()], weights=[s["n"] for s in steps.values()])) if steps else np.nan
            p["used"] = p["used"][np.isin(cap["cols"]["exposure_ns"][p["used"]], list(steps))]  # anche le righe INFO
    m.add_gamma(cap["patches"])
    cap["redo"] = None if cap["lost"] is None else f"SINCRONIA_PERSA dal segmento {cap['lost']}"
    return cap


def greys(cap, key):
    return {p["seg"]["code"]: p[key] for p in cap["patches"] if p["seg"]["role"] == "gammaGrey" and np.isfinite(p.get(key, np.nan))}


def whites(cap):
    return [p for p in cap["patches"] if p["seg"]["role"] == "gammaWhite"]


def fills(cap):
    """Scarto dei quadranti di ogni bianco dallo schermo uniforme iniziale della stessa cattura."""
    ref = cap["patches"][0]["shape"] if cap["patches"] else None
    if ref is None:
        return []
    return [float(np.max(np.abs(p["shape"] / ref - 1))) for p in whites(cap) if p["shape"] is not None]


def white_at_50ms(cap):
    """Frazione del fondo scala che il bianco avrebbe a 50 ms, in proporzione ai tempi di oggi che non saturano."""
    return max(s["frac"] * 50_000_000 / t for p in whites(cap) for t, s in full_steps(p).items())


def mean_gammas(caps):
    """(gamma media di ogni cattura sugli stessi grigi, rispetto a cosa, quanti grigi). Se in una cattura manca il bianco
    (saturo a 50 ms) tutte si confrontano col grigio più chiaro che hanno in comune. None se i grigi non bastano."""
    ratios, ref, v_ref = [greys(c, "ratio") for c in caps], "bianco", 1.0
    if not all(ratios):
        ratios = [greys(c, "s") for c in caps]
        codes = set.intersection(*(set(r) for r in ratios))
        if not codes:
            return None
        top = max(codes)
        ref, v_ref = f"grigio al codice {top}", (top - 64) / 876
        ratios = [{k: s / r[top] for k, s in r.items() if k != top} for r in ratios]
    codes = sorted(set.intersection(*(set(r) for r in ratios)))
    if len(codes) < MIN_GREYS:
        return None
    v = (np.array(codes) - 64) / 876 / v_ref
    return [m.gamma_fit(np.array([r[k] for k in codes]), v) for r in ratios], ref, len(codes)


def judge_times(caps):
    """T4: quale scala di tempi è giusta su questa TV. Decide l'arbitro, non l'accordo tra le due scale."""
    arb = caps["arbitro"]
    cv, a1 = (max(p[k] for p in arb["patches"]) for k in ("cv", "a1"))
    if cv > a.CV_MAX or a1 > a.A1_MAX:
        return "NON DECISO", f"l'arbitro non è affidabile: CV {cv:.2%}, linearità {a1:.2%}. Decide l'autore"
    got = mean_gammas([caps[n] for n in ("oggi-1", "oggi-2", "tempi-100", "arbitro")])
    if got is None:
        return "NON DECISO", "troppo pochi grigi in comune. Decide l'autore"
    (o1, o2, cento, arbiter), ref, n = got
    oggi = (o1 + o2) / 2

    def near(x, y):
        return abs(x - y) <= m.C1_MAX
    text = f"gamma media rispetto al {ref}, {n} grigi: oggi {oggi:.3f}, 10/40/120 {cento:.3f}, arbitro {arbiter:.3f} (uguali entro {m.C1_MAX})"
    match near(oggi, cento), near(arbiter, oggi), near(arbiter, cento):
        case True, True, True:
            return "PASS", f"{text}: i tempi non contano, resta la scala di oggi"
        case False, True, False:
            return "SCALA DI OGGI", f"{text}: giusta 8,33/33,3/133, la seconda scala non serve per questa TV"
        case False, False, True:
            return "SCALA 100 HZ", f"{text}: giusta 10/40/120, la seconda scala entra prima della release"
    return "NON DECISO", f"{text}: l'arbitro non indica una scala sola. Decide l'autore"


def verdicts(caps):
    out = [(f"T0 {n}", "DA RIFARE" if c["redo"] else "PASS", c["redo"] or "tutte le patch riconosciute") for n, c in caps.items() if n != "storta"]
    good = {n: c for n, c in caps.items() if not c["redo"]}
    for n in ("oggi-1", "oggi-2"):
        if n in good:
            ps = [p for p in good[n]["patches"] if p["seg"]["role"] != "gammaBlack"]
            cv, a1, codes = max(p["cv"] for p in ps), max(p["a1"] for p in ps), sorted(greys(good[n], "gamma"), reverse=True)
            top = sorted((p["seg"]["code"] for p in ps if p["seg"]["role"] == "gammaGrey"), reverse=True)[:MUST_READ]  # della versione letta: HEVC e H.264 hanno codici diversi
            ok = cv <= a.CV_MAX and a1 <= a.A1_MAX and set(top) <= set(codes)
            out.append((f"T2 {n}", "PASS" if ok else "FAIL", f"CV {cv:.2%} (max {a.CV_MAX:.0%}), linearità {a1:.2%} (max {a.A1_MAX:.0%}), {len(codes)} grigi su 8 con un numero"))
    if "oggi-1" in good:
        frac = white_at_50ms(good["oggi-1"])
        out.append(("50 ms", "INFO", f"bianco al {frac:.0%} del fondo scala: {'si legge' if frac <= a.VALID_HIGH else 'SATURA, l’arbitro si giudica solo sui grigi'} (max {a.VALID_HIGH:.0%})"))
    gap = None
    if {"oggi-1", "oggi-2"} <= good.keys():
        r1, r2 = (greys(good[n], "ratio") for n in ("oggi-1", "oggi-2"))
        c1 = m.compare(good["oggi-1"], good["oggi-2"])
        if c1 is None:
            out.append(("T1", "FAIL", "nessun grigio in comune"))
        else:
            gap = max(abs(r2[k] / r1[k] - 1) for k in r1.keys() & r2.keys())
            t1 = c1[0] <= m.C1_MAX and gap <= B1_MAX
            out.append(("T1", "PASS" if t1 else "FAIL", f"gamma media {c1[0]:.4f} (max {m.C1_MAX}), grigio che cambia di più {gap:.2%} (max {B1_MAX:.0%})"))
            gap = gap if t1 else None
    if gap is None:
        out.append(("T3–T4", "NON GIUDICATI", "serve T1 PASS con oggi-1 e oggi-2"))
    else:
        if "comando" in good:
            before, after = greys(good["oggi-2"], "ratio"), greys(good["comando"], "ratio")
            move = {k: abs(after[k] / before[k] - 1) for k in before.keys() & after.keys()}
            most = max(move.values(), default=0.0)
            out.append(("T3", "PASS" if most > B2_TIMES * gap else "FAIL", f"grigio che si sposta di più {most:.2%} (oltre {B2_TIMES * gap:.2%})"))
        if {"tempi-100", "arbitro"} <= good.keys():
            out.append(("T4", *judge_times(good)))
    centred = {n: fills(c) for n, c in good.items() if n != "storta"}
    if centred:
        read = {n: max(f) for n, f in centred.items() if f}
        blind = [n for n, f in centred.items() if not f]
        n = max(read, key=read.get, default=None)
        text = [f"riempimento peggiore {read[n]:.2%} in {n} (max {FILL_MAX:.0%})"] if read else []
        text += [f"primo schermo o bianchi non leggibili in {', '.join(blind)}"] if blind else []
        out.append(("T5", "FAIL" if read and read[n] > FILL_MAX else "NON GIUDICATO" if blind else "PASS", "; ".join(text)))
    if "storta" in caps:
        f = fills(caps["storta"])
        out.append(("T6", "DA RIFARE", caps["storta"]["redo"] or "nessun bianco leggibile") if not f else
                   ("T6", "PASS" if min(f) > FILL_MAX else "FAIL", f"riempimento da {min(f):.2%} a {max(f):.2%} (ogni bianco oltre {FILL_MAX:.0%})"))
    return out


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", type=Path)
    args = ap.parse_args(argv)
    found = {p.parent.name for p in args.folder.glob("*/frames.csv")}
    assert found and found <= set(NAMES), f"{args.folder}: cartelle non riconosciute o nessuna cattura {sorted(found - set(NAMES))}"
    caps = {n: load(args.folder / n, ARBITER_NS if n == "arbitro" else None) for n in NAMES if n in found}
    for n, c in caps.items():
        line = "  ".join(f"{(k - 64) / 876:.0%} {g:.3f}" for k, g in greys(c, "gamma").items())
        print(f"{n:>10}: gamma {line or 'nessun numero rispetto al bianco'}")
        for text in [] if c["redo"] else gamma_info.lines(c):
            print(f"{'':>12}INFO {text}")
    for name, result, text in verdicts(caps):
        print(f"   {name}: {result} {text}")
    if missing := [n for n in NAMES if n not in found]:
        print(f"   ancora da fare, in ordine: {', '.join(missing)}")


if __name__ == "__main__":
    main(sys.argv[1:])
