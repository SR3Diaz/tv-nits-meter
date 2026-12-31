"""Test di alto_st3.py su catture finte, scritti prima delle catture (ADR 0061)."""
import alto_st3 as g
import numpy as np
import pytest
import test_gamma_info as gi
import test_m5b_passo2 as fake
from test_picco_fase2 import NITS, capture


def curve(bend=0.0, dark=0.0, clip=None):
    """bend: errore in ln che alterna i gradini da 50 in su; dark: scarto a 10 e 20 nits; clip: da qui in su non leggibile."""
    return {n: np.nan if clip and n >= clip else n * (1 + dark if n < 21 else np.exp(bend * (-1) ** i)) for i, n in enumerate(NITS)}


def evening(**more):
    """Sera in cui valgono tutti e due i sì: su 5 nits 0,06 a -2, 0,02 a -3 e 0,07 a -3 con Contrasto 43."""
    caps = {g.BASE: curve(0.06), g.FIVE_3: curve(0.02), g.FIVE_43: curve(0.07), g.BACK: curve(0.06),
            g.BLACK_2: curve(), g.BLACK_3: curve(dark=-0.15), g.BLACK_43: curve(dark=-0.10)}
    return {**caps, **{getattr(g, k): x for k, x in more.items()}}


def result(caps):
    out = {n: r for n, r, _ in g.verdicts(caps)}
    return out.get("-3 MIGLIORE DI -2"), out.get("-3 CON CONTRASTO 43 INTERESSANTE")


YES, NO = "SÌ, INFO", "NO"


def test_l_ordine_e_quello_dell_adr():
    assert g.ORDER == ("cinque-1000-st-2", "nero-1000-st-2", "cinque-1000-st-3", "nero-1000-st-3",
                       "nero-1000-st-3-c43", "cinque-1000-st-3-c43", "cinque-1000-st-2-ritorno")


def test_meno_3_migliore_solo_con_tutte_e_due():
    assert result(evening()) == (YES, YES)
    assert result(evening(FIVE_3=curve(0.045))) == (NO, YES)  # 1,5 punti: non bastano
    assert result(evening(BLACK_3=curve(dark=-0.21))) == (NO, YES)
    one_only = curve()
    one_only[NITS[1]] *= 0.78
    assert result(evening(BLACK_3=one_only)) == (NO, YES)  # basta il gradino a 20 nits


def test_contrasto_43_solo_con_tutte_e_tre():
    assert result(evening(FIVE_43=curve(0.09))) == (YES, NO)
    assert result(evening(FIVE_43=curve(0.0))) == (YES, YES)  # migliore di oltre 2 punti: non è un difetto
    assert result(evening(BLACK_43=curve(dark=-0.21))) == (YES, NO)
    for last, wanted in ((NITS[-2], YES), (NITS[-3], NO)):  # 4 e 3 gradini distinti
        assert result(evening(BLACK_43={n: min(s, last) for n, s in curve().items()})) == (YES, wanted)


@pytest.mark.parametrize("gain, wanted", [(0.0201, YES), (0.0199, NO)])
def test_soglia_dei_2_punti(monkeypatch, gain, wanted):
    caps = evening()
    values = iter((0.06, 0.06 - gain, 0.06 + 0.04 - gain))
    monkeypatch.setattr(g.st, "error", lambda x: next(values))
    assert result(caps) == (wanted, wanted)


def test_ritorno_su_tutti_i_gradini_leggibili():
    for step in (NITS[0], NITS[5], NITS[-1]):
        caps = evening()
        caps[g.BACK][step] *= 1.019
        assert result(caps) == (YES, YES)
        caps[g.BACK][step] *= 1.01
        assert g.verdicts(caps)[-1][:2] == ("ST.2084 -3", "NESSUN VERDETTO") and result(caps) == (None, None)


def test_solo_i_gradini_leggibili_in_tutte():
    """Su 5 nits il gradino a 1004 è saturo solo a -3: si toglie da tutte, e il ritorno guarda quelli che restano."""
    odd = curve(0.06)
    odd[1004.192] *= 3  # se contasse, l'errore a -2 sarebbe enorme
    caps = evening(BASE=odd, BACK=dict(odd), FIVE_3=curve(0.06, clip=1000), BLACK_3=curve(dark=-0.15))
    text = {n: t for n, _, t in g.verdicts(caps)}
    assert text["GRADINI USATI SU 5 NITS"].endswith("797, 904") and text["GRADINI USATI SU NERO"].endswith("904, 1004")
    assert result(caps)[0] == NO
    assert max(g.common(caps, g.FIVE)) == pytest.approx(904.317)


def test_catture_mancanti_o_da_rifare():
    caps = evening()
    del caps[g.BACK]
    assert g.verdicts(caps) == [("CATTURE", "MANCA", g.BACK)]
    caps[g.BLACK_3][NITS[0]] = np.nan
    assert g.verdicts(caps)[0][1] == "DA RIFARE" and g.BLACK_3 in g.verdicts(caps)[0][2]
    assert g.verdicts(evening(FIVE_3=curve(0.02, clip=1000)))[0][1] == "PASS"  # saturo in alto: previsto


def test_dall_inizio_alla_fine(tmp_path, capsys):
    gi.shoot(tmp_path / "inclinazione", fake.levels(2.2), tilt=0.001)
    for name in g.ORDER[:-1]:
        capture(tmp_path, name, stop=1500 if "c43" in name else 1100, gain=1.0 if "c43" in name else 1.6 if name in g.FIVE else 1.3)
    g.main([str(tmp_path)])
    text = capsys.readouterr().out
    assert text.count(": buona") == 6 and f"MANCA {g.BACK}" in text and "Scarto" not in text  # niente numeri prima della fine
    capture(tmp_path, g.BACK, stop=1100, gain=1.6)
    g.main([str(tmp_path)])
    text = capsys.readouterr().out
    assert "INCLINAZIONE: PASS" in text and "RITORNO A -2: PASS" in text and text.count("Scarto dalla PQ") == 2
    assert "-37.5%" in text and "-23.1%" in text  # luce a 203 nits contro -2 a Contrasto 50
    assert "SATURO" in text and "NON LEGGIBILE" not in text and "Saturi su 5 nits" in text
    (tmp_path / "altra").mkdir()
    with pytest.raises(AssertionError, match="non previste"):
        g.main([str(tmp_path)])
