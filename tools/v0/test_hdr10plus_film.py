"""Test di hdr10plus_film.py su catture finte, scritti prima delle catture alla TV (ADR 0051)."""
import shutil

import hdr10plus_film as g
import numpy as np
import pytest
import test_gamma_info as gi
import test_m5b_passo2 as fake
import test_m5b_saturazione as sdr
import test_m5b_saturazione_hdr as hdr

NITS = [s["nits"] for s in g.SEQ_A["segments"]]


def capture(folder, video, stop=1000, version=6):
    parts = hdr.preamble(0, version, hdr.WHITE)
    for s in g.SEQ_A["segments"]:
        parts += [(s["durationS"], hdr.WHITE * hdr.sdr.SENSOR.sum(axis=1) * min(s["nits"], stop) / 203.703), (5, 0.0)]
    folder = sdr.write(folder, [*parts, (9, 0.0)])
    (folder / "video.txt").write_text(video + "\n", encoding="utf-8")
    return folder


def levels(bend=0.0, **at):
    """PQ esatta, piegata di bend in ln a gradini alterni; at: {"n1004": fattore} su un gradino solo."""
    return {n: n * np.exp(bend * (-1) ** i) * at.get(f"n{n:.0f}", 1) for i, n in enumerate(NITS)}


def results(a1, b, a2, shown="si"):
    return {n: r for n, r, _ in g.verdicts({"a1": a1, "b": b, "a2": a2}, shown)}


def test_regole_dell_autore():
    assert (g.two.TILT_MAX, g.REPEAT_MAX, g.CHANGE_MIN, g.BETTER_MIN, g.LOW, g.HIGH) == (0.04, 0.02, 0.04, 0.02, 50, 1000)


def test_le_due_a_entro_il_2_per_cento():
    a = levels()
    assert results(a, a, levels(n2004=1.019))["A PRIMA E DOPO"] == "PASS"
    for bad in (levels(n2004=1.021), levels(n50=0.979)):
        assert results(a, levels(0.3), bad) == {"A PRIMA E DOPO": "FAIL", "HDR10+": "NESSUN VERDETTO"}
    assert results(a, a, levels(n20=1.5))["A PRIMA E DOPO"] == "PASS"  # sotto i 50 nits è INFO


def test_cambia_solo_oltre_il_4_per_cento_tra_50_e_1000():
    a = levels()
    for at, want in (({"n1004": 1.041}, "CAMBIA"), ({"n50": 0.959}, "CAMBIA"), ({"n1004": 1.039}, "NON CAMBIA"),
                     ({"n1103": 1.5}, "NON CAMBIA"), ({"n20": 1.5}, "NON CAMBIA")):
        assert results(a, levels(**at), a)["B CONTRO A"] == want, at


def test_b_si_confronta_con_la_media_delle_due_a():
    # +4,9% sulla prima A ma +3,9% sulla media: non cambia
    assert results(levels(), levels(n401=1.0493), levels(n401=1.0195))["B CONTRO A"] == "NON CAMBIA"


def test_migliore_solo_oltre_2_punti():
    for a, b, want in ((0.05, 0.029, "B, HDR10+"), (0.05, 0.031, "PARI"), (0.03, 0.051, "A, SOLO HDR10"), (0.03, 0.049, "PARI")):
        assert results(levels(a), levels(b), levels(a))["PIÙ VICINO ALLA PQ"] == want, (a, b)


def test_se_la_tv_non_mostra_hdr10plus_si_scrive():
    a = levels()
    text = lambda shown: g.verdicts({"a1": a, "b": a, "a2": a}, shown)[-1]
    assert text("no")[1] == "NO" and "non dimostra" in text("no")[2]
    assert text(None)[1] == "MANCA" and text("si")[1] == "SÌ"


def test_catture_mancanti_o_non_leggibili():
    a = levels()
    assert g.verdicts({"a1": a})[0] == ("CATTURE", "MANCA", "b, a2")
    assert results(a, {**a, NITS[5]: np.nan}, a) == {"CATTURE": "DA RIFARE"}
    assert "CATTURE" not in results(a, {**a, NITS[0]: np.nan}, a)  # 10 nits è INFO


def test_rifiuta_nome_o_preambolo_sbagliato(tmp_path):
    folder = capture(tmp_path / "b", "A-solo-hdr10.mp4")
    with pytest.raises(AssertionError, match="serviva B-hdr10plus"):
        g.two.read_steps(folder, g.SEQ_B)
    old = capture(tmp_path / "a1", "A-solo-hdr10.mp4", version=4)  # le immagini della fase 2, per Kodi
    with pytest.raises(AssertionError, match="preambolo"):
        g.two.read_steps(old, g.SEQ_A)


def test_dall_inizio_alla_fine(tmp_path, capsys):
    gi.shoot(tmp_path / "inclinazione", fake.levels(2.4), tilt=0.001)
    first = capture(tmp_path / "a1", "A-solo-hdr10.mp4")
    shutil.copytree(first, tmp_path / "a2")
    g.main([str(tmp_path)])
    assert "CATTURE: MANCA b" in capsys.readouterr().out
    capture(tmp_path / "b", "B-hdr10plus.mp4", stop=600)
    g.main([str(tmp_path), "--mostrato", "no"])
    text = capsys.readouterr().out
    for want in ("INCLINAZIONE: PASS", "A PRIMA E DOPO: PASS", "B CONTRO A: CAMBIA", "PIÙ VICINO ALLA PQ: A, SOLO HDR10",
                 "HDR10+ SULLA TV: NO", "si ferma a 600 nits"):
        assert want in text, want
