"""Test di ombre_ripetizione.py, scritti prima delle catture (ADR 0063)."""
import ombre_ripetizione as g
import pytest
import test_gamma_info as gi
import test_m5b_passo2 as fake

PERCENTS = (90, 80, 70, 60, 50, 40, 30, 20)


def shot(low=2.20, white=100.0, **at):
    """Gamma 2,20 ovunque, low al 20%; at: {"p90": gamma}."""
    return {k: at.get(f"p{k}", low if k == 20 else 2.20) for k in PERCENTS}, white


def results(a0, a1, b0, b1):
    return [v[1] for v in g.verdicts(dict(zip(g.FOLDERS, (a0, a1, b0, b1))))]


@pytest.mark.parametrize("low, result", [(2.22, "PASS"), (2.18, "PASS"), (2.221, "FAIL"), (2.179, "FAIL")])
def test_validita_entro_002(low, result):
    for i, case in enumerate(((shot(), shot(), shot(low), shot()), (shot(), shot(), shot(), shot(low)))):
        got = results(*case)
        assert got[i] == result and got[1 - i] == "PASS" and (got[-1] == "NESSUN VERDETTO") == (result == "FAIL") == (got[-2] == "NESSUN VERDETTO")


def test_il_90_non_conta_per_validita_e_piattezza():
    assert results(shot(p90=2.0), shot(), shot(p90=2.4), shot())[:4] == ["PASS", "PASS", "PASS", "PARI"]


@pytest.mark.parametrize("white, result", [(101.0, "PASS"), (101.1, "FAIL")])
def test_bianco_entro_l_1_per_cento_tra_tutte(white, result):
    for i in range(4):
        case = [shot(white=white if i == j else 100.0) for j in range(4)]
        assert results(*case)[2] == result


@pytest.mark.parametrize("zero, minus, result", [
    ((2.185, 2.185), (2.20, 2.20), "VINCE -1"), ((2.186, 2.185), (2.20, 2.20), "PARI"), ((2.20, 2.20), (2.185, 2.185), "VINCE 0"),
    ((2.20, 2.20), (2.185, 2.186), "PARI"), ((2.18, 2.20), (2.20, 2.185), "PARI")])
def test_piattezza_in_tutte_e_due_le_coppie(zero, minus, result):
    assert results(shot(zero[0]), shot(minus[0]), shot(zero[1]), shot(minus[1]))[3] == result


@pytest.mark.parametrize("gains, result", [((1.0, 1.0), "VINCE -1"), ((0.99, 3), "PARI"), ((-1.0, -1.0), "VINCE 0"), ((-0.99, -3), "PARI"), ((2, -2), "PARI"), ((0, 0), "PARI")])
def test_vicinanza_almeno_1_punto(gains, result):
    assert g.winner(gains, g.NEARER) == result


def test_distanza_da_22():
    assert g.distance(shot()[0]) == 0
    one = 100 * (0.2 ** -0.05 - 1)  # solo il 20%, a 2,15: 8,4% di luce in più
    assert g.distance(shot(2.15)[0]) == pytest.approx(one / 8 ** 0.5) and one == pytest.approx(8.38, abs=0.01)
    assert g.distance(shot(p90=2.0)[0]) > 0  # otto grigi: il 90% conta


def test_dall_inizio_alla_fine_e_numeri_solo_dopo_la_quarta(tmp_path, capsys):
    for i, name in enumerate(g.FOLDERS):
        gi.shoot(tmp_path / name, fake.levels(2.2 if "-1-" in name else 2.1))
        g.main([str(tmp_path)])
        text = capsys.readouterr().out
        assert f"{name}: buona" in text and ("gamma:" in text) == ("VICINANZA" in text) == (i == 3)
    assert "PIATTEZZA: PARI" in text and "VICINANZA A 2,2: VINCE -1" in text and "BIANCO: PASS" in text


def test_cattura_illeggibile(tmp_path, capsys):
    (tmp_path / "ombre0-a").mkdir()
    g.main([str(tmp_path)])
    text = capsys.readouterr().out
    assert "ombre0-a: DA RIFARE" in text and "ombre-1-a: MANCA" in text
