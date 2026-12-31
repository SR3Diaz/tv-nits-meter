"""Test dei video HDR10+ e di Film HDR (ADR 0051): tools/v0/hdr10plus.json e film-usb.json. Non entrano nell'app."""

import json
import math
from pathlib import Path

import gen
import pytest
import verify
from colour.models import eotf_ST2084

LAB, NERO, USB = (json.loads((Path(__file__).resolve().parents[1] / "tools" / "v0" / f"{n}.json").read_text(encoding="utf-8"))
             for n in ("hdr10plus", "fase2-nero", "film-usb"))
A, B = LAB["sequences"]
STEP = {"label": "segment", "start": 0, "frames": 1, "code": 723, "pct": 10, "surround": None}  # 1004,192 nits


def pairs(top=10042, average=1005, index=gen.HDR10PLUS_INDEX, values=(0, 0, 255, 0, 0, 0, 10042, 10042, 10042), **more):
    """Un blocco HDR10+ come lo scrive ffprobe."""
    fields = [("side_data_type", verify.HDR10PLUS), ("application version", 1), ("num_windows", 1),
              ("targeted_system_display_maximum_luminance", "0/1"), *[("maxscl", f"{top}/100000")] * 3,
              ("average_maxrgb", f"{average}/100000"), ("num_distribution_maxrgb_percentiles", len(index))]
    for p, v in zip(index, values):
        fields += [("distribution_maxrgb_percentage", p), ("distribution_maxrgb_percentile", f"{v}/100000")]
    return [*fields, ("fraction_bright_pixels", "0/1000"), *more.items()]


def test_a_e_b_cambiano_solo_nel_nome_e_nell_hdr10plus():
    skip = ("file", "hdr10plus")
    assert {k: v for k, v in A.items() if k not in skip} == {k: v for k, v in B.items() if k not in skip}
    assert (A["hdr10plus"], B["hdr10plus"]) == (False, True)
    assert A["segments"] == NERO["sequences"][0]["segments"]  # gli stessi gradini della fase 2
    assert {k: v for k, v in LAB.items() if k != "sequences"} == {k: v for k, v in NERO.items() if k != "sequences"}
    assert (A["id"], A["version"]) == (0, 6) != (0, NERO["sequences"][0]["version"])


def test_metadati_statici_veri_e_con_la_scala_normale():
    assert verify.parse_master_display(A["masterDisplay"])["max_luminance"] == 4000 * 10000
    top = max(float(eotf_ST2084((s["code"] - 64) / 876)) for s in A["segments"])
    _, _, w, h = gen.window_box(3840, 2160, 10)
    assert A["maxCll"] == math.ceil(top) and A["maxFall"] == math.ceil(top * w * h / (3840 * 2160))


def test_pq_uguale_a_colour_science():
    for code in range(64, 941):
        assert gen.pq_nits(code) == pytest.approx(float(eotf_ST2084((code - 64) / 876)), rel=1e-6, abs=1e-6)


def test_valori_di_un_gradino_e_del_nero():
    # finestra 1214x684: 10,011% dei pixel. 1004,192 nits: massimo 10042, media 1005,3 → 1005; nero fino all'89,989%
    assert gen.hdr10plus(LAB, STEP) == (10042, 1005, [0, 0, 255, 0, 0, 0, 10042, 10042, 10042])
    assert gen.hdr10plus(LAB, {**STEP, "code": None, "pct": 0}) == (0, 0, [0, 0, 255, 0, 0, 0, 0, 0, 0])
    with pytest.raises(ValueError):
        gen.hdr10plus(LAB, {**STEP, "chroma": (512, 600)})


def test_valori_su_sfondo_grigio():
    # sfondo 39,857 nits sull'89,989% dei pixel: media 100,53 + 35,87 = 136,4 nits
    assert gen.hdr10plus(LAB, {**STEP, "surround": 431}) == (10042, 1364, [399, 0, 255, 399, 399, 399, 10042, 10042, 10042])
    # finestra a 10 nits, più scura dello sfondo: è l'1% più scuro, e il massimo è quello dello sfondo. Media 1,01 + 35,87
    assert gen.hdr10plus(LAB, {**STEP, "code": 327, "surround": 431}) == (399, 369, [101, 0, 255, 399, 399, 399, 399, 399, 399])
    assert gen.hdr10plus(LAB, {**STEP, "code": 431, "surround": 431}) == (399, 399, [399, 0, 255, *[399] * 6])


def test_i_tre_video_di_film_hanno_le_immagini_della_fase_2_e_i_metadati_veri():
    grigio = json.loads((Path(__file__).resolve().parents[1] / "tools" / "v0" / "fase2-grigio.json").read_text(encoding="utf-8"))
    peaks = {"usb-nero-1000.mp4": (NERO, 1000, False), "usb-grigio-1000.mp4": (grigio, 1000, False), "usb-grigio-hdr10plus.mp4": (grigio, 4000, True)}
    assert [s["file"] for s in USB["sequences"]] == list(peaks)
    for s in USB["sequences"]:
        old, peak, plus = peaks[s["file"]]
        same = ("id", "version", "transfer", "segments", "surround")
        assert {k: s.get(k) for k in same} == {k: old["sequences"][0].get(k) for k in same}
        assert {k: v for k, v in USB.items() if k != "sequences"} == {k: v for k, v in old.items() if k != "sequences"}
        assert s["hdr10plus"] is plus and verify.parse_master_display(s["masterDisplay"])["max_luminance"] == peak * 10000
        _, _, w, h = gen.window_box(3840, 2160, 10)
        area, light = w * h / (3840 * 2160), lambda code: float(eotf_ST2084((code - 64) / 876))
        told = [x for x in s["segments"] if plus or x["nits"] < 1010]  # HDR10: veri fino al gradino a 1000
        around = [light(x["surroundCode"]) if "surroundCode" in x else 0 for x in told]
        assert s["maxCll"] == math.ceil(max(light(x["code"]) for x in told))
        assert s["maxFall"] == math.ceil(max(light(x["code"]) * area + y * (1 - area) for x, y in zip(told, around)))


def test_un_elemento_per_fotogramma_e_una_scena_per_tratto():
    info, runs = json.loads(gen.hdr10plus_json(LAB, B))["SceneInfo"], gen.timeline(LAB, B)
    assert len(info) == sum(r["frames"] for r in runs)
    assert [f["SequenceFrameIndex"] for f in info] == list(range(len(info)))
    assert len({f["SceneId"] for f in info}) == len(runs)
    last = [r for r in runs if r["label"].startswith("segment")][-1]
    assert info[last["start"]]["LuminanceParameters"]["MaxScl"] == [20037] * 3
    assert info[last["start"] - 1]["LuminanceParameters"]["MaxScl"] == [0] * 3


def test_parametro_di_x265_solo_quando_serve():
    assert any("dhdr10-info=out/x.json" in c for c in gen.ffmpeg_cmd("ffmpeg", LAB, B, "x.mp4", "out/x.json"))
    assert not any("dhdr10" in c for c in gen.ffmpeg_cmd("ffmpeg", LAB, A, "x.mp4"))


def test_controllo_di_ogni_fotogramma():
    def side(run):
        top, average, values = gen.hdr10plus(LAB, run)
        return [[("side_data_type", verify.MASTERING)], pairs(top, average, values=values)]
    good = [side(r) for r in gen.timeline(LAB, B) for _ in range(r["frames"])]
    plain = [s[:1] for s in good]
    assert verify.check_hdr10plus(good, LAB, B) == [] == verify.check_hdr10plus(plain, LAB, A)
    assert "il primo è il 0" in verify.check_hdr10plus(good, LAB, A)[0]  # A non ne deve avere
    n = len(good) - 200  # dentro l'ultimo gradino
    for bad in (plain[n], [*good[n], good[n][1]], [pairs(20036)], [pairs(index=(1, 5, 10, 25, 50, 75, 90, 95, 98))], [pairs(knee_point_x=1)]):
        assert f"1 fotogrammi diversi dal manifest, il primo è il {n}" in verify.check_hdr10plus([*good[:n], bad, *good[n + 1:]], LAB, B)[0]
    assert "letti" in verify.check_hdr10plus(good[:-1], LAB, B)[0]
