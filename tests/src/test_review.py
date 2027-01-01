"""Tests für Review und Feintuning. Die Claude API ist durchgehend ersetzt."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any
from unittest.mock import patch

import networkx as nx
import pytest

from src.data_loader import Anforderungen, Profil, load_profile
from src.feintuning_dialog import fuehre_feintuning
from src.generators.word import _build_context
from src.graph_builder import build_graph
from src.knowledge_loader import default_knowledge_base
from src.llm import LlmAntwortFehler
from src.pim_to_psm import transform
from src.projektauswahl import Auswahl, Darstellung, Texte, wende_an
from src.review import (
    Aenderung,
    Art,
    Review,
    analysiere_stichworte,
    auftraggeber_im_klartext,
    bericht,
    profil_text,
    pruefe_profil,
    unbelegte_techniken,
)

pytestmark = pytest.mark.unit

A, K, W = Darstellung.AUSFUEHRLICH, Darstellung.GEKUERZT, Darstellung.WEGLASSEN
KB = default_knowledge_base()
AUSWAHL: Auswahl = {"Geheimname_1": A, "Geheimname_2": K, "Geheimname_3": W}

PROFILE = """
branche IT { label: "IT" }
auftraggeber Geheim { label: "Geheim AG" extern: "Industriekonzern" }
auftraggeber Offen { label: "Offen GmbH" }
wissensgebiet wg { titel: "Java" reihenfolge: 1 Sprache: ["Java"] Plattform: ["Kubernetes"] }
person Max_Geheim { title: "Architekt" contact { email: "max@geheim.de" phone: "0151 1234567" }
    kurzprofil: "Architekt mit Java."
    persoenlicheDaten { geburtsdatum: "1980-01-01" } }
projekt Geheimname_1 { title: "Plattform" auftraggeber: Geheim branche: IT
    periode: 2022-01 to today rolle: "Architekt" uses: [wg]
    description: "Baut mit Java. Zweiter Satz." achievements: ["Schneller"] }
projekt Geheimname_2 { title: "Portal" auftraggeber: Offen branche: IT
    periode: 2020-01 to 2021-12 rolle: "Entwickler" uses: [wg]
    description: "Portal in Java. Nicht sichtbar." achievements: ["Auch nicht sichtbar"] }
projekt Geheimname_3 { title: "Altsystem" auftraggeber: Offen branche: IT
    periode: 2001-01 to 2002-12 rolle: "Entwickler" uses: [wg] }
"""


@pytest.fixture
def profil(tmp_path: Path) -> Profil:
    f = tmp_path / "p.profile"
    f.write_text(PROFILE, encoding="utf-8")
    return load_profile(f)


@pytest.fixture
def anf() -> Anforderungen:
    return Anforderungen(rolle="Architekt", must_have=["Java", "COBOL"], keywords=["Kubernetes"])


@pytest.fixture
def psm(profil: Profil, anf: Anforderungen) -> nx.DiGraph[str]:
    return wende_an(transform(build_graph(profil), anf), AUSWAHL)


def _antwort(*vorschlaege: dict[str, str], score: Any = 6) -> str:
    return (
        "```json\n"
        + json.dumps(
            {
                "perspektiven": [
                    {"rolle": "HR", "score": score, "eindruck": "ok", "empfehlung": "Nachfragen"},
                    {"rolle": "KI", "score": 9, "eindruck": "gut", "empfehlung": "Einladen"},
                ],
                "staerken": ["Java"],
                "luecken": ["COBOL"],
                "vorschlaege": list(vorschlaege),
            }
        )
        + "\n```"
    )


def _pruefe(profil: Profil, psm: Any, anf: Anforderungen, antwort: str) -> tuple[Review, str]:
    text = profil_text(psm, profil, anf, AUSWAHL)
    stichworte = analysiere_stichworte(text, profil, anf, KB)
    with patch("src.review.complete", return_value=antwort) as complete:
        review = pruefe_profil(text, stichworte, profil, anf, AUSWAHL)
    return review, complete.call_args.args[0]


def test_profil_text_zeigt_nur_was_versendet_wird(
    profil: Profil, psm: nx.DiGraph[str], anf: Anforderungen
) -> None:
    text = profil_text(psm, profil, anf, AUSWAHL)
    assert "[P1, ausfuehrlich]" in text and "- Schneller" in text
    assert "[P2, gekuerzt]" in text and "Portal in Java." in text
    assert "icht sichtbar" not in text and "Altsystem" not in text


def test_prompt_ohne_namen_kontakt_und_persoenliche_daten(
    profil: Profil, psm: nx.DiGraph[str], anf: Anforderungen
) -> None:
    _, prompt = _pruefe(profil, psm, anf, _antwort())
    for geheim in ("Geheim", "geheim", "0151", "1980"):
        assert geheim not in prompt
    assert "Industriekonzern" in prompt
    assert "[P3] Altsystem" in prompt
    assert "{{" not in prompt


def test_auftraggeber_ohne_sektorbegriff_werden_gemeldet(profil: Profil) -> None:
    assert auftraggeber_im_klartext(profil, AUSWAHL) == ["Offen GmbH"]
    assert auftraggeber_im_klartext(profil, {**AUSWAHL, "Geheimname_2": W}) == []


def test_stichwort_analyse(profil: Profil, anf: Anforderungen) -> None:
    ergebnis = analysiere_stichworte("Java und JavaScript, java", profil, anf, KB)
    assert [(s.begriff, s.pflicht, s.anzahl, s.belegt) for s in ergebnis] == [
        ("Java", True, 2, True),
        ("COBOL", True, 0, False),
        ("Kubernetes", False, 0, True),
    ]
    text = bericht(Review.model_validate_json(_antwort()[8:-4]), ergebnis)
    assert "7.5 von 10" in text and "im Profil aber belegt" in text


def test_vorschlaege_werden_zugeordnet_und_unbrauchbare_entfernt(
    profil: Profil, psm: nx.DiGraph[str], anf: Anforderungen
) -> None:
    review, _ = _pruefe(
        profil,
        psm,
        anf,
        _antwort(
            {"art": "beschreibung", "projekt": "P2", "text": "Neu\n  mit Umbruch."},
            {"art": "darstellung", "projekt": "P3", "text": "gekuerzt"},
            {"art": "kurzprofil", "text": "Neu."},
            {"art": "beschreibung", "projekt": "P9", "text": "unbekannt"},
            {"art": "darstellung", "projekt": "P1", "text": "riesig"},
            {"art": "kurzprofil", "text": "  "},
        ),
    )
    assert [(v.art, v.projekt, v.text) for v in review.vorschlaege] == [
        (Art.BESCHREIBUNG, "Geheimname_2", "Neu mit Umbruch."),
        (Art.DARSTELLUNG, "Geheimname_3", "gekuerzt"),
        (Art.KURZPROFIL, "", "Neu."),
    ]


@pytest.mark.parametrize("antwort", ["kein JSON", "{}", _antwort(score=11), _antwort({"art": "x"})])
def test_unerwartete_antwort_wird_gemeldet(
    profil: Profil, psm: nx.DiGraph[str], anf: Anforderungen, antwort: str
) -> None:
    with pytest.raises(LlmAntwortFehler, match="Format"):
        _pruefe(profil, psm, anf, antwort)


def test_unbelegte_techniken(profil: Profil) -> None:
    assert unbelegte_techniken("Architekt mit Java und Python", profil, KB) == ["Python"]


# ─── Feintuning ────────────────────────────────────────────────────────────

KURZ = Aenderung(art=Art.KURZPROFIL, text="Neues Kurzprofil mit Python.", grund="klarer")
BESCHR = Aenderung(art=Art.BESCHREIBUNG, projekt="Geheimname_1", text="Neue Beschreibung.")
ZURUECK = Aenderung(art=Art.DARSTELLUNG, projekt="Geheimname_3", text="gekuerzt")


def _eingaben(*zeilen: str) -> Callable[[str], str]:
    it = iter(zeilen)

    def lies(_: str) -> str:
        try:
            return next(it)
        except StopIteration:
            raise EOFError from None

    return lies


def _tune(
    profil: Profil, *zeilen: str, auswahl: Auswahl = AUSWAHL, v: list[Aenderung] | None = None
) -> tuple[tuple[Auswahl, Texte] | None, str]:
    log: list[str] = []
    v = v or [KURZ, BESCHR, ZURUECK]
    ergebnis = fuehre_feintuning(v, profil, auswahl, Texte(), KB, _eingaben(*zeilen), log.append)
    return ergebnis, "\n".join(log)


def test_feintuning_uebernehmen(profil: Profil) -> None:
    ergebnis, text = _tune(profil, "j", "J", "j")
    assert ergebnis == (
        {**AUSWAHL, "Geheimname_3": K},
        Texte(KURZ.text, {"Geheimname_1": BESCHR.text}),
    )
    assert "Bisher: Architekt mit Java." in text
    assert "nicht belegt: Python" in text


def test_feintuning_verwerfen_ist_standard(profil: Profil) -> None:
    assert _tune(profil, "", "n", "")[0] == (AUSWAHL, Texte())


def test_feintuning_eigener_text(profil: Profil) -> None:
    ergebnis, _ = _tune(profil, "b", "", "?", "b", "Mein  Text.", "n", "n")
    assert ergebnis is not None and ergebnis[1] == Texte("Mein Text.")


def test_feintuning_abbruch(profil: Profil) -> None:
    assert _tune(profil, "j", "q")[0] is None
    assert _tune(profil, "j")[0] is None


def test_feintuning_letztes_projekt_bleibt(profil: Profil) -> None:
    nur_eins: Auswahl = {"Geheimname_1": A, "Geheimname_2": W, "Geheimname_3": W}
    weg = Aenderung(art=Art.DARSTELLUNG, projekt="Geheimname_1", text="weglassen")
    ergebnis, text = _tune(profil, "j", auswahl=nur_eins, v=[weg])
    assert ergebnis == (nur_eins, Texte())
    assert "Mindestens ein Projekt" in text


def test_angepasste_texte_erscheinen_nur_im_zuschnitt(
    profil: Profil, psm: nx.DiGraph[str], anf: Anforderungen
) -> None:
    texte = Texte("Kurz neu.", {"Geheimname_1": "Projekt neu."})
    ctx = _build_context(wende_an(psm, AUSWAHL, texte), profil, anf)
    assert ctx["kurzprofil_saetze"] == ["Kurz neu."]
    assert ctx["projekte"][0]["description"] == "Projekt neu."
    assert _build_context(psm, profil, anf)["kurzprofil_saetze"] == ["Architekt mit Java."]
    assert profil.projekte[0].description.startswith("Baut mit Java")
