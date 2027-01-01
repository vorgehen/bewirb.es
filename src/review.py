"""Review — prüft das zugeschnittene Profil vor dem Versand aus Sicht der Empfänger.

Zwei Teile: eine lokale Stichwort-Analyse ohne KI und ein Aufruf der Claude API,
der aus drei Perspektiven bewertet und konkrete Änderungen vorschlägt. Über die
Vorschläge entscheidet der Profil-Inhaber im Dialog (`src/feintuning_dialog.py`).

An die API geht nur der Inhalt, den auch das Word-Profil zeigt, und zwar ohne Name,
Kontakt und persönliche Daten. Projekte tragen neutrale Kennungen (P1, P2, …), weil
die Bezeichner im Profil Auftraggeber-Namen enthalten können.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

import networkx as nx
from pydantic import BaseModel, Field, ValidationError

from src.data_loader import Anforderungen, Profil
from src.generators.word import _build_context
from src.knowledge_loader import KnowledgeBase
from src.llm import MODEL_REVIEW, LlmAntwortFehler, complete, render_prompt
from src.matching import (
    contains_term,
    extract_known_techs,
    index_for_profil,
    match_term,
    zaehle_begriff,
)
from src.projektauswahl import Auswahl, Darstellung

PROMPT = "review_profil.md"
MAX_TOKENS = 16000


class Perspektive(BaseModel):
    rolle: str
    score: int = Field(ge=1, le=10)
    eindruck: str = ""
    empfehlung: str = ""


class Art(StrEnum):
    KURZPROFIL = "kurzprofil"
    BESCHREIBUNG = "beschreibung"
    DARSTELLUNG = "darstellung"


class Aenderung(BaseModel):
    """Ein Vorschlag des Reviews. `projekt` ist nach dem Einlesen der Bezeichner im Profil."""

    art: Art
    projekt: str = ""
    text: str
    grund: str = ""


class Review(BaseModel):
    perspektiven: list[Perspektive] = Field(min_length=1)
    staerken: list[str] = []
    luecken: list[str] = []
    vorschlaege: list[Aenderung] = []

    @property
    def score(self) -> float:
        return sum(p.score for p in self.perspektiven) / len(self.perspektiven)


@dataclass(frozen=True)
class Stichwort:
    begriff: str
    pflicht: bool
    anzahl: int  # wörtliche Nennungen im zugeschnittenen Profil
    belegt: bool  # im vollständigen Profil belegt (Regel aus matching.py)


def kennungen(profil: Profil) -> dict[str, str]:
    """Neutrale Kennung → Projekt-Bezeichner, in der Reihenfolge des Profils."""
    return {f"P{i}": p.name for i, p in enumerate(profil.projekte, 1)}


def profil_text(psm: nx.DiGraph[str], profil: Profil, anf: Anforderungen, auswahl: Auswahl) -> str:
    """Der Inhalt des Word-Profils als Text, ohne Name, Kontakt und persönliche Daten."""
    ctx = _build_context(psm, profil, anf)
    gezeigt = [
        (k, auswahl.get(name, Darstellung.AUSFUEHRLICH))
        for k, name in kennungen(profil).items()
        if auswahl.get(name) != Darstellung.WEGLASSEN
    ]
    teile = [f"Titel: {ctx['person_title']}", "", "## Kurzprofil", *ctx["kurzprofil_saetze"]]
    if ctx["schluesselkompetenzen_kategorien"]:
        teile += ["", "## Schlüsselkompetenzen"]
        teile += [
            f"{kat['label']}: {', '.join(kat['eintraege'])}"
            for kat in ctx["schluesselkompetenzen_kategorien"]
        ]
    teile += ["", "## IT-Know-How"]
    teile += [f"{wg['titel']}: {wg['kategorien_str']}" for wg in ctx["wissensgebiete"]]
    teile += ["", "## Beruflicher Werdegang"]
    teile += [
        f"{w['start']}–{w['end']} {w['titel']}. {w['beschreibung']}" for w in ctx["werdegang"]
    ]
    teile += ["", "## Projekterfahrung"]
    for (kennung, darstellung), p in zip(gezeigt, ctx["projekte"], strict=True):
        teile += [
            f"[{kennung}, {darstellung.value}] {p['start']}–{p['end']} {p['title']} "
            f"({p['auftraggeber_label']}, {p['rolle']})",
            p["description"],
        ]
        if darstellung == Darstellung.AUSFUEHRLICH:
            name = kennungen(profil)[kennung]
            projekt = next(x for x in profil.projekte if x.name == name)
            teile += [f"- {a}" for a in projekt.achievements]
    teile += ["", "## Ausbildung und Fortbildung"]
    teile += [f"{a['periode']} {a['title']}, {a['abschluss']}" for a in ctx["ausbildungen"]]
    teile += [f"{z['jahr']} {z['titel']} ({z['aussteller']})" for z in ctx["zertifikate"]]
    teile += ["", "## Sprachen", *(f"{s['bezeichnung']}: {s['level']}" for s in ctx["sprachen"])]
    return "\n".join(teile)


def weggelassene_text(profil: Profil, auswahl: Auswahl) -> str:
    projekte = {p.name: p for p in profil.projekte}
    return "\n".join(
        f"- [{k}] {projekte[name].title} ({projekte[name].rolle})"
        for k, name in kennungen(profil).items()
        if auswahl.get(name) == Darstellung.WEGLASSEN
    )


def auftraggeber_im_klartext(profil: Profil, auswahl: Auswahl) -> list[str]:
    """Gezeigte Auftraggeber ohne Sektor-Begriff (`extern`): Ihr Name stünde im Profil."""
    return list(
        dict.fromkeys(
            p.auftraggeber.label or p.auftraggeber.name
            for p in profil.projekte
            if not p.auftraggeber.extern and auswahl.get(p.name) != Darstellung.WEGLASSEN
        )
    )


def analysiere_stichworte(
    text: str, profil: Profil, anf: Anforderungen, kb: KnowledgeBase
) -> list[Stichwort]:
    """Zählt die Begriffe der Ausschreibung im zugeschnittenen Profil."""
    index = index_for_profil(profil, kb)
    ergebnis: dict[str, Stichwort] = {}
    for begriffe, pflicht in ((anf.must_have, True), (anf.nice_to_have + anf.keywords, False)):
        for b in begriffe:
            if b.lower() in ergebnis:
                continue
            belegt = match_term(b, index, kb).matched or contains_term(b, index.full_text)
            ergebnis[b.lower()] = Stichwort(b, pflicht, zaehle_begriff(b, text.lower()), belegt)
    return list(ergebnis.values())


def stichworte_text(stichworte: list[Stichwort]) -> str:
    zeilen = []
    for s in stichworte:
        art = "Pflicht" if s.pflicht else "Wunsch"
        if s.anzahl:
            stand = f"{s.anzahl}x genannt"
        elif s.belegt:
            stand = "nicht wörtlich genannt, im Profil aber belegt"
        else:
            stand = "nicht genannt, nicht belegt"
        zeilen.append(f"- {s.begriff} ({art}): {stand}")
    return "\n".join(zeilen) or "(keine Begriffe in den Anforderungen)"


def _anforderungen_text(anf: Anforderungen) -> str:
    zeilen = [f"Rolle: {anf.rolle}"]
    for label, werte in (
        ("Branchen", anf.branchen),
        ("Pflicht", anf.must_have),
        ("Wunsch", anf.nice_to_have),
        ("Stichworte", anf.keywords),
    ):
        if werte:
            zeilen.append(f"{label}: {', '.join(werte)}")
    if anf.context:
        zeilen.append(f"Kontext: {anf.context}")
    return "\n".join(zeilen)


def _parse(antwort: str, profil: Profil) -> Review:
    match = re.search(r"\{.*\}", antwort, re.DOTALL)
    try:
        daten: Any = json.loads(match.group() if match else antwort)
        review = Review.model_validate(daten)
    except (json.JSONDecodeError, ValidationError) as e:
        raise LlmAntwortFehler(f"Das Review hat nicht das erwartete Format: {e}") from e

    zuordnung = kennungen(profil)
    brauchbar = []
    for v in review.vorschlaege:
        text = " ".join(v.text.split())
        projekt = zuordnung.get(v.projekt, "")
        if v.art != Art.KURZPROFIL and not projekt:
            continue
        if not text or (v.art == Art.DARSTELLUNG and text not in set(Darstellung)):
            continue
        projekt = "" if v.art == Art.KURZPROFIL else projekt
        brauchbar.append(v.model_copy(update={"text": text, "projekt": projekt}))
    return review.model_copy(update={"vorschlaege": brauchbar})


def pruefe_profil(
    text: str,
    stichworte: list[Stichwort],
    profil: Profil,
    anf: Anforderungen,
    auswahl: Auswahl,
) -> Review:
    """Lässt das zugeschnittene Profil über die Claude API bewerten."""
    prompt = render_prompt(
        PROMPT,
        {
            "anforderungen": _anforderungen_text(anf),
            "profil": text,
            "weggelassen": weggelassene_text(profil, auswahl) or "(keine)",
            "stichworte": stichworte_text(stichworte),
        },
    )
    return _parse(complete(prompt, model=MODEL_REVIEW, max_tokens=MAX_TOKENS), profil)


def unbelegte_techniken(text: str, profil: Profil, kb: KnowledgeBase) -> list[str]:
    """Technologien, die `text` nennt, das Profil aber nirgends belegt."""
    index = index_for_profil(profil, kb)
    return [t for t in extract_known_techs(text, kb) if not match_term(t, index, kb).matched]


def bericht(review: Review, stichworte: list[Stichwort]) -> str:
    """Das Review als Markdown, für Terminal und Datei."""
    zeilen = [f"# Review: {review.score:.1f} von 10", ""]
    for p in review.perspektiven:
        zeilen.append(f"- **{p.rolle}: {p.score}/10, {p.empfehlung}.** {p.eindruck}")
    for titel, punkte in (("Stärken", review.staerken), ("Lücken", review.luecken)):
        if punkte:
            zeilen += ["", f"## {titel}", "", *(f"- {x}" for x in punkte)]
    zeilen += ["", "## Stichworte der Ausschreibung", "", stichworte_text(stichworte), ""]
    return "\n".join(zeilen)
