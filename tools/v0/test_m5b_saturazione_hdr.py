"""Test di m5b_saturazione_hdr.py su catture finte, scritti prima della serata alla TV (ADR 0030). La TV finta legge i codici
HDR del video, applica Colore a Cb e Cr e mostra la luce PQ; il sensore finto mescola i primari."""

import json

import m5b_saturazione as p
import m5b_saturazione_hdr as h
import numpy as np
import pytest
import test_m5b_saturazione as sdr
from colour.models import eotf_ST2084

SEGS = h.SEQ["segments"]
WHITE = np.array([4469.0, 10957.0, 7348.0])  # DN/s a 203 nits in Film (out/m5b-prova/r3-film-v1)
PQ = {s["id"]: s for s in json.loads((h.SDR_CSV.parents[2] / "patterns/manifest.json").read_text(encoding="utf-8"))["sequences"]}
CLICK = 0.02
PASS = ("H0", "PASS", "")


def light(seg, sat=1.0, curve=1.0):
    """Luce vista dal sensore, in frazione del bianco a 203 nits. curve: la curva della TV si allontana da PQ."""
    y = (seg["code"] - 64) / 876
    cb, cr = (seg.get("cb", 512) - 512) / 896 * sat, (seg.get("cr", 512) - 512) / 896 * sat
    r, b = y + 1.4746 * cr, y + 1.8814 * cb
    rgb = np.clip([r, (y - 0.2627 * r - 0.0593 * b) / 0.6780, b], 0, 1)
    return sdr.SENSOR @ (np.minimum(eotf_ST2084(rgb), 1000) / 203.703) ** curve


def preamble(seq_id, version, white=WHITE):
    parts = [(10, 0.0), (1.0, white * 0.49), (0.4, 0.0)]
    for b in f"{seq_id:04b}{version:04b}":
        parts += [(0.8 if b == "1" else 0.4, white * 0.49), (0.4, 0.0)]
    return [*parts, (5, 0.0)]


def video(folder, white=WHITE, tail=((5, 0.0), (9, 0.3)), **kw):
    """Il video intero; dopo l'ultimo nero, la pausa con le scritte di Kodi e il menu della TV."""
    return sdr.write(folder, [*preamble(0, 2, white), *((s["durationS"], white * light(s, **kw)) for s in SEGS),
                              (5, 0.0), *((d, white * s) for d, s in tail)])


def pq_video(folder, seq_id, white=WHITE, **kw):
    parts = preamble(seq_id, 1, white)
    for s in PQ[seq_id]["segments"]:
        parts += [(s["durationS"], white * light(s, **kw)), (5, 0.0)]
    return sdr.write(folder, [*parts, (9, 0.0)])


def cap(sat=1.0, curve=1.0, shift=0.0, low=0.0, white=WHITE):
    """low: errore delle sole patch al 50%, che Colore non muove."""
    patches = {(s["color"], s["saturationPct"]): {"x": light(s, sat, curve) + shift + low * (s["saturationPct"] == 50), "weak": []}
               for s in SEGS if s["role"] == "satColor"}
    grey = next(s for s in SEGS if s["role"] == "satGrey")
    return {"redo": None, "patches": patches, "bad": [], "q": light(grey, curve=curve), "white": white}


def evening(best=23.0, colors=(21, 23, 25), click=CLICK, film_2=0.001, **kw):
    return {"film-1": cap(), "film-2": cap(shift=film_2), **{f"gioco-{n}": cap(1 + (n - best) * click, **kw) for n in colors}}


def outcome(caps, h0=PASS):
    lines, chosen = h.verdicts(caps, h0, ("S6", "PASS", ""))
    return {n: r for n, r, _ in lines if r != "INFO"}, chosen, " | ".join(t for _, _, t in lines)


def test_legge_le_patch_hdr_e_ignora_la_pausa_finale(tmp_path):
    c = p.analyze(video(tmp_path / "c", sat=1.1), h.SEQ)
    assert c["redo"] is None and c["bad"] == []
    for s in SEGS:
        if s["role"] == "satColor":
            assert c["patches"][(s["color"], s["saturationPct"])]["x"] == pytest.approx(light(s, 1.1), abs=0.003), s


def test_non_scambia_i_video_sdr_e_hdr(tmp_path):
    with pytest.raises(AssertionError, match="video 0 versione 1"):
        p.analyze(sdr.video(tmp_path / "sdr"), h.SEQ)
    with pytest.raises(AssertionError, match="video 0 versione 2"):
        p.analyze(video(tmp_path / "hdr"))


def test_bianco_dall_inizio_del_video_mai_in_pausa(tmp_path):
    start = [*preamble(0, 2), *((s["durationS"], WHITE * light(s)) for s in SEGS[:4])]
    assert p.white_only(sdr.write(tmp_path / "a", start), h.SEQ, paused=False) == pytest.approx(WHITE, rel=0.003)
    with pytest.raises(AssertionError, match="non la pausa"):
        p.white_only(sdr.write(tmp_path / "b", [(10, WHITE)]), h.SEQ, paused=False)


@pytest.mark.parametrize("best", [17, 19, 21, 22, 23, 24, 25, 27, 28, 30])
@pytest.mark.parametrize("click", [0.02, 0.04])
def test_continua_a_misurare_finche_trova_il_valore(best, click):
    colors = [21, 23, 25]
    for _ in range(8):
        lines, chosen = h.verdicts(evening(best, colors, click), PASS, PASS)
        if chosen is not None:
            break
        text = next(t for n, r, t in lines if (n, r) == ("SCELTA", "MANCA"))
        colors.append(int(text.rsplit(" ", 1)[1]))
    assert abs(chosen - best) <= 1 and chosen in colors, (chosen, colors)
    assert min(colors) < chosen < max(colors)


def test_regola_della_scelta():
    def e(v, colors):
        return {n: abs(n - v) * 0.02 + 1e-6 for n in colors}

    assert h.choose(e(25, (21, 23, 25)))[:2] == (None, 27)  # sull'estremo non basta
    assert h.choose(e(28, (21, 23, 25)))[:2] == (None, 27)
    assert h.choose(e(21.2, (21, 23, 25)))[:2] == (None, 19)  # arrotondato cade sull'estremo
    assert h.choose(e(28, (21, 23, 25, 27)))[:2] == (None, 29)
    assert h.choose(e(28, (21, 23, 25, 27, 29)))[:2] == (None, 28)  # tra due misurati, ma va misurato
    assert h.choose(e(28, (21, 23, 25, 27, 28, 29)))[:2] == (28, None)
    assert h.choose(e(19, (21, 23, 25)))[:2] == (None, 19)
    assert h.choose({21: 0.10, 23: 0.09, 25: 0.05})[:2] == (None, 27)  # parabola senza minimo, E scende verso l'alto
    assert h.choose({21: 0.05, 23: 0.09, 25: 0.10})[:2] == (None, 19)


def test_prima_23_e_25_poi_21():
    caps = evening()
    two = {k: v for k, v in caps.items() if k != "gioco-21"}
    got, chosen, text = outcome(two)
    assert (got["S3"], got["SCELTA"], chosen) == ("PASS", "MANCA", None) and "Colore 21" in text
    assert "prima misurare Colore 23, 25, 21" in outcome({"film-1": cap(), "gioco-22": cap()})[2]


def test_prove_che_fermano_la_scelta():
    assert outcome(evening(), ("H0", "FAIL", ""))[:2] == ({"H0": "FAIL", "S1": "PASS", "S2": "PASS", "S3": "PASS", "S4": "PASS",
                                                         "SCELTA": "NESSUNA", "S6": "PASS"}, None)
    assert outcome(evening(), ("H0", "MANCA", ""))[0]["SCELTA"] == "PROVVISORIA"
    assert outcome(evening(click=0.003))[0]["S3"] == "FAIL" and outcome(evening(click=0.003))[1] is None
    assert outcome(evening(film_2=0.01))[0]["S2"] == "FAIL" and outcome(evening(film_2=0.01))[1] is None
    assert outcome(evening(white=WHITE * [1, 1, 0.988]))[0]["S4"] == "FAIL"


def test_patch_al_50_lontane_con_ogni_colore():
    caps = evening(colors=(21, 22, 23, 25), low=0.04)  # E50 intorno a 0,069
    _, chosen, text = outcome(caps)
    assert chosen in (22, 23) and "Colore non le muove" in text  # l'errore fermo può spostare il minimo di mezzo scatto
    assert "Colore non le muove" not in outcome(evening())[2]
    assert outcome(evening(colors=(21, 22, 23, 25), low=0.06))[0]["S5"] == "FAIL"


def test_curva_diversa_si_corregge_e_si_dice():
    got, chosen, text = outcome(evening(curve=1.2))
    assert chosen is not None and got["S5"] == "PASS" and "con la sola correzione di q" in text


def test_h0_usb_contro_kodi(tmp_path):
    usb, kodi = (h.read_levels(pq_video(tmp_path / n, 1), 1) for n in ("usb", "kodi"))
    assert list(usb) == [99.913, 203.703, 401.455] and h.check_source(usb, kodi)[1] == "PASS"
    assert h.check_source(usb, None)[1] == "MANCA"
    for wrong in ({k: v * [1, 1, 1.015] for k, v in usb.items()}, {k: v * 1.04 for k, v in usb.items()},
                  {**usb, 401.455: usb[401.455] * 0.97}, {**usb, 99.913: np.full(3, np.nan)}):
        assert h.check_source(usb, wrong)[1] == "FAIL"


def test_s6_curva_prima_e_dopo(tmp_path):
    one = h.read_levels(pq_video(tmp_path / "curva-1", 5), 5)
    assert len(one) == 12 and all(np.isfinite(v).all() for v in one.values())
    assert h.check_curve(one, {k: v * [1.0, 0.9, 0.88] for k, v in one.items()})[1] == "PASS"  # il guadagno da solo non conta
    worse = h.check_curve(one, {**one, 1004.192: one[1004.192] * 0.96})
    assert worse[1] == "FAIL" and "1004 nits" in worse[2]
    assert h.check_curve(one, {**one, 1004.192: np.full(3, np.nan)})[1] == "FAIL"
    assert h.check_curve(one, None)[1] == "MANCA"


def test_confronto_con_le_patch_sdr():
    d = h.read_sdr()  # dal CSV vero del 2026-12-19: E50 con Colore 21 era 0,0627
    assert np.sqrt(np.mean([np.sum(v ** 2) for v in d.values()])) == pytest.approx(0.0627, abs=0.0001)


def test_dall_inizio_alla_fine(tmp_path, capsys):
    s, game = tmp_path / "s", WHITE * 0.9
    for n in ("usb", "kodi"):
        pq_video(s / n, 1)
    for n in ("curva-1", "curva-2"):
        pq_video(s / n, 5, game)
    for n in ("film-1", "film-2"):
        video(s / n)
    sdr.write(s / "bianco-1", [*preamble(0, 2, game), *((x["durationS"], game * light(x)) for x in SEGS[:4])])
    for n in (21, 23, 25):
        video(s / f"gioco-{n}", white=game, sat=1 + (n - 23) * 0.04)
    h.main([str(s), "--csv", str(tmp_path / "out.csv")])
    text = capsys.readouterr().out
    assert "SCELTA: OK Colore 23" in text and all(f"{k}: PASS" in text for k in ("H0", "S1", "S2", "S3", "S4", "S5", "S6"))
    assert sum(r.startswith("curva-1,pq") for r in (tmp_path / "out.csv").read_text(encoding="utf-8").splitlines()) == 12 * 3
    (s / "gamma").mkdir()
    (s / "gamma" / "frames.csv").write_text("", encoding="utf-8")
    with pytest.raises(AssertionError, match="gamma"):
        h.main([str(s)])
