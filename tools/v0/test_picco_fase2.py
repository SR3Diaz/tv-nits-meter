"""Test di picco_fase2.py su catture finte e sui numeri della fase 1, scritti prima della serata alla TV (ADR 0050)."""
import csv
import json
import shutil

import numpy as np
import picco_fase2 as g
import pytest
import test_gamma_info as gi
import test_m5b_passo2 as fake
import test_m5b_saturazione as sdr
import test_m5b_saturazione_hdr as hdr

NITS = [s["nits"] for s in g.SEQUENCES["f2-nero-1000-nits.mp4"]["segments"]]


def capture(root, name, stop=1000, gain=1.0, video=None):
    """Cattura finta: PQ esatta fino a stop, poi ferma; tra i gradini nero, o niente se lo sfondo è grigio."""
    kind, peak = name.split("-")[:2]
    file = f"f2-{kind}-{peak}-nits.mp4"
    seq, white = g.SEQUENCES[file], hdr.WHITE * gain
    parts = hdr.preamble(0, seq["version"], white)
    for s in seq["segments"]:
        parts += [(s["durationS"], white * hdr.sdr.SENSOR.sum(axis=1) * min(s["nits"], stop) / 203.703)]
        if kind == "nero":
            parts.append((5, 0.0))
    folder = sdr.write(root / name, [*parts, (9, 0.0)])
    (folder / "video.txt").write_text((video or file) + "\n", encoding="utf-8")
    return folder


def levels(stop=1000.0, bend=0.0):
    """Luce per gradino, ferma da stop in su; bend: quanto la curva si allontana dalla PQ, in ln, alternando i gradini."""
    return {n: min(n, stop * 1.005) * np.exp(bend * (-1) ** i) for i, n in enumerate(NITS)}


def series(**bends):
    """Tutta la serie su nero; bends: {"n1200": errore}. Senza, l'errore è 0,10."""
    return {k: levels(5000, bends.get(f"n{n}", 0.10)) for k, n in g.BLACK.items()}


def results(caps):
    return {n: r for n, r, _ in g.verdicts(caps)}


def test_i_sei_video_di_una_serie_cambiano_solo_nel_picco():
    for kind, version in (("nero", 4), ("grigio", 5)):
        seqs = [g.SEQUENCES[f"f2-{kind}-{n}-nits.mp4"] for n in g.PEAKS]
        assert {(s["id"], s["version"]) for s in seqs} == {(0, version)}
        same = [{k: v for k, v in s.items() if k not in ("file", "masterDisplay")} for s in seqs]
        assert all(s == same[0] for s in same)
        assert [s["masterDisplay"].split("L(")[1] for s in seqs] == [f"{n},50)" for n in g.PEAKS]


@pytest.mark.parametrize("name", ["nero-1500", "grigio-1200"])
def test_legge_tutti_i_gradini_anche_a_10_nits(tmp_path, name):
    got = g.read(capture(tmp_path, name), name)
    assert list(got) == NITS and np.isfinite(list(got.values())).all()
    assert got[NITS[0]] / got[203.703] == pytest.approx(NITS[0] / 203.703, rel=0.03)
    assert got[NITS[-1]] / got[203.703] == pytest.approx(1000 / 203.703, rel=0.01)


def test_rifiuta_il_video_sbagliato(tmp_path):
    with pytest.raises(AssertionError, match="serviva f2-nero-800"):
        g.read(capture(tmp_path, "nero-800", video="f2-nero-600-nits.mp4"), "nero-800")
    folder = capture(tmp_path, "nero-600")
    (folder / "video.txt").write_text("f2-grigio-600-nits.mp4", encoding="utf-8")
    with pytest.raises(AssertionError, match="preambolo"):  # nome giusto per la cartella, immagini dell'altra serie
        g.read(folder, "grigio-600")


def test_errore_uguale_a_quello_calcolato_sulla_fase_1():
    caps = {}
    lines = (gi.ROOT / "docs/validation/m5b-2026-12-26-picco-gioco-hdr.csv").read_text(encoding="utf-8").splitlines()
    for r in csv.DictReader(x for x in lines if not x.startswith("#")):
        caps.setdefault(r["capture"], {})[float(r["nits_nominal"])] = float(r["s_green"])
    got = {k: 100 * g.error(caps[k], 100, 1000) for k in "acef"}
    assert got == pytest.approx({"a": 4.6, "c": 15.2, "e": 8.1, "f": 17.5}, abs=0.06)


def test_errore_solo_da_50_al_picco_e_senza_scala():
    x = levels()
    assert g.judged(x, 1000) == pytest.approx(0, abs=0.003)
    assert g.judged({n: 7 * s for n, s in x.items()}, 1000) == pytest.approx(g.judged(x, 1000))
    assert g.judged({**x, NITS[0]: 1.0, NITS[1]: np.nan}, 1000) == g.judged(x, 1000)  # 10 e 20 nits sono INFO
    assert g.judged(x, 2000) > 0.1  # ferma a 1000: oltre conta come errore


def test_pari_entro_2_punti_vince_il_piu_alto():
    assert g.ranking({600: 0.05, 800: 0.031, 1000: 0.03, 1200: 0.049, 1500: 0.051, 2000: 0.2}) == (1200, 1000)
    assert g.ranking({600: 0.01, 800: 0.05, 1000: 0.04}) == (600, 1000)


def test_verdetto_e_verifica_su_grigio():
    caps = series(n1200=0.03, n800=0.06)
    assert results(caps) == {"1000 ALL'INIZIO E ALLA FINE": "PASS", "PICCO": "1200", "VERIFICA SU GRIGIO": "MANCA"}
    ok = {**caps, "grigio-1200": levels(5000, 0.05), "grigio-800": levels(5000, 0.04)}
    assert results(ok)["VERIFICA SU GRIGIO"] == "PASS"  # invertito, ma entro 2 punti
    bad = {**ok, "grigio-1200": levels(5000, 0.08)}
    assert "INVERTITO" in results(bad)["VERIFICA SU GRIGIO"]


def test_confronto_alla_pari_da_50_a_600():
    """2000 vince fino al suo picco, ma nella zona comune sta oltre 2 punti dal migliore: decide l'autore."""
    def bent(low, high):  # errore low da 50 a 600, high sopra
        return {n: s * np.exp((low if n < 605 else high) * (-1) ** i) for i, (n, s) in enumerate(levels(5000).items())}
    caps = {**series(n2000=0.0, n600=0.09), "nero-2000": bent(0.06, 0.0), "nero-1500": bent(0.01, 0.12)}
    got = {n: (r, t) for n, r, t in g.verdicts(caps)}
    assert got["PICCO"][0] == "DECIDE L'AUTORE" and "VERIFICA SU GRIGIO" not in got
    assert "da 50 al picco: 2000" in got["PICCO"][1] and "da 50 a 600: 1500 1.0%" in got["PICCO"][1]
    assert results({**caps, "nero-1500": bent(0.045, 0.12)})["PICCO"] == "2000"  # entro 2 punti anche lì


def test_colore_solo_info_e_solo_con_il_picco_vincente(tmp_path):
    copies = json.loads((g.HERE / "colore-picco-kodi.json").read_text(encoding="utf-8"))
    kodi = json.loads((g.HERE / "video-kodi.json").read_text(encoding="utf-8"))
    base = next(s for s in kodi["sequences"] if s["file"] == "0k-saturazione-hdr-kodi.mp4")
    assert copies == {**kodi, "sequences": [{**base, "file": f"0k-picco-{n}-nits.mp4", "masterDisplay": base["masterDisplay"].replace("L(1000,", f"L({n},")}
                                            for n in g.PEAKS if n != 1000]}
    assert g.colors(tmp_path, 1200) == []  # è la prima cosa da saltare
    for n in (25, 26):
        folder = hdr.video(tmp_path / f"colore-{n}", sat=1 + (n - 25) * 0.03)
        (folder / "video.txt").write_text("0k-picco-1200-nits.mp4", encoding="utf-8")
    text = "\n".join(g.colors(tmp_path, 1200))
    assert text.count("INFO") == 2 and text.count("somma") == 4 and text.count("giallo") == 4
    assert g.colors(tmp_path, None) == g.colors(tmp_path, 1200)
    assert "serviva ['0k-saturazione-hdr-kodi.mp4']" in g.colors(tmp_path, 1000)[0]


def test_colore_26_solo_se_migliore_in_tutti_e_due(monkeypatch):
    def choose(sums, lights, bad=()):
        monkeypatch.setattr(g.somma, "total", lambda c: sums[c["n"]])
        monkeypatch.setattr(g.somma, "lights", lambda c, m, sat: {"rosso": lights[c["n"]]})
        return g.colour_choice({f"colore-{n}": {"n": n, "redo": None, "bad": bad} for n in (25, 26)}, None)[0]
    assert choose({25: 0.95, 26: 0.98}, {25: 0.90, 26: 0.95}) == "26"
    assert choose({25: 0.95, 26: 0.98}, {25: 0.95, 26: 1.10}) == "RESTA 25"  # meglio solo la somma
    assert choose({25: 0.98, 26: 1.03}, {25: 0.90, 26: 0.95}) == "RESTA 25"  # meglio solo i colori
    assert choose({25: 0.95, 26: 0.95}, {25: 0.90, 26: 0.95}) == "RESTA 25"
    assert choose({25: 0.95, 26: 0.98}, {25: 0.90, 26: 0.95}, bad=[("rosso", 100)]) == "NESSUNA SCELTA"


def test_nessun_verdetto_se_la_serie_si_sposta_o_manca_qualcosa():
    caps = series()
    moved = {**caps, g.END: {n: s * (1.03 if n > 1900 else 1) for n, s in caps[g.END].items()}}
    assert results(moved) == {"1000 ALL'INIZIO E ALLA FINE": "FAIL", "PICCO": "NESSUN VERDETTO"}
    assert results({**caps, "nero-800": {**caps["nero-800"], NITS[5]: np.nan}}) == {"SERIE": "DA RIFARE"}
    del caps["nero-1500"]
    assert results(caps) == {"SERIE SU NERO": "MANCA"}


def test_inclinazione():
    assert g.tilt([2.208, 2.207, 2.174, 2.173])[1] == "PASS"  # la cattura buona del 2026-12-26
    assert g.tilt([2.213, 2.222, 2.138, 2.145])[1] == "RADDRIZZARE"
    assert g.tilt(None)[1] == "DA RIFARE"


def test_dall_inizio_alla_fine(tmp_path, capsys):
    gi.shoot(tmp_path / "inclinazione", fake.levels(2.2), tilt=0.001)
    first = capture(tmp_path, g.START)
    for name, peak in list(g.BLACK.items())[1:]:  # le immagini della serie sono le stesse: basta cambiare il nome letto
        shutil.copytree(first, tmp_path / name)
        (tmp_path / name / "video.txt").write_text(f"f2-nero-{peak}-nits.mp4", encoding="utf-8")
    shutil.rmtree(tmp_path / "nero-600")
    capture(tmp_path, "nero-600", stop=300)  # lontana dalla PQ: il secondo è 800
    capture(tmp_path, "grigio-1000")
    (tmp_path / "grigio-800").mkdir()  # cattura rotta: si segnala e si va avanti
    g.main([str(tmp_path)])
    text = capsys.readouterr().out
    assert "INCLINAZIONE: PASS" in text and "PICCO: 1000" in text and "si ferma a 1004 nits" in text
    assert "grigio-800: DA RIFARE" in text and "VERIFICA SU GRIGIO: MANCA grigio-800" in text
