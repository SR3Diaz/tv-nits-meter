"""Test di honesty-check.py (regola O3 di CONSTRAINTS.md): una riga che fallisce e una che passa per ogni regola."""

import importlib.util
from pathlib import Path

import pytest

_SPEC = importlib.util.spec_from_file_location("honesty_check", Path(__file__).with_name("honesty-check.py"))
hc = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(hc)


def bad_lines(text):
    return [n for n, _ in hc.check_text(text)]


@pytest.mark.parametrize(
    "line",
    [
        "Picco: 1500 nits ± 3",
        "Misura accurata della luminanza",
        "Measures with high ACCURACY",
        "Precisione da laboratorio",
        "Precise brightness readings",
        "Errore massimo 5%",
        "5 % di errore",
        "Typical error is below 10%",
        "errors stay within 2,5% on most phones",
    ],
)
def test_riga_che_dichiara_accuratezza_fallisce(line):
    assert bad_lines(line) == [1]


@pytest.mark.parametrize(
    "line",
    [
        "I nits sono STIMATI; solo i rapporti sono MISURATI.",
        "Modalità di riferimento (Filmmaker), atteso 2,039, tolleranza 5%",
        "Finestra al 10% dello schermo",
        "Se la misura dà errore, ripeti la calibrazione.",
        "Errore di sincronia: la finestra al 10 per cento non ha un numero",
        "Il 25% dello schermo è bianco" + " " * 50 + "e qui si parla di un errore",
    ],
)
def test_riga_onesta_passa(line):
    assert bad_lines(line) == []


def test_riga_con_riferimento_a_docs_validation_passa():
    assert bad_lines("Errore misurato del 4% (docs/validation/2027-01-10.csv)") == []
    assert bad_lines("Accuratezza ± 4%: vedi docs/validation/qn90a.csv") == []


def test_numeri_di_riga_corretti():
    assert bad_lines("riga pulita\naccurato\npulita\nerror 3%") == [2, 4]


def test_main_esce_con_1_e_elenca_le_righe(tmp_path, capsys):
    f = tmp_path / "README.md"
    f.write_text("ok\nmisura accurata\n", encoding="utf-8")
    assert hc.main([str(f)]) == 1
    assert "README.md:2" in capsys.readouterr().out


def test_main_esce_con_0_su_file_puliti(tmp_path):
    f = tmp_path / "README.md"
    f.write_text("I nits sono STIMATI.\n", encoding="utf-8")
    assert hc.main([str(f)]) == 0


def test_main_esce_con_2_se_un_file_non_si_legge(tmp_path):
    assert hc.main([str(tmp_path / "manca.md")]) == 2


def test_file_controllati_di_default(tmp_path):
    (tmp_path / "README.md").write_text("x", encoding="utf-8")
    res = tmp_path / "app/src/main/res/values-it"
    res.mkdir(parents=True)
    (res / "strings.xml").write_text("x", encoding="utf-8")
    fl = tmp_path / "fastlane/metadata/android/it-IT"
    fl.mkdir(parents=True)
    (fl / "full_description.txt").write_text("x", encoding="utf-8")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/altro.md").write_text("accurato", encoding="utf-8")
    found = sorted(p.relative_to(tmp_path).as_posix() for p in hc.default_files(tmp_path))
    assert found == [
        "README.md",
        "app/src/main/res/values-it/strings.xml",
        "fastlane/metadata/android/it-IT/full_description.txt",
    ]
