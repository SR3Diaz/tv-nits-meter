"""Quanto è solida una gamma SDR già misurata: righe INFO per ogni cattura dei video 4 e 12. Nessuna soglia, nessun esito.

Uso: python tools/v0/gamma_info.py out/m5b-saturazione-gamma [altre cartelle]

Per ogni cattura: gamma media nei quattro quadranti della zona di misura (nell'ordine del sensore: alto a sinistra, alto a
destra, basso a sinistra, basso a destra), nero / bianco, assestamento di ogni grigio (seconda metà contro prima metà),
quanti grigi ci sono nella media, e la gamma che si avrebbe partendo dal secondo 3 invece che dal secondo 1.
Sono rapporti MISURATI. Il nero comprende alone, riflessi e nero della TV: non si sa quanto pesi ciascuno."""
import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import analyze_dng as a
import m5b_passo2 as m

ON_S = {4: 1 / m.K_FILM_PASSO2, 12: m.ON_NITS / m.K_FILM_PASSO2}  # come m5b_passo2.main
LATE_S = 3.0
H264_MEAN, H264_GREY = 0.02, 0.05  # ADR 0042: media (come C1) e ognuno degli otto grigi, 90% compreso
REFERENCES = {"2.2": lambda v: v**2.2, "2.4": lambda v: v**2.4,
              "sRGB": lambda v: v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4}  # IEC 61966-2-1


def volts(p):
    return (p["seg"]["code"] - 64) / 876


def mean_gamma(patches):
    """(gamma media, quanti grigi) sui grigi con un numero; (nan, 0) se non ce ne sono."""
    ok = [p for p in patches if np.isfinite(p.get("gamma", np.nan))]
    return (m.gamma_fit(np.array([p["ratio"] for p in ok]), np.array([volts(p) for p in ok])) if ok else np.nan), len(ok)


def quad_patches(cap):
    """Patch con rapporti e gamma di ogni quadrante: stessi frame e stessa formula della zona intera, ma sul verde di un
    quadrante solo. L'ombreggiatura dell'obiettivo è uguale per bianco e grigio, quindi nel rapporto si annulla. None senza
    quadranti."""
    c = cap["cols"]
    if "quad1" not in c:
        return None
    out = []
    for k in range(1, 5):
        s = (c[f"quad{k}"] - c["black_g"]) / (c["exposure_ns"] / 1e9)
        ps = [{"seg": p["seg"], "s": float(s[p["used"]].mean()) if len(p["used"]) else np.nan, "s_long": np.nan} for p in cap["patches"]]
        m.add_gamma(ps)
        out.append(ps)
    return out


def quad_gammas(cap):
    """Gamma media di ogni quadrante; None senza quadranti."""
    quads = quad_patches(cap)
    return quads and [mean_gamma(ps)[0] for ps in quads]


def gaps(cap, reference):
    """{codice: (scarto dal riferimento, minimo e massimo nei quattro quadranti)}, positivo se più chiaro (ADR 0039)."""
    quads = quad_patches(cap)
    out = {}
    for i, p in enumerate(cap["patches"]):
        if quads and np.isfinite(p.get("gamma", np.nan)):
            each = [ps[i]["ratio"] / REFERENCES[reference](volts(p)) - 1 for ps in quads]
            out[p["seg"]["code"]] = (float(p["ratio"] / REFERENCES[reference](volts(p)) - 1), float(min(each)), float(max(each)))
    return out


def black_white(cap):
    """Luce col nero sullo schermo divisa per il bianco: la patch nera del video 12, il nero tra le patch nel video 4."""
    if patch := [p["ratio_info"] for p in cap["patches"] if "ratio_info" in p]:
        return patch[0]
    whites = [p["s"] for p in cap["patches"] if p["seg"]["role"] == "gammaWhite"]
    return float(cap["black"].mean() / np.nanmean(whites)) if len(cap["black"]) and np.isfinite(whites).any() else np.nan


def settling(cap):
    """{codice: seconda metà / prima metà − 1} dei grigi con un numero."""
    s, _ = a.frame_signal(cap["cols"])
    return {p["seg"]["code"]: m.halves(cap["t"], s, p["used"]) for p in cap["patches"]
            if p["seg"]["role"] == "gammaGrey" and np.isfinite(p["s"])}


def lines(cap):
    """Righe INFO di una cattura già passata da add_gamma."""
    mean, n = mean_gamma(cap["patches"])
    greys = sum(p["seg"]["role"] == "gammaGrey" for p in cap["patches"])
    out = [f"gamma media {mean:.3f} su {n} grigi di {greys}" + ("" if n == greys else ": si confronta solo con medie sugli stessi grigi")
           if n else "gamma media: nessun grigio con un numero rispetto al bianco"]
    quads = quad_gammas(cap)
    if quads and np.isfinite(quads).all():
        out.append(f"quadranti {'  '.join(f'{q:.3f}' for q in quads)} (differenza {max(quads) - min(quads):.3f})")
    dark = black_white(cap)
    out.append(f"nero / bianco {dark:.3%}" if np.isfinite(dark) else "nero / bianco: manca il nero o il bianco")
    out.append("assestamento " + ("  ".join(f"{(k - 64) / 876:.0%} {d:+.1%}" for k, d in settling(cap).items()) or "nessun grigio leggibile"))
    return out


def video_id(folder):
    """ID del video dal preambolo, None se non si legge."""
    a.ON_S = ON_S[12]
    _, c = a.read_capture(folder)
    pre = a.read_preamble(*a.lit_tracts(c))
    return pre and pre[0]


def load(folder, vid, settle_s=a.SETTLE_S):
    cap = m.analyze(folder, vid, ON_S[vid], settle_s)
    m.add_gamma(cap["patches"])
    return cap


def differences(one, two):
    """[(grigio in percento, gamma nella prima, gamma nella seconda)] sui grigi letti in tutte e due, per posizione: le due
    versioni del video 12 hanno codici diversi per lo stesso grigio (ADR 0042)."""
    greys = [[p for p in cap["patches"] if p["seg"]["role"] == "gammaGrey"] for cap in (one, two)]
    return [(round(volts(p) * 100), p["gamma"], q["gamma"]) for p, q in zip(*greys, strict=True) if np.isfinite([p["gamma"], q["gamma"]]).all()]


def confront(folders):
    """Video 12 versione 1 contro versione 2, con i limiti dell'ADR 0042. Uscita: 0 PASS, 1 FAIL."""
    one, two = (load(f, 12) for f in folders)
    rows = differences(one, two)
    if not rows:
        print("nessun grigio in comune")
        return 1
    for pct, x, y in rows:
        print(f"{pct}%  {x:.3f}  {y:.3f}  {y - x:+.3f}")
    codes = {round(volts(p) * 100) for cap in (one, two) for p in cap["patches"] if p["seg"]["role"] == "gammaGrey"} - {r[0] for r in rows}
    fit = [mean_gamma([p for p in cap["patches"] if p["seg"]["role"] == "gammaGrey" and round(volts(p) * 100) not in codes])[0] for cap in (one, two)]
    worst = max(abs(y - x) for _, x, y in rows)
    ok = abs(fit[1] - fit[0]) <= H264_MEAN and worst <= H264_GREY and len(rows) == 8
    print(f"media {fit[0]:.3f} e {fit[1]:.3f}, differenza {fit[1] - fit[0]:+.3f} (max {H264_MEAN}); grigio peggiore {worst:.3f} (max {H264_GREY}); "
          f"grigi {len(rows)} di 8\nESITO: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folders", type=Path, nargs="+")
    ap.add_argument("--confronta", action="store_true", help="due catture: video 12 HEVC, poi H.264 (ADR 0042)")
    args = ap.parse_args(argv)
    if args.confronta:
        if len(args.folders) != 2:
            ap.error("--confronta vuole due cartelle")
        return confront(args.folders)
    found = sorted({p.parent for f in args.folders for p in f.rglob("frames.csv")})
    assert found, "nessuna cattura"
    for folder in found:
        vid = video_id(folder)
        if vid not in ON_S:
            print(f"\n{folder}: saltata, {'preambolo non letto' if vid is None else f'video {vid}, non ha la scala della gamma'}")
            continue
        cap = load(folder, vid)
        print(f"\n{folder}: video {vid}")
        for text in lines(cap):
            print(f"   INFO {text}")
        late, n = mean_gamma(load(folder, vid, LATE_S)["patches"])
        mean, n1 = mean_gamma(cap["patches"])
        print(f"   INFO dal secondo {LATE_S:.0f}: gamma media {late:.3f} su {n} grigi ({late - mean:+.3f})"
              + ("" if n == n1 else ", grigi diversi: non si confronta"))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
