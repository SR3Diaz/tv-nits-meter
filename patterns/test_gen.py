"""Test di gen.py: geometria delle finestre, calendario dei frame, contenuto dei frame, parametri x265."""

import itertools
import json
import sys
from pathlib import Path

import gen
import numpy as np
import pytest

MANIFEST = json.loads((Path(__file__).parent / "manifest.json").read_text(encoding="utf-8"))
SEQ = {s["id"]: s for s in reversed(MANIFEST["sequences"])}  # la prima versione di ogni video


def test_finestre_con_area_giusta_e_lati_pari():
    assert gen.window_box(3840, 2160, 100) == (0, 0, 3840, 2160)
    for pct in (1, 2, 5, 10, 25, 50):
        x0, y0, w, h = gen.window_box(3840, 2160, pct)
        assert w % 2 == 0 and h % 2 == 0
        assert abs(w * h / (3840 * 2160) - pct / 100) / (pct / 100) < 0.005
        assert (x0 * 2 + w, y0 * 2 + h) == (3840, 2160)  # centrata


def test_calendario_della_calibrazione():
    runs = gen.timeline(MANIFEST, SEQ[1])
    # 10 s di nero (240 frame); preambolo ID 1 versione 1 (0001 0001), ogni tratto arrotondato da solo:
    # inizio 24 + pausa 10 + 6 × (10 + 10) + 2 × (19 + 10) = 212; 5 s di nero (120);
    # patch di 8, 14 e 8 s, ognuna con 5 s di nero dopo (1080). Totale 1652 (68,8 s invece dei 68,6 nominali).
    assert sum(r["frames"] for r in runs) == 240 + 212 + 120 + 1080
    assert runs[0] == {"label": "lead", "start": 0, "frames": 240, "code": None, "pct": 0, "surround": None}
    assert sum(1 for r in runs if r["label"].startswith("preamble") and r["code"] is not None) == 9
    pulses = [r["frames"] for r in runs if r["label"].startswith("preamble") and r["code"] is not None]
    assert pulses == [24, 10, 10, 10, 19, 10, 10, 10, 19]
    segs = [r for r in runs if r["label"].startswith("segment")]
    assert [(r["code"], r["pct"], r["frames"]) for r in segs] == [(509, 10, 192), (573, 10, 336), (636, 10, 192)]
    for a, b in itertools.pairwise(runs):
        assert a["start"] + a["frames"] == b["start"]


def test_frame_con_finestra_al_codice_giusto():
    small = {**MANIFEST, "width": 64, "height": 36}
    data = gen.frame_bytes(small, 573, 25)
    buf = np.frombuffer(data, "<u2")
    assert buf.size == 64 * 36 * 3 // 2
    y = buf[: 64 * 36].reshape(36, 64)
    assert y[18, 32] == 573 and y[0, 0] == 64
    assert (buf[64 * 36 :] == 512).all()
    black = np.frombuffer(gen.frame_bytes(small, None, 0), "<u2")
    assert (black[: 64 * 36] == 64).all()


def test_parametri_x265():
    hdr = gen.x265_params(MANIFEST, SEQ[1])
    for part in ("colorprim=bt2020", "transfer=smpte2084", "colormatrix=bt2020nc", "range=limited",
                 "repeat-headers=1", "lossless=1", "max-cll=402,41", f"master-display={SEQ[1]['masterDisplay']}"):
        assert part in hdr.split(":") or part in hdr, part
    sdr = gen.x265_params(MANIFEST, SEQ[3])
    assert "hdr10=1" not in hdr  # cambierebbe le opzioni scritte nel video e i video 1–2 non sarebbero più identici
    assert "colorprim=bt709" in sdr and "master-display" not in sdr and "max-cll" not in sdr
    # video 11: PQ senza SEI del mastering e con MaxCLL e MaxFALL a 0 (ADR 0025)
    unknown = gen.x265_params(MANIFEST, SEQ[11]).split(":")
    assert "transfer=smpte2084" in unknown and "max-cll=0,0" in unknown and "hdr10=1" in unknown
    assert not any(part.startswith("master-display") for part in unknown)


def test_codifica_sconosciuta_rifiutata():
    with pytest.raises(ValueError):
        gen.x265_params({**MANIFEST, "encoding": "crf12"}, SEQ[1])


def test_ffmpeg_che_muore_da_errore_e_non_lascia_file(tmp_path, monkeypatch):
    # finto ffmpeg che esce subito senza leggere: la scrittura dei frame trova il tubo chiuso
    monkeypatch.setattr(gen, "ffmpeg_cmd", lambda *a: [sys.executable, "-c", "raise SystemExit(3)"])
    with pytest.raises(RuntimeError, match="ffmpeg"):
        gen.encode("ffmpeg", MANIFEST, SEQ[1], tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_calendario_con_sfondo_senza_nero_tra_i_segmenti():
    runs = gen.timeline(MANIFEST, SEQ[12])
    segs = [r for r in runs if r["label"].startswith("segment")]
    assert len(segs) == len(SEQ[12]["segments"])
    # dopo il preambolo 5 s di nero, poi i segmenti attaccati, poi 5 s di nero alla fine
    first = runs.index(segs[0])
    assert runs[first - 1]["label"] == "gap" and runs[first - 1]["code"] is None
    assert runs[first:first + len(segs)] == segs
    assert runs[-1]["label"] == "gap" and runs[-1]["code"] is None and runs[-1]["frames"] == 120
    assert [r["surround"] for r in segs] == [s["surroundCode"] for s in SEQ[12]["segments"]]
    assert all(r["surround"] is None for r in runs if not r["label"].startswith("segment"))
    for a, b in itertools.pairwise(runs):
        assert a["start"] + a["frames"] == b["start"]


def test_frame_con_sfondo():
    small = {**MANIFEST, "width": 64, "height": 36}
    y = np.frombuffer(gen.frame_bytes(small, 940, 10, 355), "<u2")[: 64 * 36].reshape(36, 64)
    assert y[18, 32] == 940 and y[0, 0] == 355
    assert gen.frame_bytes(small, 573, 10) == gen.frame_bytes(small, 573, 10, None)  # senza sfondo come prima
