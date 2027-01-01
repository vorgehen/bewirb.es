"""Projektauswahl — welche Projekterfahrung wie ausführlich im Profil erscheint.

Aus der Relevanz im PSM entsteht je Projekterfahrung ein begründeter Vorschlag.
Der Profil-Inhaber kann ihn ändern (`src/auswahl_dialog.py`); seine Auswahl liegt
als `<angebot>.auswahl` neben der `.req`-Datei und hat Vorrang vor dem Vorschlag.
Dort stehen auch die im Feintuning angepassten Texte (`Texte`); das Profil selbst
bleibt unverändert. Die Generatoren lesen das Ergebnis über `projekte_im_profil`
und `kurzprofil_text`.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum
from pathlib import Path
from typing import Any

import networkx as nx
from textx.exceptions import TextXError

from src.data_loader import Profil
from src.dsl_writer import DslValidationError, dsl_id, dsl_string, metamodel, write_validated
from src.models import Projekterfahrung
from src.saetze import teile_in_saetze

GRAMMAR = "auswahl.tx"

# Ausführlich erscheint, was mindestens diesen Anteil der höchsten Relevanz erreicht.
ANTEIL_AUSFUEHRLICH = 0.5
# Jüngere Projekte ohne Bezug bleiben gekürzt stehen, damit im Verlauf keine Lücke entsteht.
JAHRE_OHNE_LUECKE = 5


class Darstellung(StrEnum):
    """Werte der Regel `Darstellung` in grammar/auswahl.tx."""

    AUSFUEHRLICH = "ausfuehrlich"
    GEKUERZT = "gekuerzt"
    WEGLASSEN = "weglassen"


@dataclass(frozen=True)
class Vorschlag:
    projekt: Projekterfahrung
    darstellung: Darstellung
    grund: str
    relevanz: int = 0


def _knoten(psm: nx.DiGraph[str], projekt: Projekterfahrung) -> dict[str, Any]:
    return dict(psm.nodes.get(f"Projekterfahrung:{projekt.name}", {}))


def _treffer_text(node: Mapping[str, Any]) -> str:
    teile = [
        f"{label}: {', '.join(node[key])}"
        for label, key in (
            ("Pflicht", "treffer_must"),
            ("Wunsch", "treffer_nice"),
            ("Stichwort", "treffer_keywords"),
        )
        if node.get(key)
    ]
    if node.get("branche_passt"):
        teile.append("Branche passt")
    return "; ".join(teile)


def _ist_aelter(projekt: Projekterfahrung, stichtag: date) -> bool:
    if not projekt.end or projekt.end == "today":
        return False
    grenze = f"{stichtag.year - JAHRE_OHNE_LUECKE:04d}-{stichtag.month:02d}"
    return projekt.end < grenze


def schlage_vor(
    psm: nx.DiGraph[str], profil: Profil, stichtag: date | None = None
) -> list[Vorschlag]:
    """Schlägt je Projekterfahrung eine Darstellung vor, in der Reihenfolge des Profils."""
    stichtag = stichtag or date.today()
    knoten = [(p, _knoten(psm, p)) for p in profil.projekte]
    # Ohne belegte Anforderung gibt es keinen Maßstab zum Zuschneiden.
    if not any(n.get("relevant") for _, n in knoten):
        grund = "kein Projekt belegt eine Anforderung, daher alle"
        return [
            Vorschlag(p, Darstellung.AUSFUEHRLICH, grund, int(n.get("relevanz", 0)))
            for p, n in knoten
        ]

    hoechste = max(int(n.get("relevanz", 0)) for _, n in knoten if n.get("relevant"))
    result: list[Vorschlag] = []
    for p, n in knoten:
        relevanz = int(n.get("relevanz", 0))
        if n.get("relevant") and relevanz >= ANTEIL_AUSFUEHRLICH * hoechste:
            darstellung, grund = Darstellung.AUSFUEHRLICH, _treffer_text(n)
        elif relevanz > 0:
            darstellung, grund = Darstellung.GEKUERZT, f"weniger Bezug ({_treffer_text(n)})"
        elif _ist_aelter(p, stichtag):
            darstellung = Darstellung.WEGLASSEN
            grund = f"kein Bezug, vor mehr als {JAHRE_OHNE_LUECKE} Jahren beendet"
        else:
            darstellung = Darstellung.GEKUERZT
            grund = "kein Bezug, aber aktuell: bleibt, damit keine Lücke entsteht"
        result.append(Vorschlag(p, darstellung, grund, relevanz))
    return result


Auswahl = dict[str, Darstellung]  # Projekt-Bezeichner → Darstellung


@dataclass
class Texte:
    """Im Feintuning angepasste Texte; sie gelten nur für eine Ausschreibung."""

    kurzprofil: str = ""
    beschreibungen: dict[str, str] = field(default_factory=dict)  # Projekt-Bezeichner → Text

    @property
    def anzahl(self) -> int:
        return bool(self.kurzprofil) + len(self.beschreibungen)


def auswahl_aus(vorschlaege: list[Vorschlag]) -> Auswahl:
    return {v.projekt.name: v.darstellung for v in vorschlaege}


def auswahl_pfad(req: Path) -> Path:
    """Die Auswahl gehört zur Ausschreibung und liegt neben deren .req-Datei."""
    return req.with_suffix(".auswahl")


def lade_auswahl(path: Path) -> tuple[Auswahl, Texte]:
    try:
        model = metamodel(GRAMMAR).model_from_file(str(path))
    except TextXError as e:
        raise DslValidationError(f"Ungültige Projektauswahl {path}: {e}") from e
    auswahl: Auswahl = {}
    texte = Texte(kurzprofil=model.kurzprofil or "")
    for eintrag in model.eintraege:
        if eintrag.projekt in auswahl:
            raise DslValidationError(f"{path}: Projekt {eintrag.projekt!r} steht mehrfach darin.")
        auswahl[eintrag.projekt] = Darstellung(eintrag.darstellung)
        if eintrag.beschreibung:
            texte.beschreibungen[eintrag.projekt] = eintrag.beschreibung
    return auswahl, texte


def schreibe_auswahl(path: Path, auswahl: Auswahl, texte: Texte | None = None) -> None:
    texte = texte or Texte()
    zeilen = [f"    kurzprofil: {dsl_string(texte.kurzprofil)}"] if texte.kurzprofil else []
    for name, d in auswahl.items():
        zeilen.append(f"    projekt {name}: {d.value}")
        if texte.beschreibungen.get(name):
            zeilen.append(f"        beschreibung: {dsl_string(texte.beschreibungen[name])}")
    content = "\n".join([f"auswahl {dsl_id(path.stem)} {{", *zeilen, "}", ""])
    write_validated(path, content, GRAMMAR)


def vereine(vorschlaege: list[Vorschlag], gespeichert: Auswahl) -> tuple[Auswahl, list[str]]:
    """Gespeicherte Auswahl vor Vorschlag. Gibt auch Einträge zurück, die das Profil nicht kennt."""
    auswahl = {
        name: gespeichert.get(name, darstellung)
        for name, darstellung in auswahl_aus(vorschlaege).items()
    }
    return auswahl, [name for name in gespeichert if name not in auswahl]


def wende_an(psm: nx.DiGraph[str], auswahl: Auswahl, texte: Texte | None = None) -> nx.DiGraph[str]:
    """Trägt Auswahl (`darstellung`) und angepasste Texte in eine Kopie des PSM ein."""
    texte = texte or Texte()
    result: nx.DiGraph[str] = psm.copy()
    for name, darstellung in auswahl.items():
        node = f"Projekterfahrung:{name}"
        if node in result:
            result.nodes[node]["darstellung"] = darstellung
            result.nodes[node]["beschreibung"] = texte.beschreibungen.get(name, "")
    for _, data in result.nodes(data=True):
        if data.get("type") == "Person":
            data["kurzprofil_angepasst"] = texte.kurzprofil
    return result


def kurzprofil_text(psm: nx.DiGraph[str], profil: Profil) -> str:
    """Das im Feintuning angepasste Kurzprofil, sonst das aus dem Profil."""
    for _, data in psm.nodes(data=True):
        if data.get("type") == "Person" and data.get("kurzprofil_angepasst"):
            return str(data["kurzprofil_angepasst"])
    return profil.person.kurzprofil


def projekte_im_profil(
    psm: nx.DiGraph[str], profil: Profil
) -> list[tuple[Projekterfahrung, dict[str, Any]]]:
    """Die zu zeigenden Projekterfahrungen mit ihren PSM-Daten, chronologisch wie im Profil.

    Gekürzt heißt: nur der erste Satz der Beschreibung, keine Ergebnisse. Ohne
    eingetragene Auswahl erscheint jedes Projekt ausführlich.
    """
    result = []
    for projekt in profil.projekte:
        node = _knoten(psm, projekt)
        darstellung = node.get("darstellung", Darstellung.AUSFUEHRLICH)
        if darstellung == Darstellung.WEGLASSEN:
            continue
        if node.get("beschreibung"):
            projekt = projekt.model_copy(update={"description": node["beschreibung"]})
        if darstellung == Darstellung.GEKUERZT:
            saetze = teile_in_saetze(projekt.description)
            projekt = projekt.model_copy(
                update={"description": saetze[0] if saetze else "", "achievements": []}
            )
        result.append((projekt, node))
    return result
