"""Tests für scripts/extract.py: Einlesen der Ausschreibung (Text, HTML, E-Mail)."""

from __future__ import annotations

import importlib.util
from email.message import EmailMessage
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "extract.py"


@pytest.fixture(scope="module")
def extract_mod() -> ModuleType:
    spec = importlib.util.spec_from_file_location("extract_script", SCRIPT)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_read_text_klartext_unveraendert(extract_mod: ModuleType, tmp_path: Path) -> None:
    f = tmp_path / "ausschreibung.txt"
    f.write_text("Senior Java-Entwickler (m/w/d)\nSpring Boot", encoding="utf-8")
    assert extract_mod._read_text(f) == "Senior Java-Entwickler (m/w/d)\nSpring Boot"


def test_read_text_html_wird_zu_text(extract_mod: ModuleType, tmp_path: Path) -> None:
    f = tmp_path / "ausschreibung.html"
    f.write_text(
        '<html><body><h1>Python-Entwickler</h1><p>Mit <a href="x">Django</a></p></body></html>',
        encoding="utf-8",
    )
    text = extract_mod._read_text(f)
    assert "Python-Entwickler" in text
    assert "Django" in text
    assert "<" not in text
    assert "href" not in text


def test_read_text_eml_bevorzugt_textteil(extract_mod: ModuleType, tmp_path: Path) -> None:
    msg = EmailMessage()
    msg["Subject"] = "Projektanfrage"
    msg.set_content("Gesucht: Kotlin-Entwickler")
    msg.add_alternative("<p>HTML-Variante</p>", subtype="html")
    f = tmp_path / "anfrage.eml"
    f.write_bytes(msg.as_bytes())
    assert extract_mod._read_text(f).strip() == "Gesucht: Kotlin-Entwickler"


def test_read_text_eml_nur_html(extract_mod: ModuleType, tmp_path: Path) -> None:
    msg = EmailMessage()
    msg["Subject"] = "Projektanfrage"
    msg.set_content("<p>Gesucht: <b>Go</b>-Entwickler</p>", subtype="html")
    f = tmp_path / "anfrage.eml"
    f.write_bytes(msg.as_bytes())
    text = extract_mod._read_text(f)
    assert "Go" in text
    assert "<p>" not in text


def test_main_laesst_ausschreibung_im_angebotsordner(
    extract_mod: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    angebot = tmp_path / "angebote" / "beispiel"
    angebot.mkdir(parents=True)
    quelle = angebot / "beispiel.txt"
    quelle.write_text("Java-Entwickler gesucht", encoding="utf-8")
    aufrufe: list[tuple[str, Path, str]] = []

    def fake_extract(text: str, out: Path, name: str) -> SimpleNamespace:
        aufrufe.append((text, out, name))
        return SimpleNamespace(rolle="Entwickler", must_have=["Java"], nice_to_have=[])

    monkeypatch.setattr(extract_mod, "extract_and_write_req", fake_extract)
    monkeypatch.setattr("sys.argv", ["extract.py", str(quelle)])

    extract_mod.main()

    assert aufrufe == [("Java-Entwickler gesucht", angebot / "beispiel.req", "beispiel")]
    assert quelle.exists()
    assert not (angebot / "done").exists()


def test_read_text_eml_ohne_textteil_leer(extract_mod: ModuleType, tmp_path: Path) -> None:
    msg = EmailMessage()
    msg["Subject"] = "Nur Anhang"
    msg.add_attachment(b"\x00\x01", maintype="application", subtype="octet-stream")
    f = tmp_path / "anhang.eml"
    f.write_bytes(msg.as_bytes())
    assert extract_mod._read_text(f) == ""
