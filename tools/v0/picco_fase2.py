"""Picco in Gioco HDR, fase 2: quale picco dichiarato dà la curva più vicina alla PQ? (ADR 0050)

Uso, anche a metà serata: python tools/v0/picco_fase2.py out/picco-fase2

Cartelle: inclinazione (video 12 in SDR), nero-1000-inizio, nero-600, nero-800, nero-1200, nero-1500, nero-2000,
nero-1000-fine, grigio-<picco> per il vincitore e il secondo, colore-25 e colore-26 con il picco vincente. Una cattura da rifare si sposta altrove.
I sei video di una serie hanno le stesse immagini: li distingue solo video.txt, il nome letto sullo schermo.
I rapporti sono MISURATI; i nits scritti sono i nominali dei gradini."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import analyze_dng as a
import gamma_info
import m5b_passo2 as m
import m5b_saturazione as p
import m5b_saturazione_hdr as h
import m5b_somma_hdr as somma
import picco_gioco_hdr as one

HERE = Path(__file__).parent
SEQUENCES = {s["file"]: s for n in ("nero", "grigio", "cinque") for s in json.loads((HERE / f"fase2-{n}.json").read_text(encoding="utf-8"))["sequences"]}
PEAKS = (600, 800, 1000, 1200, 1500, 2000)
START, END = "nero-1000-inizio", "nero-1000-fine"
BLACK = {START: 1000, **{f"nero-{n}": n for n in PEAKS if n != 1000}, END: 1000}
GREY = {f"grigio-{n}": n for n in PEAKS}
COLORS = ("colore-25", "colore-26")
STEP_ON_S = 2 / m.K_FILM_PASSO2  # circa 2 nits: con la soglia normale (10) il gradino a 10 nits sembra spento
# Regole dell'autore (ADR 0050), scritte prima delle catture.
TILT_MAX, REPEAT_MAX, TIE, JUDGED_FROM, COMMON_TO = 0.04, 0.02, 0.02, 50, 600
NEAR = 1.01  # i codici cadono vicino ai nits nominali: 1000 è 1004,192, 50 è 50,188


def shown_video(folder):
    note = folder / "video.txt"
    assert note.exists(), f"{folder}: manca video.txt con il nome letto sullo schermo"
    return note.read_text(encoding="utf-8").strip()


def read(folder, name, clipped=False):
    kind, peak = name.split("-")[:2]
    return read_steps(folder, SEQUENCES[f"f2-{kind}-{peak}-nits.mp4"], clipped)


def read_tracts(folder, seq, clipped=False):
    """(ISO minimo, colonne, tempi, [(segmento, i0, i1)]) senza l'assestamento. Errore se il video non è quello previsto o manca la sincronia."""
    shown = shown_video(folder)
    assert shown == seq["file"], f"{folder}: sullo schermo c'era {shown}, serviva {seq['file']}"
    head, c, t, tracts = p.load(folder, seq, clipped)  # controlla il preambolo
    assert tracts is not None, f"{folder}: preambolo non letto"
    if "surround" not in seq:  # finestra su nero
        a.ON_S = STEP_ON_S
        _, lit = a.lit_tracts(c)
        tracts = [(*tr, a.duration(t, tr)) for tr in lit[a.read_preamble(t, lit)[2]:]]
    synced = p.in_sync(tracts, seq["segments"])
    assert len(synced) == len(seq["segments"]) and all(synced), f"{folder}: SINCRONIA_PERSA"
    return float(head["iso_min"]), c, t, [(seg, i0, i1) for seg, (i0, i1, _) in zip(seq["segments"], tracts) if seg["role"] != "peakSettle"]


def read_steps(folder, seq, clipped=False):
    """{nits nominali: S del verde}, nan se il gradino non è leggibile."""
    iso, c, t, tracts = read_tracts(folder, seq, clipped)
    found = {}
    for seg, i0, i1 in tracts:
        r = p.read_patch(c, t, i0, i1, iso)
        found.setdefault(seg["nits"], []).append(r["s"][1] if r["ok"] else np.nan)
    return {n: float(np.mean(found[n])) for n in sorted(found)}  # su grigio il 203 torna tra un gradino e l'altro


def error(levels, low, high):
    """Radice della media dei quadrati di ln(luce / PQ) tra low e high nits, con la scala migliore per quella cattura."""
    x = np.array([np.log(s / n) for n, s in levels.items() if low / NEAR <= n <= high * NEAR])
    return float(np.sqrt(np.mean((x - x.mean()) ** 2)))


def judged(levels, peak):
    return error(levels, JUDGED_FROM, peak)


def ranking(errors):
    """(vincitore, secondo): entro 2 punti dal più basso è pari e vince il picco più alto; il secondo è il migliore degli altri."""
    best = min(errors.values())
    winner = max(n for n, e in errors.items() if e <= best + TIE)
    return winner, min((n for n in errors if n != winner), key=errors.get)


def tilt(gammas):
    """(prova, esito, testo) dai quattro quadranti del video 12."""
    if gammas is None or not np.isfinite(gammas).all():
        return "INCLINAZIONE", "DA RIFARE", "quadranti non leggibili"
    d = max(gammas) - min(gammas)
    return "INCLINAZIONE", "PASS" if d <= TILT_MAX else "RADDRIZZARE", (
        f"quadranti {'  '.join(f'{g:.3f}' for g in gammas)}, differenza {d:.3f} (max {TILT_MAX})")


def verdicts(caps):
    """[(prova, esito, testo)] dalle catture {cartella: gradini}."""
    if missing := [n for n in BLACK if n not in caps]:
        return [("SERIE SU NERO", "MANCA", ", ".join(missing))]
    bad = [n for n in caps if not np.isfinite([s for k, s in caps[n].items() if k >= JUDGED_FROM]).all()]
    if bad:
        return [("SERIE", "DA RIFARE", f"gradini non leggibili in {', '.join(bad)}")]
    diff = {n: d for n, d in one.change(caps[START], caps[END]).items() if n >= JUDGED_FROM}
    ok = max(map(abs, diff.values())) <= REPEAT_MAX
    out = [("1000 ALL'INIZIO E ALLA FINE", "PASS" if ok else "FAIL", f"massimo {one.largest(diff)} (limite {REPEAT_MAX:.0%})")]
    if not ok:
        return [*out, ("PICCO", "NESSUN VERDETTO", "la serie si è spostata")]
    errors = {n: judged(caps[k], n) for k, n in BLACK.items() if k != END}
    winner, second = ranking(errors)
    tied = sorted(n for n, e in errors.items() if e <= min(errors.values()) + TIE)
    common = {n: error(caps[k], JUDGED_FROM, COMMON_TO) for k, n in BLACK.items() if k != END}
    if common[winner] > min(common.values()) + TIE:  # confronto alla pari
        lists = "; ".join(f"{title}: " + ", ".join(f"{n} {e[n]:.1%}" for n in sorted(e, key=e.get))
                          for title, e in (("da 50 al picco", errors), (f"da 50 a {COMMON_TO}", common)))
        return [*out, ("PICCO", "DECIDE L'AUTORE", f"{winner} vince da 50 al picco ma non da 50 a {COMMON_TO}. {lists}")]
    out.append(("PICCO", str(winner), f"errore {errors[winner]:.1%}; pari entro 2 punti: {tied}; secondo {second}, errore {errors[second]:.1%}"))
    keys = [f"grigio-{n}" for n in (winner, second)]
    if missing := [k for k in keys if k not in caps]:
        return [*out, ("VERIFICA SU GRIGIO", "MANCA", ", ".join(missing))]
    first, other = (judged(caps[k], n) for k, n in zip(keys, (winner, second)))
    return [*out, ("VERIFICA SU GRIGIO", "ORDINE INVERTITO, decide l'autore" if first - other > TIE else "PASS",
                   f"{winner}: {first:.1%}; {second}: {other:.1%}")]


def twelve(c, matrix):
    """(somma dei primari pieni / bianco, errore dei dodici colori: radice della media di (luce / attesa - 1)^2)."""
    light = [v for sat in (100, 50) for v in somma.lights(c, matrix, sat).values()]
    return float(np.mean(somma.total(c))), float(np.sqrt(np.mean([(v - 1) ** 2 for v in light])))


def colour_choice(caps, matrix):
    """(esito, testo): 26 solo se migliore sia nella somma sia nell'errore dei dodici colori (ADR 0050, 2b)."""
    if any(c["redo"] or c["bad"] for c in caps.values()):
        return "NESSUNA SCELTA", "una cattura è da rifare o un colore non è leggibile"
    both = {n: twelve(c, matrix) for n, c in caps.items()}
    off, err = {n: abs(x[0] - 1) for n, x in both.items()}, {n: x[1] for n, x in both.items()}
    a, b = COLORS
    return "26" if off[b] < off[a] and err[b] < err[a] else "RESTA 25", "; ".join(
        f"{n}: primari pieni insieme a {off[n]:.3f} da 1, errore dei dodici colori {err[n]:.3f}" for n in COLORS)


def colors(root, winner):
    """Righe INFO: somma dei primari e dodici colori a Colore 25 e 26, con il metodo dell'ADR 0030, 3d. winner None: decide l'autore."""
    found = [n for n in COLORS if (root / n).is_dir()]
    try:
        shown = {n: shown_video(root / n) for n in found}
        want = {f"0k-picco-{winner}-nits.mp4" if winner != 1000 else "0k-saturazione-hdr-kodi.mp4"} if winner else set(list(shown.values())[:1])
        assert set(shown.values()) <= want, f"video {sorted(set(shown.values()))}, serviva {sorted(want)}"
        caps = {n: p.analyze(root / n, h.SEQ) for n in found}
    except (AssertionError, FileNotFoundError) as e:
        return [f"COLORE: DA RIFARE, {e}"]
    matrix = somma.sdr_film()
    choice = [f"COLORE: {' '.join(colour_choice(caps, matrix))}"] if len(caps) == len(COLORS) else []
    return choice + [x for n, c in caps.items() for x in ([f"{n}: DA RIFARE, {c['redo']}"] if c["redo"] else somma.report(f"{n} (INFO, {shown[n]})", c, matrix))]


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", type=Path)
    root = ap.parse_args(argv).folder
    known = {**BLACK, **GREY}
    found = {f.name for f in root.iterdir() if f.is_dir()}
    assert found <= {"inclinazione", *COLORS, *known}, f"cartelle non previste: {sorted(found - {'inclinazione', *COLORS, *known})}"
    lines = [("INCLINAZIONE", "MANCA", "serve la cattura del video 12 in SDR")]
    if "inclinazione" in found:
        try:
            lines = [tilt(gamma_info.quad_gammas(gamma_info.load(root / "inclinazione", 12)))]
        except (AssertionError, FileNotFoundError) as e:
            lines = [("INCLINAZIONE", "DA RIFARE", str(e))]
    caps = {}
    for name in known:
        if name in found:
            try:
                caps[name] = read(root / name, name)
            except (AssertionError, FileNotFoundError) as e:
                print(f"{name}: DA RIFARE, {e}")
    for name, levels in caps.items():
        white, stop = levels[203.703], one.top({n: s for n, s in levels.items() if n >= JUDGED_FROM})
        scale = np.exp(np.mean([np.log(s / n) for n, s in levels.items() if JUDGED_FROM / NEAR <= n <= known[name] * NEAR]))
        print(f"\n{name}\n  gradino | luce / 203 (MISURATO) | luce / PQ, scala migliore")
        for n, s in levels.items():
            note = " INFO" if n < JUDGED_FROM else ""
            print(f"  {n:7.0f} | {s / white:7.3f} | {s / n / scale - 1:+.1%}{note}")
        print(f"  errore da 50 a {known[name]}: {judged(levels, known[name]):.2%}; da 50 a {COMMON_TO}: {error(levels, JUDGED_FROM, COMMON_TO):.2%}; "
              f"INFO da 50 a 1000: {error(levels, JUDGED_FROM, 1000):.2%}\n"
              f"  luce massima {np.nanmax(list(levels.values())):.0f} DN/s, {np.nanmax(list(levels.values())) / white:.2f} volte il 203; "
              + ("sale fino all'ultimo gradino, o un gradino non è leggibile" if stop is None else f"si ferma a {stop:.0f} nits"))
    print()
    lines += verdicts(caps)
    for name, result, text in lines:
        print(f"{name}: {result} {text}")
    peak = next((r for n, r, _ in lines if n == "PICCO" and r.isdigit()), None)
    print("\n".join(["", *colors(root, peak and int(peak))]))


if __name__ == "__main__":
    main(sys.argv[1:])
