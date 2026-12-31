"""Test di manifest.json e della tabella dorata PQ (design, file 11 e 14)."""

import itertools
import json
import math
from pathlib import Path

import gen
import pytest
from colour.models import eotf_inverse_ST2084, eotf_ST2084

HERE = Path(__file__).parent
MANIFEST = json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))
GOLDEN = HERE / "pq_golden.csv"
SEQUENCES = MANIFEST["sequences"]
# Video 4, uscito dall'app (QC3, ADR 0026): gli stessi controlli di prima, e il suo ID non si riusa
LAB_4 = json.loads((HERE.parent / "tools/v0/video-4.json").read_text(encoding="utf-8"))
ALL = SEQUENCES + LAB_4["sequences"]
SEQ_FIELDS = {"id", "version", "file", "transfer", "masterDisplay", "maxCll", "maxFall", "segments"}
SEG_FIELDS = {"role", "code", "nits", "windowPct", "durationS", "sustained"}
# ADR 0026: solo le sequenze con sfondo hanno "surround" e, in ogni segmento, "surroundCode"
APL_LIGHT, APL_GAMMA = 0.18, 2.2
BT2020 = "G(8500,39850)B(6550,2300)R(35400,14600)WP(15635,16450)"
# Metadati di prova dei video 5–11 (ADR 0025, tabella del design M5b): mastering massimo in nits, MaxCLL, MaxFALL
METADATI_DI_PROVA = {5: (1000, 402, 41), 6: (10000, 10000, 10000), 7: (700, 402, 41), 8: (4000, 402, 41),
                     9: (10000, 402, 41), 10: (1000, 10000, 10000), 11: (None, 0, 0)}


def pq_nits(code):
    """Nits di un codice PQ a 10 bit, range limitato, secondo colour-science (indipendente da Pq.kt)."""
    return float(eotf_ST2084((code - 64) / 876))


def golden_text():
    rows = ["code,nits"] + [f"{c},{pq_nits(c)!r}" for c in range(64, 941)]
    return "\n".join(rows) + "\n"


def preamble_s(p):
    """Durata del preambolo più lungo possibile: impulso d'inizio e tutti i bit a 1, ognuno seguito dalla pausa."""
    bits = p["idBits"] + p["versionBits"]
    return p["startS"] + p["pauseS"] + bits * (p["bit1S"] + p["pauseS"])


def video_s(seq):
    m = MANIFEST
    gaps = m["gapS"] * (1 if "surround" in seq else len(seq["segments"]))  # con lo sfondo solo il nero finale
    return m["leadS"] + preamble_s(m["preamble"]) + m["gapS"] + sum(s["durationS"] for s in seq["segments"]) + gaps


def v_of(code):
    return (code - 64) / 876


def window_area(pct, m=MANIFEST):
    _, _, w, h = gen.window_box(m["width"], m["height"], pct)
    return w * h / (m["width"] * m["height"])


def by_id(i):
    return next(s for s in ALL if s["id"] == i)


def test_tabella_dorata(request):
    if request.config.getoption("--write-golden"):
        GOLDEN.write_text(golden_text(), encoding="utf-8", newline="\n")
    # tolleranza relativa 1e-12: tra Windows e Linux l'ultima cifra dei calcoli in virgola mobile può cambiare
    got = [row.split(",") for row in GOLDEN.read_text(encoding="utf-8").splitlines()]
    want = [row.split(",") for row in golden_text().splitlines()]
    assert got[0] == want[0]
    for (code, nits), (want_code, want_nits) in zip(got[1:], want[1:], strict=True):
        assert code == want_code and math.isclose(float(nits), float(want_nits), rel_tol=1e-12), code


def test_campi_obbligatori_e_id_unici():
    for key in ("schemaVersion", "encoding", "width", "height", "fps", "blackCode", "leadS", "gapS", "preamble", "sequences"):
        assert key in MANIFEST, key
    for seq in ALL:
        surround = "surround" in seq
        own = {"codec", "width", "height"} if "codec" in seq else set()  # ADR 0042: formato proprio della versione 2
        assert set(seq) == SEQ_FIELDS | ({"surround"} if surround else set()) | own, seq["id"]
        assert seq["transfer"] in ("pq", "bt709")
        for seg in seq["segments"]:
            assert set(seg) == SEG_FIELDS | ({"surroundCode"} if surround else set()), (seq["id"], seg)
            assert seg["role"] in ("shape100", "anchor203", "shape400", "midtoneCheck", "window", "gammaWhite", "gammaGrey",
                                   "pqStep", "gammaSettle", "gammaBlack")
            assert 64 <= seg["code"] <= 940 and 0 < seg["windowPct"] <= 100 and seg["durationS"] > 0
    ids = [(s["id"], s["version"]) for s in ALL]
    assert len(ids) == len(set(ids))
    assert len({s["file"] for s in ALL}) == len(ALL)
    bits = MANIFEST["preamble"]
    assert all(0 <= s["id"] < 2 ** bits["idBits"] and 0 <= s["version"] < 2 ** bits["versionBits"] for s in ALL)


def test_codici_coincidono_con_colour_science():
    assert abs(pq_nits(MANIFEST["blackCode"])) <= 0.001
    pq_segments = [seg for seq in SEQUENCES if seq["transfer"] == "pq" for seg in seq["segments"]]
    assert pq_segments
    for seg in pq_segments:
        expected = pq_nits(seg["code"])
        assert abs(seg["nits"] - expected) / expected <= 1e-4, seg
    for seq in ALL:
        if seq["transfer"] == "bt709":
            assert all(seg["nits"] is None for seg in seq["segments"])
            assert seq["masterDisplay"] is None and seq["maxCll"] is None and seq["maxFall"] is None


def test_metadati_coerenti_con_il_contenuto():
    for seq in SEQUENCES:
        if seq["transfer"] != "pq" or seq["id"] in METADATI_DI_PROVA:
            continue
        segs = seq["segments"]
        assert seq["maxCll"] == math.ceil(max(s["nits"] for s in segs))
        # area vera della finestra generata, non quella nominale (i lati si arrotondano al pari)
        area = {s["windowPct"]: gen.window_box(MANIFEST["width"], MANIFEST["height"], s["windowPct"]) for s in segs}
        frac = {p: b[2] * b[3] / (MANIFEST["width"] * MANIFEST["height"]) for p, b in area.items()}
        assert seq["maxFall"] == math.ceil(max(s["nits"] * frac[s["windowPct"]] for s in segs))


def test_impulsi_al_massimo_3_al_secondo():
    p = MANIFEST["preamble"]
    assert 1 / (min(p["bit0S"], p["bit1S"], p["startS"]) + p["pauseS"]) <= 3


def test_calibrazione_ha_le_tre_patch():
    roles = [s["role"] for s in by_id(1)["segments"]]
    assert roles == ["shape100", "anchor203", "shape400"]


@pytest.mark.parametrize("seq", ALL, ids=lambda s: s["file"])
def test_segmenti_vicini_con_durate_diverse_almeno_25_per_cento(seq):
    d = [s["durationS"] for s in seq["segments"]]
    for a, b in itertools.pairwise(d):
        assert max(a, b) / min(a, b) >= 1.25, (seq["file"], a, b)


def test_video_di_misura_al_massimo_10_minuti():
    for seq in ALL:
        if seq["id"] != 1:
            assert video_s(seq) <= 600, seq["file"]


def test_metadati_di_prova_come_nella_tabella():
    assert {s["id"] for s in SEQUENCES if s["transfer"] == "pq" and s["id"] >= 5} == set(METADATI_DI_PROVA)
    for i, (mastering, cll, fall) in METADATI_DI_PROVA.items():
        seq = by_id(i)
        want = None if mastering is None else f"{BT2020}L({mastering * 10000},50)"
        assert (seq["masterDisplay"], seq["maxCll"], seq["maxFall"]) == (want, cll, fall), i


def test_video_4_fuori_dall_app_con_lo_stesso_formato():
    assert 4 not in {s["id"] for s in SEQUENCES} and [s["id"] for s in LAB_4["sequences"]] == [4]
    assert {k: v for k, v in LAB_4.items() if k != "sequences"} == {k: v for k, v in MANIFEST.items() if k != "sequences"}


def test_gamma_sdr_bianchi_e_grigi_alternati():
    seq = by_id(4)
    segs = seq["segments"]
    assert seq["transfer"] == "bt709" and seq["file"] == "4-gamma-sdr.mp4"
    assert [s["role"] for s in segs] == ["gammaWhite", "gammaGrey"] * 8 + ["gammaWhite"]
    whites, greys = segs[::2], segs[1::2]
    assert all((s["code"], s["durationS"]) == (940, 5) for s in whites)
    # codici a range limitato: round(64 + 876 · V), grigi dal 90% al 20%
    assert [s["code"] for s in greys] == [round(64 + 876 * v / 10) for v in range(9, 1, -1)]
    assert all(s["durationS"] == 8 for s in greys)
    assert all(s["windowPct"] == 10 and not s["sustained"] for s in segs)


def test_curva_pq_uguale_nei_video_5_11():
    nominal = [100, 203, 300, 400, 500, 600, 700, 800, 1000, 2000, 4000, 10000]
    segs = by_id(5)["segments"]
    assert [s["code"] for s in segs] == [round(64 + 876 * float(eotf_inverse_ST2084(n))) for n in nominal]
    assert [s["durationS"] for s in segs] == [8, 10.5] * 6
    assert all(s["role"] == "pqStep" and s["windowPct"] == 10 and not s["sustained"] for s in segs)
    for i in METADATI_DI_PROVA:
        seq = by_id(i)
        assert seq["transfer"] == "pq" and seq["segments"] == segs, i
        assert video_s(seq) == video_s(by_id(5)), i  # la cattura sa quando fermarsi prima di leggere l'ID


def test_gamma_con_apl_costante():
    """Video 12 (ADR 0026): grigi del video 4 senza nero in mezzo, sfondo che tiene l'APL al 18% in luce lineare."""
    seq = by_id(12)
    segs = seq["segments"]
    assert (seq["file"], seq["transfer"], seq["version"]) == ("12-gamma-sdr-apl.mp4", "bt709", 1)
    assert seq["surround"] == {"aplLight": APL_LIGHT, "gamma": APL_GAMMA}
    assert seq["masterDisplay"] is None and seq["maxCll"] is None and seq["maxFall"] is None
    # assestamento, poi bianchi e grigi del video 4 nello stesso ordine e con le stesse durate, poi patch nera e bianco
    gamma = by_id(4)["segments"]
    assert [s["role"] for s in segs] == ["gammaSettle", *[s["role"] for s in gamma], "gammaBlack", "gammaWhite"]
    assert [(s["code"], s["durationS"]) for s in segs[1:-2]] == [(s["code"], s["durationS"]) for s in gamma]
    assert (segs[0]["durationS"], segs[-2]["code"], segs[-2]["durationS"], segs[-1]["code"]) == (8, 64, 8, 940)
    assert all(s["windowPct"] == 10 and not s["sustained"] and s["nits"] is None for s in segs)
    a = window_area(10)
    for s in segs:
        want = ((APL_LIGHT - a * v_of(s["code"]) ** APL_GAMMA) / (1 - a)) ** (1 / APL_GAMMA)
        assert s["surroundCode"] == round(64 + 876 * want), s
        apl = a * v_of(s["code"]) ** APL_GAMMA + (1 - a) * v_of(s["surroundCode"]) ** APL_GAMMA
        assert abs(apl / APL_LIGHT - 1) < 0.01, s  # l'arrotondamento al codice sposta l'APL di poco
    # assestamento a schermo uniforme; livelli scritti nell'ADR 0026
    assert segs[0]["code"] == segs[0]["surroundCode"] == round(64 + 876 * APL_LIGHT ** (1 / APL_GAMMA))
    assert (segs[1]["surroundCode"], segs[-2]["surroundCode"]) == (355, 486)


def test_gamma_h264_a_8_bit():
    """Video 12 versione 2 (ADR 0042): la sequenza della versione 1 con i codici che esistono a 8 bit."""
    one, two = [s for s in SEQUENCES if s["id"] == 12]
    assert (two["version"], two["codec"], two["width"], two["height"]) == (2, "h264", 1920, 1080)
    keep = ("transfer", "masterDisplay", "maxCll", "maxFall", "surround")
    assert [two[k] for k in keep] == [one[k] for k in keep]
    for s, t in zip(one["segments"], two["segments"], strict=True):
        assert {k: v for k, v in s.items() if "ode" not in k} == {k: v for k, v in t.items() if "ode" not in k}
    # codici a 8 bit a range limitato: round(16 + 219 · V)
    codes = [t["code"] / 4 for t in two["segments"]]
    levels = [APL_LIGHT ** (1 / APL_GAMMA), *[x for v in range(9, 1, -1) for x in (1, v / 10)], 1, 0, 1]
    assert codes == [round(16 + 219 * v) for v in levels]
    a = window_area(10, gen.settings(MANIFEST, two))
    for t in two["segments"]:
        want = ((APL_LIGHT - a * v_of(t["code"]) ** APL_GAMMA) / (1 - a)) ** (1 / APL_GAMMA)
        assert t["surroundCode"] / 4 == round(16 + 219 * want), t
        apl = a * v_of(t["code"]) ** APL_GAMMA + (1 - a) * v_of(t["surroundCode"]) ** APL_GAMMA
        assert abs(apl / APL_LIGHT - 1) < 0.015, t  # a 8 bit l'arrotondamento sposta l'APL un po' di più


def test_formato_a_8_bit():
    two = next(s for s in SEQUENCES if s["version"] == 2)
    small = {**gen.settings(MANIFEST, two), "width": 64, "height": 36}
    assert small["preamble"]["code"] == 508 and MANIFEST["preamble"]["code"] == 509
    data = gen.to_format(gen.frame_bytes(small, 940, 10, 356), two)
    assert len(data) == 64 * 36 * 3 // 2 and set(data) == {235, 89, 128}
    with pytest.raises(ValueError, match="multipli di 4"):
        gen.to_format(gen.frame_bytes(small, 509, 10), two)
    assert gen.to_format(gen.frame_bytes(small, 509, 10), by_id(12)) == gen.frame_bytes(small, 509, 10)
    cmd = gen.ffmpeg_cmd("ffmpeg", small, two, "x.mp4")
    assert "libx264" in cmd and "libx265" not in cmd and cmd[cmd.index("-crf") + 1] == "1"
    assert "libx264" not in gen.ffmpeg_cmd("ffmpeg", MANIFEST, by_id(12), "x.mp4")
