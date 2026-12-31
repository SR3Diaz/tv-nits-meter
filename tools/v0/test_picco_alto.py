"""Test di picco_alto.py su catture finte, scritti prima delle catture con local dimming Alto (ADR 0052)."""
import numpy as np
import picco_alto as g
import pytest
import test_m5b_saturazione_hdr as hdr
from test_picco_fase2 import NITS, capture, levels


def caps(**bends):
    """(Alto, Basso): Basso sbaglia di 0,06 ovunque; Alto come in bends, ritorno uguale a Basso."""
    base = levels(5000, 0.06)
    high = {n: levels(5000, bends.get(n.replace("-", "_"), 0.06)) for n in g.HIGH}
    return {**high, g.BACK: base}, dict.fromkeys(g.HIGH.values(), base)


def result(*args):
    return g.verdicts(*args)[-1][:2]


@pytest.mark.parametrize("nero, grigio, esito", [
    (0.03, 0.06, "ALTO PIÙ VICINO"),  # meglio su uno, pari sull'altro
    (0.03, 0.075, "ALTO PIÙ VICINO"),  # peggio, ma entro 2 punti
    (0.03, 0.09, "RESTA BASSO"),  # oltre 2 punti peggio su grigio
    (0.045, 0.045, "RESTA BASSO"),  # meglio, ma non di oltre 2 punti
    (0.06, 0.03, "ALTO PIÙ VICINO"),
])
def test_regola_dei_2_punti(nero, grigio, esito):
    assert result(*caps(nero_1000=nero, grigio_1000=grigio)) == ("ALTO CONTRO BASSO", esito)


def test_nessun_verdetto_se_basso_non_torna_uguale():
    high, low = caps(nero_1000=0.0)
    high[g.BACK] = {n: s * (1.03 if n > 1900 else 1) for n, s in high[g.BACK].items()}
    assert result(high, low) == ("ST.2084 E ALTO", "NESSUN VERDETTO")
    high[g.BACK] = {**low["grigio-1000"], NITS[-1]: np.nan}
    assert result(high, low) == ("ST.2084 E ALTO", "NESSUN VERDETTO")
    del high[g.BACK]
    assert g.verdicts(high, low)[-1] == ("CATTURE", "MANCA", "Alto nero-1000-ritorno")


def test_gradino_non_leggibile_da_50_a_1000_e_solo_info():
    high, low = caps(nero_1000=0.0)
    high["nero-1000"][904.317] = np.nan
    out = {n: (r, t) for n, r, t in g.verdicts(high, low)}
    assert out["nero-1000"][0] == "INFO" and "tolti da tutti e due: 904 nits" in out["nero-1000"][1]
    assert out["grigio-1000"][0] == "CONFRONTO"
    assert out["ALTO CONTRO BASSO"][0] == "INFO, NESSUN VERDETTO"
    assert g.off_pq({n: 3.0 * n for n in NITS} | {904.317: 9e9}, [904.317])[600.293] == pytest.approx(0)
    without = {n: s for n, s in low["nero-1000-fine"].items() if n != 904.317}
    assert g.compare(high["nero-1000"], low["nero-1000-fine"])[1] == pytest.approx(g.two.error(without, 50, 1000))


def test_gradino_non_leggibile_oltre_1000_non_toglie_il_verdetto():
    high, low = caps(nero_1000=0.0)
    high["nero-1000"][NITS[-1]] = np.nan
    assert result(high, low) == ("ALTO CONTRO BASSO", "ALTO PIÙ VICINO")


def test_gradini_distinti_oltre_1000():
    assert g.distinct(levels(5000)) == (5, 0)
    assert g.distinct(levels(1000)) == (0, 0)
    slow = {n: s if n < 1050 else levels()[1004.192] * (1 + 0.015 * i) for i, (n, s) in zip([0] * 11 + [1, 2, 3, 4, 5], levels().items())}
    assert g.distinct(slow) == (2, 0)  # +1,5% alla volta: se ne distingue uno ogni due
    assert g.distinct({**levels(5000), NITS[-1]: np.nan}) == (4, 1)


@pytest.mark.parametrize("name", ["nero-1000", "grigio-1000"])
def test_un_gradino_saturo_non_fa_perdere_gli_altri(tmp_path, name):
    """Bianco 2,2 volte più luminoso: i gradini più alti saturano anche a 8,33 ms. Si perdono solo quelli."""
    got = g.two.read(capture(tmp_path, name, gain=2.2), name, clipped=True)
    lost = [n for n, s in got.items() if not np.isfinite(s)]
    assert lost and min(lost) > 600 and max(lost) == NITS[-1]
    assert lost == [n for n in NITS if n >= min(lost)]
    assert got[401.455] / got[203.703] == pytest.approx(401.455 / 203.703, rel=0.01)


def test_senza_saturazione_i_numeri_non_cambiano(tmp_path):
    folder = capture(tmp_path, "grigio-1000")
    assert g.two.read(folder, "grigio-1000", clipped=True) == pytest.approx(g.two.read(folder, "grigio-1000"), rel=1e-3)


def test_dall_inizio_alla_fine(tmp_path, capsys):
    high, low = tmp_path / "alto", tmp_path / "basso"
    capture(low, "nero-1000-fine"), capture(low, "grigio-1000"), capture(low, "nero-2000")
    capture(high, "nero-1000", gain=2.2), capture(high, "grigio-1000"), capture(high, "nero-2000", stop=1500)  # 2000 saturerebbe anche il sensore finto
    capture(high, g.BACK)
    g.main([str(high), str(low)])
    text = capsys.readouterr().out
    assert "RITORNO A BASSO: PASS" in text and "NON LEGGIBILE" in text and "luce massima almeno" in text
    assert "ALTO CONTRO BASSO: INFO, NESSUN VERDETTO" in text
    assert "si distinguono 4 gradini su 5" in text


def dark(lift, bend=0.0):
    """PQ con i gradini a 50 e 100 nits più luminosi di lift, come su sfondo grigio."""
    return {n: s * (1 + lift if 45 < n < 105 else 1) for n, s in levels(5000, bend).items()}


BLACK, GREY = levels(5000, 0.02), dark(0.45)


def st(base=(BLACK, GREY), **more):
    """Esito di ST.2084; more: {"m2": (nero, grigio), "m3": ...}."""
    return g.tone({0: base, **{-int(k[1]): v for k, v in more.items()}})[:2]


def test_si_prova_st_solo_se_i_toni_scuri_sono_oltre_il_10_per_cento():
    assert st() == ("MANCA", -2)
    assert st((BLACK, dark(0.08))) == ("RESTA", 0)
    assert st((BLACK, dark(0.08)), m2=(BLACK, dark(0.0))) == ("RESTA", 0)  # non serviva: anche se c'è, non conta
    one_only = {**GREY, 99.913: levels(5000)[99.913]}
    assert st((BLACK, one_only)) == ("RESTA", 0)
    assert st(({**BLACK, 600.293: np.nan}, GREY)) == ("SALTATA", 0)


def test_meno_3_solo_se_a_meno_2_i_50_nits_sono_ancora_alti():
    assert st(m2=(BLACK, dark(0.30))) == ("MANCA", -3)
    assert st(m2=(BLACK, dark(0.05))) == ("VINCE", -2)


def test_chi_vince_tra_i_valori_di_st():
    assert st(m2=(BLACK, dark(0.28)), m3=(BLACK, dark(0.20))) == ("VINCE", -2)  # entro 2 punti, il più vicino a 0
    assert st(m2=(BLACK, dark(0.28)), m3=(BLACK, dark(0.0))) == ("VINCE", -3)  # media più bassa di oltre 2 punti
    assert st(m2=(BLACK, dark(0.44)), m3=(BLACK, dark(0.43))) == ("RESTA", 0)
    assert st(m2=(BLACK, {**dark(0.28), 600.293: np.nan})) == ("RESTA", 0)  # non leggibile: non può vincere


def test_se_uno_migliora_e_l_altro_peggiora_decide_l_autore():
    assert st(m2=(levels(5000, 0.05), dark(0.05))) == ("DECIDE L'AUTORE", 0)
    assert st(m2=(levels(5000, 0.035), dark(0.05))) == ("VINCE", -2)  # il nero peggiora, ma entro 2 punti


def test_la_scelta_di_st_entra_nel_confronto_con_basso_a_st_0():
    low = dict(zip(g.HIGH.values(), (BLACK, GREY, levels(5000))))
    high = {"nero-1000": BLACK, "grigio-1000": GREY, "nero-2000": levels(5000), g.BACK: BLACK}
    assert g.verdicts(high, low)[-1][:2] == ("CATTURE", "MANCA")  # manca ST -2
    _, result_, text = g.verdicts({**high, "nero-1000-st-2": BLACK, "grigio-1000-st-2": dark(0.05)}, low)[-1]
    assert result_ == "ALTO PIÙ VICINO" and "della coppia Alto e ST -2" in text
    mixed = {"nero-1000-st-2": levels(5000, 0.05), "grigio-1000-st-2": dark(0.05)}
    _, result_, text = g.verdicts({**high, **mixed}, low)[-1]
    assert result_ == "RESTA BASSO" and "decide l'autore: confronto a ST 0" in text and "coppia" not in text


def test_candidato_non_oltre_2_punti_peggio_e_meglio_di_oltre_2_su_uno():
    def ask(black, grey, back=BLACK):
        sat = {n: np.nan if n > 1000 else s for n, s in grey.items()}  # su grigio, da 1000 in su, saturo
        high = {"nero-1000": levels(5000, 0.1), "grigio-1000": {n: np.nan if n > 1000 else s for n, s in GREY.items()},
                "nero-1000-st-2": black, "grigio-1000-st-2": sat, "nero-2000": BLACK, g.BACK: back}
        return {n: (r, t) for n, r, t in g.verdicts(high, dict(zip(g.HIGH.values(), (BLACK, GREY, BLACK))))}
    name = "CANDIDATO ALTO CON ST -2"
    good = ask(BLACK, dark(0.05))
    assert good[name][0] == "SÌ, decide l'autore" and "grigio-1000 da 50 a 904 nits" in good[name][1]
    assert good["ALTO CONTRO BASSO"][0] == "INFO, NESSUN VERDETTO"
    assert ask(levels(5000, 0.05), dark(0.05))[name][0] == "NO"  # nero oltre 2 punti peggio
    assert ask(BLACK, GREY)[name][0] == "NO"  # nessuno migliora di oltre 2 punti
    assert name not in ask(BLACK, dark(0.05), back={n: 1.05 * s for n, s in BLACK.items()})  # il ritorno non passa


def test_colore_in_alto_segnala_solo_la_somma_fuori(tmp_path):
    assert g.colour(tmp_path, tmp_path) == []
    hdr.video(tmp_path / g.COLOR, sat=1.0)
    hdr.video(tmp_path / g.COLOR_LOW, sat=1.0)
    text = "\n".join(g.colour(tmp_path, tmp_path))
    total = float(text.split("somma ")[1][:5])
    assert text.count("INFO somma") == 2 and text.count("giallo") == 4 and ("FUORI" in text) == (not 0.97 <= total <= 1.03)


def test_contrasto_43_vuole_il_nero_solo_se_il_grigio_migliora_di_oltre_2_punti():
    def ask(grey, **more):
        return [r for _, r, _ in g.contrast({"grigio-1000-st-2": levels(5000, 0.06), "nero-1000-st-2": BLACK, "grigio-1000-st-2-c43": grey, **more})]
    assert g.contrast({}) == []
    assert ask(levels(5000, 0.10)) == ask(levels(5000, 0.045)) == ["RESTA 50"]
    assert ask(levels(5000, 0.03)) == ["MANCA nero-1000-st-2-c43"]
    assert ask(levels(5000, 0.03), **{"nero-1000-st-2-c43": BLACK}) == ["INFO, decide l'autore"]
    assert ask({**levels(5000, 0.03), 1004.192: np.nan}) == ["MANCA nero-1000-st-2-c43"]  # il gradino saturo si toglie da tutti e due
