"""Test di m5b_saturazione.py su catture finte, scritti prima della serata alla TV (ADR 0029). La TV finta applica Colore a
Cb e Cr e taglia tra 0 e 1; il sensore finto mescola i primari. I valori attesi vengono da lì, non dallo script."""

import m5b_saturazione as p
import numpy as np
import pytest

SEGS = p.SEQ["segments"]
SENSOR = np.array([[0.85, 0.12, 0.03], [0.08, 0.82, 0.10], [0.02, 0.18, 0.80]])  # quanto R, G e B vede ogni canale
WHITE = np.array([2500.0, 6000.0, 3900.0])  # DN/s al 75%, come Gioco con Luminosità 25
EXPOSURES, PERIODS = [0.008333, 0.033333, 0.133333], [0.0675, 0.0675, 0.1400]
CLICK = 0.04


def light(seg, sat=1.0, gamma=2.2):
    """Luce vista dal sensore, in frazione del bianco al 75%, dai codici del video."""
    y = (seg["code"] - 64) / 876
    cb, cr = (seg.get("cb", 512) - 512) / 896 * sat, (seg.get("cr", 512) - 512) / 896 * sat
    r, b = y + 1.5748 * cr, y + 1.8556 * cb
    g = (y - 0.2126 * r - 0.0722 * b) / 0.7152
    return SENSOR @ (np.clip([r, g, b], 0, 1) / 0.75) ** gamma


def levels(white=WHITE, **kw):
    return [(s["durationS"], white * light(s, **kw)) for s in SEGS]


def write(folder, parts, bend=None, dt=0.002):
    """frames.csv della v0 da (durata, S di R, G, B). bend: {canale: fattore sul segnale a 133 ms}, per la linearità."""
    lum = np.concatenate([np.repeat(np.atleast_2d(np.broadcast_to(s, 3)), round(d / dt), axis=0) for d, s in parts])
    total = np.vstack([np.zeros(3), np.cumsum(lum, axis=0) * dt])
    grid, rng = np.arange(len(total)) * dt, np.random.default_rng(1)
    rows, t, i = [], 0.0, 0
    while t + 0.14 < grid[-1]:
        e = EXPOSURES[i % 3]
        dn = np.array([np.diff(np.interp([t, t + e], grid, total[:, k]))[0] for k in range(3)])
        dn += 0.04 * rng.standard_normal(3)
        if bend and i % 3 == 2:
            dn = dn * [bend.get(ch, 1.0) for ch in "rgb"]
        r, g, b = np.minimum(64 + dn, 1023)
        sat = float(np.mean([v - 64 > 0.8 * 959 for v in (r, g, g, b)]))
        rows.append(f"{round(1e12 + t * 1e9)},{round(e * 1e9)},100,10,1.6,64,1023,{r},{g},{g},{b},{sat}")
        t, i = t + PERIODS[i % 3], i + 1
    folder.mkdir(parents=True)
    head = ("# iso_min=100\n# aperture=1.6\n"
            "timestamp_ns,exposure_ns,iso,focus,aperture,black_g,white,mean_r,mean_g1,mean_g2,mean_b,sat_frac\n")
    (folder / "frames.csv").write_text(head + "\n".join(rows) + "\n", encoding="utf-8")
    return folder


def preamble(white=WHITE, seq_id=0, version=1):
    pulse = white * 0.42  # codice 509 contro 721, gamma 2,2
    parts = [(10, 0.0), (1.0, pulse), (0.4, 0.0)]
    for b in f"{seq_id:04b}{version:04b}":
        parts += [(0.8 if b == "1" else 0.4, pulse), (0.4, 0.0)]
    return [*parts, (5, 0.0)]


def video(folder, segs=None, white=WHITE, bend=None, tail=((12, 0.0),), **kw):
    return write(folder, [*preamble(white), *(segs or levels(white, **kw)), *tail], bend)


@pytest.mark.parametrize(("sat", "gamma"), [(1.0, 2.4), (1.1, 2.2), (0.8, 2.2)])
def test_legge_ogni_patch_rispetto_al_bianco(tmp_path, sat, gamma):
    cap = p.analyze(video(tmp_path / "c", sat=sat, gamma=gamma))
    assert cap["redo"] is None and cap["bad"] == []
    for s in SEGS:
        if s["role"] == "satColor":
            got = cap["patches"][(s["color"], s["saturationPct"])]["x"]
            assert got == pytest.approx(light(s, sat, gamma), abs=0.003), s
    assert cap["q"] == pytest.approx(np.full(3, 0.5 ** gamma), abs=0.003)


def test_bianco_che_cala_lentamente_si_annulla(tmp_path):
    segs = [(d, s * (1 - 0.0025 * i)) for i, (d, s) in enumerate(levels())]  # 5% in meno alla fine del video
    cap = p.analyze(video(tmp_path / "c", segs))
    true = {(s["color"], s["saturationPct"]): light(s) for s in SEGS if s["role"] == "satColor"}
    assert p.distance(p.xs(cap), true, true)[0] < 0.004


def test_canale_debole_si_legge_a_133_ms_e_non_scarta_la_patch(tmp_path):
    cap = p.analyze(video(tmp_path / "c", bend={"b": 1.015}))
    red = cap["patches"][("rosso", 100)]
    assert red["weak"] == ["b"] and ("rosso", 100) not in cap["bad"]  # blu a circa l'1% del fondo scala
    assert red["x"][2] == pytest.approx(0.02, abs=0.003)


@pytest.mark.parametrize(("bend", "bad"), [(1.015, False), (1.03, True)])
def test_s1_vale_sui_canali_forti(tmp_path, bend, bad):
    cap = p.analyze(video(tmp_path / "c", bend={"r": bend}))
    assert (("rosso", 100) in cap["bad"]) == bad
    assert (cap["redo"] is not None) == bad  # il rosso è forte in più di 2 patch


def test_salti_del_lettore_mai_un_numero_sbagliato(tmp_path):
    segs = levels()
    for name, s in {"avanti": segs[:5] + segs[9:], "indietro": segs[:9] + segs[5:], "corto": segs[:12]}.items():
        assert p.analyze(video(tmp_path / name, s))["redo"], name


def test_patch_lunga_o_altro_video(tmp_path):
    segs = levels()
    segs[6] = (segs[6][0] * 1.3, segs[6][1])
    assert "SINCRONIA_PERSA" in p.analyze(video(tmp_path / "a", segs))["redo"]
    with pytest.raises(AssertionError, match="video 12"):
        p.analyze(write(tmp_path / "b", [*preamble(seq_id=12), *levels(), (12, 0.0)]))
    with pytest.raises(AssertionError, match="video 0 versione 2"):  # la saturazione HDR (ADR 0030)
        p.analyze(write(tmp_path / "c", [*preamble(version=2), *levels(), (12, 0.0)]))


def h264(folder, **kw):
    """La TV finta con i codici del video H.264, versione 8 (ADR 0057)."""
    segs = [(g["durationS"], WHITE * light(g, **kw)) for g in p.SEQ_H264["segments"]]
    return write(folder, [*preamble(version=8), *segs, (12, 0.0)])


def test_h264_si_legge_solo_se_richiesto_e_non_si_mescola(tmp_path):
    new, old = h264(tmp_path / "s" / "film-1"), video(tmp_path / "s" / "gioco-20")
    assert (p.sdr_seq(new)["version"], p.sdr_seq(old)["version"]) == (8, 1)
    cap = p.analyze(new, p.sdr_seq(new))
    assert cap["redo"] is None and cap["bad"] == [] and cap["video"] == "0-saturazione-sdr-h264.mp4"
    white = light(p.SEQ_H264["segments"][1])
    for g in p.SEQ_H264["segments"]:
        if g["role"] == "satColor":
            assert cap["patches"][(g["color"], g["saturationPct"])]["x"] == pytest.approx(light(g) / white, abs=0.003), g
    with pytest.raises(AssertionError, match="video 0 versione 8"):  # gli altri script confrontano solo HEVC
        p.analyze(new)
    with pytest.raises(AssertionError, match="HEVC e H.264"):
        p.main([str(tmp_path / "s")])


def test_menu_del_lettore_dopo_la_fine_non_fa_danni(tmp_path):
    menu = ((5, 0.0), (8, WHITE), (5, 0.0), (5, WHITE * 0.3), (3, 0.0))
    assert p.analyze(video(tmp_path / "c", tail=menu))["redo"] is None


def test_luce_debole_che_si_assesta_non_e_un_fronte(tmp_path):
    """Local dimming: nella patch rossa il poco blu che passa raddoppia dopo 4 s. È l'1% del bianco, non un'altra patch."""
    segs = levels()
    d, s = segs[2]
    segs[2:3] = [(4, s * [1, 1, 0.5]), (d - 4, s)]
    assert p.analyze(video(tmp_path / "c", segs))["redo"] is None


@pytest.mark.parametrize("how", ["pausa", "inizio"])
def test_bianco_in_pausa_o_dall_inizio_del_video(tmp_path, how):
    white = WHITE * [1.07, 1, 1]
    start = [*preamble(white), *levels(white)[:2], (6, white * light(SEGS[2]))]
    folder = write(tmp_path / "bianco-1", [(10, white)] if how == "pausa" else start)
    assert p.white_only(folder) == pytest.approx(white, rel=0.003)


def test_bianco_che_non_e_fermo_si_rifiuta(tmp_path):
    with pytest.raises(AssertionError, match="non è un bianco fermo"):
        p.white_only(write(tmp_path / "a", [(5, WHITE), (5, WHITE * 0.5)]))
    with pytest.raises(AssertionError, match="primo bianco"):
        p.white_only(write(tmp_path / "b", [*preamble(), *levels()[:1], (2, WHITE)]))
    with pytest.raises(AssertionError, match="troppo scuro"):
        p.white_only(write(tmp_path / "c", [(10, 3.0)]))  # schermo nero, come bianco-22-1 del 2026-12-18


# --- prove S2–S6 e scelta, su catture finte già lette ---

def cap(sat=1.0, gamma=2.2, shift=0.0, white=WHITE, hue_sat=None):
    """hue_sat: {colore: saturazione diversa dagli altri}, per i colori che chiedono valori diversi."""
    patches = {(s["color"], s["saturationPct"]): {"x": light(s, (hue_sat or {}).get(s["color"], sat), gamma) + shift, "weak": []}
               for s in SEGS if s["role"] == "satColor"}
    return {"redo": None, "patches": patches, "bad": [], "q": np.full(3, 0.5 ** gamma), "white": white}


def evening(best=23.0, colors=(20, 22, 23, 24, 25), click=CLICK, film_2=0.001, white=WHITE):
    """Serata finta: Film a gamma 2,4; in Gioco i colori sono uguali a Film con Colore = best."""
    return {"film-1": cap(gamma=2.4), "film-2": cap(gamma=2.4, shift=film_2),
            **{f"gioco-{n}": cap(1 + (n - best) * click, white=white) for n in colors}}


def outcome(caps, gamma=None):
    lines, chosen = p.verdicts(caps, gamma)
    return {n: r for n, r, _ in lines if r != "INFO"}, chosen


@pytest.mark.parametrize("best", [21, 22, 23, 24])
@pytest.mark.parametrize("click", [0.02, 0.04, 0.06])
def test_trova_il_valore_uguale_a_film(best, click):
    got, chosen = outcome(evening(best, colors=(20, 21, 22, 23, 24, 25), click=click))
    assert chosen == best and got["SCELTA"] == "OK"
    assert {got[k] for k in ("S1", "S2", "S3", "S4", "S5")} == {"PASS"}


def test_valore_non_misurato_o_estremo_si_misura_prima():
    for best, want in ((21, "Colore 21"), (20, "Colore 18"), (25, "Colore 27")):
        lines, chosen = p.verdicts(evening(best))
        assert chosen is None and any(n == "SCELTA" and r == "MANCA" and want in t for n, r, t in lines), best


def test_arrotondamento_verso_il_basso_solo_a_meta():
    assert [p.pick(v) for v in (22.3, 22.39, 22.41, 22.5, 22.59, 22.61, 22.9, 23.0)] == [22, 22, 22, 22, 22, 23, 23, 23]


def test_metodo_che_non_distingue_non_sceglie():
    got, chosen = outcome(evening(click=0.01))  # E tra 23 e 25 circa 0,02
    assert (got["S3"], got["SCELTA"], chosen) == ("FAIL", "NESSUNA", None)
    backwards = {**evening(), "gioco-23": cap(1.0), "gioco-25": cap(0.92)}  # si distinguono, ma nel verso sbagliato
    assert outcome(backwards)[0]["S3"] == "FAIL"


def test_film_che_non_si_ripete():
    got, chosen = outcome(evening(film_2=0.007))  # E 0,012
    assert (got["S2"], got["SCELTA"], chosen) == ("FAIL", "NESSUNA", None)
    assert outcome({**evening(film_2=0.007), "film-3": cap(gamma=2.4)})[0]["S2"] == "PASS"  # rifatto, contro il primo
    one_patch = evening(film_2=0.0)
    one_patch["film-2"]["patches"][("blu", 50)]["x"][0] += 0.021  # E 0,006, ma una patch oltre 0,020
    assert outcome(one_patch)[0]["S2"] == "FAIL"


def test_s3_chiede_tre_volte_s2():
    caps = evening(film_2=0.0099 / 3 ** 0.5)  # E tra i Film 0,0099, sotto il limite di S2: servono 0,0297
    for k in caps["gioco-23"]["patches"]:
        caps["gioco-25"]["patches"][k]["x"] = caps["gioco-23"]["patches"][k]["x"] + 0.0302 / 3 ** 0.5
    assert outcome(caps)[0]["S3"] == "PASS"
    p_times, p.S3_TIMES = p.S3_TIMES, 3.2
    try:
        assert outcome(caps)[0]["S3"] == "FAIL"
    finally:
        p.S3_TIMES = p_times


def test_a_meta_serata_e_provvisorio():
    caps = {k: v for k, v in evening().items() if k in ("film-1", "gioco-23", "gioco-25")}
    got, chosen = outcome(caps)
    assert (got["S2"], got["S3"], got["SCELTA"], got["S6"], chosen) == ("MANCA", "PASS", "MANCA", "MANCA", None)
    caps = evening()
    del caps["film-2"]
    assert outcome(caps)[0]["SCELTA"] == "PROVVISORIA"
    del caps["gioco-24"]  # la parabola ci sarebbe già, ma mancano valori previsti
    assert outcome(caps) == ({**outcome(caps)[0], "SCELTA": "MANCA"}, None)


def test_bianco_s4_al_limite():
    assert outcome(evening(white=WHITE * [1.009, 1, 1]))[0]["S4"] == "PASS"
    assert outcome(evening(white=WHITE * [1, 1, 0.988]))[0]["S4"] == "FAIL"


def test_colori_lontani_da_film_con_ogni_valore():
    caps = evening()
    for n in (20, 22, 23, 24, 25):
        # un errore che Colore non corregge; il verde sale appena con Colore, come chiede S3
        caps[f"gioco-{n}"]["patches"][("verde", 100)]["x"] = np.array([0.6, 0.8 + n * 1e-4, 0.5])
    lines, _ = p.verdicts(caps)
    assert [t.split(":")[0] for n, _, t in lines if n == "COLORE" and "la causa non è Colore" in t] == ["verde"]
    assert outcome(caps)[0]["S5"] == "FAIL"


def test_patch_scartata_esce_da_tutti_i_confronti():
    caps = evening()
    caps["gioco-24"]["bad"] = [("blu", 100)]
    caps["film-2"]["patches"][("blu", 100)]["x"] = np.array([9.0, 9.0, 9.0])
    got, chosen = outcome(caps)
    assert (got["S2"], chosen) == ("PASS", 23)


def test_colori_che_chiedono_valori_diversi():
    caps = evening(22, colors=(20, 21, 22, 23, 24, 25))
    for n in (20, 21, 22, 23, 24, 25):
        caps[f"gioco-{n}"] = cap(1 + (n - 22) * CLICK, hue_sat={"rosso": 1 + (n - 25) * CLICK})
    lines, chosen = p.verdicts(caps)
    assert chosen is not None and any("valori diversi" in t for _, _, t in lines)
    assert not any("valori diversi" in t for _, _, t in p.verdicts(evening())[0])


def test_correzione_della_gamma():
    film, game = cap(gamma=2.4), cap(gamma=2.2)
    keys = list(film["patches"])
    assert p.distance(p.xs(game), p.xs(film), keys)[0] > 0.015  # la sola gamma diversa sembrerebbe un errore di colore
    assert p.distance(p.xs(game), p.film_target(film, game["q"]), keys)[0] < 0.002


def test_s6_gamma():
    ref = p.GAMMA_REF_GREYS
    assert outcome(evening(), dict(ref))[0]["S6"] == "PASS"
    assert outcome(evening(), {**ref, 239: np.nan})[0]["S6"] == "PASS"  # grigio al 20% senza numero: lo dice il testo
    assert outcome(evening(), {k: g + 0.07 for k, g in ref.items()})[0]["S6"] == "FAIL"
    assert outcome(evening(), {**ref, 852: ref[852] + 0.11})[0]["S6"] == "FAIL"
    assert outcome(evening(), dict.fromkeys(ref, np.nan))[0]["S6"] == "FAIL"


def test_dall_inizio_alla_fine(tmp_path, capsys):
    game = WHITE * 0.8
    write(tmp_path / "s" / "bianco-1", [(10, game * [0.93 * 1.07, 1.07, 1.07])])
    for name in ("film-1", "film-2"):
        video(tmp_path / "s" / name, gamma=2.4)
    for n in (20, 22, 23, 24, 25):
        video(tmp_path / "s" / f"gioco-{n}", white=game, sat=1 + (n - 23) * CLICK)
    p.main([str(tmp_path / "s"), "--csv", str(tmp_path / "out.csv")])
    text = capsys.readouterr().out
    assert "SCELTA: OK Colore 23" in text and "93.5% della luce di bianco-1" in text
    rows = (tmp_path / "out.csv").read_text(encoding="utf-8").splitlines()
    assert sum(r.startswith("film-1,") for r in rows) == (12 + 1 + 1) * 3  # patch, grigio e bianco
    (tmp_path / "s" / "prova").mkdir()
    (tmp_path / "s" / "prova" / "frames.csv").write_text("", encoding="utf-8")
    with pytest.raises(AssertionError, match="prova"):
        p.main([str(tmp_path / "s")])
