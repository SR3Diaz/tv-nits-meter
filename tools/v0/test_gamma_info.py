"""Test di gamma_info.py e letture_migliori.py su catture finte del video 12."""

from pathlib import Path

import gamma_info as g
import letture_migliori as lm
import numpy as np
import pytest
import seconda_tv
import test_m5b_passo2 as fake

ROOT = Path(__file__).parents[2]


def shoot(folder, segs, tilt=0.0, **kw):
    """Cattura finta con i quadranti: quelli in basso vedono ogni livello elevato a (1 + tilt), cioè un'altra gamma."""
    path = fake.write_capture(folder, segs, **kw) / "frames.csv"
    lines = path.read_text(encoding="utf-8").splitlines()
    i = next(i for i, x in enumerate(lines) if x.startswith("timestamp_ns"))
    lines[i] += ",quad1,quad2,quad3,quad4"
    for j in range(i + 1, len(lines)):
        v = lines[j].split(",")
        dn, full = float(v[7]) - 64, fake.WHITE * float(v[1]) / 1e9
        low = full * max(dn / full, 1e-9) ** (1 + tilt)
        lines[j] += f",{64 + 1.1 * dn},{64 + 1.1 * dn},{64 + 0.9 * low},{64 + 0.9 * low}"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return folder


def test_quadranti_nero_e_numero_di_grigi(tmp_path):
    cap = g.load(shoot(tmp_path / "a", fake.levels(2.2), tilt=0.02), 12)
    # ombreggiatura 1,1 contro 0,9: si annulla nel rapporto; resta solo la gamma diversa della metà in basso
    assert g.quad_gammas(cap) == pytest.approx([2.2, 2.2, 2.244, 2.244], abs=0.01)
    assert g.black_white(cap) == pytest.approx(0.004, rel=0.05)
    assert g.mean_gamma(cap["patches"]) == (pytest.approx(2.2, abs=0.01), 8)
    assert max(map(abs, g.settling(cap).values())) < 0.003
    dark = g.load(shoot(tmp_path / "b", fake.levels(2.95, white=12500)), 12)
    assert "7 grigi di 8: si confronta solo" in g.lines(dark)[0]


def test_assestamento_e_secondo_3(tmp_path):
    def slow(x, before, after):  # un grigio parte il 10% troppo luminoso e scende in circa 3 s
        return after * (1 + 0.1 * np.exp(-x) * (after < before))
    folder = shoot(tmp_path / "a", fake.levels(2.2), ramp=slow)
    one, three = g.load(folder, 12), g.load(folder, 12, g.LATE_S)
    assert all(-0.03 < d < -0.005 for d in g.settling(one).values())
    first, late = g.mean_gamma(one["patches"])[0], g.mean_gamma(three["patches"])[0]
    assert first < late < 2.2 + 0.005  # dal secondo 3 è più vicina al vero


def test_nero_anche_con_altri_tempi_e_senza_quadranti(tmp_path, monkeypatch):
    monkeypatch.setattr(fake, "EXPOSURES", [0.010, 0.040, 0.120])
    cap = g.load(fake.write_capture(tmp_path / "a", fake.levels(2.2)), 12)
    assert g.quad_gammas(cap) is None
    assert g.black_white(cap) == pytest.approx(0.004, rel=0.05)


def test_seconda_tv_stampa_le_righe_info(tmp_path, capsys):
    (tmp_path / "lg").mkdir()
    shoot(tmp_path / "lg/oggi-1", fake.levels(2.2, 12000.0))
    seconda_tv.main([str(tmp_path / "lg")])
    out = capsys.readouterr().out
    assert all(x in out for x in ("INFO gamma media", "INFO quadranti", "INFO nero / bianco 0.", "INFO assestamento")), out


def evening(normal=(0.05, 0.06, 0.055), **other):
    """Gamma per quadrante con una differenza alto − basso data; la media resta 2,17."""
    split = dict(zip(lm.NORMAL, normal)) | {"ruotato": -0.055, "inclinato": 0.13, "lontano": 0.06} | other
    return {n: (2.17, [2.17 + d / 2] * 2 + [2.17 - d / 2] * 2) for n, d in split.items()}


def outcome(caps):
    return {n: r for n, r, _ in lm.verdicts(caps)}


@pytest.mark.parametrize(("change", "want"), [
    ({}, "INCLINAZIONE"), ({"inclinato": 0.06, "lontano": 0.13}, "SCHERMO"), ({"lontano": 0.13}, "TUTTE E DUE"),
    ({"inclinato": 0.06}, "NON SI CAPISCE"), ({"lontano": 0.0}, "NON SI CAPISCE"),
    ({"normal": (0.01, 0.08, 0.04)}, "NON SI CAPISCE")])  # rimontando cambia più di quanto le prove possano vedere
def test_quale_risultato_indica_quale_causa(change, want):
    assert outcome(evening(**change))["ESITO"] == want


def test_ruotato_tv_cambiata_e_catture_mancanti():
    assert outcome(evening())["RUOTATO"] == "SEGUE LO SCHERMO"
    assert outcome(evening(ruotato=0.05))["RUOTATO"] == "SEGUE IL TELEFONO"
    assert outcome(evening(ruotato=0.0))["RUOTATO"] == "NON DECIDE"
    moved = evening()
    moved["normale-2"] = 2.20, moved["normale-2"][1]
    assert outcome(moved)["TV"] == "CAMBIATA" and outcome(moved)["ESITO"] == "NON SI CAPISCE"
    half = evening()
    del half["lontano"]
    assert outcome(half)["ESITO"] == "MANCA"
    assert outcome({"normale-1": half["normale-1"]}) == {"ESITO": "MANCA"}


def test_cattura_vera_ridotta_gli_stessi_numeri_di_core():
    """Lo stesso file e gli stessi attesi di RealCaptureTest.kt: se script e core si separano, uno dei due test fallisce."""
    cap = g.load(ROOT / "core/src/test/resources/gamma-gioco-c13-l38", 12)
    assert g.mean_gamma(cap["patches"]) == (pytest.approx(2.172772, abs=1e-5), 8)
    grey = {p["seg"]["code"]: p["gamma"] for p in cap["patches"] if p["seg"]["role"] == "gammaGrey"}
    assert grey == pytest.approx({852: 2.108130, 765: 2.157962, 677: 2.171819, 590: 2.168140, 502: 2.158058,
                                  414: 2.163198, 327: 2.176919, 239: 2.177363}, abs=1e-5)


@pytest.mark.parametrize("missing", ["", "null"])
def test_telefono_che_non_riporta_fuoco_e_apertura(tmp_path, missing):
    """Vuoto o "null" (app di cattura fino al 2026-12-22) in tutti i frame: gli stessi numeri (ADR 0038)."""
    source = ROOT / "core/src/test/resources/gamma-gioco-c13-l38"
    text = (source / "frames.csv").read_text(encoding="utf-8")
    assert text.count(",9.999999,1.6,") > 2000
    (tmp_path / "frames.csv").write_text(text.replace(",9.999999,1.6,", f",{missing},{missing},"), encoding="utf-8")
    assert g.mean_gamma(g.load(tmp_path, 12)["patches"]) == g.mean_gamma(g.load(source, 12)["patches"])
    # riportati solo a volte: quei frame si scartano, il grigio al 20% non è più lo stesso
    (tmp_path / "frames.csv").write_text(text.replace(",9.999999,1.6,", f",{missing},1.6,", 1), encoding="utf-8")
    assert g.mean_gamma(g.load(tmp_path, 12)["patches"])[1] == 0


def test_confronto_tra_le_due_versioni_del_video_12(tmp_path, capsys):
    """La TV finta segue 2,2 per tutti e due i video: codici diversi, stessa gamma (ADR 0042)."""
    two = next(s for s in g.a.MANIFEST["sequences"] if (s["id"], s["version"]) == (12, 2))["segments"]

    def light(segments, gamma):
        return [(s["durationS"], fake.WHITE * (0.004 if s["role"] == "gammaBlack" else ((s["code"] - 64) / 876) ** gamma)) for s in segments]
    hevc = fake.write_capture(tmp_path / "hevc", light(fake.SEGMENTS, 2.2))
    same = fake.write_capture(tmp_path / "h264", light(two, 2.2), version=2)
    other = fake.write_capture(tmp_path / "altra", light(two, 2.26), version=2)
    assert g.main([str(hevc), str(same), "--confronta"]) == 0
    assert "grigi 8 di 8" in capsys.readouterr().out
    assert g.main([str(hevc), str(other), "--confronta"]) == 1
    with pytest.raises(AssertionError, match="preambolo non letto"):  # una versione che non esiste
        g.load(fake.write_capture(tmp_path / "x", light(two, 2.2), version=3), 12)


@pytest.mark.parametrize("code", [852, 240])
def test_un_solo_grigio_oltre_il_limite_basta_a_bocciare_il_video_nuovo(tmp_path, code):
    """0,05 vale per tutti gli otto grigi, 90% compreso (ADR 0042): la media da sola non se ne accorge."""
    two = next(s for s in g.a.MANIFEST["sequences"] if (s["id"], s["version"]) == (12, 2))["segments"]

    def light(segments, moved):
        return [(s["durationS"], fake.WHITE * (0.004 if s["role"] == "gammaBlack" else ((s["code"] - 64) / 876) ** (2.2 + moved * (s["code"] == code))))
                for s in segments]
    hevc = fake.write_capture(tmp_path / "hevc", light(fake.SEGMENTS, 0))
    for moved, expected in ((0.04, 0), (0.06, 1)):
        h264 = fake.write_capture(tmp_path / f"h264-{moved}", light(two, moved), version=2)
        assert g.main([str(hevc), str(h264), "--confronta"]) == expected, moved
