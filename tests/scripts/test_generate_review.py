"""End-to-End: generate.py --review mit ersetzter Claude API."""

from __future__ import annotations

import importlib.util
import json
from collections.abc import Iterator
from pathlib import Path
from unittest.mock import patch

import pytest
from docx import Document

pytestmark = pytest.mark.unit

ROOT = Path(__file__).parent.parent.parent
EXAMPLE = ROOT / "data" / "example"
ANTWORT = json.dumps(
    {
        "perspektiven": [{"rolle": "HR", "score": 7, "eindruck": "ok", "empfehlung": "Einladen"}],
        "vorschlaege": [
            {"art": "kurzprofil", "text": "Neues Kurzprofil fuer Java."},
            {"art": "beschreibung", "projekt": "P1", "text": "Neue Beschreibung."},
        ],
    }
)


def _lauf(req: Path, out: Path, *args: str, eingaben: list[str]) -> int:
    spec = importlib.util.spec_from_file_location("generate_cli", ROOT / "scripts" / "generate.py")
    assert spec and spec.loader
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    it: Iterator[str] = iter(eingaben)
    argv = ["generate.py", str(EXAMPLE / "example.profile"), str(req), "-f", "word", "-o", str(out)]
    with (
        patch("sys.argv", [*argv, *args]),
        patch("builtins.input", lambda _="": next(it)),
        patch("src.feintuning_dialog.fuehre_feintuning.__defaults__", (lambda _: next(it), print)),
        patch("src.review.complete", return_value=ANTWORT) as complete,
    ):
        try:
            modul.main()
        except SystemExit as e:
            assert e.code == 1
    return complete.call_count


@pytest.fixture
def req(tmp_path: Path) -> Path:
    f = tmp_path / "angebot.req"
    f.write_text((EXAMPLE / "example_job.req").read_text(encoding="utf-8"), encoding="utf-8")
    return f


def _text(docx: Path) -> str:
    doc = Document(str(docx))
    zellen = [c.text for t in doc.tables for r in t.rows for c in r.cells]
    return "\n".join([*(p.text for p in doc.paragraphs), *zellen])


def test_review_uebernimmt_und_bleibt_gespeichert(req: Path, tmp_path: Path) -> None:
    out = tmp_path / "p.docx"
    # Die Demo-Auftraggeber haben keinen Sektor-Begriff: erst Freigabe, dann zwei Vorschläge.
    assert _lauf(req, out, "--review", eingaben=["j", "j", "n"]) == 1
    assert "Neues Kurzprofil" in _text(out) and "Neue Beschreibung" not in _text(out)
    assert (tmp_path / "angebot_review.md").exists()
    out.unlink()
    assert _lauf(req, out, eingaben=[]) == 0
    assert "Neues Kurzprofil" in _text(out)


def test_ohne_freigabe_kein_api_aufruf(req: Path, tmp_path: Path) -> None:
    out = tmp_path / "p.docx"
    assert _lauf(req, out, "--review", eingaben=[""]) == 0
    assert not out.exists() and not (tmp_path / "angebot.auswahl").exists()
