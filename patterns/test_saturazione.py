"""Test del video della saturazione SDR (tools/v0/saturazione.json, ADR 0029): solo laboratorio, non entra nell'app."""

import itertools
import json
from pathlib import Path

import gen
import numpy as np
import verify
from colour import WEIGHTS_YCBCR, RGB_to_YCbCr

ROOT = Path(__file__).resolve().parents[1]
APP = json.loads((ROOT / "patterns" / "manifest.json").read_text(encoding="utf-8"))
LAB = json.loads((ROOT / "tools" / "v0" / "saturazione.json").read_text(encoding="utf-8"))
SEQ = LAB["sequences"][0]
SEGS = SEQ["segments"]
HIGH = {"rosso": (1, 0, 0), "verde": (0, 1, 0), "blu": (0, 0, 1), "ciano": (0, 1, 1), "magenta": (1, 0, 1), "giallo": (1, 1, 0)}
LUMA = np.array([0.2126, 0.7152, 0.0722])  # BT.709


def signal(seg):
    """R'G'B' voluto di un segmento, tra 0 e 1."""
    if seg["role"] == "satColor":
        return np.where(HIGH[seg["color"]], 0.75, 0.75 * (1 - seg["saturationPct"] / 100))
    return np.full(3, {"satSettle": 0.18 ** (1 / 2.2), "satWhite": 0.75, "satGrey": 0.375}[seg["role"]])


def test_fuori_dal_manifest_dell_app():
    assert len(LAB["sequences"]) == 1 and (SEQ["id"], SEQ["version"], SEQ["file"]) == (0, 1, "0-saturazione-sdr.mp4")
    assert 0 not in {s["id"] for s in APP["sequences"]}  # ID riservato ai video di laboratorio
    assert {k: v for k, v in LAB.items() if k != "sequences"} == {k: v for k, v in APP.items() if k != "sequences"}


def test_ordine_e_durate():
    assert (SEGS[0]["role"], SEGS[0]["durationS"]) == ("satSettle", 8)
    body = [(s.get("color") or s["role"], s.get("saturationPct"), s["durationS"]) for s in SEGS[1:]]
    white = ("satWhite", None, 5)
    assert body == [
        white, ("rosso", 100, 8), ("ciano", 100, 5), ("magenta", 50, 8),
        white, ("verde", 100, 8), ("magenta", 100, 5), ("giallo", 50, 8),
        white, ("blu", 100, 8), ("giallo", 100, 5), ("ciano", 50, 8),
        white, ("rosso", 50, 8), ("blu", 50, 5), ("verde", 50, 8),
        white, ("satGrey", None, 8), white]
    for a, b in itertools.pairwise(s["durationS"] for s in SEGS):
        assert max(a, b) / min(a, b) >= 1.25


def test_codici_coincidono_con_colour_science():
    for s in SEGS:
        want = RGB_to_YCbCr(signal(s), K=WEIGHTS_YCBCR["ITU-R BT.709"], out_bits=10, out_legal=True) * 1023
        # entro mezzo codice: il grigio al 37,5% vale 392,5 esatti e si può arrotondare in tutti e due i versi
        assert np.abs(want - [s["code"], s.get("cb", 512), s.get("cr", 512)]).max() <= 0.5 + 1e-6, s
        assert ("cb" in s) == ("cr" in s) == (s["role"] == "satColor")


def test_apl_al_18_per_cento_in_luce_lineare():
    _, _, w, h = gen.window_box(LAB["width"], LAB["height"], 10)
    a = w * h / (LAB["width"] * LAB["height"])
    for s in SEGS:
        apl = a * LUMA @ signal(s) ** 2.2 + (1 - a) * ((s["surroundCode"] - 64) / 876) ** 2.2
        assert abs(apl / 0.18 - 1) < 0.01 and s["windowPct"] == 10, s


def test_h264_stessa_sequenza_con_codici_a_8_bit():
    """Versione 8 (ADR 0057): cambiano solo i codici, il formato e la versione, che nessun altro video di laboratorio usa."""
    lab = json.loads((ROOT / "tools" / "v0" / "saturazione-h264.json").read_text(encoding="utf-8"))
    new = lab["sequences"][0]
    assert {k: v for k, v in lab.items() if k != "sequences"} == {k: v for k, v in LAB.items() if k != "sequences"}
    assert (new["id"], new["version"], new["codec"], new["width"], new["height"]) == (0, 8, "h264", 1920, 1080)
    used = [f.name for f in (ROOT / "tools" / "v0").glob("*.json") for s in json.loads(f.read_text(encoding="utf-8")).get("sequences", [])
            if (s.get("id"), s.get("version")) == (0, 8)]
    assert used == ["saturazione-h264.json"]
    codes = ("code", "cb", "cr", "surroundCode")
    assert [{k: v for k, v in s.items() if k not in codes} for s in new["segments"]] == [{k: v for k, v in s.items() if k not in codes} for s in SEGS]
    for s in new["segments"]:
        assert all(s[k] % 4 == 0 for k in codes if k in s), s
        y, cb, cr = (s["code"] - 64) / 876, (s.get("cb", 512) - 512) / 896, (s.get("cr", 512) - 512) / 896
        r, b = y + 1.5748 * cr, y + 1.8556 * cb
        got = np.array([r, (y - LUMA[0] * r - LUMA[2] * b) / LUMA[1], b])
        assert np.abs(got - signal(s)).max() < 0.006, s  # mezzo passo a 8 bit in Y, Cb e Cr


def test_ffmpeg_non_converte_i_colori():
    cmd = gen.ffmpeg_cmd("ffmpeg", LAB, SEQ, "x.mp4")
    assert "colorspace=bt709" in cmd[cmd.index("-vf") + 1] and cmd.index("-i") < cmd.index("-vf")
    # i file HEVC 1–12 restano invariati; il filtro serve anche all'H.264 (ADR 0042)
    assert all(("-vf" in gen.ffmpeg_cmd("ffmpeg", APP, s, "x.mp4")) == ("codec" in s) for s in APP["sequences"])


def test_frame_colorato_generato_e_verificato():
    small = {**LAB, "width": 64, "height": 36}
    run = next(r for r in gen.timeline(LAB, SEQ) if ":satColor:" in r["label"])
    assert run["chroma"] == (435, 848) and run["code"] == 204  # rosso 100%
    data = gen.frame_bytes(small, run["code"], run["pct"], run["surround"], run["chroma"])
    buf = np.frombuffer(data, "<u2")
    cb, cr = buf[64 * 36 :].reshape(2, 18, 32)
    assert (cb[9, 16], cr[9, 16], cb[0, 0], cr[0, 0]) == (435, 848, 512, 512)
    x0, y0, w, h = gen.window_box(64, 36, 10)  # ogni pixel della finestra ha il suo colore
    assert (cb[y0 // 2 : (y0 + h + 1) // 2, x0 // 2 : (x0 + w + 1) // 2] == 435).all()
    assert verify.check_frame(data, small, run) == []
    assert any("Cb" in e for e in verify.check_frame(gen.frame_bytes(small, 204, 10, run["surround"]), small, run))
    assert any("Cb" in e for e in verify.check_frame(data, small, {k: v for k, v in run.items() if k != "chroma"}))
    everywhere = data[: 64 * 36 * 2] + np.repeat([435, 848], 18 * 32).astype("<u2").tobytes()
    assert any("angolo" in e for e in verify.check_frame(everywhere, small, run))
