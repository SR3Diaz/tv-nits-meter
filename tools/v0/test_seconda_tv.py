"""Test di seconda_tv.py su catture finte del video 12, scritti prima della prova sulla LG (ADR 0032)."""

import numpy as np
import pytest
import seconda_tv as p
import test_m5b_passo2 as fake

TODAY, CENTO, ARBITER = [0.008333, 0.033333, 0.133333], [0.010, 0.040, 0.120], [0.008333, 0.050, 0.100]
TIMES = {"tempi-100": CENTO, "arbitro": ARBITER}


@pytest.fixture
def shoot(tmp_path, monkeypatch):
    """Una cattura finta; tilt: quanto un lato della zona è più scuro nelle finestre, ma non nello schermo uniforme."""
    def one(name, gamma=2.2, white=12000.0, tilt=0.0, version=1):
        monkeypatch.setattr(fake, "EXPOSURES", TIMES.get(name, TODAY))
        monkeypatch.setattr(fake, "SEGMENTS", next(s["segments"] for s in p.a.MANIFEST["sequences"] if (s["id"], s["version"]) == (12, version)))
        folder = fake.write_capture(tmp_path / name, fake.levels(gamma, white), version=version)
        path = folder / "frames.csv"
        head, names, *rows = path.read_text(encoding="utf-8").split("timestamp_ns", 1)[0], *(
            "timestamp_ns" + path.read_text(encoding="utf-8").split("timestamp_ns", 1)[1]).splitlines()
        windows = 10 + 1.4 + 6 * 0.8 + 2 * 1.2 + 0.0 + 5 + 8  # fine dello schermo uniforme, circa
        out = []
        for r in rows:
            v = r.split(",")
            dn, t = float(v[7]) - 64, (int(v[0]) - 1e12) / 1e9
            k = tilt if t > windows else 0.0
            out.append(",".join([r, *(str(64 + dn * f) for f in (1 + k, 1 - k, 1 + k, 1 - k))]))
        path.write_text("\n".join([head + names + ",quad1,quad2,quad3,quad4", *out]) + "\n", encoding="utf-8")
        return p.load(folder, p.ARBITER_NS if name == "arbitro" else None)
    return one


def results(caps):
    return {n: (r, t) for n, r, t in p.verdicts(caps)}


def test_serata_buona(shoot):
    caps = {n: shoot(n) for n in ("oggi-1", "tempi-100", "arbitro", "oggi-2")}
    caps["comando"], caps["storta"] = shoot("comando", gamma=2.3), shoot("storta", tilt=0.05)
    got = results(caps)
    assert {n: r for n, (r, _) in got.items() if n != "50 ms"} == {
        **{f"T0 {n}": "PASS" for n in caps if n != "storta"}, "T2 oggi-1": "PASS", "T2 oggi-2": "PASS",
        "T1": "PASS", "T3": "PASS", "T4": "PASS", "T5": "PASS", "T6": "PASS"}, got
    assert "si legge" in got["50 ms"][1] and "rispetto al bianco" in got["T4"][1]


@pytest.mark.parametrize("white", [12000.0, 18000.0])  # con 18000 il bianco satura a 50 ms: decidono i grigi
@pytest.mark.parametrize(("cento", "arbiter", "want"), [
    (2.3, 2.2, "SCALA DI OGGI"), (2.3, 2.3, "SCALA 100 HZ"), (2.2, 2.3, "NON DECISO"), (2.3, 2.4, "NON DECISO"),
    (2.23, 2.215, "NON DECISO")])
def test_decide_l_arbitro_non_l_accordo_tra_le_scale(shoot, white, cento, arbiter, want):
    caps = {"oggi-1": shoot("oggi-1", white=white), "tempi-100": shoot("tempi-100", cento, white),
            "arbitro": shoot("arbitro", arbiter, white), "oggi-2": shoot("oggi-2", white=white)}
    got = results(caps)
    assert got["T4"][0] == want, got
    assert ("SATURA" in got["50 ms"][1]) == (white == 18000) == ("grigio al codice" in got["T4"][1])


def test_arbitro_che_sfarfalla_non_decide(shoot):
    caps = {n: shoot(n) for n in ("oggi-1", "tempi-100", "arbitro", "oggi-2")}
    caps["arbitro"]["patches"][3]["cv"] = 0.04
    assert results(caps)["T4"][0] == "NON DECISO"


def test_senza_ripetibilita_non_si_giudicano_comando_e_tempi(shoot):
    caps = {n: shoot(n) for n in ("oggi-1", "tempi-100", "arbitro")}
    caps["oggi-2"], caps["comando"] = shoot("oggi-2", gamma=2.25), shoot("comando", gamma=2.4)
    got = results(caps)
    assert got["T1"][0] == "FAIL" and got["T3–T4"][0] == "NON GIUDICATI" and "T4" not in got


def test_riempimento_comando_fermo_e_grigi_che_mancano(shoot):
    caps = {"oggi-1": shoot("oggi-1", tilt=0.04), "oggi-2": shoot("oggi-2"), "comando": shoot("comando"), "storta": shoot("storta", tilt=0.02)}
    got = results(caps)
    assert (got["T5"][0], got["T6"][0], got["T3"][0]) == ("FAIL", "FAIL", "FAIL")
    dark = results({"oggi-1": shoot("oggi-1b", gamma=3.4)})  # il 30% scende sotto la zona valida
    assert dark["T2 oggi-1"][0] == "FAIL"


def test_primo_schermo_non_leggibile_non_si_giudica(shoot):
    caps = {n: shoot(n) for n in ("oggi-1", "oggi-2")}
    caps["oggi-2"]["patches"][0]["shape"] = None
    got = results(caps)["T5"]
    assert got[0] == "NON GIUDICATO" and "oggi-2" in got[1]
    caps["oggi-1"]["patches"][0]["shape"] = None  # nessuna cattura giudicabile: la riga T5 non sparisce
    assert results(caps)["T5"][0] == "NON GIUDICATO"
    # un FAIL vero non si nasconde dietro una cattura non giudicabile
    storta = {"oggi-1": shoot("oggi-1c", tilt=0.04), "oggi-2": caps["oggi-2"]}
    assert results(storta)["T5"][0] == "FAIL" and "oggi-2" in results(storta)["T5"][1]


def test_cattura_rotta_da_rifare(shoot, tmp_path, monkeypatch):
    monkeypatch.setattr(fake, "EXPOSURES", TODAY)
    segs = fake.levels(2.2, 12000.0)
    cut = p.load(fake.write_capture(tmp_path / "salto", [*segs[:4], *segs[6:]]))
    other = p.load(fake.write_capture(tmp_path / "altro", segs, seq_id=3))
    assert results({"oggi-1": cut})["T0 oggi-1"][0] == results({"oggi-1": other})["T0 oggi-1"][0] == "DA RIFARE"
    assert not np.isfinite(list(p.greys(other, "ratio").values())).any()


@pytest.mark.parametrize("version", [1, 2])  # HEVC e H.264 hanno codici diversi per gli stessi grigi (ADR 0042)
def test_t2_usa_i_grigi_della_versione_letta(shoot, version):
    good, dark = shoot("oggi-1", version=version), shoot("oggi-2", gamma=3.4, version=version)  # il 30% scende sotto la zona valida
    got = results({"oggi-1": good, "oggi-2": dark})
    assert (677 in p.greys(good, "gamma"), 676 in p.greys(good, "gamma")) == (version == 1, version == 2)
    assert got["T2 oggi-1"][0] == "PASS" and got["T2 oggi-2"][0] == "FAIL"
