"""Test di mira.py su catture finte (ADR 0053)."""
import mira as g
import numpy as np
import pytest
import test_m5b_saturazione as sdr


def white(folder, quads, parts=((15, sdr.WHITE),)):
    """Bianco fermo con i quattro quadranti in proporzione a quads."""
    path = sdr.write(folder, list(parts)) / "frames.csv"
    lines = path.read_text(encoding="utf-8").splitlines()
    i = next(i for i, x in enumerate(lines) if x.startswith("timestamp_ns"))
    lines[i] += ",quad1,quad2,quad3,quad4"
    for j in range(i + 1, len(lines)):
        dn = float(lines[j].split(",")[8]) - 64
        lines[j] += "".join(f",{64 + q * dn}" for q in quads)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return folder


def test_legge_la_forma_e_confronta_con_il_tentativo_prima(tmp_path, capsys):
    crooked = [1.0718, 1.0002, 1.0120, 0.9160]  # l25-inclinato
    assert g.shape(white(tmp_path / "1", crooked)) == pytest.approx(crooked, abs=1e-3)
    white(tmp_path / "2", [1.0457, 1.0295, 0.9769, 0.9479])  # l25-alto-basso
    white(tmp_path / "3", [0.9, 0.9, 1.1, 1.1], [(5, sdr.WHITE), (10, sdr.WHITE / 2)])  # la luce cambia: non è un bianco fermo
    white(tmp_path / "10", g.GOOD)  # dopo il 2, non dopo l'1
    white(tmp_path / "11", g.GOOD)
    white(tmp_path / "12", crooked)
    g.main([str(tmp_path)])
    lines = capsys.readouterr().out.splitlines()
    assert [x.split(":")[0] for x in lines[:6]] == ["1", "2", "3", "10", "11", "12"]
    assert [x.split("; ")[-1] for x in (lines[1], *lines[3:6])] == ["migliora", "migliora", "come prima", "peggiora"]
    assert "DA RIFARE" in lines[2]
    assert ["LONTANO" in x for x in (*lines[:2], *lines[3:6])] == [True, True, False, False, True]
    assert "PASS" not in "\n".join(lines) and "decide il video 12" in lines[-1]


def test_il_limite_e_per_quadrante():
    assert g.off(np.array(g.GOOD) + [0.0099, 0, 0, -0.0099]) <= g.OFF_MAX < g.off(np.array(g.GOOD) + [0, 0.0101, 0, 0])
