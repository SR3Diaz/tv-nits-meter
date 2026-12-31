"""Test di cattura.py con un adb finto: il telefono non serve."""
import cattura
import pytest


@pytest.fixture
def phone(monkeypatch):
    state = {"folders": ["20261219-1"], "new": "20261219-2", "end": ["# failures=0", "# orphans=0", "# stop=Finito"]}

    def adb(*args):
        if args[1] == "ls":
            return "\n".join(state["folders"]) + "\n"
        if args[1] == "am":
            state["times"] = args[args.index("times") + 1]
            state["camera"] = args[args.index("camera") + 1] if "camera" in args else None
            state["folders"] += [state["new"]] if state["new"] else []
        if args[0] == "pull":
            assert args[1].endswith(state["new"])
            folder = cattura.Path(args[2])
            folder.mkdir()
            (folder / "frames.csv").write_text("\n".join(["1,2,3", *state["end"]]) + "\n", encoding="utf-8")
        return "# stop=Finito\n"

    monkeypatch.setattr(cattura, "adb", adb)
    monkeypatch.setattr(cattura.time, "sleep", lambda s: None)
    return state


def test_cattura_buona_e_da_rifare(phone, tmp_path, capsys):
    assert cattura.main([str(tmp_path / "x" / "film-1"), "185"]) == 0
    assert "PLAY ORA" in capsys.readouterr().out
    assert (phone["times"], phone["camera"]) == ("8.333,33.333,133.333", None)
    phone.update(new="20261219-3", end=["# failures=2", "# orphans=0", "# stop=Finito"])
    assert cattura.main([str(tmp_path / "x" / "film-2"), "185", "--tempi", "10,40,120", "--camera", "0", "--video", "x.mp4"]) == 1
    assert (tmp_path / "x" / "film-2" / "video.txt").read_text(encoding="utf-8") == "x.mp4\n"
    assert not (tmp_path / "x" / "film-1" / "video.txt").exists()
    assert (phone["times"], phone["camera"]) == ("10,40,120", "0")


def test_non_sovrascrive_e_non_copia_la_cattura_di_prima(phone, tmp_path):
    with pytest.raises(SystemExit, match="esiste già"):
        cattura.main([str(tmp_path), "185"])
    phone["new"] = ""
    with pytest.raises(SystemExit, match="nessuna cattura nuova"):
        cattura.main([str(tmp_path / "film-1"), "185"])
