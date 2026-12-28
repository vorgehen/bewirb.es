from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from textx.exceptions import TextXSyntaxError

pytestmark = pytest.mark.unit

EXAMPLE_PROFILE = Path(__file__).parent.parent.parent / "data" / "example" / "example.profile"


def test_valid_minimal_profile(profile_mm: Any, tmp_path: Path) -> None:
    content = """
    branche IT { label: "IT" }
    auftraggeber A { label: "Firma A" }
    wissensgebiet wg_py {
        titel: "Python"
        reihenfolge: 1
        Sprache: ["Python"]
    }
    person P { title: "Dev" contact { email: "x@x.de" } }
    """
    f = tmp_path / "test.profile"
    f.write_text(content, encoding="utf-8")
    model = profile_mm.model_from_file(str(f))
    assert model is not None


def test_wissensgebiet_attributes(profile_mm: Any, tmp_path: Path) -> None:
    content = """
    wissensgebiet wg_java {
        titel: "Enterprise Java"
        reihenfolge: 2
        architekturstil: "N-Tier / Microservices"
        Sprache: ["Java (8–17)"]
        Framework: ["Spring", "Spring Boot"]
        Persistenz: ["JPA / Hibernate"]
    }
    """
    f = tmp_path / "wg.profile"
    f.write_text(content, encoding="utf-8")
    model = profile_mm.model_from_file(str(f))
    wgs = [e for e in model.elements if e.__class__.__name__ == "Wissensgebiet"]
    assert len(wgs) == 1
    java = wgs[0]
    assert java.name == "wg_java"
    assert java.titel == "Enterprise Java"
    assert java.reihenfolge == 2
    assert java.architekturstil == "N-Tier / Microservices"
    typen = {k.typ for k in java.kategorien}
    assert {"Sprache", "Framework", "Persistenz"} <= typen


def test_projekterfahrung_cross_references(mini_profile: Any) -> None:
    projekte = [e for e in mini_profile.elements if e.__class__.__name__ == "Projekterfahrung"]
    assert len(projekte) == 1
    p = projekte[0]
    assert p.name == "TestProjekt"
    assert p.auftraggeber.name == "TestGmbH"
    assert p.branche.name == "IT"
    assert p.start == "2023-01"
    assert p.end == "today"
    assert len(p.uses) == 1
    assert p.uses[0].name == "wg_python"


def test_optional_fields_default_empty(mini_profile: Any) -> None:
    projekte = [e for e in mini_profile.elements if e.__class__.__name__ == "Projekterfahrung"]
    p = projekte[0]
    assert p.description == ""
    assert p.achievements == []


def test_invalid_subkategorie_typ_rejected(profile_mm: Any, tmp_path: Path) -> None:
    """SubkategorieTyp ist ein Enum — unbekannte Typen werden vom Parser zurückgewiesen."""
    content = """
    wissensgebiet wg_x {
        titel: "Test"
        reihenfolge: 1
        UngueltigerTyp: ["A"]
    }
    """
    f = tmp_path / "bad.profile"
    f.write_text(content, encoding="utf-8")
    with pytest.raises(TextXSyntaxError):
        profile_mm.model_from_file(str(f))


def test_example_profile_parses(profile_mm: Any) -> None:
    model = profile_mm.model_from_file(str(EXAMPLE_PROFILE))
    assert model is not None
    persons = [e for e in model.elements if e.__class__.__name__ == "Person"]
    assert len(persons) == 1
    projekte = [e for e in model.elements if e.__class__.__name__ == "Projekterfahrung"]
    assert len(projekte) >= 1


def test_ausbildung_parses(profile_mm: Any, tmp_path: Path) -> None:
    content = """
    ausbildung Studium {
        title: "Informatik (M.Sc.)"
        institution: "TU Beispiel"
        periode: 2005-10 to 2010-09
        abschluss: "Master of Science"
    }
    """
    f = tmp_path / "ausb.profile"
    f.write_text(content, encoding="utf-8")
    model = profile_mm.model_from_file(str(f))
    ausb = [e for e in model.elements if e.__class__.__name__ == "Ausbildung"]
    assert len(ausb) == 1
    assert ausb[0].start == "2005-10"
    assert ausb[0].end == "2010-09"


# ─── Phase 8: neue Entitäten ────────────────────────────────────────────────


def test_person_with_kurzprofil_and_persoenliche_daten(profile_mm: Any, tmp_path: Path) -> None:
    content = """
    person P {
        title: "Software Engineer"
        contact { email: "x@x.de" }
        kurzprofil: "Diplom-Physiker mit 30 Jahren Erfahrung."
        persoenlicheDaten {
            geburtsdatum: "1962-09-12"
            staatsangehoerigkeit: "Deutsch"
            familienstand: "Verheiratet"
        }
    }
    """
    f = tmp_path / "p.profile"
    f.write_text(content, encoding="utf-8")
    model = profile_mm.model_from_file(str(f))
    p = next(e for e in model.elements if e.__class__.__name__ == "Person")
    assert p.kurzprofil.startswith("Diplom-Physiker")
    assert p.persoenlicheDaten is not None
    assert p.persoenlicheDaten.staatsangehoerigkeit == "Deutsch"


def test_wissenschaftliches_interesse_parses(profile_mm: Any, tmp_path: Path) -> None:
    """WissenschaftlichesInteresse als eigenstaendige Entitaet (G4)."""
    content = """
    interesse llm_stat_physik {
        stichwort: "Statistical Physics of LLMs"
    }
    interesse quantum {
        stichwort: "Quantum Computer Science"
    }
    interesse cat {
        stichwort: "Category Theory"
    }
    """
    f = tmp_path / "wi.profile"
    f.write_text(content, encoding="utf-8")
    model = profile_mm.model_from_file(str(f))
    interessen = [
        e for e in model.elements if e.__class__.__name__ == "WissenschaftlichesInteresse"
    ]
    assert len(interessen) == 3
    stichworte = {i.stichwort for i in interessen}
    assert "Statistical Physics of LLMs" in stichworte
    assert "Quantum Computer Science" in stichworte
    assert "Category Theory" in stichworte


def test_schluesselkompetenzen_programmierparadigmen(profile_mm: Any, tmp_path: Path) -> None:
    """Schluesselkompetenzen.programmierparadigmen ist eine optionale 6. Kategorie."""
    content = """
    schluesselkompetenzen {
        methodenkompetenz: ["DDD", "MDD"]
        programmierparadigmen: [
            "Imperative Programmierung",
            "Objektorientierte Programmierung",
            "Aspect-Oriented Programming",
            "Funktionale Stilelemente",
            "Deklarative Programmierung",
            "Generative Programmierung"
        ]
    }
    """
    f = tmp_path / "pp.profile"
    f.write_text(content, encoding="utf-8")
    model = profile_mm.model_from_file(str(f))
    sk = next(e for e in model.elements if e.__class__.__name__ == "Schluesselkompetenzen")
    assert "Imperative Programmierung" in sk.programmierparadigmen
    assert "Generative Programmierung" in sk.programmierparadigmen
    assert len(sk.programmierparadigmen) == 6


def test_auftraggeber_interna_optional(profile_mm: Any, tmp_path: Path) -> None:
    """Auftraggeber kann optional ein internes interna-Feld tragen.

    Wird im extern-Output nicht gerendert.
    """
    content = """
    auftraggeber Mit {
        label: "Firma X"
        interna: "Vorsicht: schwieriger Stakeholder Y, Politik Z"
    }
    auftraggeber Ohne {
        label: "Firma Y"
    }
    """
    f = tmp_path / "i.profile"
    f.write_text(content, encoding="utf-8")
    model = profile_mm.model_from_file(str(f))
    auftraggeber = [e for e in model.elements if e.__class__.__name__ == "Auftraggeber"]
    a1 = next(a for a in auftraggeber if a.name == "Mit")
    a2 = next(a for a in auftraggeber if a.name == "Ohne")
    assert a1.interna.startswith("Vorsicht")
    assert not a2.interna


def test_kontakt_festnetz_optional(profile_mm: Any, tmp_path: Path) -> None:
    """Kontakt kann optional ein zusaetzliches Festnetz-Feld neben phone tragen."""
    content = """
    person Mit {
        title: "Dev"
        contact {
            email: "x@x.de"
            phone: "0151/...."
            festnetz: "0221/..."
        }
    }
    person Ohne {
        title: "Dev"
        contact { email: "y@y.de" }
    }
    """
    f = tmp_path / "k.profile"
    f.write_text(content, encoding="utf-8")
    model = profile_mm.model_from_file(str(f))
    persons = [e for e in model.elements if e.__class__.__name__ == "Person"]
    p1 = next(p for p in persons if p.name == "Mit")
    p2 = next(p for p in persons if p.name == "Ohne")
    assert p1.contact.festnetz == "0221/..."
    assert not p2.contact.festnetz


def test_person_foto_optional(profile_mm: Any, tmp_path: Path) -> None:
    """Person kann optional einen Pfad zu einem Foto tragen."""
    content = """
    person Mit {
        title: "Dev"
        qualifikation: "Diplom"
        foto: "bilder/ich.jpg"
        contact { email: "x@x.de" }
    }
    person Ohne {
        title: "Dev"
        contact { email: "y@y.de" }
    }
    """
    f = tmp_path / "f.profile"
    f.write_text(content, encoding="utf-8")
    model = profile_mm.model_from_file(str(f))
    persons = {e.name: e for e in model.elements if e.__class__.__name__ == "Person"}
    assert persons["Mit"].foto == "bilder/ich.jpg"
    assert not persons["Ohne"].foto


def test_sprache_parses_and_level_enum_enforced(profile_mm: Any, tmp_path: Path) -> None:
    content = """
    sprache deutsch {
        bezeichnung: "Deutsch"
        level: Muttersprache
    }
    sprache englisch {
        bezeichnung: "Englisch"
        level: Verhandlungssicher
    }
    """
    f = tmp_path / "s.profile"
    f.write_text(content, encoding="utf-8")
    model = profile_mm.model_from_file(str(f))
    sprachen = [e for e in model.elements if e.__class__.__name__ == "Sprache"]
    assert len(sprachen) == 2
    assert sprachen[0].level == "Muttersprache"


def test_sprache_invalid_level_rejected(profile_mm: Any, tmp_path: Path) -> None:
    content = """
    sprache deutsch {
        bezeichnung: "Deutsch"
        level: Fließend
    }
    """
    f = tmp_path / "s.profile"
    f.write_text(content, encoding="utf-8")
    with pytest.raises(TextXSyntaxError):
        profile_mm.model_from_file(str(f))


def test_zertifikat_parses(profile_mm: Any, tmp_path: Path) -> None:
    content = """
    zertifikat mitx_stat {
        titel: "Fundamentals of Statistics"
        aussteller: "MITx"
        jahr: 2019
    }
    """
    f = tmp_path / "z.profile"
    f.write_text(content, encoding="utf-8")
    model = profile_mm.model_from_file(str(f))
    zerts = [e for e in model.elements if e.__class__.__name__ == "Zertifikat"]
    assert len(zerts) == 1
    assert zerts[0].jahr == 2019


def test_werdegang_parses(profile_mm: Any, tmp_path: Path) -> None:
    content = """
    werdegang freiberuflich {
        titel: "Freiberuflicher Software Ingenieur"
        arbeitgeber: "vorgehen.de"
        periode: 2010-04 to today
        beschreibung: "Langfristige Projekte bei DAX-Konzernen und Behörden."
    }
    """
    f = tmp_path / "w.profile"
    f.write_text(content, encoding="utf-8")
    model = profile_mm.model_from_file(str(f))
    wd = [e for e in model.elements if e.__class__.__name__ == "Werdegang"]
    assert len(wd) == 1
    assert wd[0].arbeitgeber == "vorgehen.de"
    assert wd[0].end == "today"


def test_schluesselkompetenzen_all_four_categories(profile_mm: Any, tmp_path: Path) -> None:
    """G3 Migration (Phase 8b): vier Kategorien, technologie+spezialgebiet raus."""
    content = """
    schluesselkompetenzen {
        methodenkompetenz: ["MDD", "TDD"]
        fachkompetenz: ["Finanzaufsicht"]
        fuehrungkompetenz: ["Stakeholder-Management"]
        programmierparadigmen: ["Objektorientierung", "Funktional"]
    }
    """
    f = tmp_path / "sk.profile"
    f.write_text(content, encoding="utf-8")
    model = profile_mm.model_from_file(str(f))
    sk = next(e for e in model.elements if e.__class__.__name__ == "Schluesselkompetenzen")
    assert "MDD" in sk.methodenkompetenz
    assert "Funktional" in sk.programmierparadigmen
    assert "Stakeholder-Management" in sk.fuehrungkompetenz


def test_auftraggeber_extern_optional(profile_mm: Any, tmp_path: Path) -> None:
    """Auftraggeber kann optional einen extern: Sektor-Begriff haben."""
    content = """
    auftraggeber Anonym {
        label: "Echter Firmenname GmbH"
        location: "Frankfurt"
        extern: "Finanzdienstleister"
    }
    auftraggeber OhneExtern {
        label: "Firma B"
    }
    """
    f = tmp_path / "a.profile"
    f.write_text(content, encoding="utf-8")
    model = profile_mm.model_from_file(str(f))
    auftraggeber = [e for e in model.elements if e.__class__.__name__ == "Auftraggeber"]
    assert len(auftraggeber) == 2
    a1 = next(a for a in auftraggeber if a.name == "Anonym")
    a2 = next(a for a in auftraggeber if a.name == "OhneExtern")
    assert a1.extern == "Finanzdienstleister"
    assert not a2.extern  # leer/None bei nicht-gesetztem optionalen Feld


def test_schluesselkompetenzen_all_categories_optional(profile_mm: Any, tmp_path: Path) -> None:
    """Leere Schluesselkompetenzen sind erlaubt — alle Felder optional."""
    content = """
    schluesselkompetenzen {
    }
    """
    f = tmp_path / "sk_empty.profile"
    f.write_text(content, encoding="utf-8")
    model = profile_mm.model_from_file(str(f))
    sk = next(e for e in model.elements if e.__class__.__name__ == "Schluesselkompetenzen")
    assert sk.methodenkompetenz == []
    assert sk.fachkompetenz == []
    assert sk.fuehrungkompetenz == []
    assert sk.programmierparadigmen == []
