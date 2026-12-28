from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from src.data_loader import Anforderungen, load_profile, load_requirements
from src.dsl_writer import (
    DslValidationError,
    dsl_id,
    dsl_string,
    find_block,
    write_validated,
)
from src.extractor import extract_and_write_req
from src.profile_enricher import ProjektVorschlag, update_projekt_in_profile

pytestmark = pytest.mark.unit

EXAMPLE_PROFILE = Path(__file__).parent.parent.parent / "data" / "example" / "example.profile"


@pytest.mark.parametrize(
    ("wert", "gelesen"),
    [
        ('Tool "X"', 'Tool "X"'),
        ("Pfad C:\\temp", "Pfad C:\\temp"),
        ("Zeile 1\nZeile 2", "Zeile 1\nZeile 2"),
        # Backslash vor Anführungszeichen oder am Ende ist in TextX nicht darstellbar
        ('a\\"b', 'a\\ "b'),
        ("endet mit \\", "endet mit \\ "),
    ],
)
def test_dsl_string_roundtrip_durch_textx(tmp_path: Path, wert: str, gelesen: str) -> None:
    datei = tmp_path / "r.req"
    write_validated(
        datei, f"requirements R {{\n    rolle: {dsl_string(wert)}\n}}\n", "requirements.tx"
    )
    assert load_requirements(datei).rolle == gelesen


@pytest.mark.parametrize(
    ("name", "erwartet"),
    [
        ("2026-job", "_2026_job"),
        ("Senior Architekt (m/w/d)", "Senior_Architekt_m_w_d"),
        ("job.v2", "job_v2"),
        ("Müller & Söhne", "Mueller_Soehne"),
        ("---", "Unbenannt"),
    ],
)
def test_dsl_id_ergibt_gueltige_id(name: str, erwartet: str) -> None:
    assert dsl_id(name) == erwartet


def test_write_validated_laesst_original_bei_fehler_stehen(tmp_path: Path) -> None:
    ziel = tmp_path / "x.req"
    ziel.write_text("original", encoding="utf-8")
    with pytest.raises(DslValidationError):
        write_validated(ziel, "requirements { kaputt", "requirements.tx")
    assert ziel.read_text(encoding="utf-8") == "original"
    assert list(tmp_path.iterdir()) == [ziel]  # keine Temp-Datei bleibt liegen


def test_find_block_ignoriert_klammern_in_strings_und_kommentaren() -> None:
    text = (
        'projekt A {\n    title: "mit } Klammer"\n    // Kommentar }\n'
        '    rolle: "x"\n}\nprojekt B {\n}\n'
    )
    block = find_block(text, "projekt", "A")
    assert block is not None
    assert text[block[0] : block[1]].rstrip().endswith('rolle: "x"')
    assert find_block(text, "projekt", "C") is None


@pytest.mark.parametrize("name", ["2026-job.v2", "Senior Architekt (m/w/d)", "ok_name"])
def test_extract_and_write_req_ist_immer_ladbar(tmp_path: Path, name: str) -> None:
    anf = Anforderungen(
        name=name,
        rolle='Architekt "Senior"',
        must_have=['Tool "X"', "C# / .NET", "Pfad C:\\temp"],
        context='Projekt "Neu" {Phase 2}',
    )
    out = tmp_path / "job.req"
    with patch("src.extractor.extract_requirements", return_value=anf):
        geschrieben = extract_and_write_req("text", out, name=name)
    geladen = load_requirements(out)
    assert geladen.name == geschrieben.name == dsl_id(name)
    assert geladen.rolle == anf.rolle
    assert geladen.must_have == anf.must_have
    assert geladen.context == anf.context


def test_update_projekt_mit_klammer_im_text_bleibt_gueltig(tmp_path: Path) -> None:
    profil = load_profile(EXAMPLE_PROFILE)
    projekt = profil.projekte[0]
    quelle = EXAMPLE_PROFILE.read_text(encoding="utf-8").replace(
        projekt.title, projekt.title + " {v2}", 1
    )
    datei = tmp_path / "p.profile"
    datei.write_text(quelle, encoding="utf-8")

    vorschlag = ProjektVorschlag(description='Neu mit "Zitat" und }', achievements=["A [1]", "B"])
    assert update_projekt_in_profile(datei, projekt.name, vorschlag)
    # zweiter Lauf trifft die String-bewussten Muster (] im Text)
    assert update_projekt_in_profile(datei, projekt.name, ProjektVorschlag(achievements=["C"]))

    neu = load_profile(datei).projekte[0]
    assert neu.title.endswith("{v2}")
    assert neu.description == 'Neu mit "Zitat" und }'
    assert neu.achievements == ["C"]
    # die übrigen Projekte sind unverändert
    assert [p.name for p in load_profile(datei).projekte] == [p.name for p in profil.projekte]
