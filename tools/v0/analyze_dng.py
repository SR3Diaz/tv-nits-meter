"""Analisi della prova senza app (v0): legge le catture della piccola app e risponde alle domande di G1.

Uso:  python tools/v0/analyze_dng.py <cartella> [--csv docs/validation/v0-AAAA-MM-GG.csv]

<cartella> contiene una sottocartella per giorno (AAAA-MM-GG) e, dentro, una per video:
calibrazione/, linearita/, misura/, ognuna con il frames.csv e i DNG dell'app.
Uscita: 0 tutte le domande PASS, 1 almeno una non PASS, 2 impossibile eseguire.
Fonte di formule e soglie: docs/design.md, sezioni 2, 4, 5 e 7, e file 16. Fino a M2 le soglie stanno qui.
"""

import argparse
import itertools
import json
import logging
import re
import sys
from pathlib import Path

import numpy as np
import rawpy

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = json.loads((ROOT / "patterns" / "manifest.json").read_text(encoding="utf-8"))
SEQUENCES = {s["id"]: s for s in reversed(MANIFEST["sequences"])}  # la prima versione di ogni video
_CAL = {seg["role"]: seg["nits"] for seg in SEQUENCES[1]["segments"]}
NITS_203 = _CAL["anchor203"]
EXPECTED_203_100 = _CAL["anchor203"] / _CAL["shape100"]
EXPECTED_400_203 = _CAL["shape400"] / _CAL["anchor203"]

# Soglie provvisorie del design, da confermare con la v0.
VALID_LOW, VALID_HIGH = 0.03, 0.80  # zona valida, frazione del fondo scala (sezione 4; 3% dall'ADR 0011)
SAT_MAX = 0.001  # frazione di pixel sopra l'80% oltre cui il frame è saturo (sezione 5)
RATIO_TOL = 0.05  # rapporti 203/100 e 400/203 (G1)
MIN_FRAMES_3S = 10  # frame validi nei primi 3 s di una patch (sezione 7)
# ADR 0010: la calibrazione vale per la sessione. Ripetibilità = (max − min) / media di S_203 tra le calibrazioni
# di fila di una sessione, telefono mai toccato; il rimontaggio è solo informativo.
REPEAT_MAX = 0.03
MIN_CALIBRATIONS = 2
LIN_SLOPE_TOL = 0.02  # pendenza log-log 1,00 ± 0,02 (G1)
LIN_RESID_MAX = 0.02  # residui del fit a·(t + δ)
LIN_SPAN_MIN = 8.0  # escursione minima dei tempi
ZONE_WIDTH_MIN = 16.0  # larghezza della zona valida chiesta dalla sezione 4
FILL_MAX = 0.05  # scarto dei quadranti oltre cui una finestra non riempie la zona (sezione 5)
A1_MAX = 0.02  # linearità A1: mediana dei rapporti tra frame consecutivi di gradini vicini, 1 ± 2% (sezione 2)
BANDING_TIMES_NS = (100_000, 2_000_000)  # la domanda di G1 riguarda i tempi da 0,1 a 2 ms
CV_MAX = 0.03
LOCK_MAX = 0.02  # tempi corti contro tempi ≥ 10 ms: stessa soglia della linearità (decisione dell'autore, Checkpoint A)
LOCK_LONG_NS = 10_000_000
# S, gradini, CV e sfarfallio agganciato partono 1 s dopo l'inizio della patch: prima c'è la rampa di accensione
# della TV (Checkpoint A: primo frame al 37% del valore stabile, poi +8% fino a circa 0,5 s; S della patch a 203
# −1,1%). Il conto dei frame nei primi 3 s (frame rate) parte invece dall'inizio.
SETTLE_S = 1.0
# Un gradino conta solo se ha almeno il 90% dei frame validi ("pieno"): su un gradino al bordo della zona valida
# entrano solo i frame dalla parte giusta del bordo e la media si sposta (Checkpoint A: +5,8% a 3,14 ms sulla patch
# a 203, +1,3% su S della patch). Scostamento dal design (sezione 2: media di tutti i frame validi): docs/validation/v0.md.
FULL_STEP = 0.9
ROW_BIN = 8  # righe mediate insieme nel profilo, contro il rumore
# Ombreggiatura dell'obiettivo: curva, circa ±15% lungo la zona nei DNG veri. Una retta lascia un falso banding del
# 28%, una parabola del 5%; il grado 4 lascia l'1,5–2,2% (rumore circa 1,4%) e su un'onda quadra finta sovrastima
# di 1–3 punti, mai sottostima.
SHADING_DEG = 4
K_METER = 12.5  # costante dell'esposimetro, ISO 2720 (sezione 4)
NOMINAL_FRAC = 0.20  # la stima nominale porta la patch a 203 al 20% del fondo scala (D1)
SYNC_TOL = 0.10  # durata dei tratti rispetto al manifest (sezione 7)
# shortcut: soglia "acceso" fissa in unità di S, circa 14 nits con S_203 ≈ 15000 misurato al Checkpoint A;
# il design la vuole convertita da k (sezione 7), da rifare in core in M2.
ON_S = 1000.0
PULSE_MAX_S = 1.5  # gli impulsi del preambolo durano al massimo 1 s
BIT1_MIN_S = 0.6  # bit 0 = 0,4 s, bit 1 = 0,8 s
PULSE_GAP_MAX_S = 1.0

VIDEOS = {"calibrazione": 1, "linearita": 1, "misura": 2}
# Cartelle: <sessione>/<cattura>; sessione AAAA-MM-GG o AAAA-MM-GG-<nome>, cattura <video> o <video>-<n> (ADR 0010).
SESSION_RE = r"\d{4}-\d{2}-\d{2}(-\w+)?"


def base(capture):
    """Video di una cartella di cattura: 'calibrazione-2' → 'calibrazione'."""
    return capture.split("-")[0]
# Il CSV dell'app (M3, core Csv.write) ha anche segment, accepted e reject_reason, e un blocco dei risultati in fondo.
TEXT_COLUMNS = {"physical_id", "black_source", "segment", "accepted", "reject_reason"}
VALIDATION_COLUMNS = ["date", "phone", "tv", "picture_mode", "patch", "window_pct", "exposure_ns", "s", "ratio",
                      "nits_est", "reference_instrument", "reference_nits", "note"]
# shortcut: la v0 si fa su una sola TV e in una sola modalità (tools/v0/README.md); da M4 le scrive l'app.
TV, PICTURE_MODE = "Samsung QE50QN90A", "Film"


def read_capture(folder):
    """Intestazione (righe '# chiave=valore') e colonne del frames.csv della v0 o dell'app (M3). Un valore vuoto è
    NaN. ValueError se il file è rotto."""
    head, names, rows = {}, None, []
    for line in (Path(folder) / "frames.csv").read_text(encoding="utf-8").splitlines():
        if line == "# block=results":
            break
        if line.startswith("#"):
            if "=" in line:
                key, value = line[1:].strip().split("=", 1)
                head[key] = value
        elif names is None:
            names = line.split(",")
        elif line:
            rows.append(line.split(","))
    if names is None or not rows or any(len(r) != len(names) for r in rows):
        raise ValueError(f"{folder}: frames.csv senza righe di dati complete")
    cols = {}
    for i, name in enumerate(names):
        values = [r[i] for r in rows]
        cols[name] = np.array(values) if name in TEXT_COLUMNS else np.array(["nan" if v in ("", "null") else v for v in values], dtype=float)
    # il CSV dell'app non ha le chiavi della v0: ISO chiesto (il minimo) e apertura dai frame
    head.setdefault("iso_min", repr(float(cols["iso"].min())))
    head.setdefault("aperture", repr(float(cols["aperture"][0])))
    return head, cols


def frame_signal(cols):
    """S = (media dei due verdi − nero) / t, con t riportato dal telefono; e frazione del fondo scala (sezione 2)."""
    g = (cols["mean_g1"] + cols["mean_g2"]) / 2 - cols["black_g"]
    return g / (cols["exposure_ns"] / 1e9), g / (cols["white"] - cols["black_g"])


def valid_frames(cols, iso_min):
    """Frame dentro la zona valida, senza pixel saturi, con ISO, fuoco e apertura della sessione (sezioni 4–6)."""
    _, frac = frame_signal(cols)

    def same(x):  # un valore che il telefono non riporta mai è uguale a sé stesso (ADR 0038)
        return (x == x[0]) | (np.isnan(x) & np.isnan(x[0]))
    return (
        (frac >= VALID_LOW) & (frac <= VALID_HIGH) & (cols["sat_frac"] <= SAT_MAX)
        & (cols["iso"] == iso_min) & same(cols["focus"]) & same(cols["aperture"])
    )


def lit_tracts(cols):
    """Tempi in secondi dal primo frame e tratti accesi [i0, i1), anche con frame saturi o sotto il 5% (sezione 7)."""
    s, _ = frame_signal(cols)
    t = (cols["timestamp_ns"] - cols["timestamp_ns"][0]) / 1e9
    on = np.concatenate([[False], s > ON_S, [False]]).astype(int)
    edges = np.flatnonzero(np.diff(on))
    return t, list(zip(edges[::2], edges[1::2]))


def duration(t, tract):
    i0, i1 = tract
    period = np.median(np.diff(t)) if len(t) > 1 else 0.0
    return t[i1 - 1] - t[i0] + period


def read_preamble(t, tracts):
    """(ID, versione, indice del primo tratto dopo il preambolo), o None se 9 impulsi di fila non ci sono."""
    for k in range(len(tracts) - 8):
        group = tracts[k:k + 9]
        short = all(duration(t, tr) < PULSE_MAX_S for tr in group)
        close = all(t[b[0]] - t[a[1] - 1] < PULSE_GAP_MAX_S for a, b in itertools.pairwise(group))
        if short and close:
            bits = [int(duration(t, tr) > BIT1_MIN_S) for tr in group[1:]]
            return int("".join(map(str, bits[:4])), 2), int("".join(map(str, bits[4:])), 2), k + 9
    return None


def peak(t, s, valid, idx):
    """Picco (design, "Picco e sustained"): media più alta di 3 frame validi consecutivi nei primi 3 s dall'inizio
    della patch, senza il secondo di assestamento. "Consecutivi" tra i frame validi dei gradini pieni (S1): con la
    raffica di 4 tempi di rado sono validi 3 frame di fila. (picco, secondi dall'inizio della patch al primo dei tre),
    o (None, None)."""
    ids = idx[valid[idx] & (t[idx] < t[idx[0]] + 3)]
    if len(ids) < 3:
        return None, None
    means = np.convolve(s[ids], np.ones(3) / 3, mode="valid")
    j = int(np.argmax(means))
    return float(means[j]), float(t[ids[j]] - t[idx[0]])


def analyze_capture(head, cols, seq_id):
    """Abbina i tratti accesi dopo il preambolo ai segmenti del manifest, in ordine (D2), e calcola S per patch."""
    seq = SEQUENCES[seq_id]
    t, tracts = lit_tracts(cols)
    s, frac = frame_signal(cols)
    valid = valid_frames(cols, float(head["iso_min"]))
    pre = read_preamble(t, tracts)
    reason = "OK"
    if pre is None:
        reason, after = "SINCRONIA_PERSA", []
    elif pre[:2] != (seq["id"], seq["version"]):
        reason, after = "VIDEO_NON_VALIDO", []
    else:
        after = tracts[pre[2]:]
    patches, lost, inside = [], reason != "OK", np.zeros(len(t), dtype=bool)
    in_ok = np.zeros(len(t), dtype=bool)  # frame delle patch con un numero: gli unici DNG per il banding
    for j, seg in enumerate(seq["segments"]):
        p = {"role": seg["role"], "window_pct": seg["windowPct"], "s": np.nan, "frames_3s": 0, "steps": {}}
        if not lost and (j >= len(after) or abs(duration(t, after[j]) / seg["durationS"] - 1) > SYNC_TOL):
            lost = True
        if lost:
            p["reason"] = reason if reason != "OK" else "SINCRONIA_PERSA"
            patches.append(p)
            continue
        i0, i1 = after[j]
        # Senza l'ultimo frame: è a cavallo dello spegnimento, esposto in parte (giorno 1: −40% e ancora valido).
        inside[i0:i1 - 1] = True
        idx = np.arange(i0, i1 - 1)
        ok = idx[valid[idx]]
        p["frames_3s"] = int(np.sum(t[ok] < t[i0] + 3))
        settled = idx[t[idx] >= t[i0] + SETTLE_S]
        ok = settled[valid[settled]]
        full = full_steps(valid[settled], cols["exposure_ns"][settled])
        p["steps"] = {int(e): float(np.mean(s[ok][cols["exposure_ns"][ok] == e])) for e in full}
        p["peak"], p["peak_t"] = None, None
        p["duration"] = duration(t, after[j])
        q = np.stack([cols[f"quad{i}"][ok] for i in range(1, 5)]) - cols["black_g"][ok]
        if len(ok):
            p["fill"] = float(np.median(np.max(np.abs(q / q.mean(axis=0) - 1), axis=0)))
        p["cv"], p["locked"] = flicker(s[settled], valid[settled], cols["exposure_ns"][settled])
        p["a1"] = step_pairs(s[settled], valid[settled], cols["exposure_ns"][settled], full)
        if len(full) >= 2:
            used = ok[np.isin(cols["exposure_ns"][ok], full)]
            p["reason"], p["s"] = "OK", float(np.mean(s[used]))
            if p["frames_3s"] >= MIN_FRAMES_3S:  # sotto i 10 frame il design dà POCHI_FRAME: nessun picco
                p["peak"], p["peak_t"] = peak(t, s, valid & np.isin(cols["exposure_ns"], full), idx)
        else:
            saturated = np.any((frac[idx] > VALID_HIGH) | (cols["sat_frac"][idx] > SAT_MAX))
            p["reason"] = "SATURO" if saturated else "SEGNALE_BASSO"  # meno di 2 gradini pieni (sezione 5)
        if p["reason"] == "OK" and p["a1"] is not None and abs(p["a1"]) > A1_MAX:
            p["reason"], p["s"], p["peak"], p["peak_t"] = "NON_LINEARE", np.nan, None, None
        if p["role"] == "window" and p.get("fill", 0) > FILL_MAX:  # finestra che non copre la zona (sezione 5)
            p["reason"], p["s"], p["peak"], p["peak_t"] = "NON_RIEMPITA", np.nan, None, None
        in_ok[idx] = p["reason"] == "OK"
        # Avviso: il picco cade nel secondo che S2 toglie a S, gradini e CV (docs/validation/v0.md).
        p["peak_early"] = p["peak_t"] is not None and p["peak_t"] < SETTLE_S
        patches.append(p)
    # Larghezza della zona valida solo sui frame delle patch: fuori ci sono transizioni e la schermata del lettore.
    zone = valid_zone_width({k: v[inside] for k, v in cols.items()})
    return {"reason": reason, "patches": patches, "zone": zone, "in_ok": in_ok}


def linearity(capture):
    """Fit sui gradini della patch a 203 di una cattura a passi piccoli: pendenza log-log di g = S·t contro t,
    offset δ e residui del fit g = a·(t + δ), escursione dei tempi. None se la patch non è OK."""
    p = next((p for p in capture["patches"] if p["role"] == "anchor203" and p["reason"] == "OK"), None)
    if p is None:
        return None
    t = np.array(list(p["steps"])) / 1e9
    g = np.array(list(p["steps"].values())) * t
    slope = np.polyfit(np.log(t), np.log(g), 1)[0]
    a, b = np.polyfit(t, g, 1)
    return {"slope": float(slope), "delta": float(b / a), "resid": float(np.max(np.abs(g / (a * t + b) - 1))),
            "span": float(t.max() / t.min()), "steps": len(t)}


def nominal_factor(head, s203, full_scale):
    """Quante volte il tempo vero supera la stima nominale t = K · N² / (L · ISO) (sezione 4): solo per scegliere
    i tempi, mai per i nits."""
    t_nominal = K_METER * float(head["aperture"]) ** 2 / (NITS_203 * float(head["iso_min"]))
    return NOMINAL_FRAC * full_scale / t_nominal / s203


def valid_zone_width(cols):
    """Larghezza vera della zona valida (sezione 4), in volte. first_pixel: col limite dell'80% sul pixel più
    luminoso; sat_rule: col limite effettivo dello 0,1% di pixel saturi. None dove i dati non bastano."""
    _, frac = frame_signal(cols)
    g = (cols["mean_g1"] + cols["mean_g2"]) / 2 - cols["black_g"]
    bright = (frac > 0.15) & (cols["max"] < cols["white"])
    ratio = np.median((cols["max"][bright] - cols["black_g"][bright]) / g[bright]) if bright.any() else None
    saturated = frac[cols["sat_frac"] > SAT_MAX]
    return {"first_pixel": None if ratio is None else float(VALID_HIGH / ratio / VALID_LOW),
            "sat_rule": float(saturated.min() / VALID_LOW) if len(saturated) else None}


def full_steps(valid, exposure_ns):
    """Tempi di esposizione con almeno il 90% di frame validi, in ordine."""
    return [e for e in np.unique(exposure_ns) if valid[exposure_ns == e].mean() >= FULL_STEP]


def step_pairs(s, valid, exposure_ns, steps):
    """Linearità A1 (sezione 2): mediana di S(gradino più lungo) / S(gradino più corto) − 1 sulle coppie di frame
    consecutivi, entrambi validi, di due gradini vicini tra quelli dati. None senza coppie."""
    rank = {e: i for i, e in enumerate(sorted(steps))}
    r = np.array([rank.get(e, -9) for e in exposure_ns])
    pair = valid[:-1] & valid[1:] & (np.abs(r[1:] - r[:-1]) == 1) & (r[:-1] >= 0) & (r[1:] >= 0)
    if not pair.any():
        return None
    up = r[1:] > r[:-1]
    ratios = np.where(up, s[1:] / s[:-1], s[:-1] / s[1:])[pair]
    return float(np.median(ratios) - 1)


def flicker(s, valid, exposure_ns):
    """CV e sfarfallio agganciato di una patch (frame in ordine).
    CV: deviazione standard delle differenze relative tra frame consecutivi validi dello stesso gradino, divisa
    per √2 (la differenza di due frame indipendenti ha √2 volte la loro dispersione); il calo lento dell'ABL si annulla.
    Agganciato: scarto massimo tra S dei gradini corti e S dei gradini da 10 ms in su, solo su gradini "pieni"
    (≥ 90% di frame validi), perché un gradino sul bordo della zona valida sposta la media scegliendo i frame."""
    diffs = []
    for e in np.unique(exposure_ns):
        step = exposure_ns == e
        sv, vv = s[step], valid[step]
        both = vv[:-1] & vv[1:]
        diffs.extend(sv[1:][both] / sv[:-1][both] - 1)
    full = {e: float(np.mean(s[(exposure_ns == e) & valid])) for e in full_steps(valid, exposure_ns)}
    cv = float(np.std(diffs) / np.sqrt(2)) if len(diffs) > 1 else None
    long = [v for e, v in full.items() if e >= LOCK_LONG_NS]
    short = [v for e, v in full.items() if e < LOCK_LONG_NS]
    locked = float(max(abs(v / np.mean(long) - 1) for v in short)) if long and short else None
    return cv, locked


def row_banding(rows):
    """Banding di un profilo per righe del verde (sezione 4): righe a gruppi di 8, diviso per un polinomio di
    grado 4 (ombreggiatura dell'obiettivo, che non è lineare), (max − min). Periodo in righe dalla frequenza più
    forte; in hertz non si può: manca lo skew del rolling shutter."""
    n = len(rows) // ROW_BIN * ROW_BIN
    b = np.asarray(rows[:n], dtype=float).reshape(-1, ROW_BIN).mean(axis=1)
    x = np.linspace(-1, 1, len(b))
    r = b / np.polyval(np.polyfit(x, b, SHADING_DEG), x) - 1
    k = int(np.argmax(np.abs(np.fft.rfft(r))[1:])) + 1
    return float(r.max() - r.min()), len(b) * ROW_BIN / k


def dng_green_rows(path, zone):
    """Media del verde per riga nella zona di misura (x, y, larghezza, altezza) di un DNG, nero tolto."""
    x0, y0, w, h = zone
    with rawpy.imread(str(path)) as raw:
        z = raw.raw_image[y0:y0 + h, x0:x0 + w].astype(float)
        pattern, desc = raw.raw_pattern, raw.color_desc.decode()
        black = raw.black_level_per_channel
    rows = np.empty(h)
    for py in (0, 1):
        gx = next(px for px in (0, 1) if desc[pattern[py, px]] == "G")
        rr = slice((py - y0) % 2, h, 2)
        rows[rr] = z[rr, (gx - x0) % 2::2].mean(axis=1) - black[pattern[py, gx]]
    return rows


def _s(capture, role):
    hits = [p["s"] for p in capture["patches"] if p["role"] == role and p["reason"] == "OK"] if capture else []
    return hits[0] if hits else None


def verdicts(days):
    """Una riga (domanda, esito, dettaglio) per ogni domanda di G1. days: {data: {video: analyze_capture(...)}}."""
    out = [("HDR10 dalla chiavetta", "PASS", "badge HDR visto in M0 (a mano, tasks del 2026-12-08)")]

    fits = [(d, f) for d, caps in days.items() if "linearita" in caps
            and (f := linearity(caps["linearita"])) is not None and f["span"] >= LIN_SPAN_MIN]
    a1 = [(d, c, p["role"], p["window_pct"], p["a1"]) for d, caps in days.items() for c, cap in caps.items()
          for p in cap["patches"] if p.get("a1") is not None and p["reason"] in ("OK", "NON_LINEARE")]
    if not fits or not a1:
        out.append(("Linearità", "MANCA", f"fit su ≥ {LIN_SPAN_MIN:.0f}×: {len(fits)} catture; patch con A1: {len(a1)}"))
    else:
        good = all(abs(f["slope"] - 1) <= LIN_SLOPE_TOL and f["resid"] < LIN_RESID_MAX for _, f in fits)
        d, c, role, pct, worst = max(a1, key=lambda x: abs(x[4]))
        good = good and abs(worst) <= A1_MAX
        detail = "; ".join(f"{d}: pendenza {f['slope']:.4f}, residui {f['resid']:.2%}, δ = {f['delta'] * 1e6:.1f} µs, "
                           f"{f['steps']} tempi su {f['span']:.1f}×" for d, f in fits)
        out.append(("Linearità", "PASS" if good else "FAIL",
                    (f"{detail}; A1 peggiore {worst:+.2%} ({d} {c}, {role} {pct}%) su {len(a1)} patch "
                     f"(soglie: pendenza 1 ± {LIN_SLOPE_TOL}, residui < {LIN_RESID_MAX:.0%}, A1 ± {A1_MAX:.0%})")))

    ratios = []
    for date, caps in days.items():
        for c, cal in caps.items():
            s100, s203, s400 = (_s(cal, r) for r in ("shape100", "anchor203", "shape400"))
            if base(c) == "calibrazione" and None not in (s100, s203, s400):
                ratios.append((date if c == "calibrazione" else f"{date} {c}", s203 / s100, s400 / s203))
    if not ratios:
        out.append(("Rapporti", "MANCA", "nessuna calibrazione con le tre patch OK"))
    else:
        worst = max(max(abs(r1 / EXPECTED_203_100 - 1), abs(r2 / EXPECTED_400_203 - 1)) for _, r1, r2 in ratios)
        detail = "; ".join(f"{d}: 203/100 = {r1:.3f}, 400/203 = {r2:.3f}" for d, r1, r2 in ratios)
        out.append(("Rapporti", "PASS" if worst <= RATIO_TOL else "FAIL",
                    f"{detail} (attesi {EXPECTED_203_100:.3f} e {EXPECTED_400_203:.3f} ± {RATIO_TOL:.0%})"))

    lo, hi = BANDING_TIMES_NS
    bands = [(e, b, per) for caps in days.values() for c in caps.values() for e, b, per in c.get("dng", [])
             if lo <= e <= hi]
    cvs = [p["cv"] for caps in days.values() for c in caps.values() for p in c["patches"]
           if p["reason"] == "OK" and p.get("cv") is not None]
    if not bands or not cvs:
        out.append(("Banding", "MANCA", f"DNG validi tra 0,1 e 2 ms: {len(bands)}; patch con CV: {len(cvs)}"))
    else:
        worst = max(bands, key=lambda x: x[1])
        # ADR 0012: il banding per righe si mostra e basta; decide il CV tra frame (S della finestra stabile o no).
        out.append(("Banding", "PASS" if max(cvs) < CV_MAX else "FAIL",
                    (f"CV massimo {max(cvs):.2%} (soglia {CV_MAX:.0%}); banding per righe massimo {worst[1]:.1%} a "
                     f"{worst[0] / 1e6:.3f} ms su {len(bands)} DNG, solo mostrato (ADR 0012), periodo mediano "
                     f"{np.median([x[2] for x in bands]):.0f} righe (frequenza PWM NON CALCOLATA: manca lo skew)")))

    locks = [(d, p["role"], p["window_pct"], p["locked"]) for d, caps in days.items() for c in caps.values()
             for p in c["patches"] if p["reason"] == "OK" and p.get("locked") is not None]
    if not locks:
        out.append(("Sfarfallio agganciato", "MANCA", "nessuna patch con gradini pieni sotto e sopra i 10 ms"))
    else:
        d, role, pct, worst = max(locks, key=lambda x: x[3])
        out.append(("Sfarfallio agganciato", "PASS" if worst <= LOCK_MAX else "FAIL",
                    (f"scarto massimo tra tempi corti e tempi ≥ 10 ms: {worst:.2%} ({d}, {role} {pct}%) "
                    f"su {len(locks)} patch (soglia {LOCK_MAX:.0%}; anche un offset δ sul tempo lo sposta)")))

    counts = [p["frames_3s"] for caps in days.values() for c in caps.values() for p in c["patches"]
              if p["reason"] == "OK"]
    if not counts:
        out.append(("Frame rate", "MANCA", "nessuna patch abbinata"))
    else:
        out.append(("Frame rate", "PASS" if min(counts) >= MIN_FRAMES_3S else "FAIL",
                    f"frame validi nei primi 3 s: minimo {min(counts)} (soglia {MIN_FRAMES_3S})"))

    sessions = {d: vals for d, caps in days.items()
                if (vals := [v for c, cap in caps.items()
                             if base(c) == "calibrazione" and (v := _s(cap, "anchor203")) is not None])}
    spreads = [(d, len(v), (max(v) - min(v)) / np.mean(v)) for d, v in sessions.items() if len(v) >= MIN_CALIBRATIONS]
    if not spreads:
        out.append(("Ripetibilità nella sessione", "MANCA",
                    f"nessuna sessione con almeno {MIN_CALIBRATIONS} calibrazioni OK di fila"))
    else:
        d, n, worst = max(spreads, key=lambda x: x[2])
        out.append(("Ripetibilità nella sessione", "PASS" if worst <= REPEAT_MAX else "FAIL",
                    (f"(max − min) / media di S_203 al massimo {worst:.2%} ({d}, {n} calibrazioni) "
                    f"su {len(spreads)} sessioni (soglia {REPEAT_MAX:.0%})")))

    means = [(d, float(np.mean(v))) for d, v in sorted(sessions.items())]
    if len(means) < 2:
        out.append(("Rimontaggio", "MANCA", "serve una seconda sessione dopo aver tolto e rimesso il telefono"))
    else:
        steps = "; ".join(f"{a} → {b}: {mb / ma - 1:+.1%}" for (a, ma), (b, mb) in itertools.pairwise(means))
        out.append(("Rimontaggio", "INFO", (f"S_203 tra sessioni: {steps} (solo informativo: per questo la "
                                           "calibrazione non si riusa, ADR 0010)")))
    return out


def exit_code(table):
    """0 se ogni domanda è PASS (le righe INFO non contano), altrimenti 1."""
    return 0 if all(result in ("PASS", "INFO") for _, result, _ in table) else 1


def validation_rows(days, phones):
    """Righe del CSV di docs/validation/: una per patch e tempo di esposizione; rapporti sulla S_203 del giorno."""
    rows = []
    for date, caps in days.items():
        s203 = _s(caps.get("calibrazione"), "anchor203")
        for video, cap in caps.items():
            for p in cap["patches"]:
                if p["reason"] != "OK":
                    continue
                for exposure, s in p["steps"].items():
                    ratio = s / s203 if s203 else None
                    rows.append([date, phones[date], TV, PICTURE_MODE, p["role"], p["window_pct"], exposure, repr(s),
                                 "" if ratio is None else repr(ratio),
                                 "" if ratio is None else repr(ratio * NITS_203), "", "", video])
    return rows


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder")
    parser.add_argument("--csv", help="file di validazione da scrivere, per esempio docs/validation/v0-AAAA-MM-GG.csv")
    args = parser.parse_args(argv)

    days, phones = {}, {}
    try:
        for day in sorted(p for p in Path(args.folder).iterdir() if re.fullmatch(SESSION_RE, p.name)):
            for video in sorted(c.name for c in day.iterdir() if base(c.name) in VIDEOS):
                seq_id = VIDEOS[base(video)]
                if (day / video / "frames.csv").exists():
                    head, cols = read_capture(day / video)
                    cap = analyze_capture(head, cols, seq_id)
                    valid = valid_frames(cols, float(head["iso_min"]))
                    cap["dng"] = []
                    for path in sorted((day / video).glob("*.dng")):
                        zone = tuple(int(v) for v in head["zone"].split(","))  # solo la v0 scrive DNG e zona
                        i = np.flatnonzero(cols["timestamp_ns"] == float(path.stem))
                        if len(i) and valid[i[0]] and cap["in_ok"][i[0]]:
                            cap["dng"].append((int(cols["exposure_ns"][i[0]]),
                                               *row_banding(dng_green_rows(path, zone))))
                    s203 = _s(cap, "anchor203")
                    if base(video) == "calibrazione" and s203:
                        cap["factor"] = nominal_factor(head, s203, float(np.mean(cols["white"] - cols["black_g"])))
                    days.setdefault(day.name, {})[video] = cap
                    phones[day.name] = head.get("phone", "")
    except (OSError, ValueError, KeyError) as err:
        print(f"analyze_dng: impossibile leggere le catture: {err!r}", file=sys.stderr)
        return 2
    if not days:
        print(f"analyze_dng: nessuna cattura in {args.folder} (attese <sessione>/<video>/frames.csv)", file=sys.stderr)
        return 2

    for date, caps in days.items():
        for video, cap in caps.items():
            print(f"{date} {video}: {cap['reason']}")
            segments = SEQUENCES[VIDEOS[base(video)]]["segments"]
            segs = {seg["role"] + str(seg["windowPct"]): seg["durationS"] for seg in segments}
            for p in cap["patches"]:
                extra = ""
                if "duration" in p:
                    extra = f"durata {p['duration']:.2f} s su {segs[p['role'] + str(p['window_pct'])]} s, "
                if "fill" in p:
                    flag = " (NON_RIEMPITA?)" if p["fill"] > FILL_MAX else ""
                    extra += f"scarto dei quadranti {p['fill']:.1%}{flag}, "
                if p.get("cv") is not None:
                    extra += f"CV {p['cv']:.2%}, "
                if p.get("a1") is not None:
                    extra += f"A1 {p['a1']:+.2%}, "
                if p.get("peak") is not None:
                    early = " NEL PRIMO SECONDO, escluso da S" if p["peak_early"] else ""
                    extra += f"picco {p['peak']:.0f} a {p['peak_t']:.2f} s{early}, "
                print(f"    {p['role']:12} {p['window_pct']:>3}%  {extra}S = {p['s']:.0f}, "
                      f"validi nei primi 3 s: {p['frames_3s']}, {p['reason']}")
            zone = cap["zone"]
            print("    zona valida: " + ", ".join(
                f"{name} {'dati insufficienti' if v is None else f'{v:.1f}×'}"
                for name, v in (("col pixel più luminoso", zone["first_pixel"]), ("con lo 0,1% saturo", zone["sat_rule"])))
                + f" (il design chiede ≥ {ZONE_WIDTH_MIN:.0f}×)")
            if "factor" in cap:
                print(f"    fattore tra tempo vero e stima nominale: {cap['factor']:.2f} (STIMATO; serve solo a scegliere i tempi)")
    print("\nDomande di G1 (rapporti MISURATI; nessun numero qui è in nits):")
    table = verdicts(days)
    for question, result, detail in table:
        print(f"  {result:5}  {question}: {detail}")

    if args.csv:
        lines = ["# schemaVersion=1", ",".join(VALIDATION_COLUMNS)]
        lines += [",".join(map(str, r)) for r in validation_rows(days, phones)]
        Path(args.csv).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        print(f"\nScritto {args.csv}")
    return exit_code(table)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # la console di Windows non stampa ≥ e − con la codifica di sistema
    try:
        code = main(sys.argv[1:])
    except Exception:  # un errore imprevisto è "impossibile eseguire" (2), mai un FAIL (1)
        logging.getLogger("analyze_dng").exception("errore imprevisto")
        code = 2
    sys.exit(code)
