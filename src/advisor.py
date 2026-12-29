"""Advisory Layer — bewertet Bewerbungs-Match mit Knowledge-Layer-Unterstützung.

Phase 8a (M2): Modi 1 (Einzel-Angebot) + 2 (Portfolio-Scan).
Phase 8a (M3, später): Modi 3 (Marktpositionierung) + 4 (Profil-Diagnose).

Kein Claude-API-Call in dieser Etappe — alle Bewertungen sind deterministisch
aus Profil + Anforderungen + Knowledge ableitbar.
"""

from __future__ import annotations

import logging
import re
from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel
from textx.exceptions import TextXError

from src.data_loader import Anforderungen, Profil, load_profile, load_requirements
from src.knowledge_loader import KnowledgeBase, load_knowledge_base
from src.matching import (
    ProfilIndex,
    contains_term,
    extract_known_techs,
    index_for_profil,
    match_term,
)

_log = logging.getLogger(__name__)


# ─── Soft-Requirement-Erkennung ────────────────────────────────────────────
#
# Soft-Requirements sind must_have-Einträge die formal als Anforderung gelistet
# sind, aber keine technischen Skills — sondern formale, organisatorische oder
# rechtliche Voraussetzungen (Sprachen, Staatsangehörigkeit, Sicherheits-
# überprüfung, Hochschulabschluss, pauschale Berufserfahrung, Soft Skills,
# Reisebereitschaft).
#
# Sie werden aus dem Score-Nenner ausgeschlossen und separat angezeigt
# (Selbst-Check).

_SOFT_REQUIREMENT_PATTERNS = [
    # Sprachen DE: GER-Niveau, C1/C2/B1/B2, oder "Deutsch/Englisch ... Niveau/Kenntnisse"
    (r"\b(GER|C[12]|B[12]|A[12])\b", "Sprachkenntnisse"),
    # Zusammengesetzt: "Englischkenntnisse", "Deutschkenntnisse"
    (
        r"\b(Deutsch|Englisch|Französisch|Spanisch)(kenntnisse|sprach[ae]?)\b",
        "Sprachkenntnisse",
    ),
    # Getrennt: "Deutsch ... Niveau", "Englisch fließend", "Deutsch C1"
    (
        r"\b(Deutsch|Englisch|Französisch|Spanisch)\b.{0,30}\b"
        r"(kenntnisse|niveau|fließend|Mutter|verhandlungssicher|fluently)\b",
        "Sprachkenntnisse",
    ),
    # Sprachen EN: "English proficiency", "Fluent in English", "Native German speaker"
    (
        r"\b(English|German|French|Spanish)\s+(proficiency|fluency|skills?|level|native)\b",
        "Sprachkenntnisse",
    ),
    (
        r"\b(Fluent|Native|Proficient)\s+(in\s+)?(English|German|French|Spanish)\b",
        "Sprachkenntnisse",
    ),
    # Sicherheit
    (r"\bSicherheits(überprüfung|prüfung|check)\b", "Sicherheitsfreigabe"),
    (r"\bFührungszeugnis\b", "Sicherheitsfreigabe"),
    (r"\b(security\s+clearance|background\s+check)\b", "Sicherheitsfreigabe"),
    # Staatsangehörigkeit
    (
        r"\b(Staatsangehörigkeit|Staatsbürgerschaft|EU[-/ ]?(EWR|Bürger)|EU-Mitgliedstaat)\b",
        "Staatsangehörigkeit",
    ),
    (r"\b(citizenship|work\s+permit|right\s+to\s+work)\b", "Staatsangehörigkeit"),
    # Akademischer Abschluss
    (
        r"\b(Hochschul(studium|abschluss)|Universitätsdiplom|Master|Diplom|Bachelor)\b"
        r".*\b(in|of)\b.+",
        "Akademischer Abschluss",
    ),
    (
        r"\b(Bachelor'?s?|Master'?s?|PhD|Doctoral)\s+degree\b",
        "Akademischer Abschluss",
    ),
    # Pauschale Berufserfahrung (X Jahre ohne Tech-Spezifik)
    # Akzeptiert auch zusammengesetzte Wörter wie "Softwareentwicklungserfahrung"
    # und englische Varianten "Software Engineering", "Professional".
    (
        r"\b(Mindestens\s+\d+|\d+\+?)\s*Jahr(e)?\s+"
        r"(\w*[Ee]rfahrung|\w*[Pp]raxis|practice|"
        r"Professional|"
        r"Software\s+(Engineering|Entwicklung|Development))\b",
        "Berufserfahrung-pauschal",
    ),
    (
        r"\b\d+\+?\s+years?\s+(of\s+)?(experience|professional|software\s+engineering)\b",
        "Berufserfahrung-pauschal",
    ),
    # Reise / Mobilität
    (r"\b(Reisebereitschaft|Dienstreis(e|en)|Bereitschaft\s+zu\s+Reisen)\b", "Mobilität"),
    (r"\b(willing(ness)?\s+to\s+travel|travel\s+required)\b", "Mobilität"),
    # Soft Skills DE
    (
        r"\b(Strukturiert(e|er)?\s+(Analyse|Arbeitsweise|Denken)|"
        r"Teamfähigkeit|Kommunikationsstärke|Wertschätzender\s+Umgang|"
        r"Digitale\s+Kompetenzen?|Belastbar(keit)?|Eigenverantwortlich)\b",
        "Soft Skill",
    ),
    # Soft Skills EN
    (
        r"\b(Problem.?solving|Critical\s+thinking|Analytical\s+(thinking|skills)|"
        r"Team\s+(work|player|collaboration)|Communication\s+skills?|"
        r"Self.?starter|End.?to.?end\s+ownership|"
        r"Security\s+Mindset|Security.{0,15}aware(ness)?|"
        r"First\s+principles?\s+thinking|System(s)?\s+thinking)\b",
        "Soft Skill",
    ),
    # Einzelwörter gelten nur allein stehend als Soft Skill — „Google Drive
    # Administration" oder „Technical Leadership für 10 Entwickler" sind Anforderungen.
    (r"^\s*(Ownership|Entrepreneurial|Drive|Ambition|Leadership)\s*$", "Soft Skill"),
    # Allgemein (zu generisch um spezifischer Skill zu sein)
    (r"^\s*Software\s+(development|engineering)\s*$", "Allgemein"),
    (r"^\s*(Programming|Coding)\s*$", "Allgemein"),
    # Bereitschaft / Verfügbarkeit
    (r"\bBereitschaft\s+(zur?|für)\b", "Bereitschaft"),
]


def _is_soft_requirement(term: str, kb: KnowledgeBase) -> tuple[bool, str]:
    """Prüft ob ein must_have-String eine formale Voraussetzung ist.

    Rückgabe: (ist_soft_requirement, kategorie). Bei False ist kategorie "".

    Heuristik:
    1. Wenn der String einen klar erkennbaren Knowledge-Tech enthält
       (z.B. "Java oder TypeScript"), ist es KEIN soft-requirement —
       Tech-Anforderungen haben Vorrang.
    2. Sonst: Pattern-Matching gegen Sprache/Sicherheit/Studium/etc.
    """
    # Wenn klare Tech-Anforderung enthalten: nicht als Soft-Req klassifizieren
    if extract_known_techs(term, kb):
        return False, ""

    for pattern, kategorie in _SOFT_REQUIREMENT_PATTERNS:
        if re.search(pattern, term, re.IGNORECASE):
            return True, kategorie

    return False, ""


class GapType(StrEnum):
    """Klassen von Lücken nach Schließbarkeit."""

    ARTIKULATION = "Artikulations-Lücke"  # vorhanden, nicht kommuniziert
    ZERTIFIZIERUNG = "Zertifizierungs-Lücke"  # >70% Überlappung mit vorhandenem Wissen
    ERFAHRUNG = "Erfahrungs-Lücke"  # fehlt, mittelfristig erlernbar
    STRUKTURELL = "Strukturelle Lücke"  # fundamental fehlend
    VORAUSSETZUNG = "Voraussetzung"  # formal/rechtlich/sprachlich — Selbst-Check


class Gap(BaseModel):
    term: str
    type: GapType
    reason: str = ""
    schliessbar: bool = True


class ScoreBreakdown(BaseModel):
    """Transparente Aufschlüsselung wie der finale Score zustande kommt."""

    technical_must_total: int = 0  # Nenner: anzahl echter Tech-Anforderungen
    matched_count: int = 0  # exakte/aliased/tokenisierte Treffer
    artikulation_count: int = 0  # halb-zählende Lücken
    role_match_count: int = 0  # +0.05 pro Stück, max +0.10
    raw_score: float = 0.0  # matched / total
    artikulation_bonus: float = 0.0  # 0.5 * artikulation / total
    role_bonus: float = 0.0  # min(0.10, 0.05 * role_match)
    final_score: float = 0.0  # gecapt auf 1.0
    verdict_reason: str = ""  # warum diese Empfehlung


class AdvisoryResult(BaseModel):
    score: float
    empfehlung: str  # "✓ Bewerbung empfohlen" | "⚠ bedingt" | "✗ nicht empfohlen"
    matched_must_have: list[str] = []
    matched_nice_to_have: list[str] = []
    role_match: list[str] = []  # Knowledge-Terms aus rolle, die im Profil sind
    voraussetzungen: list[tuple[str, str]] = []  # (Original-Term, Kategorie)
    gaps: list[Gap] = []
    # Stärken die im Profil-Text auftauchen aber nicht als eigene technology
    strengths_underused: list[str] = []
    warnings: list[str] = []  # aus opinions.warn_rules
    boosts: list[str] = []  # aus opinions.boost_rules
    # Verbose-Felder
    match_explanations: dict[str, str] = {}  # term → wie es matchte
    breakdown: ScoreBreakdown = ScoreBreakdown()


# ─── Lücken-Klassifikation ──────────────────────────────────────────────────


def classify_gap(
    term: str, profil: Profil, kb: KnowledgeBase, index: ProfilIndex | None = None
) -> Gap:
    """Entscheidet welche Schließbarkeits-Klasse für einen fehlenden Begriff gilt."""
    term_lower = term.lower()
    index = index or index_for_profil(profil, kb)
    profile_techs = index.techs

    canon = kb.normalize(term) or term

    # 1. ARTIKULATION: Begriff taucht als ganzes Wort bzw. ganze Phrase im
    #    Profil-Text auf, aber nicht als eigenständige Technologie
    if canon.lower() not in profile_techs and contains_term(term, index.full_text):
        return Gap(
            term=term,
            type=GapType.ARTIKULATION,
            reason=f"Im Profil-Text gefunden ({term!r}), aber kein eigener technology-Eintrag",
            schliessbar=True,
        )

    # 2. ZERTIFIZIERUNG: gibt es eine überschneidet_sich_mit / impliziert-Relation
    #    zu einer Tech die wir haben?
    related_kinds = ("ueberschneidet_sich_mit", "impliziert", "erweitert")
    for rel in kb.relations:
        rel_source_lower = rel.source.lower()
        if (
            rel_source_lower in profile_techs
            and rel.kind in related_kinds
            and any(t.lower() == term_lower or t.lower() == canon.lower() for t in rel.targets)
        ):
            return Gap(
                term=term,
                type=GapType.ZERTIFIZIERUNG,
                reason=f"Verwandt zu vorhandener Kompetenz {rel.source!r} ({rel.kind})",
                schliessbar=True,
            )

    # 3. ERFAHRUNG vs. STRUKTURELL: Heuristik — wenn Knowledge die Tech kennt
    #    (oder mit unseren Aliasen normalisierbar), klassifizieren wir als
    #    Erfahrungslücke (in Monaten lernbar). Sonst strukturell.
    if kb.technology_by_name(canon) is not None:
        return Gap(
            term=term,
            type=GapType.ERFAHRUNG,
            reason=f"Technology {canon!r} im Knowledge Layer bekannt, aber nicht im Profil",
            schliessbar=True,
        )

    # 4. Multi-Token-Fallback: enthält der String mehrere bekannte Techs
    #    (z.B. "Java oder TypeScript")? Wenn ja, klassifizieren wir als
    #    Erfahrungslücke mit Verweis auf die enthaltenen bekannten Begriffe.
    extracted = extract_known_techs(term, kb)
    if extracted:
        return Gap(
            term=term,
            type=GapType.ERFAHRUNG,
            reason=f"Enthält bekannte Begriffe ({', '.join(extracted)}), aber keiner im Profil",
            schliessbar=True,
        )

    return Gap(
        term=term,
        type=GapType.STRUKTURELL,
        reason=f"Begriff {term!r} weder im Profil noch im Knowledge Layer",
        schliessbar=False,
    )


# ─── Opinion-Auswertung ────────────────────────────────────────────────────


def _trigger_opinion_rules(
    indicators_pool: list[str], rules: list[dict[str, list[str] | str]]
) -> list[str]:
    """Findet alle Regeln deren Indikatoren im Indicator-Pool vorkommen.

    indicators_pool ist eine Liste lowercase-Strings (z.B. Anforderungs-Keywords).
    Gibt die Reason-Texte der getriggerten Regeln zurück.
    """
    pool = [s.lower() for s in indicators_pool]
    triggered: list[str] = []
    for rule in rules:
        rule_indicators = rule.get("indicators", [])
        if not isinstance(rule_indicators, list):
            continue
        for ind in rule_indicators:
            ind_lower = ind.lower()
            if any(ind_lower in p for p in pool):
                reason = rule.get("reason", "")
                if isinstance(reason, str) and reason:
                    triggered.append(reason)
                break
    return triggered


def _anf_indicator_pool(anf: Anforderungen) -> list[str]:
    """Sammelt alle Strings aus Anforderungen für Opinion-Matching."""
    return [
        anf.rolle,
        anf.context,
        *anf.must_have,
        *anf.nice_to_have,
        *anf.keywords,
        *anf.branchen,
    ]


# ─── Hauptbewertung ────────────────────────────────────────────────────────


SCHWELLE_EMPFOHLEN = 0.80
SCHWELLE_BEDINGT = 0.50
# Die Rolle ist ein Indiz, kein Beleg: der Bonus darf eine Empfehlung stützen,
# aber keine halbe Abdeckung über die Schwelle heben.
ROLLEN_BONUS_PRO_TREFFER = 0.05
ROLLEN_BONUS_MAX = 0.10

EMPFOHLEN = "✓ Bewerbung empfohlen"
BEDINGT = "⚠ bedingt"
NICHT_EMPFOHLEN = "✗ nicht empfohlen"


def _verdict(score: float, structural_gaps: int, hat_must_have: bool) -> tuple[str, str]:
    """Gibt (Empfehlung, Begründung) zurück.

    - Ohne jede Pflichtanforderung ist das Angebot nicht bewertbar → bedingt.
    - Eine strukturelle Lücke ist ein Begriff, den der Knowledge Layer nicht
      einordnen kann (oft eine Freitext-Phrase). Sie verhindert eine
      uneingeschränkte Empfehlung, erzwingt aber keine Ablehnung: über die
      entscheidet der Score.
    """
    if not hat_must_have:
        return BEDINGT, "keine Pflichtanforderungen in der .req — Extraktion prüfen"
    if score < SCHWELLE_BEDINGT:
        return NICHT_EMPFOHLEN, f"Score < 50% ({score:.0%})"
    if structural_gaps > 0:
        return BEDINGT, (
            f"Score {score:.0%}, aber {structural_gaps} Anforderung(en) nicht einzuordnen "
            "(weder im Profil noch im Knowledge Layer) — selbst prüfen"
        )
    if score >= SCHWELLE_EMPFOHLEN:
        return EMPFOHLEN, f"Score ≥ 80% ({score:.0%})"
    return BEDINGT, f"Score zwischen 50–80% ({score:.0%})"


def evaluate_offer(profil: Profil, anf: Anforderungen, kb: KnowledgeBase) -> AdvisoryResult:
    """Bewertet ein einzelnes Stellenangebot gegen das Profil + Knowledge."""
    index = index_for_profil(profil, kb)

    # Soft-Requirements aus must_have herausfiltern — sie fließen nicht
    # in den technischen Score ein, sondern in voraussetzungen für Selbst-Check.
    voraussetzungen: list[tuple[str, str]] = []
    technical_must: list[str] = []
    for term in anf.must_have:
        is_soft, kategorie = _is_soft_requirement(term, kb)
        if is_soft:
            voraussetzungen.append((term, kategorie))
        else:
            technical_must.append(term)

    matched_must: list[str] = []
    missing_must: list[str] = []
    match_explanations: dict[str, str] = {}
    for term in technical_must:
        m = match_term(term, index, kb)
        if m.matched:
            matched_must.append(term)
            match_explanations[term] = m.reason
        else:
            missing_must.append(term)

    matched_nice: list[str] = []
    for term in anf.nice_to_have:
        m = match_term(term, index, kb)
        if m.matched:
            matched_nice.append(term)
            match_explanations[term] = m.reason

    # Rolle als zusätzlichen Match-Indikator auswerten (mit Profil-Text-Fallback)
    role_match: list[str] = []
    if anf.rolle:
        for tech in extract_known_techs(anf.rolle, kb):
            if match_term(tech, index, kb).matched:
                role_match.append(tech)

    gaps = [classify_gap(term, profil, kb, index) for term in missing_must]

    # Strukturelle Lücken begrenzen die Empfehlung (siehe _verdict);
    # Artikulations-Lücken werden hier zu Stärken-Hinweisen (das fehlt nur im
    # tech-Eintrag, ist aber im Profil-Text).
    strengths_underused: list[str] = []
    for gap in gaps:
        if gap.type == GapType.ARTIKULATION:
            strengths_underused.append(
                f"{gap.term}: im Profil-Text vorhanden, aber kein eigenständiger "
                f"technology-Eintrag — Artikulation schärfen"
            )

    # Score-Nenner sind nur die technischen Anforderungen (ohne Voraussetzungen).
    # Wenn das Angebot KEINE technischen must_haves hat (nur Voraussetzungen),
    # gilt der Score als 1.0 modulo Rolle-Match — Robert muss dann nur die
    # Voraussetzungen selbst prüfen.
    total = len(technical_must)
    raw_score = len(matched_must) / total if total > 0 else 1.0
    # Artikulations-Lücken zählen halb mit (vorhanden, nur nicht artikuliert)
    artikulation_count = sum(1 for g in gaps if g.type == GapType.ARTIKULATION)
    artikulation_bonus = 0.5 * artikulation_count / total if total > 0 else 0.0
    role_bonus = min(ROLLEN_BONUS_MAX, ROLLEN_BONUS_PRO_TREFFER * len(role_match))
    if not anf.must_have:
        # Nichts gefordert heißt nichts belegt: nicht mit 100 % ausweisen.
        raw_score = role_bonus = 0.0
    effective_score = min(1.0, raw_score + artikulation_bonus + role_bonus)

    structural_count = sum(1 for g in gaps if g.type == GapType.STRUKTURELL)
    verdict, verdict_reason = _verdict(effective_score, structural_count, bool(anf.must_have))

    breakdown = ScoreBreakdown(
        technical_must_total=total,
        matched_count=len(matched_must),
        artikulation_count=artikulation_count,
        role_match_count=len(role_match),
        raw_score=raw_score,
        artikulation_bonus=artikulation_bonus,
        role_bonus=role_bonus,
        final_score=effective_score,
        verdict_reason=verdict_reason,
    )

    pool = _anf_indicator_pool(anf)
    warnings = _trigger_opinion_rules(pool, kb.opinions.warn_rules)
    boosts = _trigger_opinion_rules(pool, kb.opinions.boost_rules)
    deprio = _trigger_opinion_rules(pool, kb.opinions.deprioritize_rules)
    if deprio:
        warnings.extend(f"[depriorisiert] {r}" for r in deprio)

    return AdvisoryResult(
        score=effective_score,
        empfehlung=verdict,
        matched_must_have=matched_must,
        matched_nice_to_have=matched_nice,
        role_match=role_match,
        voraussetzungen=voraussetzungen,
        gaps=gaps,
        strengths_underused=strengths_underused,
        warnings=warnings,
        boosts=boosts,
        match_explanations=match_explanations,
        breakdown=breakdown,
    )


# ─── Portfolio-Scan ────────────────────────────────────────────────────────


class PortfolioEntry(BaseModel):
    file: str  # nur Dateiname
    score: float
    empfehlung: str
    missing_must_have: list[str] = []


class PortfolioScan(BaseModel):
    entries: list[PortfolioEntry] = []  # absteigend nach Score
    recurring_gaps: list[tuple[str, int]] = []  # (Begriff, Anzahl Angebote)

    def top(self, n: int = 5) -> list[PortfolioEntry]:
        return self.entries[:n]


def scan_offers(profil_path: Path, offers_dir: Path) -> PortfolioScan:
    """Scannt alle .req-Dateien in offers_dir und rankt sie nach Match-Score."""
    profil = load_profile(profil_path)
    kb = load_knowledge_base()

    entries: list[PortfolioEntry] = []
    gap_counter: dict[str, int] = {}

    for req_path in sorted(offers_dir.rglob("*.req")):
        try:
            anf = load_requirements(req_path)
        except (TextXError, FileNotFoundError, OSError) as e:
            _log.warning("Konnte %s nicht laden: %s", req_path, e)
            continue
        result = evaluate_offer(profil, anf, kb)
        entries.append(
            PortfolioEntry(
                file=req_path.name,
                score=result.score,
                empfehlung=result.empfehlung,
                missing_must_have=[g.term for g in result.gaps],
            )
        )
        for g in result.gaps:
            gap_counter[g.term] = gap_counter.get(g.term, 0) + 1

    entries.sort(key=lambda e: e.score, reverse=True)
    recurring = sorted(
        [(term, count) for term, count in gap_counter.items() if count >= 2],
        key=lambda x: -x[1],
    )
    return PortfolioScan(entries=entries, recurring_gaps=recurring)
