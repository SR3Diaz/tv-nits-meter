"""Test di prove_finali.py, scritti prima delle catture (ADR 0054; ADR 0051, sezione 8)."""
import numpy as np
import prove_finali as g
import pytest
import test_gamma_info as gi
import test_m5b_passo2 as fake
from test_hdr10plus_film import capture
from test_picco_fase2 import NITS, levels

PERCENTS = (90, 80, 70, 60, 50, 40, 30, 20)


def greys(low, white=100.0, high=2.22, **at):
    """Gamma high al 50%, low al 20%, 2,20 agli altri; at: {"p90": gamma}."""
    x = {**dict.fromkeys(PERCENTS, 2.20), 50: high, 20: low}
    return {k: at.get(f"p{k}", v) for k, v in x.items()}, white


def last(first, lower, back, bar="si"):
    return g.shadows(first, lower, back, bar)[-1][1]


@pytest.mark.parametrize("gain, result", [(0.014, "SCARTATO"), (0.016, g.LIMIT), (0.024, g.LIMIT), (0.026, "CANDIDATO, decide l'autore"), (-0.02, "SCARTATO")])
def test_ombre_candidato_scartato_o_al_limite(gain, result):
    assert last(greys(2.14), greys(2.14 + gain), greys(2.14)) == result


def test_il_miglioramento_e_sulla_media_dei_due_riferimenti():
    assert last(greys(2.135), greys(2.17), greys(2.145)) == "CANDIDATO, decide l'autore"
    text = g.shadows(greys(2.135), greys(2.17), greys(2.145), "si")[1][2]
    assert "+0.030 in meno" in text


def test_barra_17_per_prima():
    assert last(None, None, None, "no") == "SCARTATO" and last(None, None, None, None) == "MANCA LA BARRA 17"
    assert g.shadows(greys(2.14), None, None, "si")[0][:2] == ("CATTURE", "MANCA")


def test_ritorno_dal_20_all_80():
    good = greys(2.14), greys(2.18)
    assert last(*good, greys(2.161)) == "NESSUN VERDETTO"
    assert last(*good, greys(2.14, p90=2.40)) == "CANDIDATO, decide l'autore"  # il 90% non si giudica
    assert last(*good, greys(np.nan)) == "DA RIFARE"


def test_media_e_bianco():
    assert last(greys(2.14), greys(2.18, white=98.9), greys(2.14)) == "SCARTATO"
    assert last(greys(2.14), greys(2.18, white=99.1), greys(2.14)) == "CANDIDATO, decide l'autore"
    up = {k: v + 0.06 for k, v in greys(2.18)[0].items()}
    assert last(greys(2.14), (up, 100.0), greys(2.14)) == "SCARTATO"


OLD = levels(1000, 0.04)


def film(low, high=OLD, shown="si"):
    return g.contrast(low, high, OLD, shown)[-1][1]


def climbs(count, bend=0.04):
    """Luce ferma a 1000 nits tranne i primi count gradini oltre."""
    x = levels(1000, bend)
    for i, n in enumerate([n for n in NITS if n > 1010][:count]):
        x[n] = x[1004.192] * 1.05 ** (i + 1)
    for n in [n for n in NITS if n > 1010][count:]:
        x[n] = x[1004.192]
    return x


def test_film_almeno_2_gradini_in_piu():
    flat = climbs(0)
    for count, result in ((1, "INFO, SCARTATO"), (2, "INFO, CANDIDATO"), (5, "INFO, CANDIDATO")):
        assert g.contrast(climbs(count), flat, flat, "si")[-1][1] == result


def test_film_errore_al_massimo_2_punti_in_piu():
    flat = climbs(0)
    assert g.contrast(climbs(5, 0.055), flat, flat, "si")[-1][1] == "INFO, CANDIDATO"
    assert g.contrast(climbs(5, 0.065), flat, flat, "si")[-1][1] == "INFO, SCARTATO"


def test_film_controllo_sul_50():
    flat = climbs(0)
    for other in (climbs(1), climbs(0, 0.065)):  # sale oltre i 1000, o errore diverso di oltre 2 punti
        assert [v[1] for v in g.contrast(climbs(5), other, flat, "si")] == ["FAIL", "INFO, NESSUN VERDETTO"]


def test_film_senza_hdr10plus_o_con_gradini_saturi():
    flat = climbs(0)
    for shown in ("no", None):
        assert g.contrast(climbs(5), flat, flat, shown)[-1][1] == "NESSUN VERDETTO"
    assert g.contrast({**climbs(5), 904.317: np.nan}, flat, flat, "si")[-1][1] == "INFO, NESSUN VERDETTO"
    assert "1 non leggibili" in g.contrast({**climbs(5), NITS[-1]: np.nan}, flat, flat, "si")[-1][2]
    assert g.contrast(None, flat, flat, "si")[0][1] == "MANCA"


def test_ombre_dall_inizio_alla_fine(tmp_path, capsys):
    for folder in (tmp_path / "st-basso" / "inclinazione", tmp_path / "sera" / "ombre-1", tmp_path / "sera" / "ombre0"):
        folder.parent.mkdir(exist_ok=True)
        gi.shoot(folder, fake.levels(2.2))
    g.main(["ombre", str(tmp_path / "sera"), "--barra-17", "si"])
    text = capsys.readouterr().out
    assert "RITORNO A OMBRE 0: PASS" in text and "b) MEDIA: SÌ" in text and "OMBRE -1: SCARTATO" in text


def test_film_dall_inizio_alla_fine(tmp_path, capsys):
    b = g.film.SEQ_B["file"]
    capture(tmp_path / "hdr10plus-film" / "b", b)
    capture(tmp_path / "sera" / "film-50", b)
    capture(tmp_path / "sera" / "film-43", b, stop=1300)
    g.main(["film", str(tmp_path / "sera"), "--hdr10plus", "si"])
    text = capsys.readouterr().out
    assert "CONTROLLO SUL 50: PASS" in text and "CONTRASTO 43: INFO, CANDIDATO gradini distinti 3 contro 0" in text


def shot(r=1.0, b=1.0, white=100.0, near=0.79, poses=(8, 33), lost=None):
    """Riferimento con R/G e B/G uguali a ogni grigio; r e b spostano solo bianco e 90%. Ogni posa ha un suo colore."""
    rgb = {k: {e: np.array([(1 + e / 1000) * (r if k >= 90 else 1), 1.0, (1 - e / 1000) * (b if k >= 90 else 1)]) for e in poses} for k in (100, *PERCENTS)}
    return {"rgb": rgb, "gamma": {}, "white": white, "near": near, "top": 0.2, "lost": lost}


def above(**kw):
    return [v[1] for v in g.above_40({"ombre0": shot(), **{k.replace("_", "-"): v for k, v in kw.items()}})]


@pytest.mark.parametrize("r, b, verso", [(0.989, 1.0, "blu-verde"), (0.989, 1.012, "blu"), (1.02, 1.02, "rosa"), (0.98, 0.98, "verde"), (1.0, 0.98, "giallo")])
def test_dominante_e_verso(r, b, verso):
    lines = g.above_40({"ombre0": shot(), "contrasto-45": shot(r, b), "contrasto-50": shot(0.991, 1.009), "contrasto-40": shot()})
    assert lines[0][1] == "INFO, DOMINANTE" and f"({verso}" in lines[0][2] and lines[2][1] == "INFO, NESSUNA DOMINANTE" and lines[-1][1] == "PASS"


def test_bianco_schiacciato_oltre_2_punti():
    got = above(contrasto_45=shot(near=0.809), contrasto_50=shot(near=0.811))
    assert got[1] == "INFO, BIANCO NON SCHIACCIATO" and got[3] == "INFO, BIANCO SCHIACCIATO" and got[-1] == "MANCA"


def test_il_colore_si_confronta_alla_stessa_posa():
    assert above(contrasto_45=shot(poses=(8,)))[0] == "INFO, NESSUNA DOMINANTE"  # a 33 ms il colore finto è diverso del 2,5%


def test_ritorno_a_40():
    for back, result in ((shot(0.996, white=101.9), "PASS"), (shot(0.994), "FAIL"), (shot(white=102.1), "FAIL"), (shot(lost=3), "FAIL")):
        assert above(contrasto_40=back)[-1].startswith(result)


def test_90_confuso_col_bianco():
    assert above(contrasto_50=shot(lost=1))[1] == "SENZA NUMERI" and above(contrasto_50=shot(near=np.nan))[1] == "SENZA NUMERI"


def tinted(folder, red=1.0, white=fake.WHITE):
    """Video 12 finto a colori: red moltiplica il rosso solo quando la luce supera l'85% del bianco."""
    path = fake.write_capture(folder, fake.levels(2.2, white)) / "frames.csv"
    lines = path.read_text(encoding="utf-8").splitlines()
    i = next(i for i, x in enumerate(lines) if x.startswith("timestamp_ns"))
    lines[i] += ",mean_r,mean_b"
    for j in range(i + 1, len(lines)):
        v = lines[j].split(",")
        dn = float(v[7]) - 64
        lines[j] += f",{64 + 0.5 * dn * (red if dn / (float(v[1]) / 1e9) > 0.85 * white else 1)},{64 + 0.6 * dn}"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_contrasto_dall_inizio_alla_fine(tmp_path, capsys):
    for name, kw in (("ombre0", {}), ("contrasto-45", {"white": 1.1 * fake.WHITE}), ("contrasto-50", {"red": 0.95}), ("contrasto-40", {})):
        tinted(tmp_path / name, **kw)
    g.main(["contrasto", str(tmp_path)])
    text = capsys.readouterr().out
    assert "CONTRASTO 45: INFO, NESSUNA DOMINANTE" in text and "luce del bianco +10.0%" in text and "RITORNO A 40: PASS" in text
    assert "CONTRASTO 50: INFO, DOMINANTE 100% R/G -5.00% B/G" in text and "(blu-verde, meno rosso)" in text


def lit(mean=2.19, r=1.0, top=0.2, lost=None, white=100.0, greys=8):
    gamma = {k: 2.2 if i < greys else np.nan for i, k in enumerate((90, 80, 70, 60, 50, 40, 30, 20))}
    return {**shot(r, white=white, lost=lost), "mean": mean, "dark": 0.0002, "top": top, "gamma": gamma}


@pytest.mark.parametrize("x, result", [
    (lit(2.209, 0.991, white=120), "INFO, VA BENE"), (lit(2.211), "INFO, NON VA BENE"), (lit(2.169), "INFO, NON VA BENE"), (lit(r=0.989), "INFO, NON VA BENE"),
    (lit(top=0.81), "INFO, NON VA BENE"), (lit(lost=2), "INFO, NON VA BENE"), (lit(greys=7), "INFO, NON VA BENE"), (None, "MANCA")])
def test_luminosita_35(x, result):
    last = g.brighter(lit(), x)[-1]
    assert last[1].startswith(result) and ("+20.0%" in last[2]) == (x is not None and x["white"] == 120)


def test_luminosita_35_senza_un_riferimento_buono():
    assert g.brighter(None, lit())[-1][1] == "MANCA" and g.brighter(lit(greys=7), lit())[-1][1] == "NESSUN VERDETTO"


def test_luminosita_dall_inizio_alla_fine(tmp_path, capsys):
    tinted(tmp_path / "contrasto-40")
    tinted(tmp_path / "luminosita-35", white=1.2 * fake.WHITE)
    g.main(["luminosita", str(tmp_path)])
    text = capsys.readouterr().out
    assert "LUMINOSITÀ 35: INFO, VA BENE" in text and "luce del bianco +20.0%" in text and "R/G, B/G contro contrasto-40" in text


def test_bianco_contro_il_90_della_stessa_cattura():
    rgb = {100: {8: np.array([0.98, 1.0, 1.01])}, 90: {8: np.array([1.0, 1.0, 1.0]), 33: np.array([1.1, 1.0, 1.0])}}
    assert g.inside(rgb) == pytest.approx((-0.02, 0.01)) and g.inside({100: rgb[100]}) is None and g.inside({100: rgb[100], 90: {33: rgb[90][33]}}) is None


def test_ritorno_fallito_toglie_il_verdetto():
    assert set(above(contrasto_45=shot(0.98), contrasto_50=shot(), contrasto_40=shot(0.994))[:-1]) == {"NESSUN VERDETTO"}


def test_riferimento_senza_numeri():
    assert g.above_40({"ombre0": shot(near=np.nan), "contrasto-45": shot()})[0][1] == "SENZA NUMERI"


def test_film_sdr_dall_inizio_alla_fine(tmp_path, capsys):
    for name, kw in (("film-45", {}), ("film-40", {"white": 0.9 * fake.WHITE}), ("film-49", {"red": 0.97}), ("film-40-l30", {"white": 1.1 * fake.WHITE}), ("film-45-fine", {})):
        tinted(tmp_path / name, **kw)
    g.main(["film-sdr", str(tmp_path)])
    text = capsys.readouterr().out
    assert "FILM 40: INFO, NESSUNA DOMINANTE" in text and "luce del bianco -10.0%" in text and "RITORNO A 45: PASS" in text
    assert "FILM 40 L30: INFO, NESSUNA DOMINANTE" in text and "luce del bianco +10.0%" in text
    assert "FILM 49: INFO, DOMINANTE 100% R/G -3.00%" in text and "stessa cattura: R/G -3.00%" in text and "media 2.200" in text
