"""Dialog im Terminal: Der Profil-Inhaber übernimmt oder verwirft die Vorschläge des Reviews."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace

from src.auswahl_dialog import LABEL
from src.data_loader import Profil
from src.knowledge_loader import KnowledgeBase
from src.projektauswahl import Auswahl, Darstellung, Texte
from src.review import Aenderung, Art, unbelegte_techniken

HILFE = "j = übernehmen, n oder Enter = verwerfen, b = eigenen Text eingeben, q = abbrechen"


def _bisher(v: Aenderung, profil: Profil, auswahl: Auswahl, texte: Texte) -> str:
    if v.art == Art.KURZPROFIL:
        return texte.kurzprofil or profil.person.kurzprofil
    if v.art == Art.DARSTELLUNG:
        return LABEL[auswahl.get(v.projekt, Darstellung.AUSFUEHRLICH)]
    projekt = next(p for p in profil.projekte if p.name == v.projekt)
    return texte.beschreibungen.get(v.projekt) or projekt.description


def _titel(v: Aenderung, profil: Profil) -> str:
    if v.art == Art.KURZPROFIL:
        return "Kurzprofil"
    titel = next(p.title for p in profil.projekte if p.name == v.projekt)
    return f"{'Darstellung' if v.art == Art.DARSTELLUNG else 'Beschreibung'}: {titel}"


def fuehre_feintuning(
    vorschlaege: list[Aenderung],
    profil: Profil,
    auswahl: Auswahl,
    texte: Texte,
    kb: KnowledgeBase,
    eingabe: Callable[[str], str] = input,
    ausgabe: Callable[[str], None] = print,
) -> tuple[Auswahl, Texte] | None:
    """Geht die Vorschläge einzeln durch. None, wenn der Profil-Inhaber abbricht."""
    auswahl = dict(auswahl)
    texte = replace(texte, beschreibungen=dict(texte.beschreibungen))
    if vorschlaege:
        ausgabe(f"\nFeintuning: {len(vorschlaege)} Vorschläge\n{HILFE}")
    for i, v in enumerate(vorschlaege, 1):
        ist_text = v.art != Art.DARSTELLUNG
        neu = v.text if ist_text else LABEL[Darstellung(v.text)]
        ausgabe(f"\n[{i}/{len(vorschlaege)}] {_titel(v, profil)}")
        if v.grund:
            ausgabe(f"  Grund:  {v.grund}")
        ausgabe(f"  Bisher: {_bisher(v, profil, auswahl, texte) or '(leer)'}")
        ausgabe(f"  Neu:    {neu}")
        if ist_text and (fremd := unbelegte_techniken(v.text, profil, kb)):
            ausgabe(f"  ACHTUNG, im Profil nicht belegt: {', '.join(fremd)}")

        text = v.text
        try:
            while (antwort := eingabe("> ").strip().lower()) not in ("j", "n", "", "q"):
                if antwort == "b" and ist_text:
                    if text := " ".join(eingabe("Eigener Text: ").split()):
                        break
                    text = v.text
                    ausgabe("Leerer Text, nichts geändert.")
                ausgabe(HILFE)
        except (EOFError, KeyboardInterrupt):
            return None
        if antwort == "q":
            return None
        if antwort in ("n", ""):
            continue
        if v.art == Art.KURZPROFIL:
            texte.kurzprofil = text
        elif v.art == Art.BESCHREIBUNG:
            texte.beschreibungen[v.projekt] = text
        else:
            geaendert = {**auswahl, v.projekt: Darstellung(text)}
            if all(d == Darstellung.WEGLASSEN for d in geaendert.values()):
                ausgabe("Mindestens ein Projekt muss im Profil bleiben, nicht übernommen.")
                continue
            auswahl = geaendert
    return auswahl, texte
