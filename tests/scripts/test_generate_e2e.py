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


def _generate(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(PROFILE), *args],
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
