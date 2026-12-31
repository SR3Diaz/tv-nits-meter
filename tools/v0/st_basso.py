"""Gioco HDR, local dimming Basso, picco 1000: ST.2084 a 0, a -1 o, se serve, a -2? (ADR 0053)

Uso, anche a metà serata: python tools/v0/st_basso.py out/st-basso

Cartelle: inclinazione (video 12 in SDR), poi quelle di ALL, in quell'ordine; quelle a -2, e a -2 con Dettaglio ombre +1, solo se lo script dice SERVE. Decide lo sfondo a 5 nits ("cinque"); nero e
grigio si riportano. Una cattura da rifare si sposta altrove. I rapporti sono MISURATI, i nits sono i nominali."""
import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import gamma_info
import picco_alto as alto
import picco_fase2 as two
import picco_gioco_hdr as one

BACK = "cinque-1000-ritorno"
PAIRS = {f"{n}-1000-st-1": f"{n}-1000" for n in ("cinque", "grigio", "nero")}  # ST -1: la stessa cattura a ST 0
ORDER = ("nero-1000", "grigio-1000", "cinque-1000", *PAIRS, BACK)
STEP_2 = {n.replace("-st-1", "-st-2"): zero for n, zero in PAIRS.items()}  # facoltative, prima del ritorno (ADR 0053, 3c)
STEP_SHADOWS = {f"{n}-1000-st-2-ombre-1": f"{n}-1000" for n in ("nero", "cinque")}  # -2 con Dettaglio ombre +1 (ADR 0053, 3e)
CONTRAST = "nero-1000-st-2-contrasto-43"  # solo INFO, fuori dal verdetto (ADR 0053, 3f)
HIGH = "nero-1000-st-2-contrasto-43-alto"  # lo stesso con local dimming Alto, solo INFO (ADR 0053, 3g)
HIGH_50 = "picco-fase2-alto", "nero-1000-st-2"  # Alto, ST -2, Contrasto 50, 2026-12-27
ALL = (*ORDER[:-1], *STEP_2, *STEP_SHADOWS, CONTRAST, HIGH, BACK)
# Regole dell'autore (ADR 0053), scritte prima delle catture. Si giudica il verde.
SHADOWS_TO, LIFTED, STILL_LIFTED, BETTER_MIN, TOO_DARK = 50, 0.15, 0.05, 0.02, -0.20
AUTHOR = "FERMI, DECIDE L'AUTORE"
NEAR_LIMIT = 0.03  # autore, 2026-12-28, prima delle catture HDR (ADR 0053, 3d)
LIMIT = "AL LIMITE, DECIDE L'AUTORE"
LIKE_1 = 0.05  # contrast(): scarto massimo dalla forma di ST -1 a 10 e 20 nits
CANDIDATE = "RESTA -1, CANDIDATO -2 CON OMBRE +1 (INFO)"


def error(levels):
    return two.error(levels, alto.LOW, alto.TOP)


def dark(levels, top=SHADOWS_TO):
    """{nits: luce / PQ - 1} fino a top nits, con la scala migliore da 50 a 1000 nits."""
    return {n: d for n, d in alto.off_pq(levels).items() if n <= top * two.NEAR}


def shadows(levels):
    return float(np.mean(list(dark(levels).values())))


def too_dark(levels, st):
    """(oltre il 20% sotto la PQ a 10 o a 20 nits?, testo) della cattura su nero."""
    black = dark(levels, 20)
    return min(black.values()) < TOO_DARK, f"su nero a ST {st}: " + ", ".join(f"{n:.0f} nits {d:+.1%}" for n, d in black.items()) + f" (limite {TOO_DARK:.0%})"


def first(caps):
    """0 contro -1: [(prova, esito, testo)], l'ultima è la scelta."""
    zero, lower = caps["cinque-1000"], caps["cinque-1000-st-1"]
    lifted, gain = shadows(zero), error(zero) - error(lower)
    a, b = lifted > LIFTED, gain >= BETTER_MIN
    near = abs(lifted - LIFTED) <= NEAR_LIMIT
    out = [("a) OMBRE A ST 0", "AL LIMITE" if near else "SÌ" if a else "NO", f"su 5 nits in media {lifted:+.1%} (serve oltre {LIFTED:+.0%})"),
           ("b) ERRORE PIÙ BASSO A ST -1", "SÌ" if b else "NO",
            f"su 5 nits {error(zero):.2%} a 0, {error(lower):.2%} a -1: {gain * 100:+.1f} punti in meno (servono almeno {BETTER_MIN * 100:.0f})")]
    if near:
        return [*out, ("ST.2084", LIMIT, f"ombre a ST 0 entro {NEAR_LIMIT * 100:.0f} punti da {LIFTED:+.0%}; " + too_dark(caps["nero-1000-st-1"], -1)[1])]
    if not (a and b):
        return [*out, ("ST.2084", "RESTA 0", "servivano tutte e due le condizioni")]
    stop, text = too_dark(caps["nero-1000-st-1"], -1)
    return [*out, ("ST.2084", AUTHOR if stop else "-1", text)]


def second(caps):
    """-1 contro -2, con le tre catture a -2 (ADR 0053, 3c)."""
    one_, two_ = error(caps["cinque-1000-st-1"]), error(caps["cinque-1000-st-2"])
    b = one_ - two_ >= BETTER_MIN
    out = [("ERRORE PIÙ BASSO A ST -2", "SÌ" if b else "NO",
            f"su 5 nits {one_:.2%} a -1, {two_:.2%} a -2: {(one_ - two_) * 100:+.1f} punti in meno (servono almeno {BETTER_MIN * 100:.0f})")]
    stop, text = too_dark(caps["nero-1000-st-2"], -2)
    black, five = STEP_SHADOWS
    if b and stop and black in caps and (five in caps or too_dark(caps[black], "")[0]):  # nero fuori: i 5 nits non possono più cambiare l'esito
        return [*out, ("SU NERO A ST -2", "TROPPO SCURO", text), *raised(caps)]
    return [*out, ("ST.2084", (AUTHOR if stop else "-2") if b else "RESTA -1", text)]


def raised(caps):
    """-2 con Dettaglio ombre +1: candidato o scartato (ADR 0053, 3e)."""
    stop, text = too_dark(caps["nero-1000-st-2-ombre-1"], "-2 con ombre +1")
    if "cinque-1000-st-2-ombre-1" not in caps:
        return [("a) CON OMBRE +1 IL NERO TORNA ENTRO IL LIMITE", "NO", text), ("ST.2084", "RESTA -1", "scartato; 5 nits con ombre +1 non misurati, non potevano cambiare l'esito")]
    one_, up = error(caps["cinque-1000-st-1"]), error(caps["cinque-1000-st-2-ombre-1"])
    b = one_ - up >= BETTER_MIN
    return [("a) CON OMBRE +1 IL NERO TORNA ENTRO IL LIMITE", "NO" if stop else "SÌ", text),
            ("b) CON OMBRE +1 ERRORE PIÙ BASSO DI -1", "SÌ" if b else "NO",
             f"su 5 nits {one_:.2%} a -1, {up:.2%} a -2 con ombre +1: {(one_ - up) * 100:+.1f} punti in meno (servono almeno {BETTER_MIN * 100:.0f})"),
            ("ST.2084", "RESTA -1" if stop or not b else CANDIDATE, "scartato" if stop or not b else "decide l'autore dopo la prova a occhio")]


def contrast(caps):
    """ST -2 a Contrasto 43 su nero contro la previsione: la forma di ST -1 a Contrasto 50. Solo INFO (ADR 0053, 3f)."""
    now, like = dark(caps[CONTRAST], 20), dark(caps["nero-1000-st-1"], 20)
    off = {n: now[n] - like[n] for n in like}
    text = ", ".join(f"{n:.0f} nits {now[n]:+.1%} contro {like[n]:+.1%}" for n in like)
    text += f"; luce a 203 nits {caps[CONTRAST][203.703] / caps['nero-1000-st-2'][203.703] - 1:+.1%} da ST -2 a Contrasto 50 (prevista -25%)"
    text += "; gradini distinti oltre 1000 nits: " + ", ".join(f"{alto.distinct(caps[n])[0]} {n}" for n in (CONTRAST, "nero-1000-st-1", "nero-1000-st-2"))
    if not np.isfinite(list(off.values())).all():
        return "CONTRASTO 43", "DA RIFARE", text
    return "CONTRASTO 43", "INFO, COME PREVISTO" if max(map(abs, off.values())) <= LIKE_1 else "INFO, DIVERSO DALLA PREVISIONE, DECIDE L'AUTORE SUI 5 NITS", text


def verdicts(caps):
    """[(prova, esito, testo)] dalle catture {cartella: gradini}."""
    missing = [n for n in ORDER if n not in caps]
    if missing and missing != [BACK]:
        return [("CATTURE", "MANCA", ", ".join(missing))]
    if bad := [n for n in caps if n not in (CONTRAST, HIGH) and not np.isfinite(list(caps[n].values())).all()]:
        return [("CATTURE", "DA RIFARE", f"gradini non leggibili in {', '.join(bad)}")]
    chosen, left = first(caps), [n for n in STEP_2 if n not in caps]
    still = shadows(caps["cinque-1000-st-1"])
    useful = chosen[-1][1] == "-1" and still > STILL_LIFTED
    if missing and chosen[-1][1] == LIMIT:  # se l'autore sceglie -1 può servire il passo a -2, che va prima del ritorno
        return [*chosen, ("OMBRE A ST -1", "INFO", f"su 5 nits in media {still:+.1%} (il passo a -2 serve oltre {STILL_LIFTED:+.0%})"), ("CATTURE", "MANCA", BACK)]
    if missing:  # manca solo il ritorno: prima, se servono, le catture a -2
        text = f"-1 vince (provvisorio) e su 5 nits le ombre a -1 sono in media {still:+.1%} (limite {STILL_LIFTED:+.0%}): prima del ritorno {', '.join(left)}"
        if useful and not left and second(caps)[-1][1] == AUTHOR and (more := [n for n in STEP_SHADOWS if n not in caps]):
            return [*second(caps)[:-1], ("PASSO CON OMBRE +1", "SERVE", f"{second(caps)[-1][2]}: prima del ritorno {', '.join(more)}")]
        return [("PASSO A ST -2", "SERVE", text)] if useful and left else [("CATTURE", "MANCA", BACK)]
    diff = one.change(caps["cinque-1000"], caps[BACK])
    ok = max(map(abs, diff.values())) <= two.REPEAT_MAX
    out = [("RITORNO A ST 0", "PASS" if ok else "FAIL", f"massimo {one.largest(diff)} (limite {two.REPEAT_MAX:.0%})")]
    if not ok:
        return [*out, ("ST.2084", "NESSUN VERDETTO, rimetti 0", "la serata non vale")]
    if useful and not left:
        return [*out, *chosen[:-1], ("PRIMA SCELTA", *chosen[-1][1:]), *second(caps)]
    if useful:
        chosen[-1] = (*chosen[-1][:2], chosen[-1][2] + "; il passo a -2 serviva ma non è stato misurato")
    return [*out, *chosen]


def table(caps):
    """Righe: scarto dalla PQ per gradino e per cattura, errore, ombre, luce a 203 nits e massima, assolute e contro ST 0."""
    names = [n for n in ALL if n in caps]
    pq = {n: alto.off_pq(caps[n]) for n in names}

    def row(title, cells):
        return f"  {title:>22} | " + " | ".join(f"{c:>23}" for c in cells)

    def against(value):  # rispetto alla stessa cattura a ST 0; il ritorno contro la prima a 5 nits
        base = {**PAIRS, **STEP_2, **STEP_SHADOWS, CONTRAST: "nero-1000", BACK: "cinque-1000"}
        return [f"{value(caps[n]) / value(caps[base[n]]) - 1:+.1%}" if base.get(n) in caps else "-" for n in names]
    levels = {"luce a 203 nits": lambda x: x[203.703], "luce massima": lambda x: np.nanmax(list(x.values()))}
    return ["Scarto dalla PQ, scala migliore da 50 a 1000 nits (MISURATO)", row("gradino", names),
            *(row(f"{n:.0f}{' INFO' if n > alto.TOP * two.NEAR else ''}", [f"{pq[k][n]:+.1%}" for k in names]) for n in caps[names[0]]),
            row("errore da 50 a 1000", [f"{error(caps[n]):.2%}" for n in names]),
            row("ombre 10, 20 e 50", [f"{shadows(caps[n]):+.1%}" for n in names]),
            *(line for title, value in levels.items() for line in (
                row(f"{title}, DN/s", [f"{value(caps[n]):.0f}" for n in names]), row("contro ST 0", against(value))))]


def inclination(root):
    if not (root / "inclinazione").is_dir():
        return "INCLINAZIONE", "MANCA", "serve la cattura del video 12 in SDR"
    try:
        return two.tilt(gamma_info.quad_gammas(gamma_info.load(root / "inclinazione", 12)))
    except (AssertionError, FileNotFoundError) as e:
        return "INCLINAZIONE", "DA RIFARE", str(e)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", type=Path)
    root = ap.parse_args(argv).folder
    found = {f.name for f in root.iterdir() if f.is_dir()}
    assert found <= {"inclinazione", *ALL}, f"cartelle non previste: {sorted(found - {'inclinazione', *ALL})}"
    tilt = inclination(root)
    caps = {n: x for n in ALL if n in found and (x := alto.load(root, n, True))}
    if caps:
        print("\n".join(table(caps)))
    if {CONTRAST, "nero-1000-st-1", "nero-1000-st-2"} <= set(caps):
        for other in ("nero-1000-st-1", "nero-1000-st-2"):
            alto.table(CONTRAST, other, caps[CONTRAST], caps[other], "Contrasto 50")
        print("\n" + "{}: {} {}".format(*contrast(caps)))
    if HIGH in caps and (old := alto.load(root.parent / HIGH_50[0], HIGH_50[1], True)):
        alto.table(HIGH, "/".join(HIGH_50), caps[HIGH], old, "Contrasto 50, altra serata: la luce assoluta è solo un'indicazione")
    lines = verdicts(caps) if tilt[1] == "PASS" else [("ST.2084", "NESSUN VERDETTO", "prima l'inclinazione")]
    print()
    for name, result, text in (tilt, *lines):
        print(f"{name}: {result} {text}")


if __name__ == "__main__":
    main(sys.argv[1:])
