"""Le prove brevi del 2026-12-28: ombre -1 (ADR 0054) e Contrasto sopra 40 (ADR 0055) in Gioco SDR, Contrasto 43 in Film HDR10+ (ADR 0051, sezione 8).

Uso, anche a metà: python tools/v0/prove_finali.py ombre out/prove-finali --barra-17 si|no
                   python tools/v0/prove_finali.py film out/prove-finali --hdr10plus si|no
                   python tools/v0/prove_finali.py contrasto out/prove-finali
                   python tools/v0/prove_finali.py luminosita out/prove-finali
                   python tools/v0/prove_finali.py film-sdr out/film-sdr-contrasto

contrasto: cartelle contrasto-45, contrasto-50 e contrasto-40 (ritorno), video 12, contro ombre0. luminosita: luminosita-35 contro contrasto-40 (Luminosità 30).
film-sdr: film-40, film-49 e film-40-l30 (Luminosità 30) contro film-45, ritorno film-45-fine, video 12 in Film SDR (ADR 0056).
Cartelle: ombre-1 e ombre0 (video 12, Gioco SDR), poi film-43 e film-50 (B-hdr10plus.mp4 dalla USB della TV). --hdr10plus: la TV
ha scritto HDR10+ in tutte e due? Il primo riferimento a ombre 0 è out/st-basso/inclinazione. I rapporti sono MISURATI."""
import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import analyze_dng as a
import gamma_info
import hdr10plus_film as film
import picco_alto as alto

# Regole dell'autore, scritte prima delle catture.
BACK_MAX, FLATTER, NEAR, MEAN, WHITE_MAX = 0.02, 0.02, (0.015, 0.025), (2.15, 2.25), 0.01  # ADR 0054
MORE_STEPS, WORSE_MAX, SAME_50 = 2, 0.02, 0.02  # ADR 0051, sezione 8
TINT_MAX, CRUSHED, BACK_TINT, BACK_WHITE = 0.01, 0.02, 0.005, 0.02  # ADR 0055
MEAN_MOVE = 0.02  # ADR 0049, Luminosità 35; il colore del bianco usa TINT_MAX
CONTRASTS = {"contrasto": ("ombre0", "contrasto-45", "contrasto-50", "contrasto-40"), "film-sdr": ("film-45", "film-40", "film-49", "film-40-l30", "film-45-fine")}  # riferimento, prove, ritorno
LIMIT = "AL LIMITE, decide l'autore a occhio"


def grey_gammas(folder):
    """({percento: gamma}, luce del bianco) del video 12; il grigio al 90% c'è ma non si giudica."""
    cap = gamma_info.load(folder, 12)
    greys = {round((p["seg"]["code"] - 64) / 8.76): float(p["gamma"]) for p in cap["patches"] if p["seg"]["role"] == "gammaGrey"}
    return greys, float(np.nanmean([p["s"] for p in cap["patches"] if p["seg"]["role"] == "gammaWhite"]))


def judged(greys):
    return {k: g for k, g in greys.items() if k <= 80}


def spread(greys):
    return max(judged(greys).values()) - min(judged(greys).values())


def shadows(first, lower, back, bar):
    """[(prova, esito, testo)]; ognuno (grigi, bianco): ombre 0 prima, ombre -1, ombre 0 dopo; bar: la barra 17 si vede ancora?"""
    if bar != "si":
        return [("OMBRE -1", "MANCA LA BARRA 17" if bar is None else "SCARTATO", "la barra 17 di Black Clipping si guarda per prima")]
    if any(x is None for x in (first, lower, back)):
        return [("CATTURE", "MANCA", "servono inclinazione, ombre-1 e ombre0")]
    if not all(np.isfinite([*judged(g).values(), w]).all() and len(judged(g)) == 7 for g, w in (first, lower, back)):
        return [("CATTURE", "DA RIFARE", "un grigio dal 20 all'80% o il bianco non ha un numero")]
    moved = {k: back[0][k] - g for k, g in judged(first[0]).items()}
    worst = max(moved, key=lambda k: abs(moved[k]))
    ok = abs(moved[worst]) <= BACK_MAX
    out = [("RITORNO A OMBRE 0", "PASS" if ok else "FAIL", f"massimo {moved[worst]:+.3f} al {worst}% (limite {BACK_MAX}, dal 20 all'80%)")]
    if not ok:
        return [*out, ("OMBRE -1", "NESSUN VERDETTO", "il ritorno non torna")]
    gain = (spread(first[0]) + spread(back[0])) / 2 - spread(lower[0])
    mean = float(np.mean(list(judged(lower[0]).values())))
    white = lower[1] / ((first[1] + back[1]) / 2) - 1
    near = NEAR[0] <= gain <= NEAR[1]
    b, c = MEAN[0] <= mean <= MEAN[1], abs(white) < WHITE_MAX
    out += [("a) PIÙ PIATTA", "AL LIMITE" if near else "SÌ" if gain >= FLATTER else "NO",
             f"da {spread(first[0]):.3f} e {spread(back[0]):.3f} a {spread(lower[0]):.3f}: {gain:+.3f} in meno (servono {FLATTER}; al limite tra {NEAR[0]} e {NEAR[1]})"),
            ("b) MEDIA", "SÌ" if b else "NO", f"{mean:.3f} dal 20 all'80% (tra {MEAN[0]} e {MEAN[1]})"),
            ("c) BIANCO", "SÌ" if c else "NO", f"{white:+.2%} (meno dell'{WHITE_MAX:.0%})")]
    return [*out, ("OMBRE -1", "SCARTATO" if not (b and c) or (gain < FLATTER and not near) else LIMIT if near else "CANDIDATO, decide l'autore", "")]


def contrast(low, high, old, shown):
    """[(prova, esito, testo)] di Contrasto 43 (low) contro 50 (high), con HDR10+; old: la cattura a 50 del 2026-12-27. Solo INFO."""
    if low is None or high is None:
        return [("CATTURE", "MANCA", "servono film-43 e film-50")]
    if shown != "si":
        return [("CONTRASTO 43", "NESSUN VERDETTO", "la TV deve scrivere HDR10+ in tutte e due: " + ("non l'ha fatto" if shown else "manca --hdr10plus"))]
    e43, e50, lost = alto.compare(low, high)
    if lost:
        return [("CONTRASTO 43", "INFO, NESSUN VERDETTO", f"da 50 a 1000 nits non si leggono: {', '.join(f'{n:.0f}' for n in lost)}")]
    (n43, lost43), (n50, lost50), before = alto.distinct(low), alto.distinct(high), film.shape(old)
    same = n50 == 0 and lost50 == 0 and abs(e50 - before) <= SAME_50
    out = [("CONTROLLO SUL 50", "PASS" if same else "FAIL", f"{n50} gradini distinti (il 27 dicembre 0), errore {e50:.2%} contro {before:.2%} (entro {SAME_50 * 100:.0f} punti)")]
    if not same:
        return [*out, ("CONTRASTO 43", "INFO, NESSUN VERDETTO", "il 50 non è come il 27 dicembre")]
    ok = n43 - n50 >= MORE_STEPS and e43 - e50 <= WORSE_MAX
    return [*out, ("CONTRASTO 43", "INFO, CANDIDATO" if ok else "INFO, SCARTATO",
                   (f"gradini distinti {n43} contro {n50} (servono almeno {MORE_STEPS} in più){f', {lost43} non leggibili' if lost43 else ''}; errore {e43:.2%} contro {e50:.2%} "
                    f"(al massimo {WORSE_MAX * 100:.0f} punti in più); luce a 203 nits {low[203.703] / high[203.703] - 1:+.1%}, massima {np.nanmax(list(low.values())) / np.nanmax(list(high.values())) - 1:+.1%}"))]


def colors(folder):
    """{"rgb": {percento: {posa: (R, G, B)}}, "gamma": {percento: gamma}, "near": 90% / 100%, "white", "top", "lost"} del video 12."""
    cap = gamma_info.load(folder, 12)
    head, c = a.read_capture(folder)
    good, rgb = a.valid_frames(c, float(head["iso_min"])), {}
    for p in cap["patches"]:
        if p["seg"]["role"] in ("gammaWhite", "gammaGrey") and len(p["used"]):
            span = np.arange(p["used"][0], p["used"][-1] + 1)
            each = rgb.setdefault(round((p["seg"]["code"] - 64) / 8.76), {})
            for e in np.unique(c["exposure_ns"][span[good[span]]]):
                i = span[good[span] & (c["exposure_ns"][span] == e)]
                each.setdefault(round(e / 1e6), []).append([np.mean((x[i] - c["black_g"][i]) / (e / 1e9)) for x in (c["mean_r"], (c["mean_g1"] + c["mean_g2"]) / 2, c["mean_b"])])
    greys = [p for p in cap["patches"] if p["seg"]["role"] == "gammaGrey"]
    gamma, white = grey_gammas(folder)
    return {"rgb": {k: {e: np.mean(x, axis=0) for e, x in v.items()} for k, v in rgb.items()}, "gamma": gamma, "white": white, "mean": gamma_info.mean_gamma(cap["patches"])[0], "dark": gamma_info.black_white(cap),
            "near": next((float(p["ratio"]) for p in greys if p["seg"]["code"] == 852), np.nan), "top": float(a.frame_signal(c)[1][c["exposure_ns"] == c["exposure_ns"].min()].max()), "lost": cap["lost"]}


def shift(now, before):
    """{percento: (R/G, B/G)} contro l'altra cattura, alla posa più lunga leggibile in tutte e due: tra una posa e l'altra il colore cambia del 2-3%."""
    out = {}
    for k in sorted(set(now) & set(before), reverse=True):
        if both := set(now[k]) & set(before[k]):
            x, y = now[k][max(both)], before[k][max(both)]
            out[k] = (float(x[0] / x[1] / (y[0] / y[1]) - 1), float(x[2] / x[1] / (y[2] / y[1]) - 1))
    return out


def tint(r, b):
    """Il verso di uno spostamento di R/G e B/G, None entro il limite."""
    side = [0 if abs(x) <= TINT_MAX else 1 if x > 0 else -1 for x in (r, b)]
    return {(0, 0): None, (-1, 0): "blu-verde, meno rosso", (-1, 1): "blu", (0, 1): "blu", (-1, -1): "verde", (1, 1): "rosa, meno verde",
            (1, 0): "rosso", (0, -1): "giallo, meno blu", (1, -1): "rosso-giallo"}[tuple(side)]


def inside(rgb):
    """(R/G, B/G) del bianco pieno contro il 90% della stessa cattura, alla posa più lunga leggibile in tutti e due; None se non c'è."""
    return shift({0: rgb.get(100, {})}, {0: rgb.get(90, {})}).get(0)


def above_40(caps, names=CONTRASTS["contrasto"]):
    """[(prova, esito, testo)] dalle catture di names (riferimento, prove, ritorno); solo INFO."""
    first, *tries, last = names
    ref, back = caps.get(first), caps.get(last)
    if ref is None:
        return [("RIFERIMENTO", "MANCA", first)]
    if ref["lost"] is not None or not np.isfinite(ref["near"]):
        return [("RIFERIMENTO", "SENZA NUMERI", f"{first}: sincronia persa o 90% non leggibile")]
    out = []
    for name in tries:
        x = caps.get(name)
        if x is None:
            out.append((name, "MANCA", ""))
            continue
        moved, title = shift(x["rgb"], ref["rgb"]), name.replace("-", " ").upper()
        if x["lost"] is not None or not {90, 100} <= set(moved) or not np.isfinite(x["near"]):
            out.append((title, "SENZA NUMERI", "sincronia persa o 90% non leggibile: può essere il 90% confuso col bianco"))
            continue
        tints = {k: t for k in (100, 90) if (t := tint(*moved[k]))}
        crushed = x["near"] - ref["near"]
        out += [(title, "INFO, DOMINANTE" if tints else "INFO, NESSUNA DOMINANTE",
                 "; ".join(f"{k}% R/G {moved[k][0]:+.2%} B/G {moved[k][1]:+.2%}" + (f" ({tints[k]})" if k in tints else "") for k in (100, 90)) + f" (limite {TINT_MAX:.0%})"),
                (title, "INFO, BIANCO SCHIACCIATO" if crushed > CRUSHED else "INFO, BIANCO NON SCHIACCIATO",
                 f"90% / 100% da {ref['near']:.3f} a {x['near']:.3f}, {crushed * 100:+.1f} punti (limite {CRUSHED * 100:.0f}); luce del bianco {x['white'] / ref['white'] - 1:+.1%}")]
    title_back = f"RITORNO A {last.split('-')[1]}"
    if back is None:
        return [*out, (title_back, "MANCA", "tutto è provvisorio")]
    moved, white = shift(back["rgb"], ref["rgb"]), back["white"] / ref["white"] - 1
    worst = max(((abs(x), f"{t} {x:+.2%} al {k}%") for k, v in moved.items() for t, x in zip(("R/G", "B/G"), v)), default=(np.inf, "nessun colore"))
    ok = set(moved) == set(ref["rgb"]) and back["lost"] is None and worst[0] <= BACK_TINT and abs(white) <= BACK_WHITE
    if not ok:
        out = [(name, "NESSUN VERDETTO", text) for name, _, text in out]
    return [*out, (title_back, "PASS" if ok else "FAIL, le due prove non valgono", f"massimo {worst[1]} (limite {BACK_TINT:.1%}); luce del bianco {white:+.2%} (limite {BACK_WHITE:.0%})")]


def brighter(ref, x):
    """[(prova, esito, testo)] di Luminosità 35 (x) contro 30 (ref, il ritorno a Contrasto 40); solo INFO."""
    if ref is None or x is None:
        return [("CATTURE", "MANCA", "servono contrasto-40 e luminosita-35")]
    if ref["lost"] is not None or not np.isfinite([*ref["gamma"].values(), ref["mean"]]).all():
        return [("LUMINOSITÀ 35", "NESSUN VERDETTO", "il riferimento a 30 non è completo")]
    r, b = shift(x["rgb"], ref["rgb"]).get(100, (np.nan, np.nan))
    move = x["mean"] - ref["mean"]
    clean = x["lost"] is None and len(x["gamma"]) == 8 and np.isfinite([*x["gamma"].values()]).all() and x["top"] <= a.VALID_HIGH
    rules = [("MEDIA DELLA GAMMA", abs(move) <= MEAN_MOVE, f"da {ref['mean']:.3f} a {x['mean']:.3f}, {move:+.3f} (limite {MEAN_MOVE})"),
             ("COLORE DEL BIANCO", max(abs(r), abs(b)) <= TINT_MAX, f"R/G {r:+.2%} B/G {b:+.2%} (limite {TINT_MAX:.0%})"),
             ("NESSUN SATURO", clean, f"fondo scala {x['top']:.2f} (max {a.VALID_HIGH}), {np.isfinite([*x['gamma'].values()]).sum()} grigi su 8 con un numero")]
    return [*((name, "SÌ" if ok else "NO", text) for name, ok, text in rules),
            ("LUMINOSITÀ 35", "INFO, VA BENE, decide l'autore a occhio" if all(ok for _, ok, _ in rules) else "INFO, NON VA BENE",
             f"luce del bianco {x['white'] / ref['white'] - 1:+.1%}; nero / bianco da {ref['dark']:.3%} a {x['dark']:.3%}")]


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("what", choices=("ombre", "film", "contrasto", "luminosita", "film-sdr"))
    ap.add_argument("folder", type=Path)
    ap.add_argument("--barra-17", choices=("si", "no"), dest="bar")
    ap.add_argument("--hdr10plus", choices=("si", "no"), dest="shown")
    args = ap.parse_args(argv)

    def read(folder, how):
        try:
            return how(folder) if folder.is_dir() else None
        except (AssertionError, FileNotFoundError) as e:
            print(f"{folder.name}: DA RIFARE, {e}")

    if args.what == "ombre":
        shots = [read(f, grey_gammas) for f in (args.folder.parent / "st-basso" / "inclinazione", args.folder / "ombre-1", args.folder / "ombre0")]
        for title, shot in zip(("ombre 0, prima", "ombre -1", "ombre 0, dopo"), shots):
            if shot:
                print(f"{title}: " + "  ".join(f"{k}% {g:.3f}" for k, g in shot[0].items()) + f"; bianco {shot[1]:.0f} DN/s")
        lines = shadows(*shots, args.bar)
    elif args.what in ("luminosita", *CONTRASTS):
        base, *others = names = CONTRASTS.get(args.what, ("contrasto-40", "luminosita-35"))
        caps = {n: x for n in (base, *others) if (x := read(args.folder / n, colors))}
        for name, x in caps.items():
            moved = shift(x["rgb"], caps[base]["rgb"]) if base in caps else {}
            print(f"{name}: bianco {x['white']:.0f} DN/s, 90% / 100% {x['near']:.4f}, fondo scala alla posa più breve {x['top']:.2f} (max {a.VALID_HIGH})")
            print(f"  gamma: media {x['mean']:.3f}  " + "  ".join(f"{k}% {g:.3f}" for k, g in x["gamma"].items()))
            print("  bianco contro il 90% della stessa cattura: " + ("R/G {:+.2%} B/G {:+.2%}".format(*own) if (own := inside(x["rgb"])) else "senza numeri"))
            print(f"  R/G, B/G contro {base}: " + "  ".join(f"{k}% {r:+.2%} {b:+.2%}" for k, (r, b) in moved.items()))
        lines = above_40(caps, names) if args.what in CONTRASTS else brighter(caps.get(base), caps.get("luminosita-35"))
    else:
        def steps(folder):
            return film.two.read_steps(folder, film.SEQ_B, True)
        low, high = (read(args.folder / n, steps) for n in ("film-43", "film-50"))
        if low and high:
            alto.table("film-43", "film-50", low, high, "Contrasto 50")
        lines = contrast(low, high, steps(args.folder.parent / "hdr10plus-film" / "b"), args.shown)
    for name, result, text in lines:
        print(f"{name}: {result} {text}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
