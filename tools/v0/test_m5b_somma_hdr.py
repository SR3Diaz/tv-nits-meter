"""Test di m5b_somma_hdr.py su catture finte, scritti prima delle catture a 23, 27 e 25 ripetuta (ADR 0030, sezione 3d)."""
import m5b_somma_hdr as m
import numpy as np
import pytest
import test_m5b_saturazione as sdr
from colour import RGB_COLOURSPACES, matrix_RGB_to_RGB
from test_m5b_saturazione_hdr import cap, video

MATRIX = sdr.SENSOR @ matrix_RGB_to_RGB(RGB_COLOURSPACES["ITU-R BT.709"], RGB_COLOURSPACES["ITU-R BT.2020"], None)
CLICK = 0.03


def outcome(best=25.0, click=CLICK, first=0.0, **change):
    """best: il Colore a cui la TV finta è fedele. first: di quanto la prima cattura a 25 è diversa dalla ripetuta."""
    games = {n: cap(1 + (n - best) * click) for n in (23, 27, 25)}
    before = cap(1 + (25 - best) * click, shift=first)
    for hue, gain in change.items():
        for c in (before, *games.values()):
            c["patches"][(hue, 100)]["x"] = c["patches"][(hue, 100)]["x"] * gain
    return {n: (r, t) for n, r, t in m.verdicts(before, games, MATRIX)}


def test_tv_fedele():
    c = cap()
    assert np.mean(m.total(c)) == pytest.approx(1, abs=0.01)
    for sat in (100, 50):
        assert list(m.lights(c, MATRIX, sat).values()) == pytest.approx([1] * 6, abs=0.03)


def test_25_coerente_solo_se_e_il_piu_vicino():
    got = outcome()
    assert [got[k][0] for k in ("S1", "S3", "VALIDA", "ESITO")] == ["PASS", "PASS", "PASS", "25 COERENTE"]
    assert m.crossing({23: 0.9, 25: 1.0, 27: 1.1}) == 25 and m.crossing({23: 1.1, 25: 1.2, 27: 1.3}) is None
    assert "a Colore 24.9" in got["SOMMA 1"][1] and "colore giusto" not in got["ESITO"][1]
    for best in (23, 27):
        got = outcome(best)
        assert got["VALIDA"][0] == "PASS" and got["ESITO"][0] == "NESSUNA SCELTA" and f"Colore {best};" in got["ESITO"][1]


def test_prova_non_valida():
    assert outcome(click=0.002)["VALIDA"][0] == "FAIL"  # Colore quasi non agisce
    assert outcome(click=-CLICK)["ESITO"][0] == "NESSUNA SCELTA"
    assert outcome(first=0.008)["VALIDA"][0] == "FAIL"  # 0,024 sulla somma di tre patch
    assert outcome(first=0.006)["VALIDA"][0] == "PASS"


def test_s3_usa_la_distanza_tra_le_due_a_25(monkeypatch):
    assert "le due a 25 distano 0.0104" in outcome(first=0.006)["S3"][1]
    monkeypatch.setattr(m.p, "S3_TIMES", 100)
    assert outcome(first=0.006)["S3"][0] == "FAIL" and outcome(first=0.006)["ESITO"][0] == "NESSUNA SCELTA"


def test_errori_che_si_compensano():
    got = outcome(rosso=1.12, verde=0.95)
    assert got["VALIDA"][0] == "PASS" and got["ESITO"][0] == "NESSUNA SCELTA" and "rosso 1.1" in got["ESITO"][1]


def test_catture_mancanti_o_da_rifare():
    assert {n: t for n, _, t in m.verdicts(cap(), {23: cap()}, MATRIX)}["ESITO"] == "prima catturare Colore 27, 25"
    bad = cap()
    bad["bad"] = [("blu", 100)]
    assert {n: r for n, r, _ in m.verdicts(cap(), {23: bad, 25: cap(), 27: cap()}, MATRIX)}["S1"] == "FAIL"


def test_taratura_dal_csv_di_film_sdr():
    assert m.sdr_film() == pytest.approx(np.array([[0.702, 0.239, 0.060], [0.111, 0.746, 0.143], [0.048, 0.263, 0.689]]), abs=0.001)


def test_dall_inizio_alla_fine(tmp_path, capsys):
    video(tmp_path / "prima")
    for n in (23, 27, 25):
        video(tmp_path / "s" / f"gioco-{n}", sat=1 + (n - 25) * CLICK)
    m.main([str(tmp_path / "s"), "--prima", str(tmp_path / "prima")])
    text = capsys.readouterr().out
    assert "VALIDA: PASS" in text and text.count("patch al 50%") == 4
