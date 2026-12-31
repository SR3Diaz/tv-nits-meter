"""Test di analyze_dng.py su tracce finte con valori noti (design, file 16; CONSTRAINTS, regole sui test)."""

import analyze_dng as a
import numpy as np
import pytest

FPS = 15
TIMES = [0.00157, 0.0063, 0.0252, 0.1008]  # scala ×4 in secondi
S100 = 7000.0
S203 = S100 * a.EXPECTED_203_100
S400 = S203 * a.EXPECTED_400_203


def trace(segments, times=TIMES, iso=100, delta=0.0, peak=1.3, jitter=0.0, short_gain=1.0):
    """Colonne come le legge read_capture: segments è una lista di (durata in s, S); S = 0 è il nero.
    delta: offset sul tempo di esposizione (sensore non lineare); peak: pixel più luminoso / media della zona;
    jitter: variazione casuale relativa tra frame; short_gain: guadagno dei tempi sotto 10 ms (PWM agganciato)."""
    n = round(sum(d for d, _ in segments) * FPS)
    t = np.arange(n) / FPS
    level = np.zeros(n)
    start = 0.0
    for d, s in segments:
        level[(t >= start - 1e-9) & (t < start + d - 1e-9)] = s
        start += d
    ex = np.array([times[i % len(times)] for i in range(n)])
    level = level * (1 + jitter * np.random.default_rng(1).standard_normal(n)) * np.where(ex < 0.010, short_gain, 1.0)
    g = np.minimum(64 + level * (ex + delta), 1023)
    frac = (g - 64) / 959
    full = np.full(n, 1.0)
    return {
        "timestamp_ns": 1e12 + t * 1e9,
        "exposure_ns": ex * 1e9,
        "iso": full * iso,
        "focus": full * 10,
        "aperture": full * 1.6,
        "black_g": full * 64,
        "white": full * 1023,
        "mean_g1": g,
        "mean_g2": g,
        "sat_frac": np.where(frac > 0.8, 0.5, 0.0),
        "max": np.minimum(64 + (g - 64) * peak, 1023),
        **{f"quad{i}": g.copy() for i in range(1, 5)},
    }


def preamble(seq_id, version, level=S100):
    bits = [int(b) for b in f"{seq_id:04b}{version:04b}"]
    segs = [(1.0, level), (0.4, 0)]
    for b in bits:
        segs += [(0.8 if b else 0.4, level), (0.4, 0)]
    return segs + [(4.6, 0)]  # 5 s di nero dopo il preambolo, compresa l'ultima pausa


def calibration(s100=S100, s203=S203, s400=S400, d203=14.0):
    return (
        [(10, 0)] + preamble(1, 1)
        + [(8, s100), (5, 0), (d203, s203), (5, 0), (8, s400), (5, 0)]
        + [(6.8, 53000.0), (5, 0)]  # schermata luminosa del lettore a fine video
    )


HEAD = {"iso_min": "100", "aperture": "1.6", "zone": "1640,768,816,1536", "phone": "OPPO CPH2797"}


# --- segnale e frame validi (design, sezioni 2 e 5) ---

def test_signal_subtracts_black_and_divides_by_reported_time():
    cols = {"mean_g1": np.array([164.0]), "mean_g2": np.array([184.0]), "black_g": np.array([64.0]),
            "exposure_ns": np.array([2e6]), "white": np.array([1023.0])}
    s, frac = a.frame_signal(cols)
    assert s[0] == pytest.approx((174 - 64) / 0.002)
    assert frac[0] == pytest.approx(110 / 959)


def valid_one(frac, sat=0.0, iso=100):
    g = 64 + frac * 959
    cols = {"mean_g1": np.array([g]), "mean_g2": np.array([g]), "black_g": np.array([64.0]),
            "exposure_ns": np.array([1e6]), "white": np.array([1023.0]), "sat_frac": np.array([sat]),
            "iso": np.array([float(iso)]), "focus": np.array([10.0]), "aperture": np.array([1.6])}
    return bool(a.valid_frames(cols, iso_min=100)[0])


def test_valid_zone_lower_edge():
    assert not valid_one(a.VALID_LOW - 0.001)
    assert valid_one(a.VALID_LOW + 0.001)


def test_valid_zone_upper_edge():
    assert valid_one(0.799)
    assert not valid_one(0.801)


def test_saturated_pixels_reject_frame():
    assert valid_one(0.5, sat=0.001)
    assert not valid_one(0.5, sat=0.0011)


def test_iso_different_from_session_rejects_frame():
    assert not valid_one(0.5, iso=125)


def test_focus_or_aperture_change_rejects_frame():
    cols = trace([(1.0, S100)])
    cols["focus"][5] = 9.0
    cols["aperture"][6] = 2.0
    v = a.valid_frames(cols, iso_min=100)
    assert not v[5] and not v[6]


# --- preambolo e abbinamento in ordine (design, sezione 7) ---

def test_preamble_gives_id_and_version():
    cols = trace(calibration())
    t, tracts = a.lit_tracts(cols)
    seq_id, version, _ = a.read_preamble(t, tracts)
    assert (seq_id, version) == (1, 1)


def test_preamble_missing_gives_none():
    cols = trace([(3, 0), (8, S100), (5, 0)])
    t, tracts = a.lit_tracts(cols)
    assert a.read_preamble(t, tracts) is None


def test_patches_matched_in_order_and_player_screen_ignored():
    cap = a.analyze_capture(HEAD, trace(calibration()), seq_id=1)
    assert cap["reason"] == "OK"
    assert [p["role"] for p in cap["patches"]] == ["shape100", "anchor203", "shape400"]
    assert [p["reason"] for p in cap["patches"]] == ["OK"] * 3
    assert cap["patches"][1]["s"] == pytest.approx(S203, rel=1e-9)


def test_wrong_duration_loses_sync_from_that_patch_on():
    cap = a.analyze_capture(HEAD, trace(calibration(d203=12.0)), seq_id=1)
    assert [p["reason"] for p in cap["patches"]] == ["OK", "SINCRONIA_PERSA", "SINCRONIA_PERSA"]


def test_duration_just_inside_tolerance_keeps_sync():
    cap = a.analyze_capture(HEAD, trace(calibration(d203=14.0 * 0.92)), seq_id=1)
    assert cap["patches"][1]["reason"] == "OK"


def test_wrong_video_is_rejected():
    cap = a.analyze_capture(HEAD, trace(calibration()), seq_id=2)
    assert cap["reason"] == "VIDEO_NON_VALIDO"


# --- domande di G1 ---

def day(s100=S100, s203=S203, s400=S400):
    return {"calibrazione": a.analyze_capture(HEAD, trace(calibration(s100, s203, s400)), seq_id=1)}


def answer(days, question):
    return next(r for r in a.verdicts(days) if r[0] == question)[1]


def test_ratios_pass_within_five_percent():
    assert answer({"2026-12-09": day(s400=S400 * 1.049)}, "Rapporti") == "PASS"


def test_ratios_fail_beyond_five_percent():
    assert answer({"2026-12-09": day(s400=S400 * 1.051)}, "Rapporti") == "FAIL"
    assert answer({"2026-12-09": day(s100=S100 / 1.051, s203=S203, s400=S400)}, "Rapporti") == "FAIL"


def test_ratios_checked_on_every_calibration_of_the_session():
    bad = day(s400=S400 * 1.06)["calibrazione"]
    assert answer({"2026-12-09-s2": {**day(), "calibrazione-2": bad}}, "Rapporti") == "FAIL"


def test_frame_rate_needs_ten_valid_frames_in_first_three_seconds():
    assert answer({"2026-12-09": day()}, "Frame rate") == "PASS"
    # patch a 203: 2 tempi validi su 10, quindi 8 o 9 frame validi in 3 s (secondo la fase), appena sotto la soglia
    sparse = [0.0063, 0.0252] + [0.4] * 8
    cap = a.analyze_capture(HEAD, trace(calibration(), times=sparse), seq_id=1)
    assert cap["patches"][1]["reason"] == "OK" and cap["patches"][1]["frames_3s"] in (8, 9)
    assert answer({"2026-12-09": {"calibrazione": cap}}, "Frame rate") == "FAIL"


def test_valid_frames_in_first_three_seconds_counted():
    cap = a.analyze_capture(HEAD, trace(calibration()), seq_id=1)
    # 45 frame in 3 s, n tempi su 4 nella zona valida: 45·n/4 arrotondato secondo la fase della raffica
    assert [len(p["steps"]) for p in cap["patches"]] == [3, 2, 3]  # col limite al 3% (ADR 0011)
    assert all(p["frames_3s"] in (45 * len(p["steps"]) // 4, 45 * len(p["steps"]) // 4 + 1) for p in cap["patches"])


def cal(s203=S203):
    return a.analyze_capture(HEAD, trace(calibration(s203=s203)), seq_id=1)


def test_session_repeatability_needs_two_calibrations():
    # ADR 0010: la ripetibilità si misura nella stessa sessione, non tra giorni diversi
    days = {"2026-12-09": {"calibrazione": cal()}, "2026-12-10": {"calibrazione": cal()}}
    assert answer(days, "Ripetibilità nella sessione") == "MANCA"


def test_session_repeatability_pass_and_fail_on_spread():
    ok = {"2026-12-09-s2": {"calibrazione": cal(), "calibrazione-2": cal(S203 * 1.0145),
                            "calibrazione-3": cal(S203 * 0.9855)}}
    assert answer(ok, "Ripetibilità nella sessione") == "PASS"
    bad = {"2026-12-09-s2": {"calibrazione": cal(), "calibrazione-2": cal(S203 * 1.016),
                             "calibrazione-3": cal(S203 * 0.984)}}
    assert answer(bad, "Ripetibilità nella sessione") == "FAIL"


def test_remount_is_information_only():
    one = {"2026-12-09-s2": {"calibrazione": cal()}}
    assert answer(one, "Rimontaggio") == "MANCA"
    two = {"2026-12-09-s2": {"calibrazione": cal(), "calibrazione-2": cal()},
           "2026-12-09-s3": {"calibrazione": cal(S203 * 0.91)}}
    row = next(r for r in a.verdicts(two) if r[0] == "Rimontaggio")
    assert row[1] == "INFO" and "-9.0%" in row[2]


def test_information_rows_do_not_change_the_exit_code():
    assert a.exit_code([("a", "PASS", ""), ("Rimontaggio", "INFO", "")]) == 0
    assert a.exit_code([("a", "PASS", ""), ("b", "MANCA", "")]) == 1


def test_session_folders_and_repeated_captures_are_read(tmp_path):
    write_capture(tmp_path / "2026-12-09-s2" / "calibrazione", trace(calibration()))
    write_capture(tmp_path / "2026-12-09-s2" / "calibrazione-2", trace(calibration()))
    out = tmp_path / "v0.csv"
    assert a.main([str(tmp_path), "--csv", str(out)]) == 1
    notes = {line.rsplit(",", 1)[1] for line in out.read_text(encoding="utf-8").splitlines()[2:]}
    assert notes == {"calibrazione", "calibrazione-2"}


# --- file e codici di uscita ---

def write_capture(folder, cols, head=HEAD):
    folder.mkdir(parents=True)
    names = list(cols)
    lines = [f"# {k}={v}" for k, v in head.items()] + [",".join(names)]
    n = len(cols[names[0]])
    lines += [",".join(repr(float(cols[c][i])) for c in names) for i in range(n)]
    lines.append(f"# frames={n}")
    (folder / "frames.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_read_capture_roundtrip(tmp_path):
    cols = trace([(1.0, S100)])
    write_capture(tmp_path / "c", cols)
    head, read = a.read_capture(tmp_path / "c")
    assert head["phone"] == "OPPO CPH2797"
    assert np.allclose(read["mean_g1"], cols["mean_g1"])


def write_app_capture(folder, cols):
    """CSV come lo scrive l'app da M3 (core, Csv.write): intestazione senza iso_min, aperture e zone; blocco dei
    frame con colonne di testo e banding vuoto; blocco dei risultati in fondo."""
    folder.mkdir(parents=True)
    n = len(cols["timestamp_ns"])
    extra = {"frame_duration_ns": [66700000.0] * n, "physical_id": [""] * n, "black_source": ["dynamic"] * n,
             "mean_r": [100.0] * n, "mean_b": [80.0] * n, "banding": [""] * n, "segment": ["anchor20310"] * n,
             "accepted": ["true"] * n, "reject_reason": [""] * n}
    cols = {**cols, **extra}
    names = list(cols)
    lines = ["# schemaVersion=1", "# video=1.1", "# calibrationReason=OK", "# s203=", "# block=frames", ",".join(names)]
    lines += [",".join(v if isinstance(v, str) else repr(float(v)) for v in (cols[c][i] for c in names))
              for i in range(n)]
    lines += ["# block=results", "window_pct,ratio_peak,reason", "10,1.0,OK"]
    (folder / "frames.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_read_capture_of_the_app_csv(tmp_path):
    cols = trace([(1.0, S100)], iso=100)
    write_app_capture(tmp_path / "c", cols)
    head, read = a.read_capture(tmp_path / "c")
    assert np.allclose(read["mean_g1"], cols["mean_g1"])
    assert len(read["timestamp_ns"]) == len(cols["timestamp_ns"])  # il blocco dei risultati non entra nei frame
    assert np.isnan(read["banding"]).all()
    assert read["segment"][0] == "anchor20310" and read["accepted"][0] == "true"
    # senza le chiavi della v0 nell'intestazione: ISO minimo e apertura dalle colonne
    assert float(head["iso_min"]) == 100 and float(head["aperture"]) == 1.6


def test_app_capture_is_analyzed_without_zone(tmp_path):
    write_app_capture(tmp_path / "2026-12-10" / "calibrazione", trace(calibration()))
    assert a.main([str(tmp_path)]) == 1  # ripetibilità: una calibrazione sola; nessun errore di lettura


def test_exit_2_on_empty_folder(tmp_path):
    assert a.main([str(tmp_path)]) == 2


def test_exit_2_on_broken_csv(tmp_path):
    (tmp_path / "2026-12-09" / "calibrazione").mkdir(parents=True)
    (tmp_path / "2026-12-09" / "calibrazione" / "frames.csv").write_text("timestamp_ns\nabc\n", encoding="utf-8")
    assert a.main([str(tmp_path)]) == 2


def test_exit_1_when_a_question_is_not_pass(tmp_path):
    write_capture(tmp_path / "2026-12-09" / "calibrazione", trace(calibration()))
    assert a.main([str(tmp_path)]) == 1  # ripetibilità: una calibrazione sola


def test_validation_csv_format(tmp_path):
    write_capture(tmp_path / "2026-12-09" / "calibrazione", trace(calibration()))
    out = tmp_path / "v0.csv"
    a.main([str(tmp_path), "--csv", str(out)])
    lines = out.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "# schemaVersion=1"
    assert lines[1] == ",".join(a.VALIDATION_COLUMNS)
    row = dict(zip(a.VALIDATION_COLUMNS, lines[2].split(",")))
    assert row["date"] == "2026-12-09" and row["patch"] == "shape100" and row["window_pct"] == "10"
    assert float(row["ratio"]) == pytest.approx(1 / a.EXPECTED_203_100, rel=1e-9)
    assert float(row["nits_est"]) == pytest.approx(203.703 / a.EXPECTED_203_100, rel=1e-6)


# --- attività 4: linearità, fattore nominale, zona valida, riempimento ---

FINE = [0.004 * 1.39 ** i for i in range(8)]  # 4–40 ms, escursione 10×


def linearity_day(delta=0.0, times=FINE):
    return {"linearita": a.analyze_capture(HEAD, trace(calibration(), times=times, delta=delta), seq_id=1)}


def test_linear_sensor_passes_fit():
    fit = a.linearity(linearity_day()["linearita"])
    assert fit["slope"] == pytest.approx(1.0, abs=1e-9)
    assert fit["span"] >= 8
    assert answer({"2026-12-09": linearity_day()}, "Linearità") == "PASS"


def test_time_offset_fails_fit():
    # g = S·(t + δ): pendenza log-log t/(t+δ), da 0,89 a 4 ms a 0,99 a 40 ms
    fit = a.linearity(linearity_day(delta=0.0005)["linearita"])
    assert fit["delta"] == pytest.approx(0.0005, rel=1e-6)
    assert answer({"2026-12-09": linearity_day(delta=0.0005)}, "Linearità") == "FAIL"


def test_small_time_offset_passes():
    assert answer({"2026-12-09": linearity_day(delta=0.00002)}, "Linearità") == "PASS"


def test_short_span_is_not_an_answer():
    narrow = [0.01 * 1.2 ** i for i in range(8)]  # 3,6×
    assert answer({"2026-12-09": linearity_day(times=narrow)}, "Linearità") == "MANCA"


def test_nominal_factor_from_exposure_equation():
    # t nominale = 12,5 · N² / (203,7 · ISO) porta la patch a 203 al 20% del fondo scala (design, sezione 4)
    t_nom = 12.5 * 1.6 ** 2 / (203.703 * 100)
    expected = (0.2 * 959 / t_nom) / S203
    assert a.nominal_factor(HEAD, S203, full_scale=959.0) == pytest.approx(expected)


def test_valid_zone_width_from_brightest_pixel():
    cols = trace(calibration(), peak=1.25)
    width = a.valid_zone_width(cols)
    assert width["first_pixel"] == pytest.approx(0.8 / 1.25 / a.VALID_LOW)


def measurement(level=S203):
    seq = a.SEQUENCES[2]
    segs = [(10, 0)] + preamble(2, seq["version"])
    for seg in seq["segments"]:
        segs += [(seg["durationS"], level), (5, 0)]
    return segs


def test_window_not_filling_the_zone_has_no_number():
    cols = trace(measurement())
    cap = a.analyze_capture(HEAD, cols, seq_id=2)
    assert cap["reason"] == "OK" and all(p["reason"] == "OK" for p in cap["patches"])
    cols["quad1"] = 64 + (cols["quad1"] - 64) * 1.1  # scarto 1,1 / 1,025 − 1 = 7,3%, sopra il 5%
    cap = a.analyze_capture(HEAD, cols, seq_id=2)
    assert [p["reason"] for p in cap["patches"] if p["role"] == "window"] == ["NON_RIEMPITA"] * 7
    assert cap["patches"][0]["role"] == "midtoneCheck" and cap["patches"][0]["reason"] == "OK"


def test_banding_frames_only_from_patches_with_a_number():
    cap = a.analyze_capture(HEAD, trace(calibration()), seq_id=1)
    _, tracts = a.lit_tracts(trace(calibration()))
    i0, i1 = tracts[-1]  # schermata del lettore a fine video: accesa ma fuori dalle patch
    assert cap["in_ok"].sum() > 0 and not cap["in_ok"][i0:i1].any()


def test_fill_spread_of_quadrants():
    cols = trace(calibration())
    cols["quad1"] = 64 + (cols["quad1"] - 64) * 1.06
    cap = a.analyze_capture(HEAD, cols, seq_id=1)
    # scarto massimo dalla media dei quattro: 1,06 / 1,015 − 1
    assert cap["patches"][1]["fill"] == pytest.approx(1.06 / 1.015 - 1, rel=1e-6)


# --- attività 5: banding, CV, sfarfallio agganciato ---

def rows_profile(n=1536, shading=0.3, square=0.0, period=128):
    """Profilo per righe del verde: ombreggiatura curva come nei DNG veri (−30% ai bordi), più un'onda quadra ±square."""
    r = np.arange(n)
    wave = np.where((r // (period // 2)) % 2 == 0, 1.0, -1.0) * square
    return 300 * (1 - shading * ((r - n / 2) / (n / 2)) ** 2) * (1 + wave)


def test_banding_ignores_lens_shading():
    banding, _ = a.row_banding(rows_profile())
    assert banding < 0.001


def test_banding_measures_square_wave_and_its_period():
    # vero (max − min) = 12%: il fondo liscio ne assorbe un po' e la stima sale, mai sotto il vero
    banding, period = a.row_banding(rows_profile(square=0.06, period=128))
    assert 0.12 <= banding <= 0.15
    assert period == pytest.approx(128, rel=0.02)


def test_cv_from_consecutive_frames_of_same_step():
    cap = a.analyze_capture(HEAD, trace(calibration(), jitter=0.02), seq_id=1)
    assert cap["patches"][1]["cv"] == pytest.approx(0.02, rel=0.25)


def dng(banding, exposure_ns=1_000_000):
    return [(exposure_ns, banding, 100.0)]


def test_row_banding_is_shown_but_does_not_fail():
    # ADR 0012: il banding per righe (qui 29%, come le finestre piccole del QN90A) non toglie il numero; decide il CV
    d = day()
    d["calibrazione"]["dng"] = dng(0.29)
    row = next(r for r in a.verdicts({"2026-12-09": d}) if r[0] == "Banding")
    assert row[1] == "PASS" and "29.0%" in row[2]


def test_a1_flags_a_patch_whose_short_step_reads_high():
    # gradino corto +3% rispetto al lungo: la mediana dei rapporti tra frame vicini esce dal 2%
    cap = a.analyze_capture(HEAD, trace(calibration(), short_gain=1.03), seq_id=1)
    assert cap["patches"][1]["reason"] == "NON_LINEARE" and cap["patches"][1]["a1"] == pytest.approx(-0.03 / 1.03)
    assert answer({"2026-12-09": {**linearity_day(), "calibrazione": cap}}, "Linearità") == "FAIL"
    assert answer({"2026-12-09": linearity_day()}, "Linearità") == "PASS"
    ok = a.analyze_capture(HEAD, trace(calibration(), short_gain=1.015), seq_id=1)
    assert ok["patches"][1]["reason"] == "OK"


def test_banding_outside_short_times_does_not_count():
    d = day()
    d["calibrazione"]["dng"] = dng(0.5, exposure_ns=10_000_000)
    assert answer({"2026-12-09": d}, "Banding") == "MANCA"


def test_cv_over_threshold_fails_banding_question():
    noisy = {"calibrazione": a.analyze_capture(HEAD, trace(calibration(), jitter=0.05), seq_id=1)}
    noisy["calibrazione"]["dng"] = dng(0.01)
    assert answer({"2026-12-09": noisy}, "Banding") == "FAIL"


def locked_day(short_gain):
    return {"calibrazione": a.analyze_capture(HEAD, trace(calibration(), short_gain=short_gain), seq_id=1)}


def test_locked_flicker_detected_when_short_times_are_shifted():
    # CV nullo (stessa fase a ogni frame) ma tempi corti spostati del 3% rispetto a quelli ≥ 10 ms
    assert answer({"2026-12-09": locked_day(1.03)}, "Sfarfallio agganciato") == "FAIL"


def test_locked_flicker_not_detected_below_threshold():
    assert answer({"2026-12-09": locked_day(1.01)}, "Sfarfallio agganciato") == "PASS"


def test_locked_flicker_ignores_steps_at_the_edge_of_the_valid_zone():
    # Patch a 203 con il gradino corto proprio sul limite basso: metà dei frame fuori, quindi il gradino non è "pieno"
    edge = [a.VALID_LOW * 959 / S203, 0.0252, a.VALID_LOW * 959 / S203, 0.0252]
    cap = a.analyze_capture(HEAD, trace(calibration(), times=edge, jitter=0.01), seq_id=1)
    assert cap["patches"][1]["locked"] is None


# --- correzioni della revisione (2026-12-08) ---

def test_patch_signal_uses_only_full_steps():
    # gradino corto proprio sul limite basso: con il rumore entra solo la metà più luminosa dei suoi frame, e la media salirebbe
    edge = a.VALID_LOW * 959 / S203
    times = [edge, 0.0252, 0.0063]
    cols = trace(calibration(), times=times, jitter=0.03)
    cap = a.analyze_capture(HEAD, cols, seq_id=1)
    p = cap["patches"][1]
    assert sorted(p["steps"]) == [6_300_000, 25_200_000]
    t, tracts = a.lit_tracts(cols)
    i0, i1 = tracts[a.read_preamble(t, tracts)[2] + 1]
    sl = slice(i0, i1 - 1)  # senza l'ultimo frame, come analyze_capture
    g = (cols["mean_g1"][sl] + cols["mean_g2"][sl]) / 2 - 64
    t_rel = t[sl] - t[i0]
    full = np.isin(cols["exposure_ns"][sl], [6.3e6, 25.2e6]) & (t_rel >= a.SETTLE_S)
    assert p["s"] == pytest.approx(np.mean(g[full] / (cols["exposure_ns"][sl][full] / 1e9)), rel=1e-12)


def test_one_full_step_plus_a_partial_one_is_not_enough():
    edge = a.VALID_LOW * 959 / S203
    cap = a.analyze_capture(HEAD, trace(calibration(), times=[edge, 0.0252], jitter=0.03), seq_id=1)
    assert cap["patches"][1]["reason"] in ("SATURO", "SEGNALE_BASSO")


def test_frame_rate_ignores_patches_without_a_number():
    d = day()
    d["calibrazione"]["patches"].append({"role": "window", "window_pct": 1, "reason": "SATURO", "frames_3s": 0})
    assert answer({"2026-12-09": d}, "Frame rate") == "PASS"


def test_valid_zone_width_uses_only_frames_inside_patches():
    cols = trace(calibration())
    t = (cols["timestamp_ns"] - cols["timestamp_ns"][0]) / 1e9
    trailer = (t > 23.2 + 45) & (t < 23.2 + 45 + 6.8)  # schermata del lettore dopo l'ultima patch
    cols["sat_frac"][trailer] = 0.01
    cap = a.analyze_capture(HEAD, cols, seq_id=1)
    # nelle patch i soli frame saturi sono a fondo scala (frazione 1,0): 1,0 / VALID_LOW
    assert cap["zone"]["sat_rule"] == pytest.approx(1.0 / a.VALID_LOW)


def test_signal_and_cv_ignore_the_ramp_at_patch_start():
    # Checkpoint A: il primo frame di un tempo dopo l'accensione vale circa il 37% del valore stabile
    cols = trace(calibration())
    t, tracts = a.lit_tracts(cols)
    i0, _ = tracts[a.read_preamble(t, tracts)[2] + 1]
    for i in range(i0, i0 + 4):
        cols["mean_g1"][i] = cols["mean_g2"][i] = 64 + (cols["mean_g1"][i] - 64) * 0.37
    cap = a.analyze_capture(HEAD, cols, seq_id=1)
    assert cap["patches"][1]["cv"] < 1e-9
    assert cap["patches"][1]["s"] == pytest.approx(S203, rel=1e-9)


def abl(cols, gain):
    """Moltiplica il segnale della patch a 203 per gain(secondi dall'inizio della patch), come fa l'ABL."""
    t, tracts = a.lit_tracts(cols)
    i0, i1 = tracts[a.read_preamble(t, tracts)[2] + 1]
    arrays = {id(cols[k]): cols[k] for k in ("mean_g1", "mean_g2", "quad1", "quad2", "quad3", "quad4")}
    for i in range(i0, i1):
        f = gain(t[i] - t[i0])
        for arr in arrays.values():  # in trace() mean_g1 e mean_g2 sono lo stesso array: una volta sola
            arr[i] = 64 + (arr[i] - 64) * f
    return cols


def test_peak_in_the_first_second_is_kept_and_flagged():
    cols = abl(trace(calibration()), lambda x: 1.3 if x < 0.8 else 1.0)
    p = a.analyze_capture(HEAD, cols, seq_id=1)["patches"][1]
    assert p["peak"] == pytest.approx(1.3 * S203, rel=1e-9)
    assert p["peak_t"] < a.SETTLE_S and p["peak_early"]
    assert p["s"] == pytest.approx(S203, rel=1e-9)  # S2 toglie il picco da S: per questo l'avviso


def test_peak_after_the_first_second_is_not_flagged():
    cols = abl(trace(calibration()), lambda x: 1.3 if 1.5 <= x < 2.5 else 1.0)
    p = a.analyze_capture(HEAD, cols, seq_id=1)["patches"][1]
    assert p["peak"] == pytest.approx(1.3 * S203, rel=1e-9)
    assert 1.5 <= p["peak_t"] < 2.5 and not p["peak_early"]


def test_peak_ignores_frames_of_partial_steps():
    # quarto tempo al 6% del fondo scala: metà dei suoi frame scende sotto il 5% e l'altra metà, valida, vale +20%.
    # Il gradino non è pieno: se il picco usasse i suoi frame validi salirebbe sopra S203.
    edge = 0.06 * 959 / S203
    cols = trace(calibration(), times=[0.0063, 0.0252, edge, 0.4])
    t, tracts = a.lit_tracts(cols)
    i0, i1 = tracts[a.read_preamble(t, tracts)[2] + 1]
    step = np.flatnonzero(np.isclose(cols["exposure_ns"][i0:i1], edge * 1e9)) + i0
    g = cols["mean_g1"]  # in trace() mean_g1 e mean_g2 sono lo stesso array
    for n, i in enumerate(step):
        g[i] = 64 + (g[i] - 64) * (0.5 if n % 2 else 1.2)
    p = a.analyze_capture(HEAD, cols, seq_id=1)["patches"][1]
    assert sorted(p["steps"]) == [6_300_000, 25_200_000]
    assert p["peak"] == pytest.approx(S203, rel=1e-9)


def test_no_peak_for_a_patch_without_a_number():
    cap = a.analyze_capture(HEAD, trace(calibration(), times=[0.0252, 0.4, 0.4, 0.4]), seq_id=1)
    p = cap["patches"][1]
    assert p["reason"] == "SATURO" and p["peak"] is None and not p["peak_early"]


def test_last_frame_of_a_patch_is_ignored():
    # giorno 1: l'ultimo frame di una patch è a cavallo dello spegnimento, esposto in parte (−40%), ma resta valido
    cols = trace(calibration(), times=[0.0063, 0.0126, 0.0252])  # tutti validi: l'ultimo frame conta di sicuro
    t, tracts = a.lit_tracts(cols)
    _, i1 = tracts[a.read_preamble(t, tracts)[2] + 1]
    cols["mean_g1"][i1 - 1] = 64 + (cols["mean_g1"][i1 - 1] - 64) * 0.6  # mean_g1 e mean_g2: stesso array
    p = a.analyze_capture(HEAD, cols, seq_id=1)["patches"][1]
    assert p["cv"] < 1e-9
    assert p["s"] == pytest.approx(S203, rel=1e-9)
