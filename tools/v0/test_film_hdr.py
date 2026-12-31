"""Test di film_hdr.py su catture finte, scritti prima delle catture alla TV (ADR 0051, sezione 6)."""
import shutil

import film_hdr as g
import numpy as np
import pytest
from test_hdr10plus_film import capture as capture_b
from test_picco_fase2 import capture, levels

FLAT = levels(5000, 0.10)
GAME = {(s, v): FLAT for s in g.GAME for v in g.GREYS}


def caps(alto=0.10, second=0.10, basso=0.10, **more):
    """Una serata completa: ogni impostazione con il suo errore, uguale nei quattro video. more: {"alto_nero_plus": gradini}; None la toglie."""
    out = {f"{s}-{v}": levels(5000, e) for s, e in (("basso", basso), ("alto", alto), ("alto-st-2", second)) for v in g.VIDEOS}
    out |= {"ritorno": out["basso-nero-plus"]} | {k.replace("_", "-"): v for k, v in more.items()}
    return {k: v for k, v in out.items() if v is not None}


def results(shots, game=GAME):
    return {n: r for n, r, _ in g.verdicts(shots, game)}


def test_regole_dell_autore_e_catture_previste():
    assert (g.STEP_MAX, g.POINTS, g.REPEAT_MAX, g.alto.LOW, g.alto.TOP) == (0.05, 0.02, 0.02, 50, 1000)
    assert len(g.CAPTURES) == 12 and g.OLD_B not in g.CAPTURES and g.CAPTURES["ritorno"]["file"] == "B-hdr10plus.mp4"


@pytest.mark.parametrize("at, factor, esito", [(1004.192, 1.049, "SÌ"), (1004.192, 1.051, "NO"), (50.188, 0.949, "NO"), (20.068, 1.5, "SÌ"), (1103.407, 1.5, "SÌ")])
def test_simile_a_gioco_entro_il_5_per_cento_da_50_a_1000(at, factor, esito):
    assert results(caps(basso_grigio_1000={**FLAT, at: FLAT[at] * factor}))["FILM SIMILE A GIOCO, BASSO ST 0"] == f"INFO, {esito}"


def test_simile_vuole_anche_l_errore_entro_2_punti():
    flat = levels(5000, 0.0)
    tilted = {n: s * (1.045 if 50 < n < 203 or n > 700 else 0.96 if 203.8 < n < 700 else 1) for n, s in flat.items()}  # sotto il 5%, errore 4%
    assert results(caps(basso_nero_1000=tilted), {**GAME, ("basso", "nero-1000"): flat})["FILM SIMILE A GIOCO, BASSO ST 0"] == "INFO, NO"


@pytest.mark.parametrize("error, esito", [(0.079, "CANDIDATO"), (0.081, "RESTA BASSO"), (0.10, "RESTA BASSO"), (0.13, "RESTA BASSO")])
def test_hdr10_e_hdr10plus_separati(error, esito):
    one = {f"alto_{v}".replace("-", "_"): levels(5000, error) for v in g.GREYS}
    hdr10, second, plus = results(caps(**one)), results(caps(second=error)), results(caps(alto=error))
    assert hdr10["HDR10"].startswith(esito) and hdr10["HDR10+"] == "RESTA BASSO ST 0" and plus["HDR10+"].startswith(esito)
    assert second["HDR10"].startswith(esito) and second["HDR10+"] == "RESTA BASSO ST 0"  # HDR10+ a ST -2 non si giudica


@pytest.mark.parametrize("second, esito", [(0.041, "CANDIDATO ALTO ST 0"), (0.039, "CANDIDATO ALTO ST -2")])
def test_tra_i_due_st_entro_2_punti_di_media_resta_0(second, esito):
    assert results(caps(0.06, second))["HDR10"].startswith(esito)


def test_nero_a_st_2_si_ripete_solo_se_a_st_0_supera_6_9():
    for error, needed in ((0.069, False), (0.070, True)):  # errori veri 6,86% e 6,96%
        shots = caps(alto_nero_1000=levels(5000, error), alto_st_2_nero_1000=None)
        found = {n: t for n, _, t in g.verdicts(shots, GAME)}
        assert found.get("CATTURE") == ("alto-st-2-nero-1000" if needed else None) and ("HDR10" in found) != needed


@pytest.mark.parametrize("worst, esito", [(0.119, "CANDIDATO ALTO ST -2, decide l'autore"), (0.121, "RESTA BASSO ST 0")])
def test_uno_sfondo_peggiore_di_oltre_2_punti_basta_a_bocciare(worst, esito):
    assert results(caps(second=0.03, alto_st_2_grigio_1000=levels(5000, worst)))["HDR10"] == esito


def test_quanto_conta_st_in_hdr10():
    name = "QUANTO CONTA ST IN HDR10, su grigio"
    assert results(caps(0.05, 0.071))[name] == "DIRLO ALL'AUTORE PRIMA DI BASSO"
    assert results(caps(0.05, 0.069))[name] == results(caps(0.09, 0.03))[name] == "INFO"


def test_gradino_non_leggibile_info_sugli_stessi_gradini_per_tutte():
    shots = caps(second=0.05, alto_grigio_1000={**levels(5000, 0.05), 1004.192: np.nan})
    out = {n: (r, t) for n, r, t in g.verdicts(shots, GAME)}
    assert out["HDR10"][0].startswith("INFO, sui gradini leggibili: CANDIDATO") and out["HDR10+"][0] == "RESTA BASSO ST 0"
    assert "1004 nits non leggibili, tolti da tutte" in out["ERRORE, grigio-1000"][1] and "non leggibili" not in out["ERRORE, nero-1000"][1]
    assert g.errors(shots, "grigio-1000")[0]["basso"] == pytest.approx(g.alto.two.error({n: s for n, s in FLAT.items() if n < 1000}, 50, 1000))


def test_catture_della_serata_e_ritorno_mancante():
    done = ("alto-st-2-nero-1000", "alto-st-2-nero-plus", "alto-st-2-grigio-plus")  # non servono
    r = results({k: v for k, v in caps(0.03).items() if k not in done})
    assert "CATTURE" not in r and r["HDR10"].startswith("CANDIDATO")
    r = results(caps(second=0.03, ritorno=None))
    assert r["RITORNO A BASSO"] == "MANCA" and "HDR10" not in r


def test_se_il_ritorno_non_torna_non_vale_niente():
    r = results(caps(0.03, ritorno={n: s * (1.021 if n > 1900 else 1) for n, s in FLAT.items()}))
    assert r["RITORNO A BASSO"] == "FAIL" and r["FILM HDR"] == "NESSUN VERDETTO" and "HDR10" not in r


def test_ingresso():
    usb, game = levels(5000, 0.014), {n: s * (1.0 if n > 203 else 1.2) for n, s in levels(5000, 0.0).items()}
    assert g.source({**usb, 1004.192: usb[1004.192] * 1.049}, usb, game)[1] == "INFO, NON C'ENTRA"
    assert g.source({**usb, 1004.192: usb[1004.192] * 1.051}, usb, game)[1] == "INFO, DIVERSO DA TUTTI E DUE, FERMARSI"
    assert g.source(game, usb, game)[1] == "INFO, COME GIOCO, FERMARSI"


def test_dall_inizio_alla_fine(tmp_path, capsys):
    b = capture_b(tmp_path / "hdr10plus-film" / "b", "B-hdr10plus.mp4")
    grey = capture(tmp_path, "grigio-1000", video="usb-grigio-1000.mp4")
    root = tmp_path / "film-hdr"
    shutil.copytree(b, root / "ritorno")
    shutil.copytree(grey, root / "basso-grigio-1000")
    g.main([str(root)])
    text = capsys.readouterr().out
    assert "RITORNO A BASSO: PASS massimo +0.0%" in text and "DA RIFARE" not in text and "Film, basso-grigio-1000 contro" in text
    (root / "basso-grigio-1000" / "video.txt").write_text("f2-grigio-1000-nits.mp4", encoding="utf-8")
    g.main([str(root)])
    assert "serviva usb-grigio-1000.mp4" in capsys.readouterr().out
