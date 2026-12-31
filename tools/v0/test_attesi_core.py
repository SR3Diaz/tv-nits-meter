"""Test di attesi_core.py: i CSV scritti dall'app si saltano, ogni altro file che non si legge no."""

import attesi_core
import pytest
import test_m5b_passo2 as fake
from test_gamma_info import shoot


def app_csv(folder):
    """Lo stesso contenuto nel formato di Csv.kt: i frame tra due righe "# block=…", poi la tabella dei risultati."""
    path = shoot(folder, fake.levels(2.2)) / "frames.csv"
    head, rows = path.read_text(encoding="utf-8").split("timestamp_ns", 1)
    path.write_text(f"{head}# block=frames\ntimestamp_ns{rows}# block=results\nwindow_pct,reason\n10,OK\n", encoding="utf-8")


def test_csv_dell_app_saltati_ed_elencati(tmp_path, capsys):
    shoot(tmp_path / "v0", fake.levels(2.2))
    app_csv(tmp_path / "app")
    assert attesi_core.main([str(tmp_path)]) == 0
    text = (tmp_path / "attesi-core.csv").read_text(encoding="utf-8")
    assert {r.split(",")[0] for r in text.splitlines()[1:]} == {"v0"}
    assert "1 CSV dell'app saltati: app" in capsys.readouterr().out


def test_con_uguale_i_csv_dell_app_si_rileggono(tmp_path):
    (tmp_path / "v0").mkdir()
    (tmp_path / "app").mkdir()
    shoot(tmp_path / "v0/uno", fake.levels(2.2))
    app_csv(tmp_path / "app/uno")
    assert attesi_core.main([str(tmp_path / "v0")]) == 0
    assert attesi_core.main([str(tmp_path / "app"), "--uguale", str(tmp_path / "v0/attesi-core.csv")]) == 0


def test_un_altro_errore_blocca(tmp_path):
    path = shoot(tmp_path / "v0", fake.levels(2.2)) / "frames.csv"
    path.write_text(path.read_text(encoding="utf-8").replace("black_g", "altro"), encoding="utf-8")
    with pytest.raises(KeyError, match="black_g"):
        attesi_core.main([str(tmp_path)])
    assert not (tmp_path / "attesi-core.csv").exists()
