from __future__ import annotations

from pathlib import Path
from typing import Any

from pydantic import BaseModel

from src.dsl_writer import metamodel
from src.models import (
    Anforderungen,
    Auftraggeber,
    Ausbildung,
    Branche,
    Kontakt,
    PersoenlicheDaten,
    Person,
    Projekterfahrung,
    Publikation,
    Schluesselkompetenzen,
    Sprache,
    Subkategorie,
    Werdegang,
    WissenschaftlichesInteresse,
    Wissensgebiet,
    Zertifikat,
)

GRAMMAR_DIR = Path(__file__).parent.parent / "grammar"

# `Anforderungen` wird aus requirements.tx generiert und hier für Aufrufer re-exportiert.
__all__ = ["Anforderungen", "Profil", "load_profile", "load_requirements"]


class Profil(BaseModel):
    person: Person
    projekte: list[Projekterfahrung] = []
    ausbildungen: list[Ausbildung] = []
    branchen: list[Branche] = []
    auftraggeber_liste: list[Auftraggeber] = []
    sprachen: list[Sprache] = []
    zertifikate: list[Zertifikat] = []
    werdegang: list[Werdegang] = []
    schluesselkompetenzen: Schluesselkompetenzen | None = None
    wissenschaftliche_interessen: list[WissenschaftlichesInteresse] = []
    wissensgebiete: list[Wissensgebiet] = []
    publikationen: list[Publikation] = []


def _pruefe_zeitraum(art: str, name: str, start: str, end: str) -> None:
    """Meldet unmögliche Monate und ein Ende vor dem Beginn mit Namen des Eintrags."""
    for wert in (start, end):
        if wert and wert != "today" and not 1 <= int(wert[5:7]) <= 12:
            raise ValueError(f"{art} {name!r}: {wert!r} ist kein gültiger Monat (JJJJ-MM).")
    if start and end and end != "today" and end < start:
        raise ValueError(f"{art} {name!r}: Ende {end} liegt vor dem Beginn {start}.")


def _einmalig(art: str, name: str, vorhandene: dict[str, Any]) -> None:
    if name in vorhandene:
        raise ValueError(f"{art} {name!r} ist in der Profil-Datei mehrfach definiert.")


def _resolve_foto(foto: str | None, profile_dir: Path) -> str:
    """Löst einen relativen Foto-Pfad gegen das Verzeichnis der .profile-Datei auf."""
    if not foto:
        return ""
    p = Path(foto)
    return str(p if p.is_absolute() else (profile_dir / p).resolve())


def _to_person(obj: Any, profile_dir: Path) -> Person:
    c = obj.contact
    pd_obj = obj.persoenlicheDaten
    persoenliche_daten: PersoenlicheDaten | None = None
    if pd_obj is not None:
        persoenliche_daten = PersoenlicheDaten(
            geburtsdatum=pd_obj.geburtsdatum or "",
            geburtsort=pd_obj.geburtsort or "",
            staatsangehoerigkeit=pd_obj.staatsangehoerigkeit or "",
            familienstand=pd_obj.familienstand or "",
            kinder=pd_obj.kinder or "",
        )
    return Person(
        name=obj.name or "",
        title=obj.title or "",
        qualifikation=obj.qualifikation or "",
        foto=_resolve_foto(obj.foto, profile_dir),
        contact=Kontakt(
            email=c.email or "",
            phone=c.phone or "",
            festnetz=c.festnetz or "",
            strasse=c.strasse or "",
            plz_ort=c.plz_ort or "",
            location=c.location or "",
            website=c.website or "",
            linkedin=c.linkedin or "",
            github=c.github or "",
        ),
        kurzprofil=obj.kurzprofil or "",
        persoenlicheDaten=persoenliche_daten,
    )


def _to_sprache(obj: Any) -> Sprache:
    return Sprache(
        name=obj.name or "",
        bezeichnung=obj.bezeichnung or "",
        level=obj.level or "",
    )


def _to_publikation(obj: Any) -> Publikation:
    return Publikation(
        name=obj.name or "",
        titel=obj.titel or "",
        jahr=obj.jahr or 0,
        typ=obj.typ or "",
        beschreibung=obj.beschreibung or "",
        url=obj.url or "",
    )


def _to_zertifikat(obj: Any) -> Zertifikat:
    return Zertifikat(
        name=obj.name or "",
        titel=obj.titel or "",
        aussteller=obj.aussteller or "",
        jahr=obj.jahr or 0,
        url=obj.url or "",
    )


def _to_werdegang(obj: Any) -> Werdegang:
    return Werdegang(
        name=obj.name or "",
        titel=obj.titel or "",
        arbeitgeber=obj.arbeitgeber or "",
        start=obj.start or "",
        end=obj.end or "",
        beschreibung=obj.beschreibung or "",
    )


def _to_schluesselkompetenzen(obj: Any) -> Schluesselkompetenzen:
    return Schluesselkompetenzen(
        methodenkompetenz=list(obj.methodenkompetenz),
        fachkompetenz=list(obj.fachkompetenz),
        fuehrungkompetenz=list(obj.fuehrungkompetenz),
        programmierparadigmen=list(obj.programmierparadigmen),
    )


def _to_wissenschaftliches_interesse(obj: Any) -> WissenschaftlichesInteresse:
    return WissenschaftlichesInteresse(
        name=obj.name or "",
        stichwort=obj.stichwort or "",
    )


def _to_subkategorie(obj: Any) -> Subkategorie:
    return Subkategorie(
        typ=obj.typ or "",
        items=list(obj.items),
    )


def _to_wissensgebiet(obj: Any) -> Wissensgebiet:
    return Wissensgebiet(
        name=obj.name or "",
        titel=obj.titel or "",
        reihenfolge=obj.reihenfolge,
        architekturstil=obj.architekturstil or "",
        kategorien=[_to_subkategorie(s) for s in obj.kategorien],
    )


def _to_branche(obj: Any) -> Branche:
    return Branche(name=obj.name or "", label=obj.label or "")


def _to_auftraggeber(obj: Any) -> Auftraggeber:
    return Auftraggeber(
        name=obj.name or "",
        label=obj.label or "",
        location=obj.location or "",
        extern=obj.extern or "",
        interna=obj.interna or "",
    )


def _to_projekterfahrung(
    obj: Any,
    branchen_map: dict[str, Branche],
    auftraggeber_map: dict[str, Auftraggeber],
    wg_map: dict[str, Wissensgebiet],
) -> Projekterfahrung:
    return Projekterfahrung(
        name=obj.name or "",
        title=obj.title or "",
        auftraggeber=auftraggeber_map[obj.auftraggeber.name],
        branche=branchen_map[obj.branche.name],
        start=obj.start or "",
        end=obj.end or "",
        rolle=obj.rolle or "",
        uses=[wg_map[w.name] for w in obj.uses],
        keywords=list(obj.keywords),
        description=obj.description or "",
        achievements=list(obj.achievements),
    )


def _to_ausbildung(obj: Any) -> Ausbildung:
    return Ausbildung(
        name=obj.name or "",
        title=obj.title or "",
        institution=obj.institution or "",
        start=obj.start or "",
        end=obj.end or "",
        abschluss=obj.abschluss or "",
    )


def load_profile(path: Path) -> Profil:
    if not path.exists():
        raise FileNotFoundError(f"Profil-Datei nicht gefunden: {path}")

    model = metamodel("profile.tx").model_from_file(str(path))

    branchen_map: dict[str, Branche] = {}
    auftraggeber_map: dict[str, Auftraggeber] = {}
    wg_map: dict[str, Wissensgebiet] = {}
    person: Person | None = None
    ausbildungen: list[Ausbildung] = []
    sprachen: list[Sprache] = []
    zertifikate: list[Zertifikat] = []
    werdegang: list[Werdegang] = []
    schluesselkompetenzen: Schluesselkompetenzen | None = None
    wissenschaftliche_interessen: list[WissenschaftlichesInteresse] = []
    publikationen: list[Publikation] = []

    for elem in model.elements:
        cls_name = elem.__class__.__name__
        if cls_name == "Branche":
            b = _to_branche(elem)
            _einmalig("Branche", b.name, branchen_map)
            branchen_map[b.name] = b
        elif cls_name == "Auftraggeber":
            a = _to_auftraggeber(elem)
            _einmalig("Auftraggeber", a.name, auftraggeber_map)
            auftraggeber_map[a.name] = a
        elif cls_name == "Person":
            if person is not None:
                raise ValueError(f"Mehr als eine Person in Profil-Datei: {path}")
            person = _to_person(elem, path.resolve().parent)
        elif cls_name == "Ausbildung":
            ausbildungen.append(_to_ausbildung(elem))
        elif cls_name == "Sprache":
            sprachen.append(_to_sprache(elem))
        elif cls_name == "Zertifikat":
            zertifikate.append(_to_zertifikat(elem))
        elif cls_name == "Werdegang":
            werdegang.append(_to_werdegang(elem))
        elif cls_name == "Schluesselkompetenzen":
            if schluesselkompetenzen is not None:
                raise ValueError(f"Mehr als ein Block schluesselkompetenzen in: {path}")
            schluesselkompetenzen = _to_schluesselkompetenzen(elem)
        elif cls_name == "WissenschaftlichesInteresse":
            wissenschaftliche_interessen.append(_to_wissenschaftliches_interesse(elem))
        elif cls_name == "Publikation":
            publikationen.append(_to_publikation(elem))
        elif cls_name == "Wissensgebiet":
            wg = _to_wissensgebiet(elem)
            _einmalig("Wissensgebiet", wg.name, wg_map)
            wg_map[wg.name] = wg

    wissensgebiete = sorted(wg_map.values(), key=lambda w: w.reihenfolge)

    projekte: list[Projekterfahrung] = [
        _to_projekterfahrung(elem, branchen_map, auftraggeber_map, wg_map)
        for elem in model.elements
        if elem.__class__.__name__ == "Projekterfahrung"
    ]

    projekt_namen: dict[str, Any] = {}
    for projekt in projekte:
        _einmalig("Projekt", projekt.name, projekt_namen)
        projekt_namen[projekt.name] = projekt
        _pruefe_zeitraum("Projekt", projekt.name, projekt.start, projekt.end)
    for ausbildung in ausbildungen:
        _pruefe_zeitraum("Ausbildung", ausbildung.name, ausbildung.start, ausbildung.end)
    for station in werdegang:
        _pruefe_zeitraum("Werdegang", station.name, station.start, station.end)

    if person is None:
        raise ValueError(f"Keine Person in Profil-Datei gefunden: {path}")

    return Profil(
        person=person,
        projekte=projekte,
        ausbildungen=ausbildungen,
        branchen=list(branchen_map.values()),
        auftraggeber_liste=list(auftraggeber_map.values()),
        sprachen=sprachen,
        zertifikate=zertifikate,
        werdegang=werdegang,
        schluesselkompetenzen=schluesselkompetenzen,
        wissenschaftliche_interessen=wissenschaftliche_interessen,
        wissensgebiete=wissensgebiete,
        publikationen=publikationen,
    )


def load_requirements(path: Path) -> Anforderungen:
    if not path.exists():
        raise FileNotFoundError(f"Anforderungs-Datei nicht gefunden: {path}")

    model = metamodel("requirements.tx").model_from_file(str(path))

    return Anforderungen(
        name=model.name or "",
        rolle=model.rolle or "",
        zielgruppe=model.zielgruppe or "",
        branchen=list(model.branchen),
        must_have=list(model.must_have),
        nice_to_have=list(model.nice_to_have),
        keywords=list(model.keywords),
        context=model.context or "",
        expires=model.expires or "",
    )
