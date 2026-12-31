"""Saturazione SDR: quale valore di Colore in Gioco somiglia di più a Film (docs/design-m5b.md, sezione 8; ADR 0029).

Uso, anche a metà serata: python tools/v0/m5b_saturazione.py out/m5b-saturazione [--csv docs/validation/<nome>.csv]

Cartelle: film-1, film-2 (film-3 se si rifà), gioco-<Colore>, bianco-<n> (in ordine), gamma (video 12 alla fine).
Una cattura da rifare si sposta in un'altra cartella, non si cancella. I rapporti sono MISURATI; qui non ci sono nits.
Dice "uguale a Film", mai "colore giusto"."""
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

# Stesse patch nello stesso ordine; l'H.264 (versione 8, ADR 0057) ha i codici arrotondati a 8 bit.
SEQ, SEQ_H264 = (json.loads((Path(__file__).parent / f).read_text(encoding="utf-8"))["sequences"][0]
                 for f in ("saturazione.json", "saturazione-h264.json"))
CHANNELS = ("r", "g", "b")
HIGH = {"rosso": "r", "verde": "g", "blu": "b", "ciano": "gb", "magenta": "rb", "giallo": "rg"}  # canali al 75%
# Canale sotto la zona valida, o coperto da un altro canale saturo: si legge a 133 ms fino al 60% del fondo scala. Fin lì
# rosso e blu a 133 e 33 ms stanno entro lo 0,6% anche col verde tagliato (catture del 2026-12-19, ADR 0029).
WEAK_MAX = 0.60
MIN_STEP = 0.10  # un fronte vale almeno il 10% della luce del preambolo in quel canale (circa il 4% del bianco al 75%)
# Soglie S1–S6 della sezione 8.4, scritte prima della misura.
COLORS = {20, 22, 23, 24, 25}  # valori di Colore previsti (sezione 8.3)
S1_BAD_MAX = 2
S2_E, S2_PATCH = 0.010, 0.020
S3_E, S3_TIMES = 0.030, 3.0
S4_MAX, S5_MIN = 0.01, 0.05
S6_MEAN, S6_GREY, GAMMA_REF = 0.05, 0.10, 2.18
# Gamma dal 90% al 20% della cattura 13 / 25 / -1 (docs/validation/m5b.md, "Regolazione dell'autore").
GAMMA_REF_GREYS = dict(zip((852, 765, 677, 590, 502, 414, 327, 239),
                           (2.160, 2.171, 2.175, 2.166, 2.158, 2.160, 2.182, 2.190)))


def view(c, ch):
    """La cattura vista da un canale: le funzioni della v0 leggono i due verdi, qui ci trovano il rosso o il blu.
    Il nero è quello del verde: nelle catture del 2026-12-19 gli altri due stanno entro 0,02 DN."""
    return c if ch == "g" else {**c, "mean_g1": c[f"mean_{ch}"], "mean_g2": c[f"mean_{ch}"]}


def read_channel(v, idx, iso_min):
    """(S, debole, A1 peggiore tra tempi vicini) di un canale nei frame dati. S è nan se non c'è modo di leggerlo."""
    s, frac = a.frame_signal(v)
    e, ok = v["exposure_ns"][idx], a.valid_frames(v, iso_min)[idx]
    full = a.full_steps(ok, e)
    if full:
        pairs = [a.step_pairs(s[idx], ok, e, list(p)) for p in itertools.pairwise(full)]
        worst = max((abs(p) for p in pairs if p is not None), default=0.0)
        return float(np.mean(s[idx][ok & np.isin(e, full)])), False, worst
    long = e == m.LONG_NS
    if long.any() and np.median(frac[idx][long]) <= WEAK_MAX:
        return float(np.mean(s[idx][long])), True, 0.0
    return np.nan, False, 0.0


def read_patch(c, t, i0, i1, iso_min):
    idx = np.arange(i0, i1 - 1)
    idx = idx[t[idx] >= t[i0] + a.SETTLE_S]
    s, weak, a1 = zip(*(read_channel(view(c, ch), idx, iso_min) for ch in CHANNELS))
    return {"s": np.array(s), "weak": [ch for ch, w in zip(CHANNELS, weak) if w], "a1": max(a1),
            "ok": max(a1) <= a.A1_MAX and bool(np.isfinite(s).all()), "t": float(t[idx].mean())}


def color_edges(t, c, start_s, min_step):
    """Fronti dei tre canali messi insieme: entro 1 s sono lo stesso cambio e vale il canale che lo vede più da vicino."""
    groups = []
    for x in sorted(x for ch in CHANNELS for x in m.find_edges(t, view(c, ch), start_s, min_step[ch])):
        if groups and x[0] - groups[-1][-1][0] <= a.SETTLE_S:
            groups[-1].append(x)
        else:
            groups.append([x])
    return [min(group, key=lambda x: x[2]) for group in groups]


def see_clipped(c):
    """Colonne in cui i frame al tempo più corto valgono per i fronti anche se saturi (ADR 0052). Solo per trovare i tratti: S non si legge da qui."""
    short = c["exposure_ns"] == c["exposure_ns"].min()
    room = (c["white"] - c["black_g"]) / (0.99 * a.VALID_HIGH)
    return {**c, "white": np.where(short, c["black_g"] + room, c["white"]), "sat_frac": np.where(short, 0.0, c["sat_frac"])}


def sdr_seq(folder):
    """SEQ (HEVC) o SEQ_H264, letta dal preambolo; None se il preambolo non c'è o è di un altro video. Chi non la usa accetta solo l'HEVC."""
    a.ON_S = m.ON_NITS / m.K_FILM_PASSO2
    pre = a.read_preamble(*a.lit_tracts(a.read_capture(folder)[1]))
    return next((s for s in (SEQ, SEQ_H264) if pre and pre[:2] == (s["id"], s["version"])), None)


def load(folder, seq=SEQ, clipped=False):
    """Intestazione, colonne, tempi e tratti dopo il preambolo; None al posto dei tratti se il preambolo non c'è.
    clipped: un gradino saturo anche al tempo più corto conta lo stesso come tratto."""
    a.ON_S = m.ON_NITS / m.K_FILM_PASSO2
    head, c = a.read_capture(folder)
    t, lit = a.lit_tracts(c)
    pre = a.read_preamble(t, lit)
    if pre is None:
        return head, c, t, None
    assert pre[:2] == (seq["id"], seq["version"]), f"{folder}: preambolo del video {pre[0]} versione {pre[1]}, non di {seq['file']}"
    pulses = np.concatenate([np.arange(i0, i1) for i0, i1 in lit[pre[2] - 9:pre[2]]])
    step = {}
    for ch in CHANNELS:
        s, frac = a.frame_signal(view(c, ch))
        step[ch] = MIN_STEP * float(np.median(s[pulses][frac[pulses] <= a.VALID_HIGH]))
    start = t[lit[pre[2] - 1][1]] + m.BLACK_SKIP_S
    return head, c, t, m.tracts_between(t, color_edges(t, see_clipped(c) if clipped else c, start, step))


def in_sync(tracts, segments):
    return [abs(d / g["durationS"] - 1) <= a.SYNC_TOL for (_, _, d), g in zip(tracts, segments)]


def in_place(key, x):
    """I canali accesi di un colore sono più luminosi di quelli spenti: se no il lettore ha saltato un pezzo di video."""
    on = [x[i] for i, ch in enumerate(CHANNELS) if ch in HIGH[key[0]]]
    off = [x[i] for i, ch in enumerate(CHANNELS) if ch not in HIGH[key[0]]]
    return min(on) > max(off)


def analyze(folder, seq=SEQ):
    """Una cattura intera del video: x di ogni patch (S / S del bianco al 75%, interpolato nel tempo), q del grigio,
    bianco medio. "redo" dice perché la cattura va rifatta, None se è buona."""
    head, c, t, tracts = load(folder, seq)
    segments = seq["segments"]
    if tracts is None:
        return {"redo": "preambolo non letto"}
    synced = in_sync(tracts, segments)  # i tratti in più dopo la fine possono essere un menu del lettore
    if len(synced) < len(segments) or not all(synced):
        return {"redo": f"SINCRONIA_PERSA, durate (s): {[round(d, 1) for _, _, d in tracts]}"}
    read = [(g, read_patch(c, t, i0, i1, float(head["iso_min"]))) for g, (i0, i1, _) in zip(segments, tracts)]
    whites = [p for g, p in read if g["role"] == "satWhite" and p["ok"]]
    if len(whites) < 2:
        return {"redo": "meno di 2 bianchi leggibili"}
    wt, ws = [p["t"] for p in whites], np.array([p["s"] for p in whites])
    for _, p in read:
        p["x"] = p["s"] / [np.interp(p["t"], wt, ws[:, k]) for k in range(3)]
    patches = {(g["color"], g["saturationPct"]): p for g, p in read if g["role"] == "satColor"}
    bad = [k for k, p in patches.items() if not p["ok"]]
    grey = next(p for g, p in read if g["role"] == "satGrey")
    moved = [label(k) for k, p in patches.items() if p["ok"] and not in_place(k, p["x"])]
    redo = None
    if moved:
        redo = f"colori non al loro posto ({', '.join(moved)}): il lettore ha saltato?"
    elif not grey["ok"]:
        redo = "grigio al 37,5% non leggibile"
    elif len(bad) > S1_BAD_MAX:
        redo = f"S1: {len(bad)} patch scartate (massimo {S1_BAD_MAX})"
    return {"redo": redo, "video": seq["file"], "patches": patches, "bad": bad, "q": grey["x"], "white": ws.mean(axis=0),
            "white_spread": float(np.max(np.ptp(ws, axis=0) / ws.mean(axis=0))), "a1": max(p["a1"] for _, p in read)}


def white_only(folder, seq=SEQ, paused=True):
    """S del bianco al 75% da una cattura breve: video in pausa sul bianco (se paused), o solo l'inizio del video col
    preambolo."""
    head, c, t, tracts = load(folder, seq)
    assert paused or tracts is not None, f"{folder}: preambolo non letto, si cattura l'inizio del video e non la pausa"
    if tracts is None:
        edges = color_edges(t, c, 0.0, dict.fromkeys(CHANNELS, 0.0))
        assert not edges, f"{folder}: niente preambolo e la luce cambia a {edges[0][0]:.1f} s, non è un bianco fermo"
        p = read_patch(c, t, 0, len(t), float(head["iso_min"]))
    else:
        first = tracts[:2]
        assert len(first) == 2 and all(in_sync(first, seq["segments"])), f"{folder}: primo bianco non trovato"
        p = read_patch(c, t, *first[1][:2], float(head["iso_min"]))
    assert p["ok"] and not p["weak"], f"{folder}: bianco troppo scuro (schermo nero?), non leggibile o non lineare"
    return p["s"]


def label(key):
    return f"{key[0]} {key[1]}%"


def xs(cap):
    return {k: p["x"] for k, p in cap["patches"].items()}


def distance(x, y, keys):
    """(E, {patch: E della patch}): radice della somma dei quadrati sui tre canali, poi media quadratica sulle patch."""
    each = {k: float(np.linalg.norm(x[k] - y[k])) for k in keys}
    return float(np.sqrt(np.mean(np.square(list(each.values()))))), each


def film_target(film, q):
    """Film come si vedrebbe con la gamma di Gioco: le patch al 50% si spostano di quanto si è spostato il grigio."""
    x = xs(film)
    return {(n, sat): v if sat == 100 else v + (q - film["q"]) * (1 - x[(n, 100)]) for (n, sat), v in x.items()}


def vertex(colors, e2):
    """Minimo della parabola di E² contro Colore; None con meno di 3 valori o se la parabola non ha un minimo."""
    if len(colors) < 3:
        return None
    k2, k1, _ = np.polyfit(colors, e2, 2)
    return float(-k1 / (2 * k2)) if k2 > 0 else None


def pick(v):
    """Scatto intero più vicino; circa a metà tra due scatti (0,4–0,6) il più basso."""
    low = int(np.floor(v))
    return low if v - low <= 0.6 else low + 1


def next_color(best, measured):
    """Valore ancora da misurare prima di scegliere, None se non ne servono: 18 o 27 se il minimo è a un estremo."""
    if best <= min(measured):
        return min(measured) - 2
    if best >= max(measured):
        return max(measured) + 2
    return None if best in measured else best


def by_color(chosen, keys, dist, limit):
    """Righe INFO: la stessa parabola per ognuno dei sei colori (sezione 8.5). Non cambiano la scelta."""
    out, found = [], []
    for hue in HIGH:
        ks = [k for k in keys if k[0] == hue]
        if not ks:
            continue
        e = {n: float(np.sqrt(np.mean([each[k] ** 2 for k in ks]))) for n, (_, each) in dist.items()}
        v = vertex(list(e), [x * x for x in e.values()])
        found += [] if v is None else [v]
        far = "" if min(e.values()) <= limit else "; resta lontano con ogni valore: la causa non è Colore"
        out.append(("COLORE", "INFO", (f"{hue}: {'nessun minimo' if v is None else f'minimo a {v:.1f}'}, "
                    f"E {e[chosen]:.4f} con Colore {chosen}{far}")))
    if found and max(found) - min(found) > 2:
        out.append(("COLORE", "INFO", (f"i colori chiedono valori diversi (da {min(found):.1f} a {max(found):.1f}): "
                    f"Colore {chosen} è il compromesso")))
    return out


def check_gamma(gamma, name="S6", ref=GAMMA_REF, greys=GAMMA_REF_GREYS):
    codes = [k for k, g in gamma.items() if np.isfinite(g)]
    if not codes:
        return name, "FAIL", "nessun grigio con un numero"
    volts = (np.array(codes) - 64) / 876
    mean = m.gamma_fit(volts ** np.array([gamma[k] for k in codes]), volts)
    worst = max(abs(gamma[k] - greys[k]) for k in codes)
    ok = abs(mean - ref) <= S6_MEAN and worst <= S6_GREY
    return name, "PASS" if ok else "FAIL", (f"gamma media {mean:.3f} (da {ref} al massimo {S6_MEAN}), grigio più lontano "
                                            f"{worst:.3f} (max {S6_GREY}), {len(codes)} grigi su {len(gamma)} con un numero")


def common(caps):
    """S1–S4 e distanze da Film, uguali in SDR e HDR (ADR 0029 e 0030). (righe, None se manca film-1 o Gioco, altrimenti
    (film, Gioco per Colore, patch confrontate, distanze per Colore, S2, S3))."""
    out = []
    redo = [f"{n} da rifare: {c['redo']}" for n, c in caps.items() if c["redo"]]
    good = {n: c for n, c in caps.items() if not c["redo"]}
    out.append(("S1", "FAIL" if redo else "PASS" if good else "MANCA", "; ".join(redo)))
    if "film-1" not in good:
        return [*out, ("S2–S5", "MANCA", "serve film-1")], None
    film = good["film-1"]
    games = {int(n.split("-")[1]): c for n, c in good.items() if n.startswith("gioco-")}
    games = dict(sorted(games.items()))
    dropped = sorted({k for c in good.values() for k in c["bad"]})
    keys = [k for k in film["patches"] if k not in dropped]
    if dropped:
        out.append(("S1", "INFO", f"fuori da tutti i confronti: {', '.join(map(label, dropped))}"))

    last_film = next((n for n in ("film-3", "film-2") if n in good), None)
    s2, e_film = None, 0.0
    if last_film is None:
        out.append(("S2", "MANCA", "serve film-2, alla fine"))
    else:
        e_film, each = distance(xs(film), xs(good[last_film]), keys)
        worst = max(each, key=each.get)
        s2 = e_film <= S2_E and each[worst] <= S2_PATCH
        out.append(("S2", "PASS" if s2 else "FAIL", (f"film-1 e {last_film}: E {e_film:.4f} (max {S2_E}), peggiore "
                    f"{label(worst)} {each[worst]:.4f} (max {S2_PATCH})")))

    s3 = None
    if not {23, 25} <= games.keys():
        out.append(("S3", "MANCA", "servono gioco-23 e gioco-25"))
    else:
        x23, x25 = xs(games[23]), xs(games[25])
        e, _ = distance(x23, x25, keys)
        up = all(x25[(n, 100)][i] > x23[(n, 100)][i] for i, n in enumerate(("rosso", "verde", "blu")) if (n, 100) in keys)
        s3 = e >= S3_E and up and e >= S3_TIMES * e_film
        out.append(("S3", "PASS" if s3 else "FAIL", (f"Colore 23 e 25: E {e:.4f} (min {max(S3_E, S3_TIMES * e_film):.4f}), "
                    f"primari più luminosi con 25: {'sì' if up else 'no'}{'; PROVVISORIO, manca S2' if s2 is None else ''}")))

    if not games:
        return out, None
    dev = {n: (c["white"] / c["white"][1]) / (film["white"] / film["white"][1]) - 1 for n, c in games.items()}
    n = max(dev, key=lambda k: np.abs(dev[k]).max())
    out.append(("S4", "PASS" if np.abs(dev[n]).max() <= S4_MAX else "FAIL",
                f"bianco peggiore con Colore {n}: R/G {dev[n][0]:+.2%}, B/G {dev[n][2]:+.2%} da Film (max {S4_MAX:.0%})"))
    dist = {n: distance(xs(c), film_target(film, c["q"]), keys) for n, c in games.items()}
    for n, (e, each) in dist.items():
        worst = max(each, key=each.get)
        out.append(("E", "INFO", f"Colore {n} contro Film: E {e:.4f}, peggiore {label(worst)} {each[worst]:.4f}"))
    return out, (film, games, keys, dist, s2, s3)


def invalid(s2, s3):
    """Perché non si può scegliere un Colore, None se si può."""
    return "il metodo non vale (S3)" if s3 is False else "la serata non vale (S2)" if s2 is False else None


def verdicts(caps, gamma=None):
    """Prove S1–S6 e scelta. caps: {nome: cattura}; gamma: {codice: gamma} del video 12 finale. (righe, Colore scelto)."""
    s6 = ("S6", "MANCA", "serve la cattura gamma") if gamma is None else check_gamma(gamma)
    out, state = common(caps)
    if state is None:
        return [*out, s6], None
    _, games, keys, dist, s2, s3 = state
    v = vertex(list(dist), [e ** 2 for e, _ in dist.values()])
    if why := invalid(s2, s3):
        return [*out, ("SCELTA", "NESSUNA", why), s6], None
    if missing := sorted(COLORS - games.keys()):
        return [*out, ("SCELTA", "MANCA", f"prima misurare Colore {', '.join(map(str, missing))}"), s6], None
    if v is None:
        return [*out, ("SCELTA", "NESSUNA", "E² non ha un minimo tra i valori misurati"), s6], None
    more = next_color(pick(v), list(dist))
    if more is not None:
        return [*out, ("SCELTA", "MANCA", f"minimo della parabola a {v:.2f}: prima misurare Colore {more}"), s6], None
    chosen = pick(v)
    out.append(("SCELTA", "OK" if s2 else "PROVVISORIA", f"Colore {chosen} (minimo della parabola a {v:.2f})"))
    clicks = [distance(xs(games[i]), xs(games[i + 1]), keys)[0] for i in (23, 24) if {i, i + 1} <= games.keys()]
    click = float(np.mean(clicks)) if clicks else 0.0
    limit = max(S5_MIN, click)
    out.append(("S5", "PASS" if dist[chosen][0] <= limit else "FAIL", (f"E {dist[chosen][0]:.4f} (max {limit:.4f}, uno scatto "
                f"{f'{click:.4f}' if clicks else 'non misurato'})")))
    return [*out, *by_color(chosen, keys, dist, limit), s6], chosen


def read_gamma(folder):
    cap = m.analyze(folder, 12, m.ON_NITS / m.K_FILM_PASSO2)
    assert cap["lost"] is None, f"{folder}: sincronia persa, la cattura della gamma va rifatta"
    m.add_gamma(cap["patches"])
    return {p["seg"]["code"]: p["gamma"] for p in cap["patches"] if p["seg"]["role"] == "gammaGrey"}


def print_whites(whites, caps, title="Bianco al 75%"):
    """Colore e luminosità del bianco contro Film, e luminosità contro la prima cattura breve, cioè prima del guadagno."""
    film = caps.get("film-1", {}).get("white")
    print(f"{title} (MISURATO)")
    for n, w in {**whites, **{n: c["white"] for n, c in caps.items() if "white" in c}}.items():
        text = f"   {n:>10}: R/G {w[0] / w[1]:.4f}, B/G {w[2] / w[1]:.4f}"
        if film is not None:
            text += f"; da Film R/G {w[0] / w[1] / (film[0] / film[1]) - 1:+.2%}, B/G {w[2] / w[1] / (film[2] / film[1]) - 1:+.2%}, luminosità {w[1] / film[1]:.1%}"
        if whites and not n.startswith("film"):
            name, first = next(iter(whites.items()))
            text += f"; {w[1] / first[1]:.1%} della luce di {name}"
        print(text)


def print_capture(name, c, grey="grigio 37,5%"):
    total = sum(c["patches"][(n, 100)]["x"] for n in ("rosso", "verde", "blu"))
    weak = [f"{label(k)} {'+'.join(p['weak']).upper()}" for k, p in c["patches"].items() if p["weak"]]
    print(f"\n{name} ({c['video']}): A1 al massimo {c['a1']:.2%}, bianchi entro {c['white_spread']:.2%}; "
          f"rosso+verde+blu / bianco (INFO) R {total[0]:.3f} G {total[1]:.3f} B {total[2]:.3f}")
    print(f"   canali deboli, letti a 133 ms: {', '.join(weak) or 'nessuno'}")
    for k, p in c["patches"].items():
        x = "  ".join(f"{ch.upper()} {v:.4f}" for ch, v in zip(CHANNELS, p["x"]))
        print(f"   {label(k):>12}: {x}{'  SCARTATA' if k in c['bad'] else ''}")
    print(f"   {grey:>12}: " + "  ".join(f"{ch.upper()} {v:.4f}" for ch, v in zip(CHANNELS, c["q"])))


def csv_rows(whites, caps):
    """Una riga per canale: s vuoto nel grigio, x vuoto nei bianchi."""
    for n, c in caps.items():
        if "patches" not in c:
            continue
        for i, ch in enumerate(CHANNELS):
            for k, p in c["patches"].items():
                yield n, *k, ch.upper(), f"{p['s'][i]:.2f}", f"{p['x'][i]:.5f}", int(ch in p["weak"]), int(k in c["bad"])
            yield n, "grigio", 0, ch.upper(), "", f"{c['q'][i]:.5f}", 0, 0
            yield n, "bianco", 0, ch.upper(), f"{c['white'][i]:.2f}", "", 0, 0
    for n, w in whites.items():
        for ch, s in zip(CHANNELS, w):
            yield n, "bianco", 0, ch.upper(), f"{s:.2f}", "", 0, 0


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", type=Path)
    ap.add_argument("--csv", type=Path)
    args = ap.parse_args(argv)
    names = sorted((p.parent.name for p in args.folder.glob("*/frames.csv")),
                   key=lambda n: [int(x) if x.isdigit() else x for x in n.split("-")])
    unknown = [n for n in names if not re.fullmatch(r"film-[123]|gioco-\d+|bianco-\d+|gamma", n)]
    assert names and not unknown, f"{args.folder}: {f'cartelle non riconosciute {unknown}' if unknown else 'nessuna cattura'}"
    seen = [s for n in names if n != "gamma" and (s := sdr_seq(args.folder / n))]
    seq = seen[0] if seen else SEQ
    assert all(s is seq for s in seen), f"{args.folder}: HEVC e H.264 insieme, il confronto sul colore è NON VERIFICATO (ADR 0057)"
    caps = {n: analyze(args.folder / n, seq) for n in names if n.startswith(("film-", "gioco-"))}
    whites = {n: white_only(args.folder / n, seq) for n in names if n.startswith("bianco-")}
    gamma = read_gamma(args.folder / "gamma") if "gamma" in names else None
    print_whites(whites, caps)
    for n, c in caps.items():
        if "patches" in c:
            print_capture(n, c)
    lines, _ = verdicts(caps, gamma)
    print("\nProve (soglie della sezione 8.4)")
    for name, result, text in lines:
        print(f"   {name}: {result} {text}")
    if args.csv:
        head = ["# schemaVersion=1", f"# video={seq['file']}", *(f"# {n}: {r} {text}" for n, r, text in lines),
                "capture,color,saturation_pct,channel,s,x_white,weak,dropped"]
        rows = [",".join(map(str, r)) for r in csv_rows(whites, caps)]
        args.csv.write_text("\n".join([*head, *rows]) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
