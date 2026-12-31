"""Test dei video HDR di laboratorio (ADR 0030): tools/v0/saturazione-hdr.json e barre-hdr.json. Non entrano nell'app."""

import hashlib
import itertools
import json
import math
from pathlib import Path

import gen
import numpy as np
import pytest
import verify
from colour import (
    RGB_COLOURSPACES,
    WEIGHTS_YCBCR,
    RGB_to_YCbCr,
    YCbCr_to_RGB,
    matrix_RGB_to_RGB,
)
from colour.models import eotf_inverse_ST2084, eotf_ST2084

ROOT = Path(__file__).resolve().parents[1]
SDR, SAT, BARS = (json.loads((ROOT / "tools" / "v0" / f"{n}.json").read_text(encoding="utf-8"))
                  for n in ("saturazione", "saturazione-hdr", "barre-hdr"))
SEQ, OLD = SAT["sequences"][0], SDR["sequences"][0]
HIGH = {"rosso": (1, 0, 0), "verde": (0, 1, 0), "blu": (0, 0, 1), "ciano": (0, 1, 1), "magenta": (1, 0, 1),
        "giallo": (1, 1, 0), "bianco": (1, 1, 1)}
K = WEIGHTS_YCBCR["ITU-R BT.2020"]
K_LUMA = np.array([K[0], 1 - sum(K), K[1]])
WHITE = float(eotf_ST2084((573 - 64) / 876))  # 203,7 nits
LOW = WHITE * 0.5 ** 2.2  # stesso rapporto di luce dell'SDR, circa 44 nits
P3_TO_2020 = matrix_RGB_to_RGB(RGB_COLOURSPACES["P3-D65"], RGB_COLOURSPACES["ITU-R BT.2020"], None)
_, _, W, H = gen.window_box(3840, 2160, 10)
AREA = W * H / (3840 * 2160)


def light(seg):
    """R, G, B lineari BT.2020 in nits. Il rosso P3 sta appena fuori da BT.2020: il suo blu (-0,25 nits) diventa 0."""
    if seg["role"] == "satColor":
        low = LOW if seg["saturationPct"] == 50 else 0.0
        return np.maximum(P3_TO_2020 @ np.where(HIGH[seg["color"]], WHITE, low), 0)
    return np.full(3, {"satSettle": 41.0, "satWhite": WHITE, "satGrey": LOW}[seg["role"]])


def ycc(signal):
    return RGB_to_YCbCr(signal, K=K, out_bits=10, out_legal=True) * 1023


def peak(codes):
    """Canale più luminoso in nits dopo l'arrotondamento dei codici: è quello che conta per MaxCLL e MaxFALL."""
    rgb = YCbCr_to_RGB(np.array(codes) / 1023, K=K, in_bits=10, in_legal=True, out_legal=False)
    return float(eotf_ST2084(max(rgb)))


def test_stessa_sequenza_del_video_sdr_ma_un_altra_versione():
    same = ("role", "color", "saturationPct", "durationS", "windowPct")
    assert [[s.get(k) for k in same] for s in SEQ["segments"]] == [[s.get(k) for k in same] for s in OLD["segments"]]
    assert (OLD["id"], OLD["version"], SEQ["id"], SEQ["version"]) == (0, 1, 0, 2)  # lo script SDR rifiuta la versione 2
    assert {k: v for k, v in SAT.items() if k != "sequences"} == {k: v for k, v in SDR.items() if k != "sequences"}


def test_codici_della_saturazione_coincidono_con_colour_science():
    for s in SEQ["segments"]:
        want = ycc(eotf_inverse_ST2084(light(s)))
        assert np.abs(want - [s["code"], s.get("cb", 512), s.get("cr", 512)]).max() <= 0.5 + 1e-3, s
        assert s["nits"] == pytest.approx(float(K_LUMA @ light(s)), abs=0.01)


def test_media_del_fotogramma_costante_e_metadati_veri():
    tops = []
    for s in SEQ["segments"]:
        surround = float(eotf_ST2084((s["surroundCode"] - 64) / 876))
        assert AREA * K_LUMA @ light(s) + (1 - AREA) * surround == pytest.approx(41, rel=0.01)
        tops.append((peak([s["code"], s.get("cb", 512), s.get("cr", 512)]), surround))
    assert SEQ["maxCll"] == math.ceil(max(p for p, _ in tops))
    assert SEQ["maxFall"] == math.ceil(max(AREA * p + (1 - AREA) * sur for p, sur in tops))


@pytest.mark.parametrize(("seq", "code"), list(zip(BARS["sequences"], (509, 573))))
def test_barre(seq, code):
    level = (code - 64) / 876
    for r in seq["rects"]:
        for name, got in ((r["color"], r["ycc"]), (r.get("altColor"), r.get("alt"))):
            if name:
                rgb = float(eotf_ST2084(level)) * np.where(HIGH[name], 1, seq["lowLightPct"] / 100)
                assert np.abs(ycc(eotf_inverse_ST2084(rgb)) - got).max() <= 0.5 + 1e-3, (name, got)
                assert (np.linalg.solve(P3_TO_2020, rgb) >= 0).all(), name  # dentro il triangolo P3-D65
    blue = {r["color"]: YCbCr_to_RGB(np.array(r["ycc"]) / 1023, K=K, in_bits=10, in_legal=True, out_legal=False)[2]
            for r in seq["rects"]}
    for name in ("bianco", "blu", "ciano", "magenta"):  # mezzo codice di Y più mezzo di Cb, in codici di B'
        assert abs(blue[name] - level) * 876 <= 0.5 + 0.5 * 1.8814 * 876 / 896 + 1e-6, name
    flash = {(r["color"], r["altColor"]) for r in seq["rects"] if "alt" in r}
    assert flash == {("bianco", "blu"), ("ciano", "magenta"), ("magenta", "ciano"), ("blu", "bianco")}
    for k in ("ycc", "alt"):
        frame = np.zeros((2160, 3840))
        for r in seq["rects"]:
            x, y, w, h = r["box"]
            frame[y:y + h, x:x + w] = peak(r.get(k, r["ycc"]))
        assert (seq["maxCll"], seq["maxFall"]) == (math.ceil(frame.max()), math.ceil(frame.mean()))
    assert all(v % 2 == 0 for r in seq["rects"] for v in r["box"])


def test_lampeggio_ogni_6_frame_per_2_minuti():
    runs = gen.timeline(BARS, BARS["sequences"][0])
    assert {r["frames"] for r in runs} == {6} and sum(r["frames"] for r in runs) == 120 * 24
    assert runs[0]["rects"] != runs[1]["rects"] and runs[0]["rects"] == runs[2]["rects"]
    assert all(a["start"] + 6 == b["start"] for a, b in itertools.pairwise(runs))


def test_disegno_e_controllo_di_ogni_frame():
    m = {"width": 8, "height": 4, "fps": 24, "blackCode": 64}
    seq = {"durationS": 1, "flashFrames": 6, "rects": [{"box": [0, 0, 4, 4], "ycc": [500, 600, 400]},
                                                      {"box": [2, 0, 2, 2], "ycc": [500, 600, 400], "alt": [90, 740, 494]}]}
    on, off = (gen.frame_bytes(m, None, 0, rects=r["rects"]) for r in gen.timeline(m, seq)[:2])
    y, cb = np.frombuffer(off, "<u2")[:32].reshape(4, 8), np.frombuffer(off, "<u2")[32:40].reshape(2, 4)
    assert y.tolist() == [[500, 500, 90, 90, 64, 64, 64, 64]] * 2 + [[500] * 4 + [64] * 4] * 2
    assert cb.tolist() == [[600, 740, 512, 512], [600, 600, 512, 512]]
    good = [hashlib.md5(f).hexdigest() for f in ([on] * 6 + [off] * 6) * 2]
    assert verify.check_hashes(good, m, seq) == []
    assert "il primo è il 5" in verify.check_hashes([*good[:5], good[6], *good[6:]], m, seq)[0]
    assert "23 frame" in verify.check_hashes(good[:-1], m, seq)[0]


def test_ffmpeg_non_converte_i_colori():
    for m in (SAT, BARS):
        for seq in m["sequences"]:
            cmd = gen.ffmpeg_cmd("ffmpeg", m, seq, "x.mp4")
            assert "colorspace=bt2020nc" in cmd[cmd.index("-vf") + 1]


def test_video_per_kodi_uguali_agli_originali_tranne_il_mastering():
    load = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))
    main, one, four = (load(p) for p in ("patterns/manifest.json", "tools/v0/calibrazione-kodi.json", "tools/v0/video-kodi.json"))
    originals = [main["sequences"][0], *BARS["sequences"], SEQ, next(s for s in main["sequences"] if s["id"] == 5)]
    copies = one["sequences"] + four["sequences"]
    assert {k: v for k, v in one.items() if k != "sequences"} == {k: v for k, v in main.items() if k != "sequences"}
    assert {k: v for k, v in four.items() if k != "sequences"} == {k: v for k, v in SAT.items() if k != "sequences"}
    assert not {s["file"] for s in originals} & {s["file"] for s in copies}
    for a, b in zip(originals, copies, strict=True):
        assert b == {**a, "file": b["file"], "masterDisplay": a["masterDisplay"].replace("L(10000000,50)", "L(1000,50)")}


def test_copie_del_picco_uguali_a_5k_tranne_il_picco_del_mastering():
    """picco-kodi.json (ADR 0048): stesse immagini, MaxCLL e MaxFALL di 5k, nella stessa scala per Kodi."""
    kodi, peaks = (json.loads((ROOT / f"tools/v0/{n}.json").read_text(encoding="utf-8")) for n in ("video-kodi", "picco-kodi"))
    five = next(s for s in kodi["sequences"] if s.get("id") == 5)
    assert {k: v for k, v in peaks.items() if k != "sequences"} == {k: v for k, v in kodi.items() if k != "sequences"}
    assert peaks["sequences"] == [{**five, "file": f"5k-picco-{n}-nits.mp4",
                                   "masterDisplay": five["masterDisplay"].replace("L(1000,50)", f"L({n},50)")}
                                  for n in (400, 600, 800, 1200, 2000, 4000)]


def test_scala_di_grigi():
    """grigi-hdr.json (ADR 0031): media costante durante la scala, stesso grigio e stesso sfondo della saturazione a 44 nits."""
    one, kodi = json.loads((ROOT / "tools/v0/grigi-hdr.json").read_text(encoding="utf-8"))["sequences"]
    assert kodi == {**one, "file": "grigi-hdr-kodi.mp4", "masterDisplay": one["masterDisplay"].replace("L(10000000,50)", "L(1000,50)")}
    assert (one["id"], one["version"]) == (0, 3)
    segs, means = one["segments"], []
    for s in segs:
        nits, surround = (float(eotf_ST2084((s[k] - 64) / 876)) for k in ("code", "surroundCode"))
        assert s["nits"] == pytest.approx(nits, abs=0.001)
        means.append(AREA * nits + (1 - AREA) * surround)
    assert means[:-2] == pytest.approx([41] * (len(segs) - 2), rel=0.01)
    assert [s["surroundCode"] for s in segs[-2:]] == [64, 64]
    assert (one["maxCll"], one["maxFall"]) == (math.ceil(max(s["nits"] for s in segs)), math.ceil(max(means)))
    steps = [s for s in segs if s["role"] == "greyStep"]
    assert [round(s["nits"]) for s in steps] == [401, 301, 150, 100, 75, 44, 20, 10, 5]
    assert all({a["role"], b["role"]} & {"greyWhite", "darkWhite"} for a, b in itertools.pairwise(segs))
    for role, old in (("greyStep", "satGrey"), ("greyWhite", "satWhite")):  # si confronta con le catture del video 0k
        want = next(s for s in SEQ["segments"] if s["role"] == old)
        assert any((s["code"], s["surroundCode"]) == (want["code"], want["surroundCode"]) for s in segs if s["role"] == role)
