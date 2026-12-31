"""Test di picco_gioco_hdr.py su catture finte, scritti prima della serata alla TV (ADR 0048)."""
import numpy as np
import picco_gioco_hdr as g
import pytest
import test_m5b_saturazione_hdr as hdr

NITS = [s["nits"] for s in hdr.PQ[5]["segments"]]


def capture(root, name, video=None, gain=1.0):
    """Cattura finta con il preambolo del video; video.txt dice il nome letto sullo schermo."""
    file = video or g.EXPECTED[name]
    folder = hdr.pq_video(root / name, g.SEQUENCES[file]["id"], white=hdr.WHITE * gain)
    (folder / "video.txt").write_text(file + "\n", encoding="utf-8")
    return folder


def levels(**change):
    """Luce per gradino, ferma da 1000 nits in su; change: {"n1004": fattore}."""
    return {n: min(n, 1004.192) * change.get(f"n{n:.0f}", 1.0) for n in NITS}


def results(caps):
    return {n: r for n, r, _ in g.verdicts(caps)}


def test_legge_5k_6_e_le_copie_nuove(tmp_path):
    for name in g.EXPECTED:
        got = g.read(capture(tmp_path, name), name)
        assert list(got) == NITS and all(np.isfinite(list(got.values()))), name


def test_le_copie_si_distinguono_solo_dal_nome_letto_sullo_schermo(tmp_path):
    assert {(s["id"], s["version"]) for f, s in g.SEQUENCES.items() if f.startswith("5k")} == {(5, 1)}
    with pytest.raises(AssertionError, match="5k-picco-600-nits.mp4"):
        g.read(capture(tmp_path, "picco-400", "5k-picco-600-nits.mp4"), "picco-400")
    (capture(tmp_path, "a") / "video.txt").unlink()
    with pytest.raises(AssertionError, match=r"manca video\.txt"):
        g.read(tmp_path / "a", "a")
    wrong = capture(tmp_path, "c", "5k-scala-pq-kodi.mp4")  # nome dichiarato giusto, ma il preambolo dice video 5
    (wrong / "video.txt").write_text(g.EXPECTED["c"], encoding="utf-8")
    with pytest.raises(AssertionError, match="preambolo"):
        g.read(wrong, "c")


def test_soglie():
    same = {n: levels() for n in "abcdef"}
    assert results(same) == {"RIPETIBILITÀ": "PASS", "a contro d": "NON CAMBIA", "a contro c": "NON CAMBIA", "e contro f": "NON CAMBIA"}
    assert results({**same, "c": levels(n797=0.95)})["a contro c"] == "CAMBIA"
    assert results({**same, "c": levels(n797=0.97)})["a contro c"] == "NON CAMBIA"
    above = {**same, "c": levels(n4015=0.8)}  # oltre 1000 nits non decide, ma si legge nel testo
    assert results(above)["a contro c"] == "NON CAMBIA"
    assert "oltre 1000 nits: -20.0%" in next(t for n, _, t in g.verdicts(above) if n == "a contro c")


def test_video_9_solo_se_il_6_cambia():
    caps = {n: levels() for n in "abdef"} | {"c": levels(n797=0.9)}
    assert results(caps)["a contro g"] == "MANCA" and "e contro h" not in results(caps)
    text = lambda g9: next((r, t) for n, r, t in g.verdicts({**caps, "g": g9}) if n == "a contro g")
    assert text(levels(n797=0.9))[0] == "CAMBIA" and "picco del mastering" in text(levels(n797=0.9))[1]
    assert text(levels())[0] == "NON CAMBIA" and "MaxCLL o MaxFALL" in text(levels())[1]
    off = {n: levels() for n in "abcde"} | {"f": levels(n600=1.1), "h": levels(n600=1.1)}
    assert results(off)["e contro h"] == "CAMBIA" and "a contro g" not in results(off)


def test_senza_ripetibilita_nessun_verdetto():
    same = {n: levels() for n in "abcdef"}
    for bad in ({"b": levels(n10000=1.03)}, {"b": levels(n100=np.nan)}):
        got = results({**same, **bad})
        assert got.pop("RIPETIBILITÀ") == "FAIL" and set(got.values()) == {"NESSUN VERDETTO"}
    del same["b"]
    got = results(same)
    assert got.pop("RIPETIBILITÀ") == "MANCA" and set(got.values()) == {"NESSUN VERDETTO"}


def test_gradino_illeggibile_o_cattura_mancante():
    same = {n: levels() for n in "abcde"}
    got = results({**same, "d": levels(n600=np.nan)})
    assert (got["a contro d"], got["e contro f"]) == ("DA RIFARE", "MANCA")


def test_dove_la_luce_non_sale_piu():
    assert g.top(levels()) == 1004.192
    assert g.top(levels(n4015=1.03)) == 4014.718  # risale di oltre il 2%: non era ferma
    assert g.top(levels(n4015=1.015)) == 1004.192
    assert g.top({n: n for n in NITS}) is None  # sale fino all'ultimo gradino
    assert g.top(levels(n401=np.nan)) is None


def test_dall_inizio_alla_fine(tmp_path, capsys):
    for name in ("a", "b", "c", "d", "picco-400"):
        capture(tmp_path, name, gain=0.9 if name == "d" else 1.0)
    (tmp_path / "e").mkdir()  # cattura rotta: si segnala e si va avanti
    g.main([str(tmp_path)])
    text = capsys.readouterr().out
    assert "RIPETIBILITÀ: PASS" in text and "a contro d: CAMBIA" in text and "a contro c: NON CAMBIA" in text
    assert "e: DA RIFARE" in text and "e contro f: MANCA" in text and "picco-400" in text
    assert "1004 nits" in text
    (tmp_path / "prova").mkdir()
    with pytest.raises(AssertionError, match="prova"):
        g.main([str(tmp_path)])
