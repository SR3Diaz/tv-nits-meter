"""Calibrazione di Gioco SDR vicino a Film, regole dell'ADR 0046. Tutti i numeri sono rapporti MISURATI.

Uso: python tools/v0/calibrazione_sdr.py colore out/calibrazione-sdr/colore   (film-1, film-2, gioco-<Colore>, bianco-<n>)
     python tools/v0/calibrazione_sdr.py gamma out/calibrazione-sdr/<cattura del video 12>   (con tre: sceglie, la prima è la partenza)
     python tools/v0/calibrazione_sdr.py luminosita out/luminosita-30/l25 [out/luminosita-30/l30]   (ADR 0049)
     python tools/v0/calibrazione_sdr.py colore-30 out/colore-luminosita-30   (l30-a, l25, l30-b; ADR 0049, Colore 21 a Luminosità 30)

Dice "vicino a Film", mai "colore giusto". Decide l'autore."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import analyze_dng as a
import m5b_passo2 as m
import m5b_saturazione as s
import numpy as np

START, TIE = 20, 0.0014  # Colore di partenza; ripetibilità di E il 2026-12-19
TARGET, GREY_MAX = 2.2, 0.10
CLEAR_WIN = 0.02  # un miglioramento più piccolo non conta
NEAR_WHITE = 0.90  # grigio al 90%: l'app vede un cambio di patch solo se la luce cambia almeno del 10%

REFERENCE, MEAN_MAX = 2.202, 0.02  # ADR 0049: gamma media del 2026-12-23 e differenza massima della media
HEVC = next(q["segments"] for q in a.MANIFEST["sequences"] if q["file"] == "12-gamma-sdr-apl.mp4")


def choose(e):
    """(Colore, True se va ancora misurato) da {Colore: E}. Uno scatto oltre l'estremo una volta sola."""
    best = min(e, key=e.get)
    if e[START] - e[best] < TIE:
        return START, False
    if len(e) == 3 and best in (min(e), max(e)):
        return best + (1 if best == max(e) else -1), True
    return best, False


def choose_gamma(devs):
    """Indice del vincitore; devs: scarti da 2,2 dall'80% al 20% di ogni candidato, il primo è quello di partenza."""
    worst = [float(np.abs(d).max()) for d in devs]
    better = [i for i in range(1, len(devs)) if worst[0] - worst[i] >= CLEAR_WIN]
    if not better:
        return 0
    if len(better) == 2 and abs(worst[better[0]] - worst[better[1]]) < CLEAR_WIN:
        return min(better, key=lambda i: np.abs(devs[i]).mean())
    return min(better, key=lambda i: worst[i])


def white_shift(cap, film):
    """Scarto di R/G e B/G del bianco al 75% da Film."""
    return ((cap / cap[1]) / (film / film[1]) - 1)[[0, 2]]


def brightness(low, high=None):
    """Luminosità 25 e 30 (ADR 0049): [(prova, esito, testo)] dai risultati di gamma()."""
    shift = low["mean"] - REFERENCE
    lines = [("RIFERIMENTO", "FERMARSI" if low["redo"] or abs(shift) > MEAN_MAX else "PASS",
              f"media a 25 {low['mean']:.3f}, dal 23 dicembre {shift:+.3f} (max {MEAN_MAX}) {low['redo'] or ''}")]
    if high is None or lines[0][1] != "PASS":
        return lines
    if high["redo"]:
        return [*lines, ("LUMINOSITÀ 30", "DA RIFARE", high["redo"])]
    far, moved = np.abs(high["devs"]).max(), high["mean"] - low["mean"]
    ok = far <= GREY_MAX and abs(moved) <= MEAN_MAX and high["near_white"] <= NEAR_WHITE
    text = (f"grigio più lontano da {TARGET} {far:.3f} (max {GREY_MAX}); media {moved:+.3f} da 25 (max {MEAN_MAX}); 90% / bianco "
            f"{high['near_white']:.3f} (max {NEAR_WHITE}); luce del bianco {high['white'] / low['white'] - 1:+.1%}. "
            f"{'Sceglie l’autore; fino ad allora resta 25' if ok else 'Resta 25'}. Colore e bianco a 30: NON VERIFICATI")
    return [*lines, ("LUMINOSITÀ 30", "PASS" if ok else "FAIL", text)]


def color_at_30(caps):
    """Colore 21 a Luminosità 30 contro 25 (ADR 0049): [(prova, esito, testo)] da {l30-a, l25, l30-b: risultato di s.analyze}."""
    redo = [f"{n}: {c['redo']}" for n, c in caps.items() if c["redo"]]
    missing = [n for n in ("l30-a", "l25", "l30-b") if n not in caps]
    if redo or missing:
        return [*[("CATTURA", "DA RIFARE", r) for r in redo], *[("CATTURA", "MANCA", n) for n in missing]]
    keys = [k for k in caps["l25"]["patches"] if all(k not in c["bad"] for c in caps.values())]
    out, ok = [], True
    for title, one, two in (("PROVA VALIDA, 30 e 30", "l30-a", "l30-b"), ("30 (prima) contro 25", "l25", "l30-a"), ("30 (dopo) contro 25", "l25", "l30-b")):
        e, each = s.distance(s.xs(caps[one]), s.xs(caps[two]), keys)
        worst, (r, b) = max(each, key=each.get), white_shift(caps[two]["white"], caps[one]["white"])
        good = e <= s.S2_E and (not out or max(abs(r), abs(b)) <= s.S4_MAX)  # per la validità conta solo E
        out.append((title, "PASS" if good else "FAIL", (f"E {e:.4f} (max {s.S2_E}), peggiore {s.label(worst)} {each[worst]:.4f} INFO; "
                    f"bianco R/G {r:+.2%}, B/G {b:+.2%} (max 1%), luce {caps[two]['white'][1] / caps[one]['white'][1] - 1:+.1%}")))
        ok &= good
    if len(keys) < len(caps["l25"]["patches"]):
        out.append(("COLORI TOLTI", "INFO", ", ".join(s.label(k) for k in caps["l25"]["patches"] if k not in keys)))
    result = "NESSUN VERDETTO, la prova non è valida" if out[0][1] == "FAIL" else "VALE ANCHE A 30" if ok else "OLTRE IL LIMITE, decide l'autore"
    return [*out, ("COLORE 21", result, "dice 'uguale a 25', non 'colore giusto'")]


def color(folder):
    names = sorted(p.parent.name for p in folder.glob("*-*/frames.csv"))
    caps = {n: s.analyze(folder / n) for n in names if not n.startswith("bianco-")}
    for n in [n for n in caps if caps[n]["redo"]]:
        print(f"   {n}: DA RIFARE, {caps.pop(n)['redo']}")
    film = caps["film-1"]
    whites = {n: s.white_only(folder / n) for n in names if n.startswith("bianco-")}
    for n, w in {**whites, **{n: c["white"] for n, c in caps.items()}}.items():
        r, b = white_shift(w, film["white"])
        print(f"   {n}: R/G {w[0] / w[1]:.4f}, B/G {w[2] / w[1]:.4f}; da Film {r:+.2%}, {b:+.2%} "
              f"({'entro' if max(abs(r), abs(b)) <= s.S4_MAX else 'FUORI'} 1%); luce {w[1] / film['white'][1]:.1%}")
    keys = [k for k in film["patches"] if all(k not in c["bad"] for c in caps.values())]
    games = {int(n.split("-")[1]): c for n, c in caps.items() if n.startswith("gioco-")}
    e = {}
    for n, c in sorted(games.items()):
        e[n], each = s.distance(s.xs(c), s.film_target(film, c["q"]), keys)
        worst = max(each, key=each.get)
        print(f"   Colore {n}: E {e[n]:.4f}, peggiore {s.label(worst)} {each[worst]:.4f}")
    if len(e) >= 3 and START in e:
        value, missing = choose(e)
        print(f"   {'DA MISURARE ANCORA' if missing else 'PROPOSTA'}: Colore {value}")
    if "film-2" in caps:
        ef, _ = s.distance(s.xs(film), s.xs(caps["film-2"]), keys)
        ok = np.abs(white_shift(caps["film-2"]["white"], film["white"])).max() <= s.S4_MAX and ef <= s.S2_E
        print(f"   Film ripetuto: E {ef:.4f} (max {s.S2_E}): {'la serata vale' if ok else 'LA SERATA NON VALE come confronto'}")


def gamma(folder):
    cap = m.analyze(folder, 12, m.ON_NITS / m.K_FILM_PASSO2)
    if cap["lost"] is not None:
        sys.exit("SINCRONIA PERSA: può essere il 90% confuso col bianco. FERMARSI")
    m.add_gamma(cap["patches"])
    greys = [((p["seg"]["code"] - 64) / 876, p["gamma"]) for p in cap["patches"] if p["seg"]["role"] == "gammaGrey"]
    v, g = np.array(greys).T
    for x, y in greys:
        print(f"   {x:.0%}: gamma {y:.3f}, da {TARGET} {y - TARGET:+.3f}, luce / bianco {x**y:.3f}")
    ok = np.isfinite(g)
    print(f"   media {m.gamma_fit(v[ok] ** g[ok], v[ok]):.3f}, {ok.sum()} grigi su {len(g)}")
    far, used = np.abs(g - TARGET), v < 0.85
    print(f"   dall'80% al 20%: scarto massimo {far[used].max():.3f} (max {GREY_MAX}), medio {far[used].mean():.3f}: "
          f"{'PASS' if far[used].max() <= GREY_MAX else 'FAIL'}; 90%: {far[0]:.3f} {'ok' if far[0] <= GREY_MAX else 'FUORI'}")
    print(f"   90% distinto dal bianco: {'sì' if v[0] ** g[0] <= NEAR_WHITE else 'NO, FERMARSI'} (luce al massimo {NEAR_WHITE})")
    _, c = a.read_capture(folder)
    e, frac = c["exposure_ns"], a.frame_signal(c)[1]
    top = frac[e == e.min()].max()
    print(f"   fondo scala alla posa più breve: {top:.3f} (max {a.VALID_HIGH}): {'non satura' if top <= a.VALID_HIGH else 'SATURA, FERMARSI'}")
    redo = ("video diverso dal 12 HEVC" if [p["seg"] for p in cap["patches"]] != HEVC else "SATURA" if top > a.VALID_HIGH else
            None if ok.all() else "un grigio non ha un numero")
    whites = [p["s"] for p in cap["patches"] if p["seg"]["role"] == "gammaWhite"]
    return {"devs": g - TARGET, "used": used, "mean": m.gamma_fit(v[ok] ** g[ok], v[ok]), "near_white": v[0] ** g[0],
            "white": float(np.nanmean(whites)), "redo": redo}


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("what", choices=("colore", "gamma", "luminosita", "colore-30"))
    ap.add_argument("folder", type=Path, nargs="+")
    args = ap.parse_args(argv)
    if args.what == "colore":
        return color(args.folder[0])
    if args.what == "colore-30":
        shots = {n: s.analyze(args.folder[0] / n) for n in ("l30-a", "l25", "l30-b") if (args.folder[0] / n).is_dir()}
        for n, c in shots.items():
            if "patches" in c:
                s.print_capture(n, c)
        for name, result, text in color_at_30(shots):
            print(f"{name}: {result} {text}")
        return None
    caps = []
    for f in args.folder:
        print(f)
        caps.append(gamma(f))
    if args.what == "luminosita":
        for name, result, text in brightness(*caps):
            print(f"{name}: {result} {text}")
    elif len(caps) == 3:
        print(f"PROPOSTA: {args.folder[choose_gamma([c['devs'][c['used']] for c in caps])]}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
