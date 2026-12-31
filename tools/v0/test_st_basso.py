"""Test di st_basso.py su catture finte, scritti prima della serata alla TV (ADR 0053)."""
import json

import numpy as np
import pytest
import st_basso as g
import test_gamma_info as gi
import test_m5b_passo2 as fake
import test_m5b_saturazione as sdr
import test_m5b_saturazione_hdr as hdr
from test_picco_fase2 import NITS, capture, levels

FIVE, GREY = (g.two.SEQUENCES[f"f2-{n}-1000-nits.mp4"] for n in ("cinque", "grigio"))


def lift(shadows=0.0, bend=0.0):
    """Curva con le ombre (10, 20, 50 nits) alzate di shadows e un errore bend in ln sui gradini sopra."""
    return {n: s * (1 + shadows if n < 51 else np.exp(bend * (-1) ** i)) for i, (n, s) in enumerate(levels(5000).items())}


def evening(zero=0.30, lower=0.0, black=0.0):
    """Le sette catture; zero e lower: ombre su 5 nits con ST 0 e -1; black: ombre su nero con ST -1."""
    return {"nero-1000": lift(), "grigio-1000": lift(0.3), "cinque-1000": lift(zero), "cinque-1000-st-1": lift(lower),
            "grigio-1000-st-1": lift(0.1), "nero-1000-st-1": lift(black), g.BACK: lift(zero)}


def outcome(caps):
    return g.verdicts(caps)[-1][:2]


def test_il_video_cambia_solo_nello_sfondo_e_nella_versione():
    skip = ("file", "version", "surround", "segments")
    assert {k: v for k, v in FIVE.items() if k not in skip} == {k: v for k, v in GREY.items() if k not in skip}
    assert [{**s, "surroundCode": 431} for s in FIVE["segments"]] == GREY["segments"]
    assert {s["surroundCode"] for s in FIVE["segments"]} == {281} and FIVE["surround"]["nits"] == pytest.approx(5, abs=0.05)
    names = [f.stem for f in g.two.HERE.glob("*.json")]
    used = {s["version"] for n in names if n != "fase2-cinque"
            for s in json.loads((g.two.HERE / f"{n}.json").read_text(encoding="utf-8"))["sequences"] if s.get("id") == 0 and "version" in s}
    assert FIVE["version"] not in used


def five(folder, dim=1.0, settle=39.857):
    """Cattura finta su 5 nits: la TV si ferma a 1000; dim: quanto sono più scuri i toni fino a 50 nits, assestamento compreso."""
    parts = hdr.preamble(0, 7)
    for s in FIVE["segments"]:
        nits = settle if s["role"] == "peakSettle" else min(s["nits"], 1000)
        parts.append((s["durationS"], hdr.WHITE * sdr.SENSOR.sum(axis=1) * nits * (dim if nits < 51 else 1) / 203.703))
    sdr.write(folder, [*parts, (9, 0.0)])
    (folder / "video.txt").write_text(FIVE["file"], encoding="utf-8")
    return folder


@pytest.mark.parametrize("dim", [1.0, 0.6])
def test_su_5_nits_si_riconoscono_tutti_i_gradini(tmp_path, dim):
    got = g.two.read(five(tmp_path / "c", dim), "cinque-1000")
    assert list(got) == NITS and np.isfinite(list(got.values())).all()
    assert got[NITS[0]] / got[203.703] == pytest.approx(dim * NITS[0] / 203.703, rel=0.03)


def test_perche_l_assestamento_non_e_a_5_nits(tmp_path):
    """Con il rettangolo a 5 nits come lo sfondo il primo fronte non si vede e la cattura si perde."""
    with pytest.raises(AssertionError, match="SINCRONIA_PERSA"):
        g.two.read(five(tmp_path / "c", settle=4.991), "cinque-1000")


def test_non_scambia_i_tre_sfondi(tmp_path):
    folder = capture(tmp_path, "grigio-1000")
    (folder / "video.txt").write_text(FIVE["file"], encoding="utf-8")
    with pytest.raises(AssertionError, match="preambolo del video 0 versione 5"):
        g.two.read(folder, "cinque-1000")


def test_ombre_media_con_segno_a_10_20_e_50():
    x = {n: float(n) for n in NITS}
    x[NITS[0]] *= 1.6
    x[NITS[1]] *= 0.9
    assert g.shadows(x) == pytest.approx(0.5 / 3)  # 10 e 20 nits non spostano la scala


def test_vince_solo_con_tutte_e_due_le_condizioni():
    assert outcome(evening()) == ("ST.2084", "-1")
    low = evening(zero=0.08)
    assert g.shadows(low["cinque-1000"]) < g.LIFTED and outcome(low) == ("ST.2084", "RESTA 0")
    assert outcome(evening(lower=0.29)) == ("ST.2084", "RESTA 0")  # ombre alte, ma -1 non migliora
    assert outcome({**evening(), "cinque-1000-st-1": lift(0.0, 0.3)}) == ("ST.2084", "RESTA 0")


@pytest.mark.parametrize("value, result", [(0.119, "RESTA 0"), (0.121, g.LIMIT), (0.179, g.LIMIT), (0.181, "-1")])
def test_ombre_entro_3_punti_dal_15_per_cento_decide_l_autore(monkeypatch, value, result):
    caps = evening()
    monkeypatch.setattr(g, "shadows", lambda x: value if x is caps["cinque-1000"] else 0.0)
    assert outcome(caps) == ("ST.2084", result)
    before = [v[1] for v in g.verdicts(without(caps, g.BACK))]
    assert (g.LIMIT in before) == (result == g.LIMIT) and before[-1] == "MANCA"
    caps[g.BACK][NITS[5]] *= 1.03
    assert outcome(caps) == ("ST.2084", "NESSUN VERDETTO, rimetti 0")


def test_inclinazione_resta_a_0_04():
    """Lo 0,08 proposto il 2026-12-28 è stato ritirato (ADR 0053, 3d)."""
    for top, result in ((2.239, "PASS"), (2.241, "RADDRIZZARE"), (2.279, "RADDRIZZARE")):
        assert g.two.tilt([2.2, 2.2, 2.2, top])[1] == result


def test_almeno_2_punti(monkeypatch):
    caps = evening()
    for gain, result in ((0.0201, "-1"), (0.0199, "RESTA 0")):
        monkeypatch.setattr(g, "error", lambda x, gain=gain: 0.10 - gain * (x is caps["cinque-1000-st-1"]))
        assert outcome(caps) == ("ST.2084", result)


def test_su_nero_10_o_20_nits_troppo_scuri_decide_l_autore():
    assert outcome(evening(black=-0.25)) == ("ST.2084", "FERMI, DECIDE L'AUTORE")
    assert outcome(evening(black=-0.10)) == ("ST.2084", "-1")
    one = evening()
    one["nero-1000-st-1"][NITS[1]] *= 0.78
    assert outcome(one) == ("ST.2084", "FERMI, DECIDE L'AUTORE")
    assert outcome(evening(zero=0.08, black=-0.25)) == ("ST.2084", "RESTA 0")  # se -1 non vince non serve


@pytest.mark.parametrize("step", [NITS[0], NITS[5], NITS[-1]])
def test_ritorno_entro_il_2_per_cento_su_tutti_i_gradini(step):
    caps = evening()
    caps[g.BACK][step] *= 1.019
    assert outcome(caps) == ("ST.2084", "-1")
    caps[g.BACK][step] *= 1.01
    assert outcome(caps) == ("ST.2084", "NESSUN VERDETTO, rimetti 0")


def test_catture_mancanti_o_non_leggibili():
    caps = evening()
    del caps[g.BACK], caps["nero-1000-st-1"]
    assert g.verdicts(caps) == [("CATTURE", "MANCA", "nero-1000-st-1, cinque-1000-ritorno")]
    caps = evening()
    caps["grigio-1000"][NITS[0]] = np.nan
    assert g.verdicts(caps) == [("CATTURE", "DA RIFARE", "gradini non leggibili in grigio-1000")]


def with_2(lower=0.20, two=0.0, black=0.0, **kw):
    """Una serata in cui -1 vince ma le ombre a -1 restano alte, con le tre catture a -2."""
    return {**evening(zero=0.60, lower=lower, **kw), "cinque-1000-st-2": lift(two), "grigio-1000-st-2": lift(), "nero-1000-st-2": lift(black)}


def without(caps, *names):
    return {n: x for n, x in caps.items() if n not in names}


def test_il_passo_a_meno_2_si_chiede_prima_del_ritorno():
    before = without(with_2(), g.BACK, *g.STEP_2)
    [(name, result, text)] = g.verdicts(before)
    assert (name, result) == ("PASSO A ST -2", "SERVE") and text.endswith("cinque-1000-st-2, grigio-1000-st-2, nero-1000-st-2")
    some = g.verdicts({**before, "cinque-1000-st-2": lift()})[0]
    assert some[1] == "SERVE" and some[2].endswith("prima del ritorno grigio-1000-st-2, nero-1000-st-2")
    back = [("CATTURE", "MANCA", g.BACK)]
    assert g.verdicts(without(with_2(), g.BACK)) == back
    for caps in (evening(lower=0.04), evening(zero=0.08, lower=0.08), evening(zero=0.60, lower=0.20, black=-0.25)):
        assert g.verdicts(without(caps, g.BACK)) == back  # ombre a posto, -1 non vince, o decide già l'autore


def test_soglia_delle_ombre_a_meno_1(monkeypatch):
    caps = without(evening(), g.BACK)
    for value, result in ((0.051, "SERVE"), (0.05, "MANCA")):
        monkeypatch.setattr(g, "shadows", lambda x, value=value: value if x is caps["cinque-1000-st-1"] else 0.3)
        assert g.verdicts(caps)[0][1] == result


def test_meno_2_batte_meno_1_solo_di_almeno_2_punti():
    assert outcome(with_2()) == ("ST.2084", "-2")
    assert outcome(with_2(two=0.18)) == ("ST.2084", "RESTA -1")
    assert outcome(with_2(black=-0.25)) == ("ST.2084", "FERMI, DECIDE L'AUTORE")
    assert outcome(with_2(two=0.18, black=-0.25)) == ("ST.2084", "RESTA -1")  # -2 non vince: il nero non serve
    caps = with_2()
    caps[g.BACK][NITS[5]] *= 1.03
    assert outcome(caps) == ("ST.2084", "NESSUN VERDETTO, rimetti 0")


def test_meno_2_non_conta_se_non_serviva_o_manca():
    assert outcome({**with_2(), "cinque-1000-st-1": lift(0.0)}) == ("ST.2084", "-1")
    name, result, text = g.verdicts(without(with_2(), "nero-1000-st-2"))[-1]
    assert (name, result) == ("ST.2084", "-1") and "non è stato misurato" in text


def with_shadows(black=-0.10, five=0.0):
    """-2 batte -1 ma su nero è troppo scuro; poi le due catture a -2 con Dettaglio ombre +1."""
    return {**with_2(black=-0.25), "nero-1000-st-2-ombre-1": lift(black), "cinque-1000-st-2-ombre-1": lift(five)}


def test_il_passo_con_ombre_1_si_chiede_solo_se_serve():
    def asked(caps):
        return g.verdicts(without(caps, g.BACK))[-1][:2]
    before = without(with_shadows(), *g.STEP_SHADOWS)
    assert asked(before) == ("PASSO CON OMBRE +1", "SERVE")
    assert g.verdicts(without(before, g.BACK))[-1][2].endswith("prima del ritorno nero-1000-st-2-ombre-1, cinque-1000-st-2-ombre-1")
    assert asked(without(with_shadows(), "cinque-1000-st-2-ombre-1")) == ("PASSO CON OMBRE +1", "SERVE")
    for caps in (with_shadows(), with_2(), with_2(two=0.18, black=-0.25)):  # già fatto, nero a posto, -2 non batte -1
        assert asked(caps) == ("CATTURE", "MANCA")
    assert outcome(before) == ("ST.2084", g.AUTHOR)  # serviva e non è stato misurato


def test_ombre_1_candidato_solo_con_tutte_e_due_le_condizioni():
    assert outcome(with_shadows()) == ("ST.2084", g.CANDIDATE)
    assert outcome(with_shadows(black=-0.25)) == ("ST.2084", "RESTA -1")
    assert outcome(with_shadows(five=0.18)) == ("ST.2084", "RESTA -1")
    one = with_shadows()
    one["nero-1000-st-2-ombre-1"][NITS[1]] *= 0.85  # basta il gradino a 20 nits
    assert outcome(one) == ("ST.2084", "RESTA -1")
    caps = with_shadows()
    caps[g.BACK][NITS[5]] *= 1.03
    assert outcome(caps) == ("ST.2084", "NESSUN VERDETTO, rimetti 0")


def test_ombre_1_nero_ancora_scuro_i_5_nits_non_servono_piu():
    caps = without(with_shadows(black=-0.25), "cinque-1000-st-2-ombre-1")
    assert outcome(caps) == ("ST.2084", "RESTA -1") and "non potevano cambiare" in g.verdicts(caps)[-1][2]
    assert g.verdicts(without(caps, g.BACK)) == [("CATTURE", "MANCA", g.BACK)]


@pytest.mark.parametrize("off, result", [(0.0, "COME PREVISTO"), (0.04, "COME PREVISTO"), (0.07, "DIVERSO"), (-0.07, "DIVERSO")])
def test_contrasto_43_e_solo_info(off, result):
    caps = with_shadows(black=-0.25)
    before = g.verdicts(caps)
    caps["nero-1000-st-1"] = lift()
    caps[g.CONTRAST] = {n: 0.75 * s for n, s in lift().items()}
    caps[g.CONTRAST][NITS[1]] *= 1 + off
    name, got = g.contrast(caps)[:2]
    assert name == "CONTRASTO 43" and got.startswith("INFO") and result in got
    caps[g.CONTRAST][NITS[0]] = np.nan
    assert g.contrast(caps)[1] == "DA RIFARE" and g.verdicts(caps) == before  # non tocca il verdetto nemmeno se è da rifare


def test_alto_a_contrasto_43_non_tocca_il_verdetto(tmp_path, capsys):
    caps = evening()
    assert g.verdicts({**caps, g.HIGH: dict.fromkeys(NITS, np.nan)}) == g.verdicts(caps)
    capture(tmp_path / g.HIGH_50[0], g.HIGH_50[1])
    capture(tmp_path / "sera", g.HIGH, gain=0.75)
    g.main([str(tmp_path / "sera")])
    text = capsys.readouterr().out
    assert f"{g.HIGH} contro {'/'.join(g.HIGH_50)}" in text and "| -25.0% |" in text and "si distinguono" in text


def test_dall_inizio_alla_fine(tmp_path, capsys):
    gi.shoot(tmp_path / "inclinazione", fake.levels(2.2), tilt=0.001)
    for name in g.ORDER:
        capture(tmp_path, name, gain=0.94 if "st-1" in name else 1.0)
    g.main([str(tmp_path)])
    text = capsys.readouterr().out
    assert "INCLINAZIONE: PASS" in text and "RITORNO A ST 0: PASS" in text and "ST.2084: RESTA 0" in text
    assert text.count("-6.0%") == 6  # luce a 203 e luce massima rispetto a ST 0, sui tre sfondi
    (tmp_path / "altra").mkdir()
    with pytest.raises(AssertionError, match="non previste"):
        g.main([str(tmp_path)])
    (tmp_path / "vuota").mkdir()
    g.main([str(tmp_path / "vuota")])
    text = capsys.readouterr().out
    assert "INCLINAZIONE: MANCA" in text and "ST.2084: NESSUN VERDETTO" in text
