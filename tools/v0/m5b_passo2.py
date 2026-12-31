"""Prove alla TV della M5b, passi 2 e 2b (docs/design-m5b.md): catture dell'app della v0 con i tempi 8,33, 33,3 e
133,3 ms. Riusa le funzioni di analyze_dng.py; stampa le tabelle e scrive il CSV per docs/validation/.

Uso: python tools/v0/m5b_passo2.py out/m5b-prova --csv docs/validation/m5b-2026-12-18-passo2.csv
     python tools/v0/m5b_passo2.py out/m5b-passo2b --csv docs/validation/m5b-2026-12-19-passo2b.csv

Video 12 (sfondo, ADR 0026): patch riconosciute dai fronti; criteri C1, C2 e C2-controllo della sezione 7 del progetto.
k dalla patch a 203 del video 1 in Film: della sessione nel passo 2, quella del passo 2 nel passo 2b (nessuna
calibrazione: nits solo indicativi, la gamma non usa k). I nits sono STIMATI (O2).
Rapporti, CV, gamma e frazioni del fondo scala sono MISURATI."""
import argparse
import itertools
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import analyze_dng as a

CAPTURES = {  # cartella della prova: {cattura: (video, modalità e impostazioni)}
    "m5b-prova": {
        "gamma-22-200": (4, "Gioco via Xbox; BT.1886 0; Luminosità 28"),
        "gamma-24-160": (4, "Gioco via Xbox; BT.1886 -2; Luminosità 20"),
        "r3-film-v1": (1, "Film da USB"),
        "r3-film-v6": (6, "Film da USB"),
        "r3-filmmaker-v1": (1, "Filmmaker da USB"),
        "r3-filmmaker-v6": (6, "Filmmaker da USB"),
    },
    "m5b-passo2b": {
        "v12-basso-1": (12, "Gioco via Xbox con VLC; BT.1886 0; Luminosità 28; local dimming Basso"),
        "v12-basso-2": (12, "Gioco via Xbox con VLC; BT.1886 0; Luminosità 28; local dimming Basso"),
        "v4-basso": (4, "Gioco via Xbox con VLC; BT.1886 0; Luminosità 28; local dimming Basso"),
        "v12-alto": (12, "Gioco via Xbox con VLC; BT.1886 0; Luminosità 28; local dimming Alto"),
        "v4-alto": (4, "Gioco via Xbox con VLC; BT.1886 0; Luminosità 28; local dimming Alto"),
        "v4-basso-usb": (4, "Gioco da USB; BT.1886 0; Luminosità 28; local dimming Basso"),  # facoltativa, INFO
    },
    "m5b-passo2b-bt2": {  # impostazioni sbagliate, scoperte dall'autore dopo la terza cattura: solo INFO, niente criteri
        "v12-basso-1": (12, "Gioco via Xbox con VLC; BT.1886 -2; Luminosità 20; local dimming Basso"),
        "v12-basso-2": (12, "Gioco via Xbox con VLC; BT.1886 -2; Luminosità 20; local dimming Basso"),
        "v4-basso": (4, "Gioco via Xbox con VLC; BT.1886 -2; Luminosità 20; local dimming Basso"),
    },
    "m5b-regolazione": {  # regolazione verso 2,2 (Gioco) e 2,4 (Film), via Xbox con VLC: solo INFO
        "ombre-0": (12, "Gioco; BT.1886 0; Contrasto 20; Luminosità 28; ombre 0; local dimming Basso"),
        "c0-l50-ombre+1": (12, "Gioco; BT.1886 0; Contrasto 0; Luminosità 50; ombre +1; local dimming Basso"),
        "c0-l50-ombre0": (12, "Gioco; BT.1886 0; Contrasto 0; Luminosità 50; ombre 0; local dimming Basso"),
        "c0-l50-ombre-1": (12, "Gioco; BT.1886 0; Contrasto 0; Luminosità 50; ombre -1; local dimming Basso"),
        "c13-l38-ombre+1": (12, "Gioco; BT.1886 0; Contrasto 13; Luminosità 38; ombre +1; local dimming Basso"),
        "c13-l38-ombre0": (12, "Gioco; BT.1886 0; Contrasto 13; Luminosità 38; ombre 0; local dimming Basso"),
        "c13-l38-ombre-1": (12, "Gioco; BT.1886 0; Contrasto 13; Luminosità 38; ombre -1; local dimming Basso"),
        "c8-l43-ombre-1": (12, "Gioco; BT.1886 0; Contrasto 8; Luminosità 43; ombre -1; local dimming Basso"),
        "c13-l25-ombre-1": (12, "Gioco; BT.1886 0; Contrasto 13; Luminosità 25; ombre -1; local dimming Basso"),
        "c16-l25-ombre-1": (12, "Gioco; BT.1886 0; Contrasto 16; Luminosità 25; ombre -1; local dimming Basso"),
        "film-c43-l20-bt0-ombre0": (12, "Film; BT.1886 0; Contrasto 43; Luminosità 20; ombre 0; local dimming Basso"),
    },
}
# Video 4: fuori dall'app (QC3, ADR 0026), serve solo a rileggere le catture vecchie
VIDEO_4 = json.loads((Path(__file__).parent / "video-4.json").read_text(encoding="utf-8"))["sequences"]
LONG_NS = 133_333_000
BLACK_SKIP_S = 1.0  # nero tra le patch: senza il primo secondo dopo lo spegnimento (rampa della TV)
K_FILM_PASSO2 = 0.0185913  # nits per DN/s, STIMATA il 2026-12-18 con un altro montaggio del telefono
ON_NITS = 10.0  # soglia di acceso del preambolo, come Thresholds.kt
EDGE_MIN_CHANGE = 0.10  # ADR 0026: cambio di S tra le mediane dei frame utili prima e dopo
EDGE_MIN_FRAC = 0.002  # ADR 0026: frame utile per i fronti, frazione del fondo scala
EDGE_GUARD_S = 0.2  # senza gli ultimi 0,2 s prima di un fronte: la TV sta già cambiando
EDGE_FRAMES = 3  # ADR 0026: frame utili per mediana e durata minima di un fronte
C1_MAX, C2_MAX, C2_GREY_MAX = 0.02, 0.05, 0.10  # sezione 7 del progetto


def gamma_point(r, v):
    return float(np.log(r) / np.log(v))


def gamma_fit(rs, vs):
    """Retta per l'origine nel piano (ln V, ln r) (design-m5b, sezione 3)."""
    x, y = np.log(vs), np.log(rs)
    return float(np.sum(x * y) / np.sum(x * x))


assert abs(gamma_point(0.2 ** 2.2, 0.2) - 2.2) < 1e-9
assert abs(gamma_fit(np.array([0.5, 0.2]) ** 2.4, np.array([0.5, 0.2])) - 2.4) < 1e-9


def step_cv(s, valid):
    """CV di un gradino come in analyze_dng.flicker: differenze tra frame consecutivi validi, diviso √2."""
    both = valid[:-1] & valid[1:]
    d = s[1:][both] / s[:-1][both] - 1
    return float(np.std(d) / np.sqrt(2)) if len(d) > 1 else None


def find_edges(t, c, start_s, min_step=0.0):
    """Fronti (istante in s, primo frame utile di dopo, secondi tra i due frame utili attorno) dal tempo start_s in poi
    (ADR 0026, punto 3). min_step: cambio minimo di S oltre al 10%, per i canali deboli dei colori (ADR 0029).
    L'istante di un fronte è a metà tra l'ultimo frame utile di prima e il primo di dopo: nel buio i frame utili sono
    uno ogni 0,27 s e il solo primo frame di dopo allungherebbe sempre il bianco che precede.

    Frame utile: non saturo e con almeno lo 0,2% del fondo scala. Precisazione: al tempo più lungo un frame sotto lo
    0,2% è buio di sicuro e vale quel limite; senza, il nero prima e dopo la sequenza non avrebbe frame e il primo e
    l'ultimo fronte non si vedrebbero."""
    s, frac = a.frame_signal(c)
    e = c["exposure_ns"]
    dark = (frac < EDGE_MIN_FRAC) & (e == e.max())
    unsaturated = (frac <= a.VALID_HIGH) & (c["sat_frac"] <= a.SAT_MAX)
    u = np.flatnonzero(unsaturated & ((frac >= EDGE_MIN_FRAC) | dark) & (t >= start_s))
    x = np.where(dark, EDGE_MIN_FRAC * (c["white"] - c["black_g"]) / (e / 1e9), s)[u]
    n = EDGE_FRAMES
    if len(u) < 2 * n:
        return []
    med = np.median(np.lib.stride_tricks.sliding_window_view(x, n), axis=1)  # med[j] = mediana di x[j:j + n]
    # hit[j]: prima x[j:j + n], dopo x[j + n:j + 2n]
    hit = (np.abs(med[n:] / med[:-n] - 1) >= EDGE_MIN_CHANGE) & (np.abs(med[n:] - med[:-n]) >= min_step)
    at_hit = np.flatnonzero(hit)
    if not len(at_hit):
        return []
    edges = []  # posizioni entro il secondo di assestamento sono un cambio solo (rampa lenta, scatto breve)
    for group in np.split(at_hit, np.flatnonzero(np.diff(t[u[at_hit + n]]) > a.SETTLE_S) + 1):
        lo, hi = group[0] + n, group[-1] + n
        before, after = med[lo - n], med[hi]
        # uno scatto breve torna al livello di prima: non è un fronte
        if abs(after / before - 1) >= EDGE_MIN_CHANGE and abs(after - before) >= min_step:
            y = np.log(x[lo:hi + n])
            edges.append(lo + int(np.argmax(np.abs(y - np.log(after)) < np.abs(y - np.log(before)))))
    return [(float(t[u[i - 1]] + t[u[i]]) / 2, int(u[i]), float(t[u[i]] - t[u[i - 1]])) for i in edges]


def tracts_between(t, edges):
    """Intervalli (i0, i1, durata in s) tra due fronti consecutivi; i1 si ferma 0,2 s prima del fronte che li chiude."""
    return [(i0, int(np.searchsorted(t, t1 - EDGE_GUARD_S)), t1 - t0)
            for (t0, i0, _), (t1, _, _) in itertools.pairwise(edges)]


def edge_tracts(t, c, start_s):
    return tracts_between(t, find_edges(t, c, start_s))


def quad_shape(c, idx, average=np.median):
    """Quadranti della zona divisi per la loro media, mediana sui frame dati come in core (ADR 0058)."""
    if "quad1" not in c or not len(idx):
        return None
    q = np.stack([c[f"quad{k}"][idx] - c["black_g"][idx] for k in range(1, 5)])
    return average(q / q.mean(axis=0), axis=1)


def halves(t, s, used):
    """Assestamento: seconda metà contro prima metà della patch, sui frame dati. Un frame proprio a metà va nella seconda,
    come in core: 0,1 ns di margine, o deciderebbe l'arrotondamento dei secondi."""
    first = t[used] < (t[used[0]] + t[used[-1]]) / 2 - 1e-10
    return float(s[used[~first]].mean() / s[used[first]].mean() - 1)


def analyze(folder, seq_id, on_s, settle_s=a.SETTLE_S):
    """Patch in ordine col preambolo letto; per ogni patch S sui gradini pieni dal secondo settle_s (la regola è 1), CV e
    frazione del fondo scala per gradino; nero tra le patch al gradino lungo."""
    a.ON_S = on_s
    head, c = a.read_capture(folder)
    t, tracts = a.lit_tracts(c)
    s, frac = a.frame_signal(c)
    valid = a.valid_frames(c, float(head["iso_min"]))
    e = c["exposure_ns"]
    pre = a.read_preamble(t, tracts)
    seq = next((s for s in a.MANIFEST["sequences"] + VIDEO_4 if pre and pre[:2] == (s["id"], s["version"])), None)  # anche la 12.2 (ADR 0042)
    assert seq is not None and seq["id"] == seq_id, f"{folder}: preambolo non letto"
    segments, lost = seq["segments"], None
    if "surround" in seq:
        after = edge_tracts(t, c, t[tracts[pre[2] - 1][1]] + BLACK_SKIP_S)
        ok = [abs(d / g["durationS"] - 1) <= a.SYNC_TOL for g, (_, _, d) in zip(segments, after)]
        good = (ok + [False]).index(False)  # dal primo intervallo fuori tolleranza la sincronia è persa
        if good < len(segments):
            lost = good
            print(f"   {folder}: SINCRONIA_PERSA dal segmento {good}; durate tra i fronti (s): "
                  f"{[round(d, 2) for _, _, d in after]}")
        segments, after = segments[:good], after[:good]
    else:
        after = [(*tr, a.duration(t, tr)) for tr in tracts[pre[2]:pre[2] + len(segments)]]
    patches = []
    for seg, (i0, i1, dur) in zip(segments, after, strict=True):
        assert abs(dur / seg["durationS"] - 1) <= a.SYNC_TOL, f"{folder}: durata fuori tolleranza"
        idx = np.arange(i0, i1 - 1)
        first3 = int(np.sum(valid[idx] & (t[idx] < t[i0] + 3)))
        idx = idx[t[idx] >= t[i0] + settle_s]
        full = a.full_steps(valid[idx], e[idx])
        steps = {}
        for x in np.unique(e[idx]):
            m = idx[e[idx] == x]
            steps[int(x)] = {"n": int(valid[m].sum()), "of": len(m), "frac": float(np.median(frac[m])),
                             "s": float(np.mean(s[m][valid[m]])) if valid[m].any() else np.nan,
                             "cv": step_cv(s[m], valid[m])}
        used = idx[valid[idx] & np.isin(e[idx], full)]
        a1 = a.step_pairs(s[idx], valid[idx], e[idx], full) if len(full) >= 2 else None
        patches.append({"seg": seg, "s": float(np.mean(s[used])) if len(used) else np.nan, "steps": steps,
                        "shape": quad_shape(c, used), "used": used, "first3": first3, "a1": a1, "t0": float(t[i0]), "duration": float(dur),
                        "s_long": float(np.mean(s[idx][e[idx] == e.max()]))})
    black = []
    for (_, j1, _), (k0, _, _) in itertools.pairwise(after):
        m = np.arange(j1, k0)
        m = m[(t[m] >= t[j1] + BLACK_SKIP_S) & (t[m] < t[k0] - EDGE_GUARD_S) & (e[m] == LONG_NS)]
        black.extend(s[m])
    fps = (len(t) - 1) / t[-1]
    return {"head": head, "patches": patches, "black": np.array(black), "fps": fps, "lost": lost, "cols": c, "t": t}


def add_gamma(ps):
    """Rapporto col bianco medio dei due vicini e gamma di ogni grigio con un numero; per la patch nera solo il
    rapporto al tempo lungo (INFO, fuori dalla zona valida, non si sottrae: ADR 0026)."""
    for j, p in enumerate(ps):
        role = p["seg"]["role"]
        if role not in ("gammaGrey", "gammaBlack"):
            continue
        near = [q["s"] for q in ps[j - 1:j + 2:2]]
        white = np.nanmean(near) if np.isfinite(near).any() else np.nan
        if role == "gammaBlack":
            p["ratio_info"] = p["s_long"] / white
            continue
        p["ratio"] = p["s"] / white
        v = (p["seg"]["code"] - 64) / 876
        p["gamma"] = gamma_point(p["ratio"], v) if np.isfinite(p["ratio"]) else np.nan


def compare(one, two):
    """(differenza della gamma media, differenza massima per grigio, quanti grigi) sui grigi con un numero in tutte e
    due le catture; None se una manca, ha perso la sincronia prima della fine dei grigi o non ci sono grigi in comune.
    Persa dalla patch nera in poi va bene: i grigi e i loro bianchi sono già abbinati."""
    end = [s["role"] for s in a.SEQUENCES[12]["segments"]].index("gammaBlack")
    if any(c is None or (c["lost"] is not None and c["lost"] < end) for c in (one, two)):
        return None
    r1, r2 = ({p["seg"]["code"]: p["ratio"] for p in c["patches"] if p["seg"]["role"] == "gammaGrey"}
              for c in (one, two))
    codes = [c for c in r1 if np.isfinite(r1[c]) and np.isfinite(r2.get(c, np.nan))]
    if not codes:
        return None
    v = (np.array(codes) - 64) / 876
    x1, x2 = (np.array([r[c] for c in codes]) for r in (r1, r2))
    return (abs(gamma_fit(x1, v) - gamma_fit(x2, v)),
            float(np.max(np.abs(np.log(x1) / np.log(v) - np.log(x2) / np.log(v)))), len(codes))


def verdicts(caps):
    """Criteri della sezione 7, scritti prima della misura. Scelte fissate prima dei dati dove il progetto non
    dice: il confronto usa i grigi con un numero in tutte e due le catture; C2 deve passare contro tutte e due le
    catture Basso."""
    out = {}
    b1, b2, alto = (caps.get(n) for n in ("v12-basso-1", "v12-basso-2", "v12-alto"))
    c1 = compare(b1, b2)
    out["C1"] = ("MANCA", "") if c1 is None else (
        "PASS" if c1[0] <= C1_MAX else "FAIL", f"gamma media {c1[0]:.4f} (max {C1_MAX}), {c1[2]} grigi")
    ctl = compare(caps.get("v4-basso"), caps.get("v4-alto"))
    out["C2-controllo"] = ("MANCA", "") if ctl is None else (
        "PASS" if ctl[0] > C2_MAX else "NON SUPERATO", f"gamma media {ctl[0]:.4f} (oltre {C2_MAX}), {ctl[2]} grigi")
    c2 = [compare(b, alto) for b in (b1, b2)]
    if None in c2:
        out["C2"] = ("MANCA", "")
        return out
    ok = all(d <= C2_MAX and g <= C2_GREY_MAX for d, g, _ in c2)
    judged = out["C1"][0] == "PASS" and out["C2-controllo"][0] == "PASS"
    text = "; ".join(f"Basso {i}: gamma media {d:.4f} (max {C2_MAX}), per grigio {g:.4f} (max {C2_GREY_MAX}), {n} grigi"
                     for i, (d, g, n) in enumerate(c2, 1))
    out["C2"] = (("PASS" if ok else "FAIL") if judged else "NON GIUDICABILE", text)
    return out


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--csv")
    args = ap.parse_args(argv)
    root = Path(args.folder)
    captures = CAPTURES[root.name]
    caps = {}
    k = {"film": K_FILM_PASSO2}
    for name in captures.keys() & {"r3-film-v1", "r3-filmmaker-v1"}:  # prima la k di ogni modalità, dalla patch a 203
        caps[name] = analyze(root / name, 1, a.ON_S)
        s203 = next(p["s"] for p in caps[name]["patches"] if p["seg"]["role"] == "anchor203")
        k[name.split("-")[1]] = a.NITS_203 / s203
    k_film = k["film"]
    on_1nit = 1 / k_film
    rows = []
    for name, (vid, mode) in captures.items():
        if not (root / name).exists():
            print(f"\n== {name}: MANCA")
            continue
        if name not in caps:
            caps[name] = analyze(root / name, vid, {4: on_1nit, 12: ON_NITS / k_film}.get(vid, 1000.0))
        cap = caps[name]
        if not cap["patches"]:
            continue  # nessun segmento abbinato: le durate le ha già scritte analyze
        kk = k["filmmaker"] if "filmmaker" in name else k_film
        print(f"\n== {name}: video {vid}, {mode}; {cap['fps']:.2f} frame/s, "
              f"frame validi nei primi 3 s: min {min(p['first3'] for p in cap['patches'])}")
        if len(cap["black"]):
            b = cap["black"] * kk
            print(f"   nero tra le patch a 133 ms (nits STIMATI): media {b.mean():.3f}, 99° perc. "
                  f"{np.percentile(b, 99):.3f}, max {b.max():.3f} ({len(b)} frame)")
        ps = cap["patches"]
        if vid in (4, 12):
            add_gamma(ps)
            whites = [p["s"] for p in ps if p["seg"]["role"] == "gammaWhite"]
            print(f"   bianco {np.nanmean(whites) * kk:.1f} nits STIMATI, stabilità (max-min)/media "
                  f"{(np.nanmax(whites) - np.nanmin(whites)) / np.nanmean(whites) * 100:.2f}%")
            ok = [p for p in ps if np.isfinite(p.get("gamma", np.nan))]
            rs, vs = np.array([p["ratio"] for p in ok]), np.array([(p["seg"]["code"] - 64) / 876 for p in ok])
            print(f"   gamma media (retta per l'origine, {len(ok)} grigi): {gamma_fit(rs, vs):.3f}")
            for p in ps:
                if "ratio_info" in p:
                    print(f"   INFO patch nera / bianco al tempo più lungo: {p['ratio_info'] * 100:.3f}% "
                          "(STIMATO fuori dalla zona valida, non sottratto)")
        if vid == 1:
            sp = {p["seg"]["role"]: p["s"] for p in ps}
            print(f"   203/100 {sp['anchor203'] / sp['shape100']:.4f} (atteso {a.EXPECTED_203_100:.4f}), "
                  f"400/203 {sp['shape400'] / sp['anchor203']:.4f} (atteso {a.EXPECTED_400_203:.4f})")
        if vid == 6:
            v1 = caps[name.replace("v6", "v1")]
            s203 = next(p["s"] for p in v1["patches"] if p["seg"]["role"] == "anchor203")
            print(f"   c = S_203(video 6) / S_203(video 1) = {ps[1]['s'] / s203:.4f}")
        for p in ps:
            seg = p["seg"]
            label = seg["nits"] if seg.get("nits") else f"{(seg['code'] - 64) / 876 * 100:.0f}%"
            st = "  ".join(f"{x / 1e6:.0f}ms {v['n']}/{v['of']} {v['frac'] * 100:5.1f}% "
                           f"CV {'-' if v['cv'] is None else f'{v["cv"] * 100:.2f}%'}"
                           for x, v in p["steps"].items())
            extra = f" γ {p['gamma']:.3f}" if "gamma" in p and np.isfinite(p["gamma"]) else ""
            a1 = "" if p["a1"] is None else f" A1 {p['a1'] * 100:+.2f}%"
            print(f"   {seg['role']:>11} {label!s:>9}: {p['s'] * kk:9.2f} nits STIMATI{extra}{a1} | {st}")
            for x, v in p["steps"].items():
                rows.append([name, vid, mode, seg["role"], seg["code"], seg.get("nits") or "", x, v["n"], v["of"],
                             f"{v['frac']:.5f}", "" if v["cv"] is None else f"{v['cv']:.5f}",
                             "" if np.isnan(p["s"]) else f"{p['s']:.2f}",
                             "" if np.isnan(p["s"]) else f"{p['s'] * kk:.3f}",
                             f"{p['ratio']:.5f}" if np.isfinite(p.get("ratio", np.nan)) else "",
                             f"{p['gamma']:.4f}" if np.isfinite(p.get("gamma", np.nan)) else ""])
    print("\n" + ", ".join(f"k {m} {x:.6g}" for m, x in sorted(k.items())) + " nits per DN/s (STIMATE)")
    if "v12-alto" in captures:
        for name, (result, text) in verdicts(caps).items():
            print(f"{name}: {result} {text}")
    if args.csv:
        head = ["capture", "video", "mode", "role", "code", "nits_nominal", "exposure_ns", "valid", "frames",
                "frac_median", "cv", "s_patch", "nits_est", "ratio_white", "gamma_point"]
        lines = ["# schemaVersion=1", *(f"# k_{m}={x:.6g}" for m, x in sorted(k.items())),
                 ",".join(head), *(",".join(map(str, r)) for r in rows)]
        Path(args.csv).write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
