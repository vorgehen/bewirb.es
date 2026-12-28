from __future__ import annotations

from pathlib import Path

import pytest

from src.data_loader import Profil, load_profile
from src.knowledge_loader import KnowledgeBase, load_knowledge_base
from src.matching import (
    alternatives,
    build_index,
    contains_term,
    extract_known_techs,
    index_for_profil,
    match_term,
)
from src.models import Kontakt, Person, Subkategorie, Wissensgebiet

pytestmark = pytest.mark.unit

EXAMPLE_PROFILE = Path(__file__).parent.parent.parent / "data" / "example" / "example.profile"


@pytest.fixture(scope="module")
def kb() -> KnowledgeBase:
    return load_knowledge_base()


@pytest.fixture(scope="module")
def profil() -> Profil:
    return load_profile(EXAMPLE_PROFILE)


def _profil(items: list[str]) -> Profil:
    person = Person(name="TestDev", title="Entwickler", contact=Kontakt(email="t@t.de"))
    wg = Wissensgebiet(
        name="wg_test",
        titel="Test-Wissensgebiet",
        reihenfolge=1,
        kategorien=[Subkategorie(typ="Sprache", items=items)],
    )
    return Profil(person=person, wissensgebiete=[wg])


# ─── Wortgrenzen ────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("begriff", "text", "erwartet"),
    [
        ("java", "java (8–17)", True),
        ("java", "java-entwickler gesucht", True),
        ("java", "javascript", False),
        ("c", "c++ und c#", False),
        ("c++", "c++ und c#", True),
        ("c", "sprachen: c, go", True),
        ("rest", "restaurant", False),
        ("go", "going", False),
        ("r", "enterprise java", False),
        ("prüfung", "sicherheitsüberprüfung", False),
    ],
)
def test_contains_term_achtet_auf_wortgrenzen(begriff: str, text: str, erwartet: bool) -> None:
    assert contains_term(begriff, text) is erwartet


def test_alternatives_trennt_oder_und_schraegstrich(kb: KnowledgeBase) -> None:
    assert alternatives("Java oder TypeScript", kb) == ["Java", "TypeScript"]
    assert alternatives("React/Angular/Vue", kb) == ["React", "Angular", "Vue"]
    # kurze Teile bleiben zusammen
    assert alternatives("PL/I", kb) == ["PL/I"]
    assert alternatives("TCP/IP", kb) == ["TCP/IP"]


def test_extract_known_techs_normalisiert_gender(kb: KnowledgeBase) -> None:
    assert extract_known_techs("Java-Entwickler:in", kb) == extract_known_techs(
        "Java-Entwickler", kb
    )
    assert "Java" in extract_known_techs("Java-Entwicklerin", kb)


# ─── Falsche Treffer aus dem Review (dürfen nicht wiederkommen) ────────────


@pytest.mark.parametrize(
    "term",
    [
        "JavaScript",
        "C",
        "R",
        "Restaurant-Erfahrung",
        "Rust",
        "Microservices-Architektur mit Rust",
        "Erfahrung in Großprojekten der öffentlichen Hand",
    ],
)
def test_kein_treffer_gegen_demo_profil(term: str, profil: Profil, kb: KnowledgeBase) -> None:
    assert not match_term(term, index_for_profil(profil, kb), kb).matched


@pytest.mark.parametrize(
    "term",
    [
        "Java",
        "JVM",  # Alias
        "Microservices-Architektur",
        "Java oder Kotlin",  # eine Alternative genügt
        "COBOL/Java",
        "Mindestens 5 Jahre Erfahrung mit Java",
        "REST",
        "PYTHON",
    ],
)
def test_treffer_gegen_demo_profil(term: str, profil: Profil, kb: KnowledgeBase) -> None:
    m = match_term(term, index_for_profil(profil, kb), kb)
    assert m.matched
    assert m.reason


def test_alle_techs_einer_alternative_muessen_vorhanden_sein(kb: KnowledgeBase) -> None:
    index = index_for_profil(_profil(["Java", "Docker"]), kb)
    assert match_term("Java mit Docker", index, kb).matched
    assert not match_term("Java mit Kubernetes", index, kb).matched
    assert match_term("Java mit Kubernetes oder Docker", index, kb).matched


def test_versionsangabe_in_klammern_ist_unschaedlich(kb: KnowledgeBase) -> None:
    index = index_for_profil(_profil(["Java (8–17)"]), kb)
    assert "java" in index.techs
    assert match_term("Java", index, kb).matched


def test_begriff_ohne_taxonomie_eintrag_matcht_woertlich(kb: KnowledgeBase) -> None:
    index = index_for_profil(_profil(["FooLang", "BarDB 3"]), kb)
    assert match_term("FooLang", index, kb).matched
    assert match_term("BarDB", index, kb).matched
    assert not match_term("Foo", index, kb).matched


def test_build_index_trennt_technik_und_text(kb: KnowledgeBase) -> None:
    index = build_index(["Python"], ["Projekt mit Kafka-Anbindung"], kb)
    assert "kafka" not in index.tech_text
    assert "kafka" in index.full_text
