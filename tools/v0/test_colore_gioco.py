"""Colore 21, 22 o 23 (ADR 0060): formula contro colour-science, regola del margine e una serata finta intera."""
import colore_gioco as z
import colour
import numpy as np
import pytest
import test_m5b_saturazione as fake


def test_de2000_come_colour_science():
    points = np.random.default_rng(1).uniform((0, -90, -90), (100, 90, 90), (200, 2, 3))
    for one, two in points:  # fino a 0,00012 con tinte lontane, per come si fa la loro media: il margine è 0,06
        assert z.de2000(one, two) == pytest.approx(float(colour.difference.delta_E_CIE2000(one, two)), abs=2e-4)


@pytest.mark.parametrize(("first", "back", "n22", "n23", "near"), [
    (1.40, 1.40, 1.39, 1.60, [21, 22]),
    (1.40, 1.40, 1.33, 1.60, [22]),
    (1.40, 1.40, 1.45, 1.47, [21, 22]),  # 23 oltre il margine dal migliore
    (1.40, 1.50, 1.36, 1.60, [21, 22]),  # 21 = 1,45; il margine sale a 0,10
    (1.40, 1.40, 1.50, 1.60, [21]),
])
def test_vince_solo_oltre_il_margine(first, back, n22, n23, near):
    assert z.verdict(first, back, {22: n22, 23: n23})[0] == near


def evening(tmp_path, make, back=1.0):
    one, two = tmp_path / "a", tmp_path / "b"
    for folder, sat in ((one / "film-1", 1.0), (one / "gioco-21", 1.0), (one / "gioco-22", 1.1), (one / "gioco-23", 1.2), (two / "gioco-21", back)):
        make(folder, sat=sat)
    return [str(one), str(two)]


@pytest.mark.parametrize("make", [fake.video, fake.h264])
def test_serata_finta(tmp_path, capsys, make):
    z.main(evening(tmp_path, make))
    out = capsys.readouterr().out
    assert "PROVA VALIDA" in out and "ESITO: vince Colore 21" in out


def test_hevc_e_h264_non_si_mescolano(tmp_path):
    fake.video(tmp_path / "a" / "film-1")
    fake.h264(tmp_path / "a" / "gioco-21")
    with pytest.raises(AssertionError, match="insieme"):
        z.main([str(tmp_path / "a"), str(tmp_path / "b")])


def test_ritorno_diverso_nessun_verdetto(tmp_path, capsys):
    z.main(evening(tmp_path, fake.video, back=1.1))
    assert "ESITO: NESSUN VERDETTO" in capsys.readouterr().out
