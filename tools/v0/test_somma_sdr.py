"""Somma dei colori pieni: una TV finta in equilibrio fa 1, una con i colori più forti fa di più."""
import pytest
import somma_sdr as z
import test_m5b_saturazione as fake


def video(folder, sat, make=fake.video):
    f = make(folder, sat=sat) / "frames.csv"  # la TV finta non scrive i quadranti: qui sono uguali al verde
    out = []
    for line in f.read_text(encoding="utf-8").splitlines():
        green = "quad1,quad2,quad3,quad4" if line.startswith("timestamp") else ",".join([line.split(",")[8]] * 4) if line[0] != "#" else None
        out.append(f"{line},{green}" if green else line)
    f.write_text("\n".join(out) + "\n", encoding="utf-8")
    return folder


def test_in_equilibrio_fa_uno_e_colori_forti_di_piu(tmp_path):
    x, q, cap = z.full_sum(video(tmp_path / "pari", 1.0))
    assert cap["video"] == "0-saturazione-sdr.mp4"
    assert x == pytest.approx([1, 1, 1], abs=0.005)
    assert q == pytest.approx([1] * 4, abs=0.005)
    x, q, _ = z.full_sum(video(tmp_path / "forte", 1.1))
    assert x.min() > 1.03
    assert q == pytest.approx([x[1]] * 4, abs=0.002)


def test_h264_fa_uno_e_dall_inizio_alla_fine(tmp_path, capsys):
    folders = [video(tmp_path / n, sat, fake.h264) for n, sat in (("colore-a", 1.1), ("colore-b", 1.0), ("colore-a2", 1.1))]
    x, _, cap = z.full_sum(folders[1])
    assert x == pytest.approx([1, 1, 1], abs=0.008) and x.mean() == pytest.approx(1, abs=0.003)  # arrotondamento a 8 bit
    assert cap["video"] == "0-saturazione-sdr-h264.mp4"
    base = [str(video(tmp_path / d / "film-1", 1.0)) for d in ("x", "y")]
    z.main([*map(str, folders), *base, "--valori", "50,45"])
    out = capsys.readouterr().out
    assert out.count("film-1 | ") == 4  # due cartelle con lo stesso nome, in due tabelle
    assert "ritorno valido" in out and "candidato: Colore 45" in out and "0-saturazione-sdr.mp4" in out


def test_passi_sulla_lg():
    a, b, c, a2 = "colore-a", "colore-b", "colore-c", "colore-a2"
    assert "Colore 45" in z.lg_step({a: 50}, {a: 1.06})
    assert "Colore 55" in z.lg_step({a: 50}, {a: 0.97})
    assert "colore-c, Colore 47" in z.lg_step({a: 50, b: 45}, {a: 1.03, b: 0.98})
    assert "colore-a2, Colore 50" in z.lg_step({a: 50, b: 45}, {a: 1.05, b: 1.001})  # l'incrocio è già misurato
    assert "colore-a2, Colore 50" in z.lg_step({a: 50, b: 45}, {a: 1.05, b: 1.045})  # Colore quasi non sposta la somma
    assert "colore-a2, Colore 50" in z.lg_step({a: 50, b: 45, c: 47}, {a: 1.03, b: 0.98, c: 1.0})
    done = {a: 1.03, b: 0.98, c: 1.004}
    assert "candidato: Colore 47" in z.lg_step({a: 50, b: 45, c: 47}, {**done, a2: 1.021})
    text = z.lg_step({a: 50, b: 45, c: 47}, {**done, a2: 1.041})
    assert "NESSUN VERDETTO" in text and "candidato" not in text


def test_incrocio():
    assert z.crossing([20, 21], [0.98, 1.02]) == pytest.approx(20.5)
    assert z.crossing([20, 21, 25], [1.02, 1.05, 1.2]) == pytest.approx(19 + 1 / 3)  # prolungamento sotto il primo valore
