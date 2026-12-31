"""Test di bianco_film.py su catture finte, scritti prima delle tre catture (ADR 0045)."""
import bianco_film as p
import numpy as np
import pytest
from test_m5b_saturazione import WHITE, video

COLD = WHITE * [0.93, 1, 1.02]  # Gioco con guadagno 0/0/0: meno rosso e più blu di Film, come il 2026-12-19
PHONE = np.array([1.02, 0.97, 1.0])  # telefono montato in un altro punto: cambia i canali allo stesso modo in ogni cattura


@pytest.fixture(scope="module")
def old(tmp_path_factory):
    d = tmp_path_factory.mktemp("prima")
    return p.s.analyze(video(d / "film", gamma=2.4)), p.s.analyze(video(d / "gioco"))


def run(folder, old, film, zero, sat=1.0):
    caps = {"gioco": video(folder / "gioco", white=WHITE * PHONE), "film": video(folder / "film", white=film * PHONE, gamma=2.4, sat=sat),
            "gioco-guadagno-0": video(folder / "zero", white=zero * PHONE)}
    return p.verdicts({n: p.s.analyze(f) for n, f in caps.items()}, *old)


def find(rows, name, start=""):
    return next((r, t) for n, r, t in rows if n == name and t.startswith(start))


def test_film_uguale_il_guadagno_resta_e_la_posizione_del_telefono_non_conta(tmp_path, old):
    rows = run(tmp_path, old, film=WHITE, zero=COLD)
    assert find(rows, "FILM")[0] == "UGUALE"
    assert find(rows, "PROPOSTA")[1] == "R0 V-11 B-13 resta"
    # senza la correzione il telefono spostato sembrerebbe un Film diverso: lo script lo dice
    assert ("FILM", "ATTENZIONE") in {r[:2] for r in rows}


def test_film_diverso_e_guadagno_zero_gia_uguale(tmp_path, old):
    rows = run(tmp_path, old, film=COLD * [1.005, 1, 1], zero=COLD)
    assert find(rows, "FILM")[0] == "DIVERSO"
    assert find(rows, "PROPOSTA")[1].endswith("si propone 0/0/0")


def test_film_diverso_ma_zero_non_basta(tmp_path, old):
    rows = run(tmp_path, old, film=COLD * [1.03, 1, 1], zero=COLD, sat=1.2)
    assert find(rows, "FILM")[0] == "DIVERSO"
    assert find(rows, "PROPOSTA")[1].endswith("non basta")
    # con Film più saturo la distanza di oggi sale, quella del 19 dicembre no
    far, before = (float(find(rows, "COLORI", f"distanza da Film, {x}")[1].split("E ")[1][:6]) for x in ("oggi, R0", "19"))
    assert before < 0.005
    assert far > 0.02


@pytest.mark.parametrize(("red", "expected"), [(1.009, "UGUALE"), (1.012, "DIVERSO")])
def test_limite_uno_per_cento(tmp_path, old, red, expected):
    assert find(run(tmp_path, old, film=WHITE * [red, 1, 1], zero=COLD), "FILM")[0] == expected
