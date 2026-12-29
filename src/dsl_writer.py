"""Sicheres Schreiben von DSL-Dateien (.profile, .req).

Alle Stellen, die DSL-Text erzeugen oder in-place ändern, laufen über dieses
Modul: Werte werden escaped, Bezeichner auf gültige IDs gebracht und der neue
Inhalt wird gegen die Grammatik geparst, bevor er die Zieldatei ersetzt. Eine
ungültige Datei entsteht so nicht — im Fehlerfall bleibt das Original stehen.
"""

from __future__ import annotations

import os
import re
import tempfile
from functools import cache
from pathlib import Path
from typing import Any

from textx import metamodel_from_file
from textx.exceptions import TextXError

GRAMMAR_DIR = Path(__file__).parent.parent / "grammar"


class DslValidationError(ValueError):
    """Der zu schreibende DSL-Text verletzt die Grammatik."""


@cache
def metamodel(grammar: str) -> Any:
    """TextX-Metamodell zu `grammar/<grammar>` — pro Prozess einmal geparst."""
    return metamodel_from_file(str(GRAMMAR_DIR / grammar))


def dsl_string(value: str) -> str:
    """Gibt `value` als DSL-String-Literal in doppelten Anführungszeichen zurück.

    TextX kennt in Strings genau eine Escape-Sequenz: `\\"` für ein
    Anführungszeichen. Ein Backslash bleibt sonst wörtlich stehen und darf
    deshalb nicht verdoppelt werden. Stünde ein Backslash direkt vor einem
    Anführungszeichen oder am Ende, würde er das folgende Zeichen maskieren —
    dort wird ein Leerzeichen eingefügt.
    """
    value = re.sub(r'\\(?="|$)', r"\\ ", value)
    return '"' + value.replace('"', '\\"') + '"'


def dsl_string_list(values: list[str]) -> str:
    return "[" + ", ".join(dsl_string(v) for v in values) + "]"


_UMLAUTE = str.maketrans(
    {"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue", "ß": "ss"}
)


def dsl_id(name: str, fallback: str = "Unbenannt") -> str:
    """Formt einen beliebigen Namen (z. B. Dateinamen) in eine gültige TextX-ID um."""
    ident = re.sub(r"[^A-Za-z0-9_]+", "_", name.translate(_UMLAUTE)).strip("_")
    if not ident:
        return fallback
    if ident[0].isdigit():
        ident = "_" + ident
    return ident


def validate(content: str, grammar: str) -> None:
    """Wirft DslValidationError, wenn `content` die Grammatik verletzt."""
    try:
        metamodel(grammar).model_from_str(content)
    except TextXError as e:
        raise DslValidationError(f"Ungültiger DSL-Text ({grammar}): {e}") from e


def write_validated(path: Path, content: str, grammar: str) -> None:
    """Validiert `content` und ersetzt `path` atomar. Bei Fehler bleibt `path` unverändert."""
    validate(content, grammar)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(content)
        os.replace(tmp_name, path)
    except BaseException:
        Path(tmp_name).unlink(missing_ok=True)
        raise


def find_block(content: str, keyword: str, name: str) -> tuple[int, int] | None:
    """Findet den Rumpf von `<keyword> <name> { … }`.

    Gibt (start, ende) des Texts zwischen den geschweiften Klammern zurück.
    Klammern innerhalb von String-Literalen und Zeilen-Kommentaren zählen nicht.
    """
    head = re.search(rf"^\s*{re.escape(keyword)}\s+{re.escape(name)}\s*\{{", content, re.MULTILINE)
    if head is None:
        return None
    start = head.end()
    depth = 1
    i = start
    n = len(content)
    while i < n:
        ch = content[i]
        if ch == '"':
            i += 1
            while i < n and content[i] != '"':
                i += 2 if content[i] == "\\" else 1
        elif content.startswith("//", i):
            nl = content.find("\n", i)
            i = n if nl == -1 else nl
            continue
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return start, i
        i += 1
    return None
