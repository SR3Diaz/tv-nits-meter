"""Saturazione HDR: quale valore di Colore in Gioco HDR somiglia di più a Film HDR (ADR 0030).

Uso, anche a metà serata: python tools/v0/m5b_saturazione_hdr.py out/m5b-saturazione-hdr [--csv docs/validation/<nome>.csv]

Cartelle: usb e kodi (video 1 in Film), film-1, film-2 (film-3 se si rifà), curva-1 e curva-2 (video 5 in Gioco, prima e
dopo), bianco-<n> (inizio del video), gioco-<Colore>. Una cattura da rifare si sposta in un'altra cartella.
I rapporti sono MISURATI; qui non ci sono nits. Dice "vicino a Film HDR", mai "colore giusto". Che la TV fosse in HDR e
nella modalità giusta lo sa solo chi guarda il menu, non lo script."""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import m5b_passo2 as m
import m5b_saturazione as p

SEQ = json.loads((Path(__file__).parent / "saturazione-hdr.json").read_text(encoding="utf-8"))["sequences"][0]
SDR_CSV = Path(__file__).parents[2] / "docs/validation/m5b-2026-12-19-saturazione.csv"
SDR_CHOSEN = "gioco-21"
# Soglie dell'ADR 0030, scritte prima della misura. S1–S5 sono quelle dell'SDR.
REQUIRED = {21, 23, 25}
H0_MAX = {"203/100": 0.02, "400/203": 0.02, "R/G a 203": 0.01, "B/G a 203": 0.01, "luce a 203": 0.03}
S6_MAX = 0.03
FAR_E50, FLAT_E50, APART = 0.05, 0.010, 2  # sezione 5: patch al 50% lontane, ferme con Colore, minimi distanti


def read_levels(folder, seq_id):
    """{nits: S di R, G e B} delle patch grigie di un video PQ, nan dove una patch non è leggibile o lineare."""
    cap = m.analyze(folder, seq_id, m.ON_NITS / m.K_FILM_PASSO2)
    head, c = m.a.read_capture(folder)
    t, _ = m.a.lit_tracts(c)
    out = {}
    for q in cap["patches"]:
        i0, i1 = np.searchsorted(t, [q["t0"] - 1e-6, q["t0"] + q["duration"] - 1e-6])
        r = p.read_patch(c, t, i0, i1, float(head["iso_min"]))
        out[q["seg"]["nits"]] = r["s"] if r["ok"] else np.full(3, np.nan)
    return out


def check_source(usb, kodi):
    """H0: il video 1 in Film dalla USB e dall'Xbox con Kodi è lo stesso?"""
    if usb is None or kodi is None:
        return "H0", "MANCA", "servono usb e kodi (video 1 in Film)"

    def values(levels):
        s100, s203, s400 = levels.values()
        return s203[1] / s100[1], s400[1] / s203[1], s203[0] / s203[1], s203[2] / s203[1], s203[1]

    diff = dict(zip(H0_MAX, np.array(values(kodi)) / values(usb) - 1, strict=True))
    ok = all(abs(d) <= H0_MAX[k] for k, d in diff.items())  # un nan non passa
    return "H0", "PASS" if ok else "FAIL", "Kodi contro USB: " + ", ".join(f"{k} {d:+.2%} (max {H0_MAX[k]:.0%})" for k, d in diff.items())


def check_curve(one, two):
    """S6: la curva PQ di Gioco prima e dopo, ogni patch divisa per quella a 203. Giudica il verde."""
    if one is None or two is None:
        return "S6", "MANCA", "servono curva-1 (prima del guadagno) e curva-2 (alla fine)"
    nits = list(one)
    s1, s2 = np.array(list(one.values())), np.array([two[n] for n in nits])
    ref = min(range(len(nits)), key=lambda i: abs(nits[i] - 203.703))
    d = (s2 / s2[ref]) / (s1 / s1[ref]) - 1
    if not np.isfinite(d[:, 1]).all():
        return "S6", "FAIL", f"patch non leggibili: {[round(n) for n, x in zip(nits, d[:, 1]) if not np.isfinite(x)]} nits"
    i = int(np.argmax(np.abs(d[:, 1])))
    return "S6", "PASS" if abs(d[i, 1]) <= S6_MAX else "FAIL", (
        f"curva-2 contro curva-1: peggiore la patch a {nits[i]:.0f} nits, {d[i, 1]:+.2%} (max {S6_MAX:.0%}); "
        f"INFO rosso {np.abs(d[:, 0]).max():.2%}, blu {np.abs(d[:, 2]).max():.2%}")


def choose(e):
    """(Colore scelto, prossimo valore da misurare, minimo della parabola) da {Colore: E}. Finché il minimo, arrotondato allo
    scatto, non sta tra due valori misurati si va avanti di 2 in 2; il valore scelto deve essere misurato."""
    low, high = min(e), max(e)
    v = p.vertex(list(e), [x * x for x in e.values()])
    if v is None:  # nessun minimo: si continua dalla parte della E più bassa, se è a un estremo
        best = min(e, key=e.get)
        return None, {low: low - 2, high: high + 2}.get(best), None
    n = p.pick(v)
    if n <= low:
        return None, low - 2, v
    if n >= high:
        return None, high + 2, v
    return (n, None, v) if n in e else (None, n, v)


def parts(each):
    """E sulle sole patch al 100% e sulle sole patch al 50%."""
    return {sat: float(np.sqrt(np.mean([d * d for (_, s), d in each.items() if s == sat]))) for sat in (100, 50)}


def residual(film, game):
    """Gioco meno Film, canale per canale, nelle patch al 50%, con la correzione di q."""
    want, x = p.film_target(film, game["q"]), p.xs(game)
    return {hue: x[(hue, 50)] - want[(hue, 50)] for hue in p.HIGH}


def read_sdr():
    """film-1 e il Colore scelto dal CSV della serata SDR, per il confronto della sezione 5."""
    caps = {n: {"patches": {}, "q": np.zeros(3)} for n in ("film-1", SDR_CHOSEN)}
    with SDR_CSV.open(encoding="utf-8") as f:
        for row in csv.DictReader(x for x in f if not x.startswith("#")):
            if row["capture"] in caps and row["color"] != "bianco":
                cap, i = caps[row["capture"]], "RGB".index(row["channel"])
                key = (row["color"], int(row["saturation_pct"]))
                x = cap["q"] if row["color"] == "grigio" else cap["patches"].setdefault(key, {"x": np.zeros(3)})["x"]
                x[i] = float(row["x_white"])
    return residual(caps["film-1"], caps[SDR_CHOSEN])


def reading(chosen, film, games, keys, dist):
    """Sezione 5: cosa dicono le patch al 50%. Non cambia la scelta né S5."""
    split = {n: parts(each) for n, (_, each) in dist.items()}
    raw = p.distance(p.xs(games[chosen]), p.xs(film), keys)
    e50, raw50 = split[chosen][50], parts(raw[1])[50]
    out = [("LETTURA", "INFO", f"senza la correzione di q: E {raw[0]:.4f}, E50 {raw50:.4f}")]
    v = {sat: p.vertex(list(split), [s[sat] ** 2 for s in split.values()]) for sat in (100, 50)}
    out.append(("LETTURA", "INFO", "; ".join(f"patch al {sat}%: {'nessun minimo' if x is None else f'minimo a {x:.1f}'}"
                                              for sat, x in v.items())))
    a, b = sorted(dist, key=lambda n: dist[n][0])[:2]
    if a != chosen:
        out.append(("LETTURA", "INFO", f"la E più bassa tra quelle misurate è con Colore {a}; vale il minimo della parabola"))
    far = min(split[a][50], split[b][50]) > FAR_E50
    if far and abs(split[a][50] - split[b][50]) < FLAT_E50:
        out.append(("LETTURA", "INFO", (f"le patch al 50% restano lontane e Colore non le muove (E50 {split[a][50]:.4f} e "
                    f"{split[b][50]:.4f} con Colore {a} e {b}), come in SDR: la scelta la fanno i colori pieni e S5 non cambia")))
    elif None not in v.values() and abs(v[100] - v[50]) > APART:
        out.append(("LETTURA", "INFO", f"Colore {chosen} è un compromesso: i due minimi distano più di {APART} scatti"))
    if min(e50, raw50) <= FAR_E50 < max(e50, raw50):
        out.append(("LETTURA", "INFO", "E50 passa da una parte all'altra di 0,05 con la sola correzione di q: non si attribuisce ai colori"))
    return out


def verdicts(caps, h0, s6):
    """Prove H0 e S1–S6, scelta e lettura delle patch al 50%. (righe, Colore scelto)."""
    out, state = p.common(caps)
    out = [h0, *out]
    if h0[1] == "FAIL":
        return [*out, ("SCELTA", "NESSUNA", "Kodi e USB non danno lo stesso video (H0)"), s6], None
    if state is None:
        return [*out, s6], None
    film, games, keys, dist, s2, s3 = state
    for n, (_, each) in dist.items():
        e = parts(each)
        out.append(("E", "INFO", f"Colore {n}: E100 {e[100]:.4f}, E50 {e[50]:.4f}"))
    if why := p.invalid(s2, s3):
        return [*out, ("SCELTA", "NESSUNA", why), s6], None
    if missing := sorted(REQUIRED - games.keys(), key=lambda n: (n == 21, n)):  # 23 e 25 prima, per S3
        return [*out, ("SCELTA", "MANCA", f"prima misurare Colore {', '.join(map(str, missing))}"), s6], None
    chosen, more, v = choose({n: e for n, (e, _) in dist.items()})
    where = "E² non ha un minimo" if v is None else f"minimo della parabola a {v:.2f}"
    if chosen is None:
        if more is None or not 0 <= more <= 50:
            return [*out, ("SCELTA", "NESSUNA", f"{where} tra i valori misurati"), s6], None
        return [*out, ("SCELTA", "MANCA", f"{where}: prima misurare Colore {more}"), s6], None
    sure = s2 and h0[1] == "PASS"
    out.append(("SCELTA", "OK" if sure else "PROVVISORIA", f"Colore {chosen} ({where})"))
    click = p.distance(p.xs(games[23]), p.xs(games[25]), keys)[0] / 2
    limit = max(p.S5_MIN, click)
    out.append(("S5", "PASS" if dist[chosen][0] <= limit else "FAIL",
                f"E {dist[chosen][0]:.4f} (max {limit:.4f}, uno scatto {click:.4f})"))
    return [*out, *p.by_color(chosen, keys, dist, limit), *reading(chosen, film, games, keys, dist), s6], chosen


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", type=Path)
    ap.add_argument("--csv", type=Path)
    args = ap.parse_args(argv)
    names = sorted((f.parent.name for f in args.folder.glob("*/frames.csv")),
                   key=lambda n: [int(x) if x.isdigit() else x for x in n.split("-")])
    unknown = [n for n in names if not re.fullmatch(r"usb|kodi|film-[123]|curva-[12]|gioco-\d+|bianco-\d+", n)]
    assert names and not unknown, f"{args.folder}: {f'cartelle non riconosciute {unknown}' if unknown else 'nessuna cattura'}"
    caps = {n: p.analyze(args.folder / n, SEQ) for n in names if n.startswith(("film-", "gioco-"))}
    whites = {n: p.white_only(args.folder / n, SEQ, paused=False) for n in names if n.startswith("bianco-")}
    levels = {n: read_levels(args.folder / n, 1 if n in ("usb", "kodi") else 5) for n in names if n.startswith(("usb", "kodi", "curva-"))}
    if caps or whites:
        p.print_whites(whites, caps, "Bianco a 203 nits")
    for n, c in caps.items():
        if "patches" in c:
            p.print_capture(n, c, "grigio 44 nits")
    lines, chosen = verdicts(caps, check_source(levels.get("usb"), levels.get("kodi")),
                             check_curve(levels.get("curva-1"), levels.get("curva-2")))
    if chosen is not None:
        print(f"\nPatch al 50%, Gioco meno Film in % del bianco: HDR con Colore {chosen}, accanto SDR con Colore {SDR_CHOSEN[6:]}")
        sdr = read_sdr()
        for hue, d in residual(caps["film-1"], caps[f"gioco-{chosen}"]).items():
            print(f"   {hue:>8}: " + "   ".join(f"{ch} {x:+6.1%} ({y:+.1%})" for ch, x, y in zip("RGB", d, sdr[hue])))
    print("\nProve (soglie dell'ADR 0030)")
    for name, result, text in lines:
        print(f"   {name}: {result} {text}")
    if args.csv:
        head = ["# schemaVersion=1", *(f"# {n}: {r} {text}" for n, r, text in lines),
                "capture,color,saturation_pct,channel,s,x_white,weak,dropped"]
        rows = [*p.csv_rows(whites, caps), *((n, f"pq{nits:.0f}", 0, ch, f"{s:.2f}", "", 0, int(not np.isfinite(s)))
                                            for n, lv in levels.items() for nits, rgb in lv.items() for ch, s in zip("RGB", rgb))]
        args.csv.write_text("\n".join([*head, *(",".join(map(str, r)) for r in rows)]) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
