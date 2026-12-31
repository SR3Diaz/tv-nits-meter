"""Test di m5b_curva_hdr.py su catture finte, scritti prima della serata alla TV (ADR 0031). La TV finta parte con i grigi
troppo chiari, 44 nits a 0,274 del bianco, e ogni scatto di ST.2084 li scurisce."""
import m5b_curva_hdr as k
import numpy as np
import pytest
import test_m5b_saturazione as sdr
import test_m5b_saturazione_hdr as hdr

GAME = np.array([5152.0, 12373.0, 7971.0])  # DN/s a 203 nits in Gioco HDR (out/m5b-saturazione-hdr-gioco/gioco-25)
POWER = {0: 0.849, 1: 0.90, 2: 0.95, 3: 1.0}  # 1 = curva giusta
GLARE = 0.00023


def grey(ratio, power=1.0, dark=None):
    """Luce di un grigio / bianco. dark: {nits: fattore} in più sulle ombre."""
    return (ratio ** power if 0 < ratio < 1 else ratio) * (dark or {}).get(round(ratio * k.WHITE), 1)


def cap(power, dark=None, black=GLARE, white=GAME, moving=(), tail=0.0, bright=1.0):
    x = {n: np.full(3, grey(r, power, dark) * (bright if n > 203 else 1)) for n, r in k.IDEAL.items()}
    return {"redo": None, "moving": list(moving), "x": x, "dev": {n: v[1] / k.IDEAL[n] - 1 for n, v in x.items()}, "lost": [],
            "drift": dict.fromkeys(x, 0.0), "black": black, "white": white, "dark": tail, "dark_drift": 0.0}


def evening(**change):
    """Quattro valori di ST.2084, il −3 perfetto. change: st1={...} cambia la cattura a −1."""
    return {n: cap(**{"power": POWER[n], **change.get(f"st{n}", {})}) for n in POWER}


def result(st):
    lines, chosen, drop = k.choose(st)
    return lines[-1][1] if chosen is None else "OK", chosen, drop, " | ".join(f"{n} {r} {t}" for n, r, t in lines)


def video(folder, power=1.0, dark=None, white=GAME, ramp=None, black=GLARE):
    """La scala intera. ramp: {nits: quanto è più chiara la patch all'inizio}, e scende in linea retta."""
    parts = hdr.preamble(0, 3, white)
    for s in k.SEQ["segments"]:
        level = white * (grey(s["nits"] / k.WHITE, power, dark) + black * (s["surroundCode"] > 64))
        up = (ramp or {}).get(round(s["nits"]), 0) if s["role"] == "greyStep" else 0
        parts += [(0.25, level * (1 + up * (1 - (i + 0.5) / (s["durationS"] * 4)))) for i in range(round(s["durationS"] * 4))]
    return sdr.write(folder, [*parts, (5, 0.0), (9, white * 0.3)])


def test_legge_la_scala(tmp_path):
    c = k.analyze(video(tmp_path / "c", POWER[0], dark={5: 0.4}))
    assert c["redo"] is None and c["moving"] == [] and c["lost"] == [5]
    for n, r in k.IDEAL.items():
        assert c["x"][n] == pytest.approx(np.full(3, grey(r, POWER[0], {5: 0.4}) + GLARE), rel=0.004), n
    assert c["black"] == pytest.approx(GLARE, abs=2e-5) and max(map(abs, c["drift"].values())) < 0.002
    assert c["dark"] == pytest.approx(0.2584, abs=0.005)


def test_la_luce_che_si_muove_si_vede(tmp_path):
    c = k.analyze(video(tmp_path / "c", ramp={10: 0.06, 75: 0.02}))
    assert c["redo"] is None and len(c["moving"]) == 1 and c["moving"][0].startswith("10 nits -")
    assert k.analyze(sdr.write(tmp_path / "corto", [*hdr.preamble(0, 3, GAME), (8, GAME * 0.2), (5, GAME), (9, 0.0)]))["redo"]
    with pytest.raises(AssertionError, match="video 0 versione 2"):
        k.analyze(hdr.video(tmp_path / "altro"))


def test_vince_il_valore_con_i_grigi_giusti():
    assert result(evening())[:2] == ("OK", 3)
    assert result(evening(st3={"power": 1.06}))[1] == 2
    assert result(evening(st2={"power": 0.998}))[1] == 2  # quasi pari: il più vicino a 0


def test_ombre_schiacciate_non_vincono():
    got = result(evening(st3={"dark": {5: 0.6, 10: 0.8}}))
    assert got[1] == 2 and "ombre schiacciate a [5, 10] nits" in got[3]
    lost = evening()
    lost[3]["lost"] = [5]  # sotto la zona leggibile
    assert result(lost)[1] == 2
    early = {n: c for n, c in evening(st1={"dark": {5: 0.4}}).items() if n < 2}
    assert result(early)[1] == 0 and "più giù non si misura" in result(early)[3]


def test_chi_non_si_assesta_non_vince():
    got = result(evening(st3={"moving": ["10 nits -3.0%"]}))
    assert got[0] == "MANCA" and got[1] is None and "rifare ST.2084 a [-3]" in got[3]
    assert "troppo corti" in result(evening(**{f"st{n}": {"moving": ["5 nits -3.0%"]} for n in POWER}))[3]


def test_nessun_miglioramento_si_torna_a_zero():
    assert result(evening(**{f"st{n}": {"power": 0.855} for n in (1, 2, 3)}))[:2] == ("OK", 0)
    assert result(evening(st3={"bright": 0.9}, st2={"bright": 0.9}, st1={"bright": 0.9}))[1] == 0  # G3: peggiorano 301 e 401


def test_luce_parassita():
    st = {f"st{n}": {"black": 0.0015} for n in POWER}
    st["st3"]["dark"] = {5: 0.6}
    got = result(evening(**st))
    assert got[1:3] == (3, (5,)) and "il 5 nits è solo INFO" in got[3]
    assert result(evening(st2={"black": 0.003}))[0] == "FERMA"


def test_ci_si_ferma():
    assert result(evening(st0={"power": 0.80}))[0] == "FERMA"  # 44 nits non come nel video 0k
    assert result({0: cap(POWER[0]), 1: cap(0.80)})[0] == "FERMA"  # a −1 più chiari
    assert result({0: cap(POWER[0])})[3].endswith("prima misurare ST.2084 a -1")
    assert "DECIDE L'AUTORE" in result(evening(st3={"white": GAME * 0.9}))[3]
    assert "SCENA SCURA AVVISO" in result(evening(st3={"tail": -0.2}))[3]


def test_bianco_e_scala_finale():
    film = GAME * [1.02, 1, 1.01]
    assert k.check_white(GAME * [1.009, 1, 0.995], GAME, {})[1] == "PASS"
    assert k.check_white(film, GAME, {})[1] == "MANCA"
    assert k.check_white(film, GAME, {1: GAME * [1, 0.97, 0.99], 2: GAME * [1, 0.982, 0.99]})[1] == "PASS"
    assert k.check_white(film, GAME, dict.fromkeys(range(1, 7), GAME))[1] == "IL PIÙ VICINO"
    assert k.check_final(cap(1.0), cap(1.004), ())[1] == "PASS"
    assert k.check_final(cap(1.0), cap(1.0, dark={5: 0.9}), ())[1] == "FAIL"
    assert k.check_final(cap(1.0), cap(1.0, dark={5: 0.9}), (5,))[1] == "PASS"


def test_colore(monkeypatch):
    monkeypatch.setattr(k.sums, "lights", lambda c, *_: c["light"])
    c = lambda total, red=1.0: {"redo": None, "bad": [], "light": {"rosso": red, "verde": 1.0, "blu": 1.0},
                                "patches": {(hue, 100): {"x": np.full(3, total / 3)} for hue in k.sums.PRIMARIES}}
    check = lambda caps: k.check_color(caps, None)[1:]
    assert check({25: c(1.02)})[0] == "RESTA 25" and check({25: c(1.0, red=1.1)})[0] == "DECIDE L'AUTORE"
    assert check({25: c(1.05)})[1].endswith("Colore 23") and check({25: c(0.95)})[1].endswith("Colore 27")
    assert check({25: c(0.95), 27: c(1.0)})[0] == "DECIDE L'AUTORE"


def test_dall_inizio_alla_fine(tmp_path, capsys):
    for n, power in POWER.items():
        video(tmp_path / f"st-{n}", power)
    video(tmp_path / "grigi-finale")
    video(tmp_path / "bianco-film-hdr", white=GAME * 0.9)
    sdr.video(tmp_path / "bianco-film-sdr")
    k.main([str(tmp_path)])
    text = capsys.readouterr().out
    assert "SCELTA: OK ST.2084 a -3" in text and "BIANCO: PASS" in text and "G4: PASS" in text and "FILM: INFO" in text
