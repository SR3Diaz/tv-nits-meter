import calibrazione_sdr as c
import numpy as np
import pytest


@pytest.mark.parametrize(("e", "expected"), [
    ({19: 0.060, 20: 0.050, 21: 0.055}, (20, False)),
    ({19: 0.060, 20: 0.0514, 21: 0.0511}, (20, False)),  # pari: resta 20, senza lo scatto in più
    ({19: 0.060, 20: 0.055, 21: 0.050}, (22, True)),
    ({19: 0.050, 20: 0.055, 21: 0.060}, (18, True)),
    ({19: 0.060, 20: 0.055, 21: 0.050, 22: 0.052}, (21, False)),
    ({19: 0.060, 20: 0.055, 21: 0.050, 22: 0.045}, (22, False)),  # ancora all'estremo: ci si ferma
])
def test_choose(e, expected):
    assert c.choose(e) == expected


@pytest.mark.parametrize(("devs", "expected"), [
    ([[-0.112, 0], [0.095, 0], [0.093, 0]], 0),  # miglioramenti sotto 0,02
    ([[-0.112, 0], [0.080, 0], [0.050, 0]], 2),
    ([[-0.112, 0], [0.050, 0.010], [0.045, 0.040]], 1),  # quasi pari: conta lo scarto medio
    ([[-0.112, 0], [0.080, 0], [0.095, 0]], 1),
])
def test_choose_gamma(devs, expected):
    assert c.choose_gamma([np.array(d) for d in devs]) == expected


def test_white_shift_ignores_brightness():
    film = np.array([447.0, 1000.0, 629.0])
    assert np.allclose(c.white_shift(film * 2, film), 0)
    assert np.allclose(c.white_shift(film * [0.93, 1, 1.02], film), [-0.07, 0.02])


def gamma_cap(mean=2.20, dev=0.05, near=0.80, white=100.0, redo=None):
    return {"mean": mean, "devs": np.array([0.0, -dev]), "near_white": near, "white": white, "redo": redo}


@pytest.mark.parametrize(("low", "high", "expected"), [
    ({}, None, ["PASS"]),
    ({"mean": 2.23}, {}, ["FERMARSI"]),  # lontana dal 23 dicembre: 30 non si giudica
    ({"redo": "SATURA"}, {}, ["FERMARSI"]),
    ({}, {}, ["PASS", "PASS"]),
    ({}, {"dev": 0.11}, ["PASS", "FAIL"]),
    ({}, {"mean": 2.225}, ["PASS", "FAIL"]),
    ({}, {"near": 0.91}, ["PASS", "FAIL"]),
    ({}, {"redo": "SATURA"}, ["PASS", "DA RIFARE"]),
])
def test_luminosita_30(low, high, expected):
    got = c.brightness(gamma_cap(**low), None if high is None else gamma_cap(**{"white": 112.0, **high}))
    assert [r for _, r, _ in got] == expected
    if expected == ["PASS", "PASS"]:
        assert "luce del bianco +12.0%" in got[1][2] and "NON VERIFICATI" in got[1][2]


KEYS = [(n, sat) for n in ("rosso", "verde", "blu", "ciano", "magenta", "giallo") for sat in (100, 50)]


def colour_cap(move=0.0, white=(1.0, 2.0, 1.5), redo=None, bad=()):
    """move: di quanto si sposta ogni colore sul verde, cioè la distanza E da una cattura con move 0."""
    return {"redo": redo, "bad": list(bad), "white": np.array(white), "patches": {k: {"x": np.array([0.3, 0.3 + move, 0.3])} for k in KEYS}}


@pytest.mark.parametrize("first, low, second, expected", [
    (colour_cap(), colour_cap(0.0099), colour_cap(), "VALE ANCHE A 30"),
    (colour_cap(), colour_cap(0.0101), colour_cap(), "OLTRE IL LIMITE, decide l'autore"),
    (colour_cap(), colour_cap(0.0054), colour_cap(-0.0045), "VALE ANCHE A 30"),
    (colour_cap(), colour_cap(0.0055), colour_cap(-0.0055), "OLTRE IL LIMITE, decide l'autore"),  # basta una delle due a 30
    (colour_cap(), colour_cap(0.005), colour_cap(0.0101), "NESSUN VERDETTO, la prova non è valida"),
    (colour_cap(), colour_cap(white=(2.0, 4.0, 3.0)), colour_cap(), "VALE ANCHE A 30"),  # la luce del bianco non conta
    (colour_cap(), colour_cap(white=(1.011, 2.0, 1.5)), colour_cap(), "OLTRE IL LIMITE, decide l'autore"),
])
def test_colore_21_a_30(first, low, second, expected):
    assert c.color_at_30({"l30-a": first, "l25": low, "l30-b": second})[-1][:2] == ("COLORE 21", expected)


def test_colore_21_a_30_cattura_mancante_o_da_rifare():
    assert c.color_at_30({"l30-a": colour_cap()})[0] == ("CATTURA", "MANCA", "l25")
    assert c.color_at_30({"l30-a": {"redo": "preambolo non letto"}, "l25": colour_cap(), "l30-b": colour_cap()}) == [("CATTURA", "DA RIFARE", "l30-a: preambolo non letto")]
