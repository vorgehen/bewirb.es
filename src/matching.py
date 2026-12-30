"""Matching — der eine Baustein, der Anforderungs-Begriffe gegen Profil-Texte prüft.

Matcher (`src/matcher.py`), M2M-Transformation (`src/pim_to_psm.py`) und
Advisory Layer (`src/advisor.py`) nutzen dieselben Regeln:

1. Begriffe werden über die Taxonomie des Knowledge Layers normalisiert
   (Name oder Alias → kanonischer Name).
2. Gesucht wird immer an Wortgrenzen — „Java" trifft „Java (8–17)" und
   „Java-Entwickler", aber nicht „JavaScript"; „C" trifft nicht „C++".
3. „A oder B" und „A/B" sind Alternativen: eine genügt. Innerhalb einer
   Alternative müssen alle erkannten Technologien vorhanden sein
   („Spring Boot mit Kafka" verlangt beide).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import cache

from src.data_loader import Profil
from src.knowledge_loader import KnowledgeBase
from src.models import Projekterfahrung

# Gender-Marker: Architekt*in, Architekt:in, Architekt_in, Architekt/in, …*innen
_GENDER_SUFFIX_RE = re.compile(r"([\*:/_])innen\b|([\*:/_])in\b", re.IGNORECASE)
# Weibliche -in Endung (Architektin, Entwicklerin): konservativ nur nach
# bestimmten Stämmen — naives Suffix-Stripping würde zu viele False-Positives
# liefern ("Maschine", "Limousine").
_FEMALE_ENDING_RE = re.compile(
    r"\b(\w*(?:arbeiter|architekt|berater|consultant|developer|engineer|"
    r"entwickler|expert|ingenieur|leiter|manager|programmierer|spezialist))in(?:nen)?\b",
    re.IGNORECASE,
)
_ALTERNATIVE_RE = re.compile(r"\s+(?:oder|or|bzw\.?|und/oder|and/or)\s+", re.IGNORECASE)
_KLAMMER_RE = re.compile(r"\s*\([^)]*\)")


def normalize_gender(text: str) -> str:
    """Entfernt Gender-Marker und ersetzt weibliche Endungen klarer Rollen-Stämme."""
    text = _GENDER_SUFFIX_RE.sub("", text)
    return _FEMALE_ENDING_RE.sub(r"\1", text)


@cache
def _wort_re(begriff: str) -> re.Pattern[str]:
    # Vorne kein Wortzeichen, hinten weder Wortzeichen noch + oder # (C ≠ C++ ≠ C#).
    return re.compile(r"(?<!\w)" + re.escape(begriff.lower()) + r"(?![\w+#])")


def contains_term(begriff: str, text: str) -> bool:
    """True, wenn `begriff` als ganzes Wort bzw. ganze Phrase in `text` (lowercase) steht."""
    begriff = begriff.strip()
    return bool(begriff) and _wort_re(begriff).search(text) is not None


def zaehle_begriff(begriff: str, text: str) -> int:
    """Wie oft `begriff` als ganzes Wort bzw. ganze Phrase in `text` (lowercase) steht."""
    begriff = begriff.strip()
    return len(_wort_re(begriff).findall(text)) if begriff else 0


def extract_known_techs(text: str, kb: KnowledgeBase) -> list[str]:
    """Kanonische Namen aller Taxonomie-Technologien, die als ganzes Wort in `text` stehen."""
    normalized = normalize_gender(text).lower()
    found: list[str] = []
    for t in kb.technologies:
        if any(contains_term(cand, normalized) for cand in (t.name, *t.aliases)):
            found.append(t.name)
    return found


def alternatives(term: str, kb: KnowledgeBase) -> list[str]:
    """Zerlegt „A oder B" und „A/B" in Alternativen.

    Am Schrägstrich wird nur getrennt, wenn jeder Teil mindestens drei Zeichen
    hat (CI/CD, PL/I und TCP/IP bleiben ganz) und der Begriff nicht selbst in
    der Taxonomie steht.
    """
    result: list[str] = []
    for teil in _ALTERNATIVE_RE.split(term):
        teil = teil.strip()
        if not teil:
            continue
        sub = [s.strip() for s in teil.split("/")]
        if len(sub) > 1 and kb.normalize(teil) is None and all(len(s) >= 3 for s in sub):
            result.extend(sub)
        else:
            result.append(teil)
    return result


@dataclass
class ProfilIndex:
    """Durchsuchbare Sicht auf ein Profil (oder einen Ausschnitt davon)."""

    techs: set[str] = field(default_factory=set)  # kanonische Namen, lowercase
    tech_text: str = ""  # Wissensgebiet-Titel, Architekturstil, Items (lowercase)
    full_text: str = ""  # zusätzlich Projekte, Werdegang, Schlüsselkompetenzen (lowercase)


def build_index(tech_texts: list[str], weitere_texte: list[str], kb: KnowledgeBase) -> ProfilIndex:
    """Baut einen Index aus Technik-Angaben und weiteren Profil-Texten."""
    techs: set[str] = set()
    for item in tech_texts:
        ohne_klammer = _KLAMMER_RE.sub("", item).strip()
        for variante in {item.strip(), ohne_klammer}:
            if variante:
                techs.add((kb.normalize(variante) or variante).lower())
        techs.update(t.lower() for t in extract_known_techs(item, kb))
    tech_text = " | ".join(t for t in tech_texts if t).lower()
    full_text = " | ".join([tech_text, *(t.lower() for t in weitere_texte if t)])
    return ProfilIndex(techs=techs, tech_text=tech_text, full_text=full_text)


@dataclass(frozen=True)
class TermMatch:
    matched: bool
    reason: str = ""


def _tech_im_index(tech: str, index: ProfilIndex, kb: KnowledgeBase) -> str:
    """Gibt die Fundstelle („technik" | „text") zurück oder "" wenn nicht vorhanden."""
    if tech.lower() in index.techs:
        return "technik"
    tech_obj = kb.technology_by_name(tech)
    kandidaten = (tech_obj.name, *tech_obj.aliases) if tech_obj else (tech,)
    if any(contains_term(k, index.full_text) for k in kandidaten):
        return "text"
    return ""


def _match_alternative(alt: str, index: ProfilIndex, kb: KnowledgeBase) -> TermMatch:
    canon = kb.normalize(alt)
    if canon is not None and canon.lower() in index.techs:
        if canon.lower() == alt.lower():
            return TermMatch(True, f"direkter Match: {alt!r} im Profil als Technologie")
        return TermMatch(True, f"über Alias: {alt!r} → {canon!r}")

    techs = extract_known_techs(alt, kb)
    if techs:
        fundstellen = {t: _tech_im_index(t, index, kb) for t in techs}
        fehlend = [t for t, f in fundstellen.items() if not f]
        if fehlend:
            return TermMatch(False)
        if all(f == "technik" for f in fundstellen.values()):
            return TermMatch(True, f"erkannt: {', '.join(techs)} (im Profil als Technologie)")
        return TermMatch(True, f"Profil-Text-Match: {', '.join(techs)}")

    # Begriff ohne Taxonomie-Eintrag: nur ein wörtlicher Treffer in den Technik-Angaben zählt.
    if contains_term(normalize_gender(alt), index.tech_text):
        return TermMatch(True, f"wörtlicher Match: {alt!r} (nicht in der Taxonomie)")
    return TermMatch(False)


def match_term(term: str, index: ProfilIndex, kb: KnowledgeBase) -> TermMatch:
    """Prüft einen Anforderungs-Begriff gegen den Index. Siehe Modul-Docstring."""
    ganz = _match_alternative(term.strip(), index, kb)
    if ganz.matched:
        return ganz
    alts = alternatives(term, kb)
    if len(alts) > 1:
        for alt in alts:
            m = _match_alternative(alt, index, kb)
            if m.matched:
                return TermMatch(True, f"Alternative {alt!r} — {m.reason}")
    return TermMatch(False)


def wissensgebiet_texte(titel: str, architekturstil: str, items: list[str]) -> list[str]:
    return [t for t in (titel, architekturstil, *items) if t]


def projekt_texte(projekt: Projekterfahrung) -> list[str]:
    """Eigene Texte eines Projekts (ohne die verwiesenen Wissensgebiete)."""
    return [
        t
        for t in (
            projekt.title,
            projekt.rolle,
            projekt.description,
            *projekt.keywords,
            *projekt.achievements,
        )
        if t
    ]


def index_for_profil(profil: Profil, kb: KnowledgeBase) -> ProfilIndex:
    """Index über das ganze Profil: Wissensgebiete als Technik, der Rest als Text."""
    tech_texts: list[str] = []
    for wg in profil.wissensgebiete:
        items = [item for kat in wg.kategorien for item in kat.items]
        tech_texts.extend(wissensgebiet_texte(wg.titel, wg.architekturstil, items))
    weitere: list[str] = [profil.person.title, profil.person.kurzprofil]
    for p in profil.projekte:
        weitere.extend(projekt_texte(p))
    for w in profil.werdegang:
        weitere.extend([w.titel, w.beschreibung, w.arbeitgeber])
    sk = profil.schluesselkompetenzen
    if sk is not None:
        for cat in (
            sk.methodenkompetenz,
            sk.fachkompetenz,
            sk.fuehrungkompetenz,
            sk.programmierparadigmen,
        ):
            weitere.extend(cat)
    return build_index(tech_texts, weitere, kb)
