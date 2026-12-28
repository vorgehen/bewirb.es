"""KI-Anreicherung von .profile-Daten via Claude API.

Phase 11 (M2). Aktuell implementiert:

- Mode `kurzprofil`: generiert/aktualisiert das Kurzprofil-Feld aus
  Profilinhalten, zielgruppen-spezifisch in Tonalität.
- Mode `projekt`: verbessert description und achievements eines
  Projekt-Eintrags anhand eines anonymisierten Artefakt-Extrakts
  (NDA-sicher per AISE — Nutzer hat das Extrakt selbst bereinigt
  und freigegeben).

Phase 8b G3 (2026-05-31): Mode `keywords` entfernt — die Tech-Keyword-Listen
hingen an der Technologiekompetenz-Entität, die mit Migration auf
Wissensgebiete weggefallen ist.

Nur das eigene Profil geht in die API — keine Kundendokumente.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import anthropic
from anthropic.types import TextBlock
from dotenv import load_dotenv

from src.data_loader import Profil
from src.dsl_writer import dsl_string, dsl_string_list, find_block, write_validated

PROMPT_KURZPROFIL = Path(__file__).parent.parent / "prompts" / "generate_kurzprofil.md"
PROMPT_PROJEKT = Path(__file__).parent.parent / "prompts" / "enrich_projekt.md"
MODEL = "claude-sonnet-4-6"
MAX_TOKENS = 4000  # Kurzprofil ~500 Zeichen, aber Reasoning-Modi brauchen Headroom
MAX_TOKENS_PROJEKT = 4000  # Verbesserte description + achievements

load_dotenv()


def _format_projekte(profil: Profil, n: int = 5) -> str:
    """Top-N Projekte (neueste zuerst) als kompakten Text."""
    sorted_projekte = sorted(profil.projekte, key=lambda p: p.start, reverse=True)
    lines: list[str] = []
    for p in sorted_projekte[:n]:
        # Sektor-Begriff (extern) vor dem Namen: der Kundenname erreicht die API dann gar nicht
        ag = p.auftraggeber
        auftraggeber = (ag.extern or ag.label or ag.name) if ag else ""
        wgs = ", ".join(w.titel for w in p.uses) if p.uses else ""
        line = f"- {p.start}–{p.end} {p.title} ({auftraggeber}, {p.rolle})"
        if wgs:
            line += f" [{wgs}]"
        lines.append(line)
    return "\n".join(lines)


def _format_wissensgebiete(profil: Profil) -> str:
    """Wissensgebiete sortiert nach Aneignungs-Reihenfolge, ein Halbsatz je Gebiet."""
    sorted_wgs = sorted(profil.wissensgebiete, key=lambda w: w.reihenfolge)
    lines: list[str] = []
    for w in sorted_wgs:
        items = []
        for kat in w.kategorien:
            items.append(f"{kat.typ}: {', '.join(kat.items)}")
        details = " · ".join(items) if items else ""
        stil = f" — {w.architekturstil}" if w.architekturstil else ""
        line = f"- {w.titel}{stil}"
        if details:
            line += f"\n    {details}"
        lines.append(line)
    return "\n".join(lines)


def _format_werdegang(profil: Profil) -> str:
    """Werdegang-Stationen als kompakter Text."""
    sorted_wd = sorted(profil.werdegang, key=lambda w: w.start, reverse=True)
    return "\n".join(f"- {w.start}–{w.end} {w.titel} @ {w.arbeitgeber}" for w in sorted_wd)


def _format_schluesselkompetenz_kategorie(profil: Profil, kategorie: str) -> str:
    """Schluesselkompetenz-Kategorie als Komma-getrennt."""
    sk = profil.schluesselkompetenzen
    if sk is None:
        return ""
    items: list[str] = getattr(sk, kategorie, []) or []
    return ", ".join(items)


def _build_prompt(profil: Profil, zielgruppe: str) -> str:
    """Bereitet den Prompt mit Profil-Inhalten als Substitutionen vor."""
    template = PROMPT_KURZPROFIL.read_text(encoding="utf-8")
    substitutions = {
        "{{person_title}}": profil.person.title or "",
        "{{zielgruppe}}": zielgruppe or "Standard",
        "{{kurzprofil_alt}}": profil.person.kurzprofil or "(keines vorhanden)",
        "{{wissensgebiete}}": _format_wissensgebiete(profil),
        "{{projekte}}": _format_projekte(profil),
        "{{methoden}}": _format_schluesselkompetenz_kategorie(profil, "methodenkompetenz"),
        "{{fachgebiete}}": _format_schluesselkompetenz_kategorie(profil, "fachkompetenz"),
        "{{werdegang}}": _format_werdegang(profil),
    }
    out = template
    for key, value in substitutions.items():
        out = out.replace(key, value)
    return out


def _strip_artifacts(text: str) -> str:
    """Entfernt Code-Fences und führende/abschließende Anführungszeichen."""
    text = text.strip()
    fence_re = re.compile(r"^```(?:\w+)?\n(.*?)\n```$", re.DOTALL)
    m = fence_re.match(text)
    if m:
        text = m.group(1).strip()
    # Häufiger Fehler: Antwort in "..." gewrappt
    if len(text) >= 2 and text[0] == text[-1] and text[0] in ('"', "'"):
        text = text[1:-1].strip()
    return text


def generate_kurzprofil(profil: Profil, zielgruppe: str = "Standard") -> str:
    """Ruft Claude API und gibt einen neu generierten Kurzprofil-Text zurück."""
    client = anthropic.Anthropic()
    prompt = _build_prompt(profil, zielgruppe)
    message = client.messages.create(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        messages=[{"role": "user", "content": prompt}],
    )
    block = message.content[0]
    if not isinstance(block, TextBlock):
        raise ValueError(f"Unerwarteter Block-Typ: {type(block)}")
    return _strip_artifacts(block.text)


# ─── Profile-Datei-Manipulation ────────────────────────────────────────────


_KURZPROFIL_LINE_RE = re.compile(r'^(\s*kurzprofil:\s*)"(?:[^"\\]|\\.)*"', re.MULTILINE)


def _escape_dsl_string(s: str) -> str:
    """Escaped doppelte Anführungszeichen und Backslashes für TextX-Strings."""
    return dsl_string(s)[1:-1]


def update_kurzprofil_in_profile(profile_path: Path, neues_kurzprofil: str) -> bool:
    """Aktualisiert das kurzprofil-Feld im person-Block der .profile-Datei.

    Gibt True zurück, wenn ein Eintrag aktualisiert wurde, False sonst.
    Der neue Inhalt wird gegen die Grammatik geprüft und erst dann atomar
    geschrieben (DslValidationError lässt die Datei unverändert).
    """
    content = profile_path.read_text(encoding="utf-8")
    if not _KURZPROFIL_LINE_RE.search(content):
        return False
    literal = dsl_string(neues_kurzprofil)
    new_content = _KURZPROFIL_LINE_RE.sub(lambda m: m.group(1) + literal, content, count=1)
    write_validated(profile_path, new_content, "profile.tx")
    return True


# ─── Mode projekt ──────────────────────────────────────────────────────────


class ProjektVorschlag:
    """Container für den von Claude gelieferten Verbesserungs-Vorschlag."""

    def __init__(self, description: str = "", achievements: list[str] | None = None) -> None:
        self.description = description
        self.achievements = achievements or []

    @property
    def hat_aenderung(self) -> bool:
        return bool(self.description) or bool(self.achievements)


def _find_projekt(profil: Profil, projekt_id: str) -> object:
    for p in profil.projekte:
        if p.name == projekt_id:
            return p
    raise KeyError(f"Projekt-ID {projekt_id!r} nicht im Profil gefunden.")


def _build_projekt_prompt(projekt: object, extrakt: str) -> str:
    template = PROMPT_PROJEKT.read_text(encoding="utf-8")
    tech_names = ", ".join(t.titel for t in getattr(projekt, "uses", []) or []) or "(keine)"
    achievements = getattr(projekt, "achievements", []) or []
    ach_text = "\n".join(f"- {a}" for a in achievements) if achievements else "(keine)"
    substitutions = {
        "{{projekt_id}}": getattr(projekt, "name", ""),
        "{{projekt_title}}": getattr(projekt, "title", ""),
        "{{projekt_start}}": getattr(projekt, "start", ""),
        "{{projekt_end}}": getattr(projekt, "end", ""),
        "{{projekt_rolle}}": getattr(projekt, "rolle", ""),
        "{{projekt_tech}}": tech_names,
        "{{projekt_description}}": getattr(projekt, "description", "") or "(keine)",
        "{{projekt_achievements}}": ach_text,
        "{{extrakt}}": extrakt,
    }
    out = template
    for key, value in substitutions.items():
        out = out.replace(key, value)
    return out


def enrich_projekt(profil: Profil, projekt_id: str, extrakt: str) -> ProjektVorschlag:
    """Ruft Claude API mit Projekt-Eintrag + anonymisiertem Extrakt.

    Gibt ProjektVorschlag mit verbesserter description und achievements zurück.
    """
    projekt = _find_projekt(profil, projekt_id)
    client = anthropic.Anthropic()
    prompt = _build_projekt_prompt(projekt, extrakt)
    message = client.messages.create(
        model=MODEL,
        max_tokens=MAX_TOKENS_PROJEKT,
        messages=[{"role": "user", "content": prompt}],
    )
    block = message.content[0]
    if not isinstance(block, TextBlock):
        raise ValueError(f"Unerwarteter Block-Typ: {type(block)}")
    raw = _strip_artifacts(block.text).strip()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        # Defensive: vielleicht ist nur das umschließende { ... } fehlerhaft
        # Versuche das erste JSON-Objekt im Text zu finden
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if not match:
            raise ValueError(f"Claude-Antwort ist kein JSON: {raw[:200]}") from e
        data = json.loads(match.group(0))
    description = str(data.get("description", "") or "")
    achievements_raw = data.get("achievements") or []
    achievements = [str(a) for a in achievements_raw if str(a).strip()]
    return ProjektVorschlag(description=description, achievements=achievements)


_STRING = r'"(?:[^"\\]|\\.)*"'
_DESC_LINE_RE = re.compile(rf"^(\s*description:\s*){_STRING}", re.MULTILINE)
# String-bewusst: ein `]` innerhalb eines achievements-Texts beendet die Liste nicht.
_ACHIEVEMENTS_LINE_RE = re.compile(
    rf"^(\s*achievements:\s*)\[(?:[^\]\"]|{_STRING})*\]", re.MULTILINE
)


def update_projekt_in_profile(
    profile_path: Path, projekt_id: str, vorschlag: ProjektVorschlag
) -> bool:
    """Aktualisiert description und/oder achievements eines Projekt-Blocks
    in-place. Wenn ein Feld leer ist, wird es nicht überschrieben.

    Gibt True zurück, wenn mindestens ein Feld aktualisiert wurde. Der neue
    Inhalt wird gegen die Grammatik geprüft und erst dann atomar geschrieben
    (DslValidationError lässt die Datei unverändert).
    """
    content = profile_path.read_text(encoding="utf-8")
    block = find_block(content, "projekt", projekt_id)
    if block is None:
        return False
    start, end = block
    new_body = content[start:end]
    changed = False

    if vorschlag.description:
        literal = dsl_string(vorschlag.description)
        if _DESC_LINE_RE.search(new_body):
            new_body = _DESC_LINE_RE.sub(lambda m: m.group(1) + literal, new_body, count=1)
        else:
            new_body = new_body.rstrip() + f"\n    description: {literal}\n"
        changed = True

    if vorschlag.achievements:
        items = dsl_string_list(vorschlag.achievements)
        if _ACHIEVEMENTS_LINE_RE.search(new_body):
            new_body = _ACHIEVEMENTS_LINE_RE.sub(lambda m: m.group(1) + items, new_body, count=1)
        else:
            new_body = new_body.rstrip() + f"\n    achievements: {items}\n"
        changed = True

    if not changed:
        return False

    write_validated(profile_path, content[:start] + new_body + content[end:], "profile.tx")
    return True
