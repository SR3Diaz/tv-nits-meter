"""Test di m5b_ricontrollo_sdr.py su catture finte, scritti prima della serata (ADR 0033)."""

import m5b_ricontrollo_sdr as p
import test_m5b_passo2 as gamma_tv
from test_m5b_saturazione import WHITE, video


def results(*args):
    return {(n, r): t for n, r, t in p.verdicts(*args)}


def test_valori_uguali_a_prima_passano(tmp_path):
    before = p.s.analyze(video(tmp_path / "prima", gamma=2.4))
    caps = {"film-1": p.s.analyze(video(tmp_path / "film-1", gamma=2.35)), "gioco-20": p.s.analyze(video(tmp_path / "gioco-20", white=WHITE * 1.2)),
            "film-2": p.s.analyze(video(tmp_path / "film-2", gamma=2.35))}
    got = results(caps, {"gamma-film": p.FILM_REF_GREYS, "gamma-gioco": p.s.GAMMA_REF_GREYS}, before)
    assert {(n, "PASS") for n in ("S1", "S2", "S4", "S5", "F1", "gamma-film", "gamma-gioco")} <= got.keys(), got
    assert "120.0%" in got[("BIANCO", "INFO")] and not any(n == "S3" for n, _ in got)


def test_ogni_prova_puo_non_passare(tmp_path):
    before = p.s.analyze(video(tmp_path / "prima", gamma=2.4))
    caps = {"film-1": p.s.analyze(video(tmp_path / "film-1", gamma=2.4, sat=1.3)),
            "gioco-20": p.s.analyze(video(tmp_path / "gioco-20", white=WHITE * [1.03, 1, 1])),
            "film-2": p.s.analyze(video(tmp_path / "film-2", gamma=2.4, sat=1.2))}
    # gamma di Contrasto 40, Luminosità 20, ombre -1 (docs/validation/m5b.md): con i limiti di S6 non passa
    c40 = dict(zip(p.s.GAMMA_REF_GREYS, (2.104, 2.145, 2.158, 2.146, 2.241, 2.253, 2.284, 2.263)))
    got = results(caps, {"gamma-film": c40, "gamma-gioco": c40}, before)
    assert {(n, "FAIL") for n in ("S2", "S4", "S5", "F1", "gamma-film", "gamma-gioco")} <= got.keys(), got


def test_a_meta_serata_dice_cosa_manca(tmp_path):
    before = p.s.analyze(video(tmp_path / "prima"))
    got = results({"film-1": before}, {}, before)
    assert {("S2", "MANCA"), ("gamma-film", "MANCA"), ("gamma-gioco", "MANCA"), ("F1", "PASS")} <= got.keys()
    assert gamma_tv.GREYS == list(p.FILM_REF_GREYS)
