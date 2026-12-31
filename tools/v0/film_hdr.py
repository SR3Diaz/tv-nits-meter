"""Film HDR dalla USB della TV: local dimming Alto contro Basso e ST.2084, con HDR10 e con HDR10+ (ADR 0051, sezione 6).

Uso, anche a metà serata: python tools/v0/film_hdr.py out/film-hdr

Cartelle: <impostazione>-<video>, con impostazione basso, alto o alto-st-2 e video nero-1000, grigio-1000, nero-plus (B-hdr10plus)
o grigio-plus; in più ritorno, cioè B di nuovo in Basso. basso-nero-plus non si rifà: è la cattura b di out/hdr10plus-film.
HDR10 e HDR10+ si giudicano separati. I rapporti sono MISURATI, i nits sono i nominali."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import hdr10plus_film as film
import picco_alto as alto
import picco_gioco_hdr as one

USB = {s["file"]: s for s in json.loads((Path(__file__).parent / "film-usb.json").read_text(encoding="utf-8"))["sequences"]}
VIDEOS = {"nero-1000": USB["usb-nero-1000.mp4"], "grigio-1000": USB["usb-grigio-1000.mp4"],
          "nero-plus": film.SEQ_B, "grigio-plus": USB["usb-grigio-hdr10plus.mp4"]}
GREYS = "nero-1000", "grigio-1000"  # HDR10: gli stessi due video di Gioco
SETTINGS = {"basso": "Basso ST 0", "alto": "Alto ST 0", "alto-st-2": "Alto ST -2"}
# formato: (impostazioni di Alto da giudicare contro Basso a ST 0, video su nero e su grigio)
KINDS = {"HDR10": (("alto", "alto-st-2"), GREYS), "HDR10+": (("alto",), ("nero-plus", "grigio-plus"))}
ST_CHECK = "grigio-1000"  # in HDR10 dice quanto conta ST: Alto a ST 0 contro -2
OLD_B, BACK = "basso-nero-plus", "ritorno"
CAPTURES = {**{f"{s}-{v}": seq for s in SETTINGS for v, seq in VIDEOS.items() if f"{s}-{v}" != OLD_B}, BACK: film.SEQ_B}
KODI = "kodi-alto-nero-1000"  # Film HDR dall'Xbox, lo stesso file di Gioco (ADR 0051, sezione 7)
# Gioco HDR del 2026-12-27, picco 1000: (cartella, nero, grigio)
GAME = {"basso": ("picco-fase2", alto.HIGH["nero-1000"], "grigio-1000"), "alto": ("picco-fase2-alto", *GREYS),
        "alto-st-2": ("picco-fase2-alto", "nero-1000-st-2", "grigio-1000-st-2")}
# Regole dell'autore (ADR 0051, sezione 6), scritte prima delle catture. Si giudica il verde.
# Oltre SECOND_FROM, su nero in Alto a ST 0, serve anche ST -2.
STEP_MAX, POINTS, REPEAT_MAX, SECOND_FROM = 0.05, 0.02, 0.02, 0.069


def nits(steps):
    return ", ".join(f"{n:.0f}" for n in steps)


def same_shape(x, y):
    """(simile?, testo) di due curve da 50 a 1000 nits: ogni gradino diviso per il 203 ed errore di forma."""
    ex, ey, lost = alto.compare(x, y)
    diff = {n: x[n] / x[203.703] / (y[n] / y[203.703]) - 1 for n in x if alto.judged(n) and n not in lost}
    return (max(map(abs, diff.values())) <= STEP_MAX and abs(ex - ey) <= POINTS,
            f"massimo {one.largest(diff)} (limite {STEP_MAX:.0%}), errore {ex:.2%} contro {ey:.2%}" + (f", senza {nits(lost)} nits" if lost else ""))


def source(kodi, usb, game):
    """(prova, esito, testo): Film da Kodi è come Film dalla USB o come Gioco da Kodi? INFO."""
    (like_usb, a), (like_game, b) = same_shape(kodi, usb), same_shape(kodi, game)
    result = "NON C'ENTRA" if like_usb else "COME GIOCO, FERMARSI" if like_game else "DIVERSO DA TUTTI E DUE, FERMARSI"
    return "INGRESSO", f"INFO, {result}", f"da Film USB: {a}; da Gioco Kodi: {b}"


def similar(caps, game, setting):
    """(simile?, testo) di Film contro Gioco, su nero e su grigio, solo INFO; None se manca una cattura."""
    ok, text = True, []
    for name in GREYS:
        if f"{setting}-{name}" not in caps or (setting, name) not in game:
            return None
        same, one_text = same_shape(caps[f"{setting}-{name}"], game[setting, name])
        ok &= same
        text.append(f"{name}: {one_text}")
    return ok, "; ".join(text)


def errors(caps, video):
    """({impostazione: errore}, gradini da 50 a 1000 non leggibili) di un video, sui gradini leggibili in tutte le impostazioni fatte."""
    shots = {s: caps[f"{s}-{video}"] for s in SETTINGS if f"{s}-{video}" in caps}
    steps = [n for n in next(iter(shots.values()), {}) if alto.judged(n)]
    good = [n for n in steps if all(np.isfinite(x[n]) for x in shots.values())]
    return {s: alto.two.error({n: x[n] for n in good}, alto.LOW, alto.TOP) for s, x in shots.items()}, [n for n in steps if n not in good]


def choose(settings, cases):
    """(esito, testo) da {video: {impostazione: errore}}, su nero e su grigio: prima l'ST con la media più bassa (entro 2 punti
    resta 0), poi Alto a quell'ST contro Basso a ST 0."""
    mean = {s: np.mean([e[s] for e in cases.values()]) for s in settings}
    setting = "alto-st-2" if "alto-st-2" in mean and mean["alto"] - mean["alto-st-2"] > POINTS else "alto"
    more = {v: e[setting] - e["basso"] for v, e in cases.items()}
    ok = max(more.values()) <= POINTS and min(more.values()) < -POINTS
    return (f"CANDIDATO {SETTINGS[setting].upper()}, decide l'autore" if ok else "RESTA BASSO ST 0",
            f"{SETTINGS[setting]}, punti contro Basso: " + ", ".join(f"{v} {d * 100:+.1f}" for v, d in more.items()) + f" (serve oltre {POINTS:.0%})")


def verdicts(caps, game):
    """[(prova, esito, testo)]; caps {cartella: gradini} con basso-nero-plus, game {(impostazione, video): gradini}."""
    out = []
    for setting, title in SETTINGS.items():
        if found := similar(caps, game, setting):
            out.append((f"FILM SIMILE A GIOCO, {title.upper()}", "INFO, SÌ" if found[0] else "INFO, NO", found[1]))
    cases, broken = {}, {}
    for video in VIDEOS:
        cases[video], lost = errors(caps, video)
        broken[video] = bool(lost)
        if cases[video]:
            out.append((f"ERRORE, {video}", "INFO", ", ".join(f"{SETTINGS[s]} {e:.2%}" for s, e in cases[video].items())
                        + (f"; {nits(lost)} nits non leggibili, tolti da tutte" if lost else "")))
    e = cases[ST_CHECK]
    if {"alto", "alto-st-2"} <= e.keys():
        out.append(("QUANTO CONTA ST IN HDR10, su grigio", "DIRLO ALL'AUTORE PRIMA DI BASSO" if e["alto-st-2"] - e["alto"] > POINTS else "INFO",
                    f"Alto ST -2 contro ST 0: {(e['alto-st-2'] - e['alto']) * 100:+.1f} punti"))
    need = [f"{s}-{v}" for _, videos in KINDS.values() for v in videos for s in ("alto", "basso")]
    if (first := cases["nero-1000"].get("alto")) and first > SECOND_FROM:
        need.append("alto-st-2-nero-1000")
    missing = [n for n in need if n not in caps]
    if missing:
        out.append(("CATTURE", "MANCA", ", ".join(missing)))
    if BACK not in caps or OLD_B not in caps:
        return [*out, ("RITORNO A BASSO", "MANCA", "tutto è provvisorio, nessun verdetto")]
    diff = {n: d for n, d in one.change(caps[OLD_B], caps[BACK]).items() if n >= alto.LOW}
    ok = np.isfinite(list(diff.values())).all() and max(map(abs, diff.values())) <= REPEAT_MAX
    out.append(("RITORNO A BASSO", "PASS" if ok else "FAIL", f"massimo {one.largest(diff)} (limite {REPEAT_MAX:.0%})"))
    if not ok:
        return [*out, ("FILM HDR", "NESSUN VERDETTO", "non vale niente di Film in Alto")]
    for kind, (settings, videos) in KINDS.items():
        if all(n in caps for n in need if n.endswith(videos)):
            result, text = choose([s for s in settings if all(s in cases[v] for v in videos)], {v: cases[v] for v in videos})
            out.append((kind, f"INFO, sui gradini leggibili: {result}" if any(broken[v] for v in videos) else result, text))
    return out


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", type=Path)
    root = ap.parse_args(argv).folder
    found = {f.name for f in root.iterdir() if f.is_dir()} if root.is_dir() else set()
    assert found <= {*CAPTURES, KODI}, f"cartelle non previste: {sorted(found - {*CAPTURES, KODI})}"
    caps = {}
    for name, seq, folder in [(OLD_B, film.SEQ_B, root.parent / "hdr10plus-film" / "b"), *((n, s, root / n) for n, s in CAPTURES.items() if n in found)]:
        try:
            caps[name] = film.two.read_steps(folder, seq, True)
        except (AssertionError, FileNotFoundError) as e:
            print(f"{name}: DA RIFARE, {e}")
    game = {}
    for setting, (folder, *names) in GAME.items():
        for name, other in zip(GREYS, names):
            if (root.parent / folder / other).is_dir():
                game[setting, name] = film.two.read(root.parent / folder / other, other, True)
    for name, x in caps.items():
        setting, video = ("basso", "nero-plus") if name == BACK else next((s, v) for s in SETTINGS for v in VIDEOS if name == f"{s}-{v}")
        base = f"basso-{video}"
        if base in caps:
            alto.table(f"Film, {name}", base, x, caps[base], "Film, Basso a ST 0")
        if (setting, video) in game:
            alto.table(f"Film, {name}", video, x, game[setting, video], f"Gioco, {SETTINGS[setting]}")
    print()
    lines = verdicts(caps, game)
    if KODI in found and "alto-nero-1000" in caps and ("alto", "nero-1000") in game:
        kodi = film.two.read(root / KODI, "nero-1000", True)
        alto.table(f"Film da Kodi, {KODI}", "alto-nero-1000", kodi, caps["alto-nero-1000"], "Film dalla USB")
        lines.append(source(kodi, caps["alto-nero-1000"], game["alto", "nero-1000"]))
    for name, result, text in lines:
        print(f"{name}: {result} {text}")


if __name__ == "__main__":
    main(sys.argv[1:])
