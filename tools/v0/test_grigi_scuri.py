"""Test di grigi_scuri.py (ADR 0043) su catture finte: la TV segue una legge di potenza e ogni frame integra la luce."""
import json
import re
from pathlib import Path

import grigi_scuri as g
import numpy as np
import pytest

EXPOSURES = [0.008333, 0.033333, 0.133333, 0.533333]
PERIODS = [0.0675, 0.0675, 0.1400, 0.5400]


def write(folder, white, gamma=2.2, glare=0.0002, skip=None, bend=1.0, phase=0.0):
    """glare: luce del nero, sommata a tutto. bend: errore di linearità della posa più lunga. skip: segmento saltato."""
    segs = [(s["durationS"], white * (((s["code"] - 64) / 876) ** gamma + glare)) for i, s in enumerate(g.SEQ["segments"]) if i != skip]
    parts = [(10, 0.0), (5.0, white * 0.2), (2.0, 0.0), (5.0, 0.0), *segs, (12, 0.0)]
    light = np.concatenate([np.full(round(d * 1000), s) for d, s in parts])
    total = np.concatenate([[0.0], np.cumsum(light) / 1000])
    grid = np.arange(len(total)) / 1000
    rng = np.random.default_rng(1)
    rows, t, i = ["# iso_min=100", "# aperture=1.6", "timestamp_ns,exposure_ns,iso,focus,aperture,black_g,white,mean_g1,mean_g2,sat_frac"], phase, 0
    while t + 0.54 < grid[-1]:
        e = EXPOSURES[i % 4]
        dn = np.diff(np.interp([t, t + e], grid, total))[0] * (bend if i % 4 == 3 else 1) + 0.04 * rng.standard_normal()
        x = min(64 + dn, 1023)
        rows.append(f"{round(1e12 + t * 1e9)},{round(e * 1e9)},100,10,1.6,64,1023,{x},{x},{0.5 if x - 64 > 0.8 * 959 else 0.0}")
        t += PERIODS[i % 4]
        i += 1
    folder.mkdir()
    (folder / "frames.csv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    return folder


# bianco in DN/s: il 10% arriva a circa il 3,5% (Film) e il 6,3% (Gioco) del fondo scala a 533 ms
@pytest.mark.parametrize("white", [10000.0, 18000.0])
@pytest.mark.parametrize("phase", [0.0, 0.2, 0.45, 0.7])
def test_il_10_per_cento_ha_una_gamma_il_5_no(tmp_path, white, phase):
    patches = g.analyze(write(tmp_path / "c", white, glare=0.0, phase=phase))
    assert not isinstance(patches, str), patches
    lines = g.report(patches)
    assert "10%: gamma 2.2" in lines[3] or "10%: gamma 2.19" in lines[3], lines
    assert lines[4].startswith("5%:") and "STIMATO" in lines[4] and "gamma 2" not in lines[4]


def test_la_luce_del_nero_si_vede_nei_numeri(tmp_path):
    lines = g.report(g.analyze(write(tmp_path / "c", 18000.0, glare=0.0005)))
    assert lines[0] == "nero / bianco 0.050% (STIMATO)"
    # a mano, con V = 88/876 e 44/876: 0,0005 / (V^2,2 + 0,0005) = 7,3% e 26,7%; sotto la zona valida il rumore pesa di più
    share = [float(re.search(r"il nero è il (\d+)%", x)[1]) for x in lines[3:5]]
    assert share == pytest.approx([7.3, 26.7], abs=1)


def test_catture_da_rifare(tmp_path, capsys):
    skipped = write(tmp_path / "salto", 18000.0, skip=4)
    assert g.main([str(skipped)]) == 1
    assert "SINCRONIA_PERSA" in capsys.readouterr().out
    assert "non lineare tra 133 e 533 ms" in g.analyze(write(tmp_path / "storta", 18000.0, bend=0.95))


def test_manifest_coerente():
    """Stessi codici e stesso sfondo del video 12 dove i livelli sono gli stessi."""
    video12 = {s["code"]: s["surroundCode"] for s in g.a.SEQUENCES[12]["segments"]}
    mine = {s["code"]: s["surroundCode"] for s in g.SEQ["segments"]}
    assert [c for c in mine if c not in video12] == [152, 108]  # 10% e 5%
    assert all(video12[c] == s for c, s in mine.items() if c in video12)
    text = (Path(g.__file__).parent / "grigi-scuri.json").read_text(encoding="utf-8")
    assert json.loads(text)["preamble"]["startS"] == g.START_S
