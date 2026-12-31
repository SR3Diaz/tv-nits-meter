"""Perché la gamma cambia da un punto all'altro della zona di misura (ADR 0035): inclinazione del telefono o schermo?

Uso, anche a metà serata: python tools/v0/letture_migliori.py out/letture-migliori

Cartelle, in ordine: normale-1, rimontato, ruotato (180 gradi), inclinato (un bordo lungo 10 mm più vicino), lontano (5 cm
invece di 2), normale-2. Video 12, impostazioni mai cambiate. La regola è dell'ADR 0035, scritta prima delle catture. Sono
rapporti MISURATI; che il telefono fosse davvero inclinato o a 5 cm lo sa solo chi lo ha misurato col righello."""
import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import gamma_info as g
import m5b_passo2 as m

NAMES = ("normale-1", "rimontato", "ruotato", "inclinato", "lontano", "normale-2")
NORMAL = ("normale-1", "rimontato", "normale-2")
FAR_TIMES = 5 / 2  # distanze dell'ADR: se conta il punto dello schermo, la differenza cresce in proporzione


def split(quads):
    """Differenza di gamma tra le due metà della zona, nel verso del sensore: (alto − basso, sinistra − destra)."""
    q = np.asarray(quads)
    return np.array([q[0] + q[1] - q[2] - q[3], q[0] + q[2] - q[1] - q[3]]) / 2


def verdicts(caps):
    """Righe (prova, esito, testo). caps: {nome: (gamma media, gamma dei quattro quadranti)}."""
    if not set(NORMAL) <= caps.keys():
        return [("ESITO", "MANCA", "servono normale-1, rimontato e normale-2")]
    means = [caps[n][0] for n in NORMAL]
    normal = np.array([split(caps[n][1]) for n in NORMAL])
    n0, spread = normal.mean(axis=0), float(np.ptp(normal, axis=0).max())
    limit, axis = max(m.C1_MAX, spread), int(np.argmax(np.abs(n0)))
    base = abs(n0[axis])
    along = lambda n: float(split(caps[n][1])[axis] * np.sign(n0[axis]))  # positivo: stesso verso del montaggio normale
    steady = float(np.ptp(means)) <= m.C1_MAX
    out = [("TV", "FERMA" if steady else "CAMBIATA", f"gamma media dei tre montaggi normali entro {np.ptp(means):.3f} (max {m.C1_MAX})"),
           ("BASE", "INFO", f"differenza tra le due metà {base:.3f}, cambia di {spread:.3f} rimontando; un cambio conta oltre {limit:.3f}")]
    tilt = far = None
    if "ruotato" in caps:
        x = along("ruotato")
        same, flipped = abs(x - base) <= limit, abs(x + base) <= limit
        out.append(("RUOTATO", "NON DECIDE" if same == flipped else "SEGUE IL TELEFONO" if same else "SEGUE LO SCHERMO", f"differenza {x:+.3f} contro {base:+.3f}"))
    if "inclinato" in caps:
        move = float(np.max(np.abs(split(caps["inclinato"][1]) - n0)))
        tilt = move > limit
        out.append(("INCLINATO", "CONTA" if tilt else "NON CONTA", f"la differenza si sposta di {move:.3f}"))
    if "lontano" in caps:
        grow, expected = along("lontano") - base, (FAR_TIMES - 1) * base
        far = "NON DECIDE" if expected <= limit or grow < -limit else "CRESCE" if grow > limit else "NON CRESCE"
        out.append(("LONTANO", far, f"la differenza cambia di {grow:+.3f}; se contasse lo schermo sarebbe circa {expected:+.3f}"))
    if tilt is None or far is None:
        return [*out, ("ESITO", "MANCA", "servono inclinato e lontano")]
    result = {(True, "NON CRESCE"): "INCLINAZIONE", (False, "CRESCE"): "SCHERMO", (True, "CRESCE"): "TUTTE E DUE"}.get((tilt, far))
    return [*out, ("ESITO", result if result and steady else "NON SI CAPISCE", "")]


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", type=Path)
    args = ap.parse_args(argv)
    found = {p.parent.name for p in args.folder.glob("*/frames.csv")}
    assert found and found <= set(NAMES), f"{args.folder}: cartelle non riconosciute o nessuna cattura {sorted(found - set(NAMES))}"
    caps, first = {}, None
    for n in (n for n in NAMES if n in found):
        try:
            cap = g.load(args.folder / n, 12)
        except AssertionError as why:
            print(f"{n}: DA RIFARE {why}")
            continue
        mean, count = g.mean_gamma(cap["patches"])
        quads = g.quad_gammas(cap)
        good = cap["lost"] is None and count == 8 and np.isfinite(quads).all()
        print(f"{n}: {'MISURATA' if good else 'DA RIFARE, mancano patch o grigi'}")
        for text in g.lines(cap):
            print(f"   INFO {text}")
        white = np.nanmean([p["s"] for p in cap["patches"] if p["seg"]["role"] == "gammaWhite"])
        first = first or white
        print(f"   INFO luce del bianco: {white / first:.1%} di quella della prima cattura")
        if good:
            caps[n] = mean, quads
    for name, result, text in verdicts(caps):
        print(f"{name}: {result} {text}")
    if missing := [n for n in NAMES if n not in found]:
        print(f"ancora da fare, in ordine: {', '.join(missing)}")


if __name__ == "__main__":
    main(sys.argv[1:])
