"""Test di sfondi.py su catture finte, scritti prima delle catture (ADR 0062)."""
import json
import shutil

import numpy as np
import pytest
import sfondi as g
import test_m5b_saturazione as sdr
import test_m5b_saturazione_hdr as hdr

UP = [0.0, 0.0102, 0.1017, 0.5014, 2.005, 4.9908]


def blocks(shares, effect=0.6, last=1.0):
    """Luce a 10, 50 e 203 nits; shares: quota a 0,01, 0,1, 0,5 e 2 nits, uguale in salita e discesa; last: ultimo blocco nero / primo."""
    curve = np.array([0, *shares, 1, *shares[::-1], 0], float)
    out = {n: n * k * (1 + effect * curve) for n, k in ((g.DARK, 1.0), (g.MID, 0.8), (g.WHITE, 0.9))}
    for x in out.values():
        x[-1] *= last
    return out


def result(*args, **kw):
    return g.verdicts(blocks(*args, **kw))[-1][1]


def test_il_manifest_cambia_solo_lo_sfondo():
    segs = g.SEQ["segments"]
    assert (g.SEQ["id"], g.SEQ["version"], len(segs)) == (0, 9, 34) and g.AROUND == [*UP, *UP[-2::-1]]
    assert segs[0]["role"] == "peakSettle" and all(s["nits"] == g.LEVELS[i % 3] for i, s in enumerate(segs[1:]))
    assert all(s["surroundNits"] == g.AROUND[i // 3] for i, s in enumerate(segs[1:]))
    assert {g.SNAP_AT, g.GROW_AT} <= {*g.AROUND}
    others = [s for f in g.two.HERE.glob("*.json") if f.name != "sfondi-hdr.json" for s in json.loads(f.read_text(encoding="utf-8"))["sequences"]]
    assert not [s["file"] for s in others if (s.get("id"), s.get("version")) == (0, 9)]


@pytest.mark.parametrize("shares, wanted", [
    ((0.1, 0.71, 0.9, 1.0), "SCATTA APPENA NON È NERO"),
    ((0.1, 0.69, 0.9, 1.0), "INTERMEDIO"),
    ((0.0, 0.1, 0.51, 0.9), "INTERMEDIO"),
    ((0.0, 0.1, 0.49, 0.9), "CRESCE CON LO SFONDO"),
    ((0.0, 0.8, 0.3, 0.9), "INTERMEDIO"),  # tutte e due le regole insieme: non è né l'uno né l'altro
])
def test_le_tre_risposte(shares, wanted):
    assert result(shares) == wanted


def test_la_quota_e_la_media_di_salita_e_discesa():
    light = blocks((0.0, 0.5, 0.9, 1.0))
    light[g.DARK][-3] = g.DARK * (1 + 0.6 * 0.92)  # 0,1 nits in discesa: 0,92; la media è 0,71
    assert g.shares(light)[1][g.SNAP_AT] == pytest.approx(0.71) and g.verdicts(light)[-1][1] == "SCATTA APPENA NON È NERO"
    assert g.shares(light)[0] == pytest.approx(0.6)


def test_valida_solo_se_il_nero_torna_entro_il_5_per_cento():
    assert [result((0, 0.1, 0.3, 0.8), last=x) for x in (0.951, 1.049)] == ["CRESCE CON LO SFONDO"] * 2
    assert [result((0, 0.1, 0.3, 0.8), last=x) for x in (0.949, 1.051)] == ["NESSUN VERDETTO"] * 2
    for level in g.LEVELS:  # basta uno dei tre livelli
        light = blocks((0, 0.1, 0.3, 0.8))
        light[level][-1] *= 1.06
        assert g.verdicts(light)[0][1] == "FAIL" and g.verdicts(light)[-1][1] == "NESSUN VERDETTO"


def test_effetto_sotto_il_20_per_cento():
    assert g.verdicts(blocks((0, 1, 1, 1), effect=0.19))[1][1] == "NON RIPRODOTTO"
    assert result((0, 1, 1, 1), effect=0.19) == "NESSUN VERDETTO" and result((0, 1, 1, 1), effect=0.21) == "SCATTA APPENA NON È NERO"


def test_blocco_non_leggibile():
    light = blocks((0, 0.1, 0.3, 0.8))
    light[g.MID][4] = np.nan
    assert g.verdicts(light) == [("LETTURA", "DA RIFARE", "non leggibili: 50 nits, blocco 5")]


@pytest.mark.parametrize("effects, wanted", [
    ((0.56, 0.61, 0.655), "non cambiano"),
    ((0.56, 0.67, 0.68), "cambia con ST.2084"),
    ((0.56, 0.57, 0.40), "cambia con Contrasto"),
    ((0.50, 0.65, 0.40), "cambia con ST.2084 e Contrasto"),
    ((0.50, 0.56, 0.62), "cambia con ST.2084 e Contrasto insieme"),  # nessuno dei due da solo supera 10 punti
])
def test_confronto_tra_le_tre_in_alto(effects, wanted):
    lights = {n: blocks((0, 0.5, 0.8, 1), effect=e) for n, e in zip(g.HIGH, effects)}
    assert g.compare(lights)[1].endswith(wanted) or (wanted == "non cambiano" and wanted in g.compare(lights)[1])
    lights[g.HIGH[1]] = blocks((0, 0.5, 0.8, 1), last=1.06)
    assert g.compare(lights)[1:] == ("NON SI FA", "non valide: alto-st-3")


def shoot(folder, light, slow=0.0, name=None):
    """Cattura finta: ogni blocco ha la sua luce; slow: quanto cresce la luce a metà di ogni tratto."""
    parts, colour = hdr.preamble(0, 9), hdr.WHITE * sdr.SENSOR.sum(axis=1) / 203.703
    for i, s in enumerate(g.SEQ["segments"]):
        x = colour * (s["nits"] if i == 0 else light[s["nits"]][(i - 1) // 3])
        parts += [(s["durationS"] / 2, x), (s["durationS"] / 2, x * (1 + slow))]
    sdr.write(folder, [*parts, (9, 0.0)])
    (folder / "video.txt").write_text(name or g.SEQ["file"], encoding="utf-8")


def test_dall_inizio_alla_fine(tmp_path, capsys):
    dim, slow = 0.35, 0.04  # luce di Basso su nero a 10 nits, circa 330 DN/s
    basso = {n: x * (dim if n < 20 else 0.8) for n, x in blocks((0.0, 0.9, 1.0, 1.0)).items()}
    shoot(tmp_path / "basso", basso, slow)
    g.main([str(tmp_path)])
    assert capsys.readouterr().out == "basso: buona\n" + "".join(f"{n}: MANCA\n" for n in g.HIGH)  # niente numeri prima della fine
    shoot(tmp_path / "alto-st-2", blocks((0.0, 0.1, 0.3, 0.8)))
    for name in g.HIGH[1:]:
        shutil.copytree(tmp_path / "alto-st-2", tmp_path / name)
    light, drift = g.read(tmp_path / "basso")
    for n in g.LEVELS:  # i blocchi restano separati, anche con la stessa luce nominale
        assert len(light[n]) == 11 and light[n] / light[n][0] == pytest.approx(basso[n] / basso[n][0], rel=0.01)
    assert drift[g.WHITE] == pytest.approx(np.full(11, slow), abs=0.012) and np.abs(g.read(tmp_path / "alto-st-2")[1][g.WHITE]).max() < 0.003
    g.main([str(tmp_path)])
    text = capsys.readouterr().out
    assert "BASSO, SFONDO: SCATTA APPENA NON È NERO" in text and text.count("SFONDO: CRESCE CON LO SFONDO") == 3 and "non cambiano l'effetto" in text
    (tmp_path / "altra").mkdir()
    with pytest.raises(AssertionError, match="non previste"):
        g.main([str(tmp_path)])


def test_rifiuta_il_video_sbagliato(tmp_path, capsys):
    shoot(tmp_path / "basso", blocks((0, 0, 0, 0)), name="f2-cinque-1000-nits.mp4")
    g.main([str(tmp_path)])
    assert "basso: DA RIFARE" in capsys.readouterr().out
