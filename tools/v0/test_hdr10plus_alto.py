"""Test di hdr10plus_alto.py, scritti prima delle catture (ADR 0051, sezione 5)."""
import shutil

import hdr10plus_alto as g
import numpy as np
import pytest
from test_hdr10plus_film import capture
from test_picco_fase2 import NITS, levels


def last(new, old):
    return g.verdicts(new, old, "si")[-1][1]


@pytest.mark.parametrize("bend, esito", [(0.03, "ALTO PIÙ VICINO"), (0.045, "PARI, decide l'autore"), (0.075, "PARI, decide l'autore"), (0.09, "BASSO PIÙ VICINO")])
def test_oltre_2_punti_o_pari(bend, esito):
    b = levels(5000, 0.06)
    assert last({"b-alto": levels(5000, bend), "b-basso": b}, {"b": b}) == esito


def test_nessun_verdetto_se_il_controllo_non_torna():
    b = levels(5000, 0.06)
    moved = {n: s * (1.03 if n > 1900 else 1) for n, s in b.items()}
    assert last({"b-alto": levels(5000), "b-basso": moved}, {"b": b}) == "NESSUN VERDETTO"


def test_gradino_non_leggibile_ci_si_ferma_ed_e_solo_info():
    b = levels(5000, 0.06)
    broken = {**levels(5000), 904.317: np.nan}
    assert g.verdicts({"b-alto": broken}, {"b": b})[0] == ("GRADINI NON LEGGIBILI IN ALTO", "FERMARSI", "904 nits: prima si decide come rifarli")
    assert last({"b-alto": broken, "b-basso": b}, {"b": b}) == "INFO, NESSUN VERDETTO"
    beyond = {**levels(5000), NITS[-1]: np.nan}  # oltre 1000 è INFO: non ferma e non toglie il verdetto
    assert last({"b-alto": beyond, "b-basso": b}, {"b": b}) == "ALTO PIÙ VICINO"


def test_dall_inizio_alla_fine(tmp_path, capsys):
    a, b = g.film.SEQ_A["file"], g.film.SEQ_B["file"]
    first = capture(tmp_path / "basso" / "b", b)
    for name, video in (("b-alto", b), ("b-basso", b), ("a-alto", a)):  # immagini identiche: cambia solo il nome letto
        shutil.copytree(first, tmp_path / "alto" / name)
        (tmp_path / "alto" / name / "video.txt").write_text(video, encoding="utf-8")
    g.main([str(tmp_path / "alto"), str(tmp_path / "basso"), "--mostrato", "si"])
    text = capsys.readouterr().out
    assert "CONTROLLO, B IN BASSO: PASS" in text and "HDR10+ IN ALTO: SÌ" in text
    assert "ALTO CONTRO BASSO: PARI, decide l'autore" in text and "si ferma a 1004 nits" in text
