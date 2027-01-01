"""End-to-End: scripts/generate.py erzeugt aus den Demo-Daten Markdown und Word."""

import os
import subprocess
import sys
from pathlib import Path

import pytest
from docx import Document

pytestmark = pytest.mark.unit

REPO_ROOT = Path(__file__).parent.parent.parent
SCRIPT = REPO_ROOT / "scripts" / "generate.py"
PROFILE = REPO_ROOT / "data" / "example" / "example.profile"
REQ = REPO_ROOT / "data" / "example" / "example_job.req"


def _generate(*args: str, eingabe: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(PROFILE), *args],
        input=eingabe,
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=str(REPO_ROOT),
        env={**os.environ, "PYTHONPATH": str(REPO_ROOT), "PYTHONIOENCODING": "utf-8"},
    )


def test_generate_markdown(tmp_path: Path) -> None:
    out = tmp_path / "profil.md"
    result = _generate(str(REQ), "--output", str(out))
    assert result.returncode == 0, result.stderr
    assert "Match-Score:" in result.stdout
    assert out.read_text(encoding="utf-8").startswith("#")


def test_generate_word(tmp_path: Path) -> None:
    out = tmp_path / "profil.docx"
    result = _generate(str(REQ), "--format", "word", "--output", str(out))
    assert result.returncode == 0, result.stderr
    doc = Document(str(out))
    text = "\n".join(p.text for p in doc.paragraphs)
    assert "{{" not in text and "{%" not in text, "Platzhalter wurden nicht ersetzt"


def test_generate_ohne_anforderungen(tmp_path: Path) -> None:
    out = tmp_path / "profil.md"
    result = _generate("--output", str(out))
    assert result.returncode == 0, result.stderr
    assert out.exists()


def _req_kopie(tmp_path: Path) -> Path:
    req = tmp_path / "angebot.req"
    req.write_text(REQ.read_text(encoding="utf-8"), encoding="utf-8")
    return req


def test_dialog_speichert_und_gilt_beim_naechsten_lauf(tmp_path: Path) -> None:
    req = _req_kopie(tmp_path)
    out = tmp_path / "profil.docx"
    args = (str(req), "--format", "word", "--output", str(out))
    result = _generate(*args, "--dialog", eingabe="2 w\n3 k\n\n")
    assert result.returncode == 0, result.stderr
    assert (tmp_path / "angebot.auswahl").exists()

    for lauf in ("mit Dialog", "ohne Dialog"):
        text = "\n".join(c.text for t in Document(str(out)).tables for r in t.rows for c in r.cells)
        assert "Modernisierung einer Kernbankanwendung" in text, lauf
        assert "Logistikplattform" not in text, lauf
        out.unlink()
        result = _generate(*args)
        assert result.returncode == 0, result.stderr
        assert "gespeichert in" in result.stdout

    md = tmp_path / "alle.md"
    assert _generate(str(req), "--alle-projekte", "-o", str(md)).returncode == 0
    assert "Logistikplattform" in md.read_text(encoding="utf-8")


def test_dialog_abbruch_schreibt_nichts(tmp_path: Path) -> None:
    out = tmp_path / "profil.md"
    result = _generate(str(_req_kopie(tmp_path)), "-o", str(out), "--dialog", eingabe="1 w\nq\n")
    assert result.returncode == 1
    assert not out.exists()
    assert not (tmp_path / "angebot.auswahl").exists()


def test_dialog_ohne_req_wird_abgelehnt() -> None:
    result = _generate("--dialog")
    assert result.returncode == 2
    assert "brauchen eine .req-Datei" in result.stderr
