from __future__ import annotations

from pathlib import Path

import pytest

from src.advisor import GapType, classify_gap, evaluate_offer, scan_offers
from src.data_loader import Anforderungen, load_profile
from src.knowledge_loader import KnowledgeBase, load_knowledge_base

pytestmark = pytest.mark.unit


EXAMPLE_PROFILE = Path(__file__).parent.parent.parent / "data" / "example" / "example.profile"


@pytest.fixture(scope="module")
def kb() -> KnowledgeBase:
    return load_knowledge_base()


@pytest.fixture(scope="module")
def profil() -> object:
    return load_profile(EXAMPLE_PROFILE)


# ─── classify_gap ──────────────────────────────────────────────────────────


def test_classify_artikulation_gap(profil: object, kb: KnowledgeBase) -> None:
    """example.profile hat 'Microservices' im Schluesselkompetenzen-Text aber
    keinen eigenständigen technology-Eintrag mit dem Namen."""
    # example.profile hat eine Technology mit name="Microservices" — also testen
    # wir hier einen anderen Begriff der im Text vorkommt aber nicht als ID
    g = classify_gap("Modellgetriebene Entwicklung", profil, kb)  # type: ignore[arg-type]
    assert g.type == GapType.ARTIKULATION


def test_classify_erfahrungs_gap_for_known_taxonomy_tech(profil: object, kb: KnowledgeBase) -> None:
    """Eine Tech die im Knowledge Layer ist aber nicht im Profil-Text."""
    # 'Quarkus' ist in der Taxonomie aber nicht im example.profile
    # (keine Tech, kein Keyword, kein Schluesselkompetenz-Eintrag)
    g = classify_gap("Quarkus", profil, kb)  # type: ignore[arg-type]
    assert g.type in (GapType.ERFAHRUNG, GapType.ZERTIFIZIERUNG)
    assert g.schliessbar is True


def test_classify_strukturelle_gap_for_unknown_tech(profil: object, kb: KnowledgeBase) -> None:
    g = classify_gap("ObsoleteTechXYZ_unknown", profil, kb)  # type: ignore[arg-type]
    assert g.type == GapType.STRUKTURELL
    assert g.schliessbar is False


# ─── evaluate_offer ────────────────────────────────────────────────────────


def test_evaluate_score_for_full_match(profil: object, kb: KnowledgeBase) -> None:
    anf = Anforderungen(must_have=["Java"], rolle="Test")
    r = evaluate_offer(profil, anf, kb)  # type: ignore[arg-type]
    assert r.score == 1.0
    assert "Java" in r.matched_must_have
    assert r.gaps == []


def test_evaluate_score_for_zero_match(profil: object, kb: KnowledgeBase) -> None:
    anf = Anforderungen(must_have=["Cobol", "Fortran"], rolle="Test")
    r = evaluate_offer(profil, anf, kb)  # type: ignore[arg-type]
    assert r.score == 0.0
    assert len(r.gaps) == 2
    assert all(g.type == GapType.STRUKTURELL for g in r.gaps)


def test_evaluate_recommendation_strings(profil: object, kb: KnowledgeBase) -> None:
    """Verdict-Strings sind die definierten drei Varianten."""
    valid = {"✓ Bewerbung empfohlen", "⚠ bedingt", "✗ nicht empfohlen"}
    for must in (["Java"], ["Java", "Cobol"], ["Cobol", "Fortran"]):
        anf = Anforderungen(must_have=must, rolle="Test")
        r = evaluate_offer(profil, anf, kb)  # type: ignore[arg-type]
        assert r.empfehlung in valid


def test_structural_gap_verhindert_uneingeschraenkte_empfehlung(
    profil: object, kb: KnowledgeBase
) -> None:
    """Ein nicht einzuordnender Begriff kappt auf 'bedingt', lehnt aber nicht pauschal ab."""
    anf = Anforderungen(
        rolle="Test",
        must_have=["Java", "Microservices", "REST", "Docker", "ObsoleteUnknownTech_x"],
    )
    r = evaluate_offer(profil, anf, kb)  # type: ignore[arg-type]
    assert r.score == 0.8
    assert r.empfehlung == "⚠ bedingt"
    assert "nicht einzuordnen" in r.breakdown.verdict_reason


def test_structural_gap_bei_niedrigem_score_bleibt_ablehnung(
    profil: object, kb: KnowledgeBase
) -> None:
    anf = Anforderungen(must_have=["Java", "UnknownA_x", "UnknownB_x"], rolle="Test")
    r = evaluate_offer(profil, anf, kb)  # type: ignore[arg-type]
    assert r.empfehlung == "✗ nicht empfohlen"


def test_ohne_must_have_keine_empfehlung(profil: object, kb: KnowledgeBase) -> None:
    """Eine leere (z. B. fehlgeschlagen extrahierte) .req darf nicht 100 % ergeben."""
    r = evaluate_offer(profil, Anforderungen(rolle="Senior Java Architekt"), kb)  # type: ignore[arg-type]
    assert r.score == 0.0
    assert r.empfehlung == "⚠ bedingt"
    assert "Extraktion prüfen" in r.breakdown.verdict_reason


def test_rollen_bonus_hebt_halbe_abdeckung_nicht_ueber_die_schwelle(
    profil: object, kb: KnowledgeBase
) -> None:
    anf = Anforderungen(rolle="Senior Java Architekt", must_have=["Java", "Rust"])
    r = evaluate_offer(profil, anf, kb)  # type: ignore[arg-type]
    assert r.breakdown.raw_score == 0.5
    assert 0 < r.breakdown.role_bonus <= 0.10
    assert r.empfehlung == "⚠ bedingt"


def test_einzelbuchstaben_sind_keine_artikulations_luecke(
    profil: object, kb: KnowledgeBase
) -> None:
    """'R' und 'C' stecken als Buchstaben in jedem Text — das ist kein Beleg."""
    anf = Anforderungen(rolle="Dev", must_have=["Java", "R", "C"])
    r = evaluate_offer(profil, anf, kb)  # type: ignore[arg-type]
    assert r.breakdown.artikulation_count == 0
    assert r.strengths_underused == []


@pytest.mark.parametrize(
    "term", ["Google Drive Administration", "Technical Leadership für 10 Entwickler"]
)
def test_einzelwort_muster_greifen_nur_allein_stehend(
    term: str, profil: object, kb: KnowledgeBase
) -> None:
    r = evaluate_offer(profil, Anforderungen(rolle="X", must_have=[term]), kb)  # type: ignore[arg-type]
    assert r.voraussetzungen == []


def test_leadership_allein_bleibt_soft_skill(profil: object, kb: KnowledgeBase) -> None:
    r = evaluate_offer(profil, Anforderungen(rolle="X", must_have=["Java", "Leadership"]), kb)  # type: ignore[arg-type]
    assert r.voraussetzungen == [("Leadership", "Soft Skill")]


def test_evaluate_alias_resolution(profil: object, kb: KnowledgeBase) -> None:
    """Wenn must_have 'JVM' fordert und das Profil 'Java' hat, soll matchen."""
    anf = Anforderungen(must_have=["JVM"], rolle="Test")
    r = evaluate_offer(profil, anf, kb)  # type: ignore[arg-type]
    assert "JVM" in r.matched_must_have
    assert r.score == 1.0


# ─── Portfolio-Scan ────────────────────────────────────────────────────────


def test_scan_empty_dir_returns_empty(tmp_path: Path) -> None:
    result = scan_offers(EXAMPLE_PROFILE, tmp_path)
    assert result.entries == []
    assert result.recurring_gaps == []


def test_scan_ranks_by_score(tmp_path: Path) -> None:
    # Drei Test-Req-Dateien mit unterschiedlichem Match
    (tmp_path / "good.req").write_text(
        'requirements Good { rolle: "X" must_have: ["Java"] }', encoding="utf-8"
    )
    (tmp_path / "bad.req").write_text(
        'requirements Bad { rolle: "X" must_have: ["Cobol", "Fortran", "AssemblyVAX"] }',
        encoding="utf-8",
    )
    (tmp_path / "mid.req").write_text(
        'requirements Mid { rolle: "X" must_have: ["Java", "Cobol"] }', encoding="utf-8"
    )
    result = scan_offers(EXAMPLE_PROFILE, tmp_path)
    assert len(result.entries) == 3
    # Absteigend nach Score sortiert
    scores = [e.score for e in result.entries]
    assert scores == sorted(scores, reverse=True)
    assert result.entries[0].file == "good.req"


def test_voraussetzungen_filter_aus_score(profil: object, kb: KnowledgeBase) -> None:
    """Formale Voraussetzungen (Sprache, Staatsangehörigkeit, etc.) fließen
    nicht in den Score, sondern werden separat als voraussetzungen gelistet.
    """
    from src.data_loader import Anforderungen

    anf = Anforderungen(
        rolle="Test",
        must_have=[
            "Java",  # technische Anforderung
            "Deutsch C1 GER",  # Sprache
            "EU/EWR-Staatsangehörigkeit",  # Staatsangehörigkeit
            "Mindestens 5 Jahre Berufserfahrung",  # pauschal
            "Hochschulabschluss in Informatik",  # akademisch
        ],
    )
    r = evaluate_offer(profil, anf, kb)  # type: ignore[arg-type]
    assert len(r.voraussetzungen) == 4
    kategorien = {kat for _, kat in r.voraussetzungen}
    assert "Sprachkenntnisse" in kategorien
    assert "Staatsangehörigkeit" in kategorien
    assert "Berufserfahrung-pauschal" in kategorien
    assert "Akademischer Abschluss" in kategorien
    # Java ist die einzige echte must_have → 100%
    assert r.score == 1.0
    assert r.matched_must_have == ["Java"]


def test_tech_anforderung_wird_nicht_als_voraussetzung_klassifiziert(
    profil: object, kb: KnowledgeBase
) -> None:
    """5 Jahre Java-Erfahrung enthält 'Java' → kein soft-requirement."""
    from src.data_loader import Anforderungen

    anf = Anforderungen(rolle="Test", must_have=["Mindestens 5 Jahre Erfahrung mit Java"])
    r = evaluate_offer(profil, anf, kb)  # type: ignore[arg-type]
    assert r.voraussetzungen == []
    assert "Mindestens 5 Jahre Erfahrung mit Java" in r.matched_must_have


def test_scan_detects_recurring_gaps(tmp_path: Path) -> None:
    """Wenn 'Cobol' in mehreren Angeboten als must_have fehlt, taucht es in recurring_gaps."""
    (tmp_path / "a.req").write_text(
        'requirements A { rolle: "X" must_have: ["Cobol"] }', encoding="utf-8"
    )
    (tmp_path / "b.req").write_text(
        'requirements B { rolle: "X" must_have: ["Cobol", "Fortran"] }', encoding="utf-8"
    )
    result = scan_offers(EXAMPLE_PROFILE, tmp_path)
    terms = [term for term, _ in result.recurring_gaps]
    assert "Cobol" in terms
