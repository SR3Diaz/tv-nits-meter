"""Test di m5b_passo2.py su catture finte del video 12 (ADR 0026), scritti prima della prova alla TV del passo 2b."""

import analyze_dng as a
import m5b_passo2 as p
import numpy as np
import pytest

EXPOSURES = [0.008333, 0.033333, 0.133333]
PERIODS = [0.0675, 0.0675, 0.1400]  # ritmo vero della v0 con questi tempi: circa 10,9 frame al secondo
WHITE = 18000.0  # DN/s, circa il bianco del caso "2,2" del passo 2
SEGMENTS = a.SEQUENCES[12]["segments"]
GREYS = [s["code"] for s in SEGMENTS if s["role"] == "gammaGrey"]


def levels(gamma, white=WHITE, halo=0.004):
    """(durata, S) di ogni segmento; la patch nera ha solo l'alone."""
    return [(s["durationS"], white * (halo if s["role"] == "gammaBlack" else ((s["code"] - 64) / 876) ** gamma))
            for s in SEGMENTS]


def write_capture(folder, segs, preamble_s=WHITE * 0.2, ramp=None, spike=None, seq_id=12, version=1):
    """frames.csv come quello della v0. Ogni frame integra la luce sulla sua posa, quindi quelli a cavallo di un cambio
    sono esposti in parte. ramp: funzione (secondi dal cambio, S prima, S dopo) → S, solo dopo il preambolo (21 tratti);
    spike: (inizio, durata, S)."""
    bits = [int(b) for b in f"{seq_id:04b}{version:04b}"]
    parts = [(10, 0.0), (1.0, preamble_s), (0.4, 0.0)]
    for b in bits:
        parts += [(0.8 if b else 0.4, preamble_s), (0.4, 0.0)]
    parts += [(5, 0.0), *segs, (12, 0.0)]
    dt = 0.001
    light, prev = [], 0.0
    for k, (d, s) in enumerate(parts):
        x = np.arange(round(d / dt)) * dt
        light.append(np.full(len(x), s) if ramp is None or k < 21 else ramp(x, prev, s))
        prev = s
    light = np.concatenate(light)
    if spike:
        light[round(spike[0] / dt):round((spike[0] + spike[1]) / dt)] = spike[2]
    total = np.concatenate([[0.0], np.cumsum(light) * dt])
    grid = np.arange(len(total)) * dt
    rng = np.random.default_rng(1)
    lines = ["# iso_min=100", "# aperture=1.6",
             "timestamp_ns,exposure_ns,iso,focus,aperture,black_g,white,mean_g1,mean_g2,sat_frac"]
    t, i = 0.0, 0
    while t + 0.14 < len(light) * dt:
        e = EXPOSURES[i % 3]
        dn = np.diff(np.interp([t, t + e], grid, total))[0] + 0.04 * rng.standard_normal()
        g = min(64 + dn, 1023)
        sat = 0.5 if g - 64 > 0.8 * 959 else 0.0
        lines.append(f"{round(1e12 + t * 1e9)},{round(e * 1e9)},100,10,1.6,64,1023,{g},{g},{sat}")
        t += PERIODS[i % 3]
        i += 1
    folder.mkdir()
    (folder / "frames.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return folder


def run(tmp_path, segs, name="c", **kw):
    return p.analyze(write_capture(tmp_path / name, segs, **kw), 12, 10 / p.K_FILM_PASSO2)


def gammas(cap):
    p.add_gamma(cap["patches"])
    return {q["seg"]["code"]: q["gamma"] for q in cap["patches"] if q["seg"]["role"] == "gammaGrey"}


@pytest.mark.parametrize("gamma", [1.8, 2.2, 2.46])
def test_fronti_trovano_tutti_i_segmenti_e_la_gamma(tmp_path, gamma):
    cap = run(tmp_path, levels(gamma))
    assert cap["lost"] is None and len(cap["patches"]) == len(SEGMENTS)
    got = gammas(cap)
    assert list(got) == GREYS
    assert all(abs(g - gamma) < 0.02 for g in got.values()), got
    for q in cap["patches"]:
        assert abs(q["duration"] / q["seg"]["durationS"] - 1) < 0.07


def test_grigio_sotto_il_3_per_cento_trova_i_fronti_ma_non_ha_numero(tmp_path):
    cap = run(tmp_path, levels(2.95, white=12500))  # il caso "2,4" del passo 2: 1,8% a 133 ms
    got = gammas(cap)
    assert cap["lost"] is None
    assert np.isnan(got[GREYS[-1]]) and np.isfinite([got[c] for c in GREYS[:-1]]).all()


def test_patch_nera_senza_alone_resta_un_segmento(tmp_path):
    cap = run(tmp_path, levels(2.2, halo=0.0))  # nessun frame sopra lo 0,2%: vale come buio, non come buco
    assert cap["lost"] is None
    assert cap["patches"][-2]["seg"]["role"] == "gammaBlack"


def test_patch_nera_e_solo_informazione(tmp_path):
    cap = run(tmp_path, levels(2.2, halo=0.004))
    black = cap["patches"][-2]
    p.add_gamma(cap["patches"])
    assert np.isnan(black["s"])  # sotto il 3%: nessun numero
    assert black["ratio_info"] == pytest.approx(0.004, rel=0.05)


def test_rampa_della_tv_non_crea_fronti_in_piu(tmp_path):
    def ramp(x, before, after):  # 40% del salto subito, poi sale; +8% fino a 0,5 s (Checkpoint A)
        up = np.minimum(0.4 + x / 0.2 * 0.6, 1.0)
        return (before + (after - before) * up) * np.where((x > 0.2) & (x < 0.5), 1.08, 1.0)
    got = gammas(cap := run(tmp_path, levels(2.2), ramp=ramp))
    assert cap["lost"] is None
    assert all(abs(g - 2.2) < 0.02 for g in got.values()), got


def test_scatto_piu_corto_di_3_frame_utili_non_e_un_fronte(tmp_path):
    clean = run(tmp_path, levels(2.2), name="a")
    start = clean["patches"][2]["t0"] + 4  # dentro il grigio al 90%
    cap = run(tmp_path, levels(2.2), name="b", spike=(start, 0.10, 0.0))
    assert cap["lost"] is None and len(cap["patches"]) == len(SEGMENTS)


def test_durata_sbagliata_perde_la_sincronia_da_li(tmp_path):
    segs = levels(2.2)
    segs[6] = (segs[6][0] * 1.3, segs[6][1])
    cap = run(tmp_path, segs)
    assert cap["lost"] == 6 and len(cap["patches"]) == 6


def test_video_diverso_si_rifiuta(tmp_path):
    with pytest.raises(AssertionError, match="preambolo"):
        run(tmp_path, levels(2.2), seq_id=4)


# --- criteri della sezione 7 del progetto ---

V = {c: (c - 64) / 876 for c in GREYS}


def cap_of(gamma, shift=None, lost=None, drop=()):
    """Cattura finta già analizzata: rapporti esatti, con uno spostamento della gamma per singolo grigio."""
    r = {c: np.nan if c in drop else V[c] ** (gamma + (shift or {}).get(c, 0)) for c in GREYS}
    return {"lost": lost, "patches": [{"seg": {"role": "gammaGrey", "code": c}, "ratio": x} for c, x in r.items()]}


def caps(b1=2.30, b2=2.31, alto=2.33, v4b=2.46, v4a=2.60, **kw):
    return {"v12-basso-1": cap_of(b1), "v12-basso-2": cap_of(b2), "v12-alto": cap_of(alto, **kw),
            "v4-basso": cap_of(v4b), "v4-alto": cap_of(v4a)}


def outcome(c):
    return {k: v[0] for k, v in p.verdicts(c).items()}


def test_criteri_tutti_passano():
    assert outcome(caps()) == {"C1": "PASS", "C2-controllo": "PASS", "C2": "PASS"}


def test_c1_fallito_c2_non_si_giudica():
    assert outcome(caps(b2=2.33)) == {"C1": "FAIL", "C2-controllo": "PASS", "C2": "NON GIUDICABILE"}


def test_controllo_che_non_si_muove_c2_non_giudicabile():
    assert outcome(caps(v4a=2.50)) == {"C1": "PASS", "C2-controllo": "NON SUPERATO", "C2": "NON GIUDICABILE"}


def test_c2_fallisce_sulla_media_o_su_un_grigio():
    assert outcome(caps(alto=2.355))["C2"] == "FAIL"  # 0,055 dalla prima cattura Basso, 0,045 dalla seconda
    assert outcome(caps(alto=2.30, shift={GREYS[0]: 0.12}))["C2"] == "FAIL"


def test_cattura_mancante_o_sincronia_persa_non_passa_mai():
    c = caps()
    del c["v4-alto"]
    assert outcome(c) == {"C1": "PASS", "C2-controllo": "MANCA", "C2": "NON GIUDICABILE"}
    assert outcome(caps(lost=9))["C2"] == "MANCA"
    assert outcome(caps(lost=18))["C2"] == "PASS"  # persa dalla patch nera in poi: i grigi ci sono tutti


def test_livello_di_passaggio_breve_lascia_un_fronte_solo():
    """Salto in due tempi o rampa lenta: un fronte solo; uno scatto che torna indietro non ne lascia."""
    def edges(levels_dn):
        g = 64 + np.repeat(*zip(*levels_dn)).astype(float)
        n = len(g)
        c = {"mean_g1": g, "mean_g2": g, "black_g": np.full(n, 64.0), "white": np.full(n, 1023.0),
             "exposure_ns": np.full(n, 1e7), "sat_frac": np.zeros(n)}
        return [(i, round(d, 1)) for i, _, d in p.edge_tracts(np.arange(n) / 10, c, 0.0)]
    assert edges([(50, 20), (120, 2), (200, 20), (50, 20)]) == [(20, 2.2)]
    # come il grigio al 20% dopo il nero nel caso "2,4" del passo 2: sale per 1,6 s, anche a scatti sotto il 10%
    slow = [(82, 1), (94, 1), (101, 1), (103, 1), (104, 2), (106, 1), (108, 1), (112, 1), (114, 1), (119, 1), (121, 1),
            (126, 1), (128, 1), (131, 60)]
    assert len(edges([(5, 20), *slow, (5, 20)])) == 1
    assert edges([(50, 20), (200, 2), (50, 20), (200, 20), (50, 20)]) == [(42, 2.0)]


def test_grigio_senza_numero_in_una_cattura_esce_dal_confronto():
    out = p.verdicts(caps(alto=2.31, drop=(GREYS[-1],)))
    assert out["C2"][0] == "PASS" and "7 grigi" in out["C2"][1]


def test_assestamento_un_frame_proprio_a_meta_va_sempre_nella_seconda():
    s = np.array([1.0, 1.0, 4.0, 1.0, 1.0])
    for start in (0.0, 0.1, 37.7, 61.3):  # inizi diversi arrotondano la metà in su o in giù
        t = start + np.arange(5) * 0.267
        assert p.halves(t, s, np.arange(5)) == pytest.approx(1.0)


def test_riempimento_con_la_mediana_come_core():
    # tre frame: uno con lo sfarfallio in un quadrante; la media dei frame si sposterebbe, la mediana no
    quads = {f"quad{k}": np.array([164.0, 164.0, 164.0]) for k in range(1, 5)}
    quads["quad1"] = np.array([164.0, 164.0, 264.0])
    c = {**quads, "black_g": np.full(3, 64.0)}
    assert p.quad_shape(c, np.arange(3)) == pytest.approx([1, 1, 1, 1])
    assert p.quad_shape(c, np.array([], dtype=int)) is None
