"""Der eine Zugang zur Claude API.

Alle Module, die Claude aufrufen (Extraktion, Import, Anreicherung, Review), gehen über
`complete()`. Hier liegen die Modellwahl, das Laden der Prompt-Templates und die
Prüfung der Antwort — eine abgeschnittene oder verweigerte Antwort wird als
Fehler gemeldet statt als kaputtes JSON oder halbe DSL weiterverarbeitet.

Modelle lassen sich ohne Code-Änderung über Umgebungsvariablen (auch in `.env`)
umstellen: `PROFIL_MODEL_EXTRAKTION`, `PROFIL_MODEL_TEXT`,
`PROFIL_MODEL_REVIEW`.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import anthropic
from dotenv import load_dotenv

# .env einmal laden, damit ANTHROPIC_API_KEY ohne manuelles Preloading verfügbar
# ist (idempotent, überschreibt keine bereits gesetzten Umgebungsvariablen).
load_dotenv()

PROMPT_DIR = Path(__file__).parent.parent / "prompts"

# Strukturierte Extraktion aus Ausschreibungen: schnell und günstig.
MODEL_EXTRAKTION = os.environ.get("PROFIL_MODEL_EXTRAKTION", "claude-haiku-4-5-20251001")
# Texte und DSL (Import, Kurzprofil, Projekt-Anreicherung).
MODEL_TEXT = os.environ.get("PROFIL_MODEL_TEXT", "claude-sonnet-4-6")
# Review aus Recruiter-Sicht: wenige Aufrufe, das Urteil zählt.
MODEL_REVIEW = os.environ.get("PROFIL_MODEL_REVIEW", "claude-opus-5-6")


class LlmAntwortFehler(ValueError):
    """Die Antwort der Claude API ist nicht verwertbar (abgeschnitten, verweigert, leer)."""


def render_prompt(template_name: str, werte: dict[str, str]) -> str:
    """Lädt `prompts/<template_name>` und ersetzt `{{schluessel}}`-Platzhalter.

    Es wird in einem Durchgang ersetzt: ein eingesetzter Wert, der selbst wie
    ein Platzhalter aussieht, wird nicht noch einmal ersetzt.
    """
    template = (PROMPT_DIR / template_name).read_text(encoding="utf-8")
    return re.sub(
        r"\{\{(\w+)\}\}",
        lambda m: werte[m.group(1)] if m.group(1) in werte else m.group(0),
        template,
    )


def complete(prompt: str, *, model: str, max_tokens: int) -> str:
    """Sendet einen Prompt und gibt den Antworttext zurück.

    Wirft LlmAntwortFehler, wenn die Antwort am Token-Limit abgeschnitten wurde,
    verweigert wurde oder keinen Text enthält.
    """
    client = anthropic.Anthropic()
    try:
        message = client.messages.create(
            model=model,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )
    except TypeError as e:
        # So meldet das SDK fehlende Zugangsdaten.
        if "authentication" not in str(e):
            raise
        raise LlmAntwortFehler(
            "Kein Zugang zur Claude API: ANTHROPIC_API_KEY fehlt (siehe .env.example)."
        ) from e
    stop_reason = getattr(message, "stop_reason", None)
    if stop_reason == "max_tokens":
        raise LlmAntwortFehler(
            f"Antwort bei max_tokens={max_tokens} abgeschnitten — Eingabe kürzen "
            "oder das Limit erhöhen."
        )
    if stop_reason == "refusal":
        raise LlmAntwortFehler("Die Anfrage wurde vom Modell abgelehnt (stop_reason=refusal).")
    for block in message.content:
        text = getattr(block, "text", None)
        if isinstance(text, str) and text.strip():
            return text
    raise LlmAntwortFehler("Antwort enthält keinen Text.")
