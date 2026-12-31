import luce_nota as x
import numpy as np
import pytest

BLACK = 0.0012


def levels(**change):
    """Monitor finto e perfetto: bianco 15000, nero allo 0,12%; [change] moltiplica un'immagine."""
    out = {}
    for name in x.ORDER:
        lit = x.picture(name).mean() / 255
        out[name] = np.full(5, 15000 * (lit + (1 - lit) * BLACK)) * change.get(name.replace("-", "_"), 1)
    return out


def test_immagini_solo_0_e_255_con_la_frazione_giusta():
    want = {"bianco-inizio": 1, "nero": 0, "meta": 1 / 2, "meta-altra": 1 / 2, "sedicesimo": 1 / 16, "quarto-1": 1 / 4}
    for name, lit in want.items():
        p = x.picture(name)
        assert p.shape == (1080, 1920) and p.dtype == np.uint8 and set(np.unique(p)) <= {0, 255}
        assert p.mean() / 255 == lit


def test_le_quattro_posizioni_coprono_ogni_pixel_una_volta():
    assert (sum(x.picture(f"quarto-{k}").astype(int) for k in (1, 2, 3, 4)) == 255).all()
    assert (x.picture("meta").astype(int) + x.picture("meta-altra") == 255).all()


def test_monitor_perfetto():
    result, rows = x.judge(levels())
    assert result == "PASS"
    assert max(abs(r[3]) for r in rows) < 1e-9


@pytest.mark.parametrize("change, result", [
    ({"meta": 1.019}, "PASS"), ({"meta": 1.021}, "FAIL"),
    ({"quarto_3": 0.979}, "FAIL"),  # la somma dei quattro cambia dello 0,5%: la prova resta valida
    ({"sedicesimo": 0.971}, "PASS"), ({"sedicesimo": 0.969}, "FAIL"),
    ({"meta_altra": 1.5}, "PASS"),  # solo informazione
    ({f"quarto_{k}": 1.011 for k in (1, 2, 3, 4)}, "NON GIUDICABILE"),
    ({"bianco_fine": 0.989}, "NON GIUDICABILE"),
    ({"bianco_fine": 0.991}, "PASS"),
    ({"sedicesimo": np.nan}, "NON GIUDICABILE"),
])
def test_regole(change, result):
    assert x.judge(levels(**change))[0] == result


def test_livello_come_l_app_scarta_il_primo_secondo_e_i_gradini_non_pieni():
    n = 90
    e = np.tile([8_333_333.0, 33_333_333.0, 133_333_333.0], n // 3)
    signal = 1000 * e / 1e9
    signal[:10] *= 2  # il primo secondo non conta
    c = {"timestamp_ns": np.arange(n) * 1e8, "exposure_ns": e, "black_g": np.full(n, 64.0), "white": np.full(n, 1023.0),
         "sat_frac": np.zeros(n), "iso": np.full(n, 100.0), "focus": np.full(n, 10.0), "aperture": np.full(n, 1.6)}
    c |= {k: 64 + signal for k in ("mean_g1", "mean_g2", "quad1", "quad2", "quad3", "quad4")}
    level, steps = x.level({"iso_min": "100"}, c, "sedicesimo")
    assert level == pytest.approx([1000] * 5)
    assert steps == [33, 133]  # a 8,33 ms è sotto il 3%
    assert x.level({"iso_min": "100"}, c, "nero")[1] == [133]
