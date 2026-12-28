from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import anthropic
from anthropic.types import TextBlock
from dotenv import load_dotenv

from src.data_loader import Anforderungen
from src.dsl_writer import dsl_id, dsl_string, dsl_string_list, write_validated

# .env wird beim Import einmal geladen, damit ANTHROPIC_API_KEY ohne
# manuelles Preloading verfügbar ist (idempotent).
load_dotenv()

PROMPT_FILE = Path(__file__).parent.parent / "prompts" / "extract_requirements.md"
MODEL = "claude-haiku-4-5-20251001"


def _load_prompt(ausschreibung: str) -> str:
    template = PROMPT_FILE.read_text(encoding="utf-8")
    return template.replace("{{ausschreibung}}", ausschreibung)


def _parse_json(text: str) -> dict[str, Any]:
    text = text.strip()
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        text = match.group()
    return dict(json.loads(text))


def extract_requirements(ausschreibung: str, name: str = "Extraktion") -> Anforderungen:
    """Extrahiert Anforderungen aus einem Ausschreibungstext via Claude API."""
    client = anthropic.Anthropic()
    prompt = _load_prompt(ausschreibung)

    message = client.messages.create(
        model=MODEL,
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )

    block = message.content[0]
    if not isinstance(block, TextBlock):
        raise ValueError(f"Unerwarteter Block-Typ: {type(block)}")
    raw = block.text
    data = _parse_json(raw)

    return Anforderungen(
        name=name,
        rolle=str(data.get("rolle", "")),
        branchen=[str(b) for b in data.get("branchen") or []],
        must_have=[str(t) for t in data.get("must_have") or []],
        nice_to_have=[str(t) for t in data.get("nice_to_have") or []],
        keywords=[str(k) for k in data.get("keywords") or []],
        context=str(data.get("context", "")),
    )


def extract_and_write_req(
    ausschreibung: str, output: Path, name: str = "Extraktion"
) -> Anforderungen:
    """Extrahiert Anforderungen und schreibt eine validierte .req-Datei.

    `name` wird auf eine gültige DSL-ID gebracht (z. B. `2026-job.v2` → `_2026_job_v2`).
    """
    anf = extract_requirements(ausschreibung, name=name)

    anf = anf.model_copy(update={"name": dsl_id(anf.name, fallback="Extraktion")})
    lines = [f"requirements {anf.name} {{", f"    rolle: {dsl_string(anf.rolle)}"]
    for feld in ("branchen", "must_have", "nice_to_have", "keywords"):
        werte: list[str] = getattr(anf, feld)
        if werte:
            lines.append(f"    {feld}: {dsl_string_list(werte)}")
    if anf.context:
        lines.append(f"    context: {dsl_string(anf.context)}")
    lines.append("}")

    # Erst parsen, dann schreiben: eine ungültige .req entsteht nicht.
    write_validated(output, "\n".join(lines) + "\n", "requirements.tx")
    return anf
