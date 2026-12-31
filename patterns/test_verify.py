"""Test di verify.py sulla parte di confronto, con dati di ffprobe e frame costruiti a mano."""

import copy
import hashlib
import json
from pathlib import Path

import gen
import verify

MANIFEST = json.loads((Path(__file__).parent / "manifest.json").read_text(encoding="utf-8"))
SEQ = {s["id"]: s for s in reversed(MANIFEST["sequences"])}  # la prima versione di ogni video


def probe_ok(seq):
    """Quello che ffprobe restituisce per un video giusto: tag dello stream e dati laterali del primo frame."""
    pq = seq["transfer"] == "pq"
    frames = sum(r["frames"] for r in gen.timeline(MANIFEST, seq))
    stream = {"codec_name": "hevc", "pix_fmt": "yuv420p10le", "width": 3840, "height": 2160, "r_frame_rate": "24/1",
              "nb_frames": str(frames), "color_range": "tv",
              "color_space": "bt2020nc" if pq else "bt709", "color_transfer": "smpte2084" if pq else "bt709",
              "color_primaries": "bt2020" if pq else "bt709"}
    side = [{"side_data_type": "H.26[45] User Data Unregistered SEI message"}]
    if pq and seq["masterDisplay"]:
        md = verify.parse_master_display(seq["masterDisplay"])
        side.append({"side_data_type": "Mastering display metadata",
                     **{k: f"{v}/50000" for k, v in md.items() if not k.endswith("luminance")},
                     "min_luminance": f"{md['min_luminance']}/10000", "max_luminance": f"{md['max_luminance']}/10000"})
    if pq:
        side.append({"side_data_type": "Content light level metadata", "max_content": seq["maxCll"], "max_average": seq["maxFall"]})
    return stream, side


def test_master_display_letto():
    md = verify.parse_master_display(SEQ[1]["masterDisplay"])
    assert md == {"green_x": 8500, "green_y": 39850, "blue_x": 6550, "blue_y": 2300, "red_x": 35400, "red_y": 14600,
                  "white_point_x": 15635, "white_point_y": 16450, "max_luminance": 10000000, "min_luminance": 50}


def test_stream_giusto_nessun_errore():
    for seq in SEQ.values():
        assert verify.check_stream(*probe_ok(seq), MANIFEST, seq) == [], seq["file"]


def test_metadati_sbagliati_segnalati():
    stream, side = probe_ok(SEQ[1])
    bad = copy.deepcopy(side)
    bad[1]["max_luminance"] = "40000000/10000"
    bad[2]["max_content"] = 1000
    errors = verify.check_stream(stream, bad, MANIFEST, SEQ[1])
    assert any("max_luminance" in e for e in errors) and any("max_content" in e for e in errors)
    assert any("Mastering" in e for e in verify.check_stream(stream, side[:1], MANIFEST, SEQ[1]))
    assert verify.check_stream({**stream, "color_transfer": "bt709"}, side, MANIFEST, SEQ[1])
    assert verify.check_stream({**stream, "nb_frames": "1651"}, side, MANIFEST, SEQ[1])


def test_sdr_senza_metadati_hdr():
    stream, _ = probe_ok(SEQ[3])
    _, hdr_side = probe_ok(SEQ[1])
    assert verify.check_stream(stream, hdr_side, MANIFEST, SEQ[3])


def test_video_senza_mastering():
    stream, side = probe_ok(SEQ[11])
    assert verify.check_stream(stream, side, MANIFEST, SEQ[11]) == []
    _, with_mastering = probe_ok(SEQ[5])
    assert any("Mastering" in e for e in verify.check_stream(stream, with_mastering, MANIFEST, SEQ[11]))
    assert any("Content light" in e for e in verify.check_stream(stream, side[:1], MANIFEST, SEQ[11]))


def test_frame_giusto_e_frame_sbagliati():
    small = {**MANIFEST, "width": 64, "height": 36}
    run = {"label": "segment1:anchor203:10", "start": 0, "frames": 1, "code": 573, "pct": 10}
    assert verify.check_frame(gen.frame_bytes(small, 573, 10), small, run) == []
    assert verify.check_frame(gen.frame_bytes(small, 574, 10), small, run)
    assert verify.check_frame(gen.frame_bytes(small, 573, 10)[:-2] + (513).to_bytes(2, "little"), small, run)
    assert verify.check_frame(b"", small, run)


def test_frame_con_sfondo():
    small = {**MANIFEST, "width": 64, "height": 36}
    run = {"label": "segment1:gammaWhite:10", "start": 0, "frames": 1, "code": 940, "pct": 10, "surround": 355}
    assert verify.check_frame(gen.frame_bytes(small, 940, 10, 355), small, run) == []
    assert any("angolo" in e for e in verify.check_frame(gen.frame_bytes(small, 940, 10), small, run))


def test_h264_stream_e_ogni_frame():
    two = next(s for s in MANIFEST["sequences"] if s["version"] == 2)
    m = {**gen.settings(MANIFEST, two), "width": 64, "height": 36}
    stream, side = probe_ok(SEQ[12])
    good = {**stream, "codec_name": "h264", "profile": "High", "level": 40, "pix_fmt": "yuv420p", "width": 64, "height": 36}
    assert verify.check_stream(good, side, m, two) == []
    for wrong in ({"level": 41}, {"profile": "High 10"}, {"codec_name": "hevc"}, {"pix_fmt": "yuv420p10le"}):
        assert verify.check_stream({**good, **wrong}, side, m, two), wrong
    runs = gen.timeline(m, two)
    frames = [hashlib.md5(gen.to_format(gen.frame_bytes(m, r["code"], r["pct"], r["surround"]), two)).hexdigest()
              for r in runs for _ in range(r["frames"])]
    assert verify.check_hashes(frames, m, two) == []
    assert verify.check_hashes([*frames[:900], "0", *frames[901:]], m, two) == ["1 frame diversi dal manifest, il primo è il 900"]
    assert verify.check_hashes(frames[:-1], m, two)
