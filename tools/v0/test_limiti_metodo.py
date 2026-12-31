import limiti_metodo as x
import numpy as np
import pytest


def test_telefono_a_posto_non_sposta_niente():
    mean, dark, black, fill = x.off_centre(0)
    assert mean == pytest.approx(2.2)
    assert (dark, black, fill) == pytest.approx((0, 0, 0))


def test_poco_fuori_la_gamma_scende_e_il_controllo_al_3_percento_non_la_ferma():
    # a mano, un solo grigio: 20%, fuori il 3%, sfondo del grigio a codice 487
    around = ((487 - 64) / 876) ** 2.2
    mean, dark, _, fill = x.off_centre(0.03)
    assert mean == pytest.approx(2.121, abs=0.001)
    assert dark == pytest.approx(0.97 * 1 + 0.03 * around / 0.2**2.2 - 1, abs=0.04)
    assert fill < 0.03 < x.off_centre(0.035)[3]


def test_bt1886_senza_nero_e_una_potenza_2_4():
    v = np.array([0.9, 0.5, 0.2])
    assert x.bt1886(v, 0) == pytest.approx(v**2.4)
    assert x.bt1886(np.array([0.0, 1.0]), 0.001) == pytest.approx([0.001, 1])


def test_angolo_ricava_l_effetto_a_telefono_dritto():
    # gamma vista di fronte 2,25, cala con k per il quadrato dell'angolo; la forma vera dentro un quadrante si trascura
    k, half = 2.0, np.array(x.HALF)
    centres = np.array([(-1, -1), (1, -1), (-1, 1), (1, 1)]) * half / 2
    zone = (half**2).sum() / 3
    rows = [2.25 - k * (tilt @ tilt + 2 * centres @ tilt + zone) for tilt in np.array([(0, 0), (0.05, 0.02), (-0.1, 0.1), (0, 0.2)])]
    assert x.straight_error(rows) == pytest.approx(-k * zone)
