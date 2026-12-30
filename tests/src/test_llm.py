"""Tests für den zentralen Claude-API-Zugang (src/llm.py)."""

from types import SimpleNamespace
from unittest.mock import patch

import pytest

from src.llm import LlmAntwortFehler, complete, render_prompt


def _antwort(stop_reason: str, *bloecke: object) -> SimpleNamespace:
    return SimpleNamespace(stop_reason=stop_reason, content=list(bloecke))


def _complete_mit(antwort: SimpleNamespace) -> str:
    with patch("src.llm.anthropic.Anthropic") as client_cls:
        client_cls.return_value.messages.create.return_value = antwort
        return complete("Prompt", model="test-modell", max_tokens=10)


def test_complete_gibt_text_zurueck() -> None:
    assert (
        _complete_mit(_antwort("end_turn", SimpleNamespace(type="text", text="Hallo"))) == "Hallo"
    )


def test_complete_ueberspringt_bloecke_ohne_text() -> None:
    antwort = _antwort(
        "end_turn",
        SimpleNamespace(type="thinking", thinking="…"),
        SimpleNamespace(type="text", text="Ergebnis"),
    )
    assert _complete_mit(antwort) == "Ergebnis"


def test_complete_meldet_abgeschnittene_antwort() -> None:
    antwort = _antwort("max_tokens", SimpleNamespace(type="text", text='{"must_have": ["Ja'))
    with pytest.raises(LlmAntwortFehler, match="abgeschnitten"):
        _complete_mit(antwort)


def test_complete_meldet_ablehnung() -> None:
    with pytest.raises(LlmAntwortFehler, match="abgelehnt"):
        _complete_mit(_antwort("refusal"))


def test_complete_meldet_leere_antwort() -> None:
    with pytest.raises(LlmAntwortFehler, match="keinen Text"):
        _complete_mit(_antwort("end_turn"))


def test_complete_reicht_modell_und_limit_durch() -> None:
    with patch("src.llm.anthropic.Anthropic") as client_cls:
        create = client_cls.return_value.messages.create
        create.return_value = _antwort("end_turn", SimpleNamespace(type="text", text="ok"))
        complete("Prompt", model="test-modell", max_tokens=42)
    assert create.call_args.kwargs["model"] == "test-modell"
    assert create.call_args.kwargs["max_tokens"] == 42


def test_render_prompt_ersetzt_nur_einmal() -> None:
    """Ein eingesetzter Wert, der wie ein Platzhalter aussieht, bleibt wörtlich stehen."""
    prompt = render_prompt(
        "enrich_projekt.md",
        {"projekt_description": "siehe {{extrakt}}", "extrakt": "GEHEIMER-EXTRAKT"},
    )
    assert prompt.count("GEHEIMER-EXTRAKT") == 1
    assert "siehe {{extrakt}}" in prompt


def test_prompts_grenzen_fremde_eingaben_ab() -> None:
    assert "<ausschreibung>\nTEXT\n</ausschreibung>" in render_prompt(
        "extract_requirements.md", {"ausschreibung": "TEXT"}
    )
    assert "<extrakt>\nTEXT\n</extrakt>" in render_prompt("enrich_projekt.md", {"extrakt": "TEXT"})
    assert "<profil_text>\nTEXT\n</profil_text>" in render_prompt(
        "import_profile.md", {"profil_text": "TEXT"}
    )


def test_complete_meldet_fehlenden_zugang() -> None:
    with patch("src.llm.anthropic.Anthropic") as client_cls:
        client_cls.return_value.messages.create.side_effect = TypeError(
            "Could not resolve authentication method."
        )
        with pytest.raises(LlmAntwortFehler, match="ANTHROPIC_API_KEY"):
            complete("Prompt", model="test-modell", max_tokens=10)
