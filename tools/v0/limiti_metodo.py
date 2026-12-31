"""Numeri citati nei limiti del README e in docs/validation/limiti-del-metodo.md, rifatti dalle catture vere del video 12.
Solo INFO: nessuna soglia, nessun esito.

Uso: python tools/v0/limiti_metodo.py out

MISURATO: grigio al 90% letto con i tempi dell'app e con il solo tempo di 8,33 ms; giudizi "più chiaro / più scuro" con
uno scarto piccolo. CALCOLATO: telefono poco fuori posto, LCD con il nero alto, angolo sul pannello VA."""
import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import analyze_dng as a
import attesi_core
import gamma_info as g
import m5b_passo2 as m

MANIFEST = Path(__file__).parents[2] / "patterns/manifest.json"
HALF = (0.1, 0.1875)  # mezza zona di misura in larghezze del sensore: 20% × 50% di un RAW 4:3
VA_SERIES = {  # stesse impostazioni in ogni serie, inclinazioni diverse
    "28 dicembre": ["st-basso/inclinazione", "st-basso-scartate/inclinazione-1", "st-basso-scartate/inclinazione-2",
                    "st-basso-scartate/inclinazione-3", "prove-finali/ombre0", "prove-finali/contrasto-40"],
    "26 dicembre": ["luminosita-30/l25", "luminosita-30-scartate/l25-alto-basso", "luminosita-30-scartate/l25-inclinato"],
}


def light(code, gamma=2.2):
    return ((code - 64) / 876) ** gamma


def off_centre(outside, gamma=2.2):
    """Un lato lungo della zona cade fuori dal rettangolo per la frazione [outside]: (gamma media, luce del 20% in più,
    nero / bianco, riempimento peggiore). Il nero della patch nera vale zero; lo sfondo è quello del video 12."""
    seq = next(s for s in json.loads(MANIFEST.read_text(encoding="utf-8"))["sequences"] if s["id"] == 12)["segments"]
    around = {s["role"]: light(s["surroundCode"], gamma) for s in seq}
    greys = [s for s in seq if s["role"] == "gammaGrey"]
    v = np.array([(s["code"] - 64) / 876 for s in greys])
    white = lambda out: 1 - out + out * around["gammaWhite"]
    ratio = np.array([(1 - outside) * x**gamma + outside * light(s["surroundCode"], gamma) for x, s in zip(v, greys, strict=True)]) / white(outside)
    quads = np.array([white(2 * outside), white(2 * outside), 1, 1])
    fill = np.abs(quads / quads.mean() - 1).max()
    return m.gamma_fit(ratio, v), ratio[-1] / v[-1] ** gamma - 1, outside * around["gammaBlack"] / white(outside), fill


def bt1886(v, black):
    """ITU-R BT.1886, luce relativa al bianco, con il nero [black] in frazione del bianco."""
    b = black ** (1 / 2.4)
    return (np.maximum(v * (1 - b) + b, 0)) ** 2.4


def straight_error(quads):
    """Quanto cambia un valore anche a telefono dritto se la luce cambia con il quadrato dell'angolo. [quads]: una riga
    per cattura con i quattro quadranti. y = y0 − k·(T² + zona), quindi pendenza dei quadranti e media danno k."""
    q = np.asarray(quads)
    dx = (q[:, 1] + q[:, 3] - q[:, 0] - q[:, 2]) / 2 / HALF[0]
    dy = (q[:, 2] + q[:, 3] - q[:, 0] - q[:, 1]) / 2 / HALF[1]
    slope = np.polyfit(dx**2 + dy**2, q.mean(axis=1), 1)[0]
    return (HALF[0] ** 2 + HALF[1] ** 2) / 3 / (4 * slope)


def read(folder):
    try:
        if attesi_core.from_app(folder) or g.video_id(folder) != 12:
            return None
        cap = g.load(folder, 12)
    except (AssertionError, ValueError):
        return None
    s, _ = a.frame_signal(cap["cols"])
    ms = np.round(cap["cols"]["exposure_ns"] / 1e6)
    greys = [i for i, p in enumerate(cap["patches"]) if p["seg"]["role"] == "gammaGrey"]
    i = greys[0]
    at8 = [s[[k for k in p["used"] if ms[k] == 8]].mean() if 8 in ms[p["used"]] else np.nan for p in cap["patches"][i - 1:i + 2]]
    top = cap["patches"][i]
    judged = [abs(gap) for ref in g.REFERENCES for gap, low, high in g.gaps(cap, ref).values() if low > 0 or high < 0]
    quads = g.quad_patches(cap)
    return {
        "90%": top.get("gamma", np.nan), "90% a 8 ms": m.gamma_point(at8[1] / np.mean([at8[0], at8[2]]), g.volts(top)), "giudizi": judged,
        "quadranti": [g.mean_gamma(ps)[0] for ps in quads] if quads else None,
        "quadranti 20%": [np.log(ps[greys[-1]].get("ratio", np.nan)) for ps in quads] if quads else None,
    }


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("root", type=Path)
    root = ap.parse_args(argv).root
    # le copie scaricate dal telefono sono doppioni
    folders = sorted(p.parent for p in root.rglob("frames.csv") if "telefono-" not in p.as_posix())
    with ProcessPoolExecutor(6) as pool:
        caps = {f.relative_to(root).as_posix(): c for f, c in zip(folders, pool.map(read, folders), strict=True) if c}
    print(f"MISURATO, {len(caps)} catture")
    judged = np.array([x for c in caps.values() for x in c["giudizi"]])
    print(f"  giudizi 'più chiaro / più scuro': {len(judged)}, sotto l'1% {(judged < 0.01).sum()}, sotto il 2% {(judged < 0.02).sum()}")
    for name in ("luminosita-30/l25", "luminosita-30/l30", "h264/hevc", "h264/h264", "h264-ripetizione/h264"):
        print(f"  {name}: 90% {caps[name]['90%']:.3f}, solo 8 ms {caps[name]['90% a 8 ms']:.3f}")
    print("CALCOLATO")
    print(f"  90%: l'1% di luce vale {m.gamma_point(1 / 1.01, 788 / 876):.3f} di gamma")
    for out in (0.005, 0.01, 0.02, 0.03, 0.035, 0.04):
        mean, dark, black, fill = off_centre(out)
        print(f"  fuori {out:.1%}: media {mean:.3f} (vera 2,2), 20% {dark:+.0%} di luce, nero / bianco {black:.2%}, riempimento {fill:.2%}")
    v = np.arange(9, 1, -1) / 10
    for black in (0.0002, 0.0011, 0.00146):
        print(f"  LCD perfetta BT.1886 con nero {black:.3%}: media {m.gamma_fit(bt1886(v, black), v):.3f}")
    for name, series in VA_SERIES.items():
        mean = [caps[c]["quadranti"] for c in series]
        each = [straight_error(mean[:i] + mean[i + 1:]) for i in range(len(mean))] if len(mean) > 3 else []
        print(f"  angolo, {name}: media {straight_error(mean):+.3f}{f' (da {max(each):+.3f} a {min(each):+.3f} togliendone una)' if each else ''}, "
              f"20% {np.exp(-straight_error([[-x for x in caps[c]['quadranti 20%']] for c in series])) - 1:+.1%} di luce")


if __name__ == "__main__":
    main(sys.argv[1:])
