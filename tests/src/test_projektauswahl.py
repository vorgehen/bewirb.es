from __future__ import annotations

from datetime import date
from pathlib import Path

import networkx as nx
import pytest

from src.data_loader import Anforderungen, Profil, load_profile, load_requirements
from src.dsl_writer import DslValidationError, metamodel
from src.generators.markdown import generate_markdown
from src.generators.word import _build_context
from src.graph_builder import build_graph
from src.pim_to_psm import transform
from src.projektauswahl import (
    Darstellung,
    Texte,
    auswahl_aus,
    auswahl_pfad,
    lade_auswahl,
    projekte_im_profil,
    schlage_vor,
    schreibe_auswahl,
    vereine,
    wende_an,
)

pytestmark = pytest.mark.unit

A, K, W = Darstellung.AUSFUEHRLICH, Darstellung.GEKUERZT, Darstellung.WEGLASSEN
EXAMPLE = Path(__file__).parent.parent.parent / "data" / "example"
STICHTAG = date(2026, 6, 1)

PROFILE = """
branche IT { label: "IT" }
branche Bank { label: "Bankwesen" }
auftraggeber X { label: "X" }
wissensgebiet wg_java { titel: "Java" reihenfolge: 1 Sprache: ["Java"] Framework: ["Spring"] }
wissensgebiet wg_py { titel: "Python" reihenfolge: 2 Sprache: ["Python"] }
person P { title: "Dev" contact { email: "x@x.de" } }
projekt Voll { title: "Voll" auftraggeber: X branche: Bank periode: 2010-01 to 2012-12
    rolle: "Dev" uses: [wg_java] description: "Erster Satz. Zweiter Satz."
    achievements: ["Ergebnis Voll"] }
projekt Schwach { title: "Schwach" auftraggeber: X branche: Bank periode: 2011-01 to 2012-12
    rolle: "Dev" uses: [wg_py] description: "Erster Satz, z. B. dieser. Zweiter Satz."
    achievements: ["Ergebnis Schwach"] }
projekt Neu { title: "Neu" auftraggeber: X branche: IT periode: 2024-01 to today
    rolle: "Dev" uses: [wg_py] }
projekt Alt { title: "Alt" auftraggeber: X branche: IT periode: 2008-01 to 2009-12
    rolle: "Dev" uses: [wg_py] }
"""


@pytest.fixture
def profil(tmp_path: Path) -> Profil:
    f = tmp_path / "p.profile"
    f.write_text(PROFILE, encoding="utf-8")
    return load_profile(f)


@pytest.fixture
def anf() -> Anforderungen:
    return Anforderungen(rolle="Dev", must_have=["Java", "Spring"], branchen=["Bank"])


@pytest.fixture
def psm(profil: Profil, anf: Anforderungen) -> nx.DiGraph[str]:
    return transform(build_graph(profil), anf)


def test_vorschlag_staffelt_nach_relevanz_und_alter(psm: nx.DiGraph[str], profil: Profil) -> None:
    vorschlaege = schlage_vor(psm, profil, STICHTAG)
    assert auswahl_aus(vorschlaege) == {"Voll": A, "Schwach": K, "Neu": K, "Alt": W}
    gruende = {v.projekt.name: v.grund for v in vorschlaege}
    assert "Pflicht: Java, Spring" in gruende["Voll"]
    assert "Branche passt" in gruende["Schwach"]
    assert "Lücke" in gruende["Neu"]


def test_vorschlag_grenze_genau_fuenf_jahre(profil: Profil, psm: nx.DiGraph[str]) -> None:
    genau = auswahl_aus(schlage_vor(psm, profil, date(2014, 12, 31)))
    danach = auswahl_aus(schlage_vor(psm, profil, date(2015, 1, 1)))
    assert (genau["Alt"], danach["Alt"]) == (K, W)


def test_vorschlag_ohne_belegte_anforderung_zeigt_alle(profil: Profil) -> None:
    psm = transform(build_graph(profil), Anforderungen(must_have=["COBOL"], branchen=["Bank"]))
    assert set(auswahl_aus(schlage_vor(psm, profil, STICHTAG)).values()) == {A}


def test_gegensaetzliche_ausschreibungen_ergeben_verschiedene_profile(profil: Profil) -> None:
    texte = []
    for must in ("Java", "Python"):
        anf = Anforderungen(rolle="Dev", must_have=[must])
        psm = transform(build_graph(profil), anf)
        psm = wende_an(psm, auswahl_aus(schlage_vor(psm, profil, STICHTAG)))
        texte.append([p["title"] for p in _build_context(psm, profil, anf)["projekte"]])
    assert texte == [["Voll", "Neu"], ["Schwach", "Neu", "Alt"]]


def test_projekte_im_profil_kuerzt_und_laesst_weg(psm: nx.DiGraph[str], profil: Profil) -> None:
    psm2 = wende_an(psm, {"Voll": W, "Schwach": K, "Neu": A})
    result = {p.name: p for p, _ in projekte_im_profil(psm2, profil)}
    # Alt hat keinen Eintrag und bleibt ausführlich.
    assert list(result) == ["Schwach", "Neu", "Alt"]
    assert result["Schwach"].description == "Erster Satz, z. B. dieser."
    assert result["Schwach"].achievements == []
    # Das Profil selbst bleibt unverändert, ebenso das ursprüngliche PSM.
    assert profil.projekte[1].achievements == ["Ergebnis Schwach"]
    assert len(projekte_im_profil(psm, profil)) == 4


def test_beide_generatoren_folgen_der_auswahl(
    psm: nx.DiGraph[str], profil: Profil, anf: Anforderungen
) -> None:
    psm = wende_an(psm, {"Voll": A, "Schwach": K, "Neu": W, "Alt": W})
    md = generate_markdown(psm, profil, anf)
    assert "Ergebnis Voll" in md and "### Schwach" in md
    assert "Ergebnis Schwach" not in md and "### Neu" not in md
    projekte = _build_context(psm, profil, anf)["projekte"]
    assert [p["title"] for p in projekte] == ["Voll", "Schwach"]
    assert projekte[1]["achievements_str"] == ""


def test_auswahl_speichern_und_laden(tmp_path: Path) -> None:
    pfad = auswahl_pfad(tmp_path / "2026 Bank-Projekt.req")
    assert pfad.name == "2026 Bank-Projekt.auswahl"
    auswahl = {"B": W, "A": K, "C": A}
    schreibe_auswahl(pfad, auswahl)
    assert lade_auswahl(pfad) == (auswahl, Texte())


def test_angepasste_texte_speichern_und_laden(tmp_path: Path) -> None:
    pfad = tmp_path / "a.auswahl"
    texte = Texte('Mit "Zitat" und \\ Backslash.', {"A": "Beschreibung: projekt B: weglassen }"})
    schreibe_auswahl(pfad, {"A": A, "B": K}, texte)
    assert lade_auswahl(pfad) == ({"A": A, "B": K}, texte)


@pytest.mark.parametrize(
    "inhalt",
    [
        "auswahl X { projekt A: vielleicht }",
        "auswahl X { projekt A: gekuerzt projekt A: weglassen }",
    ],
)
def test_ungueltige_auswahl_wird_gemeldet(tmp_path: Path, inhalt: str) -> None:
    f = tmp_path / "x.auswahl"
    f.write_text(inhalt, encoding="utf-8")
    with pytest.raises(DslValidationError, match=r"x\.auswahl"):
        lade_auswahl(f)


def test_vereine_gespeichert_vor_vorschlag(psm: nx.DiGraph[str], profil: Profil) -> None:
    auswahl, unbekannt = vereine(schlage_vor(psm, profil, STICHTAG), {"Voll": W, "Entfernt": A})
    assert auswahl == {"Voll": W, "Schwach": K, "Neu": K, "Alt": W}
    assert unbekannt == ["Entfernt"]


def test_darstellung_entspricht_der_grammatik() -> None:
    mm = metamodel("auswahl.tx")
    for d in Darstellung:
        model = mm.model_from_str(f"auswahl X {{ projekt A: {d.value} }}")
        assert model.eintraege[0].darstellung == d.value


def test_demo_daten_ergeben_einen_vorschlag() -> None:
    profil = load_profile(EXAMPLE / "example.profile")
    psm = transform(build_graph(profil), load_requirements(EXAMPLE / "example_job.req"))
    assert schlage_vor(psm, profil)[0].darstellung == A
