# AUTO-GENERATED -- nicht manuell bearbeiten.
# Quelle: grammar/{profile.tx, requirements.tx, knowledge.tx, auswahl.tx}  ->  codegen/codegen.py
from __future__ import annotations

from pydantic import BaseModel


class PersonResponse(BaseModel):
    name: str = ""
    title: str = ""
    qualifikation: str = ""
    foto: str = ""
    contact: KontaktResponse
    kurzprofil: str = ""
    persoenlicheDaten: PersoenlicheDatenResponse | None = None


class PersoenlicheDatenResponse(BaseModel):
    geburtsdatum: str = ""
    geburtsort: str = ""
    staatsangehoerigkeit: str = ""
    familienstand: str = ""
    kinder: str = ""


class KontaktResponse(BaseModel):
    email: str = ""
    phone: str = ""
    festnetz: str = ""
    strasse: str = ""
    plz_ort: str = ""
    location: str = ""
    website: str = ""
    linkedin: str = ""
    github: str = ""


class BrancheResponse(BaseModel):
    name: str = ""
    label: str = ""


class AuftraggeberResponse(BaseModel):
    name: str = ""
    label: str = ""
    location: str = ""
    extern: str = ""
    interna: str = ""


class ProjekterfahrungResponse(BaseModel):
    name: str = ""
    title: str = ""
    auftraggeber: AuftraggeberResponse
    branche: BrancheResponse
    start: str = ""
    end: str = ""
    rolle: str = ""
    uses: list[WissensgebietResponse] = []
    keywords: list[str] = []
    description: str = ""
    achievements: list[str] = []


class AusbildungResponse(BaseModel):
    name: str = ""
    title: str = ""
    institution: str = ""
    start: str = ""
    end: str = ""
    abschluss: str = ""


class SpracheResponse(BaseModel):
    name: str = ""
    bezeichnung: str = ""
    level: str = ""


class ZertifikatResponse(BaseModel):
    name: str = ""
    titel: str = ""
    aussteller: str = ""
    jahr: int
    url: str = ""


class WerdegangResponse(BaseModel):
    name: str = ""
    titel: str = ""
    arbeitgeber: str = ""
    start: str = ""
    end: str = ""
    beschreibung: str = ""


class SchluesselkompetenzenResponse(BaseModel):
    methodenkompetenz: list[str] = []
    fachkompetenz: list[str] = []
    fuehrungkompetenz: list[str] = []
    programmierparadigmen: list[str] = []


class WissenschaftlichesInteresseResponse(BaseModel):
    name: str = ""
    stichwort: str = ""


class WissensgebietResponse(BaseModel):
    name: str = ""
    titel: str = ""
    reihenfolge: int
    architekturstil: str = ""
    kategorien: list[SubkategorieResponse] = []


class SubkategorieResponse(BaseModel):
    typ: str = ""
    items: list[str] = []


class PublikationResponse(BaseModel):
    name: str = ""
    titel: str = ""
    jahr: int
    typ: str = ""
    beschreibung: str = ""
    url: str = ""


class AnforderungenResponse(BaseModel):
    name: str = ""
    rolle: str = ""
    zielgruppe: str = ""
    branchen: list[str] = []
    must_have: list[str] = []
    nice_to_have: list[str] = []
    keywords: list[str] = []
    context: str = ""
    expires: str = ""


class TechnologyResponse(BaseModel):
    name: str = ""
    category: str = ""
    aliases: list[str] = []
    sfia_levels: list[SfiaLevelResponse] = []


class SfiaLevelResponse(BaseModel):
    years: int
    level: int


class TechnologyRelationResponse(BaseModel):
    name: str = ""
    source: TechnologyResponse
    kind: str = ""
    targets: list[str] = []


class RoleProfileResponse(BaseModel):
    name: str = ""
    title: str = ""
    sfia_level: int
    sfia_min: int | None = None
    sfia_max: int | None = None
    description: str = ""
    competencies: list[CompetencyAreaResponse] = []
    abgrenzung: list[str] = []


class CompetencyAreaResponse(BaseModel):
    area: str = ""
    erwartet: list[str] = []
    wuenschenswert: list[str] = []


class PreferenceResponse(BaseModel):
    name: str = ""
    topic: str = ""
    prefer: str = ""
    over: str = ""
    reason: str = ""


class WarnRuleResponse(BaseModel):
    name: str = ""
    indicators: list[str] = []
    reason: str = ""


class BoostRuleResponse(BaseModel):
    name: str = ""
    indicators: list[str] = []
    reason: str = ""


class DeprioritizeRuleResponse(BaseModel):
    name: str = ""
    indicators: list[str] = []
    reason: str = ""


class ProjektauswahlResponse(BaseModel):
    name: str = ""
    kurzprofil: str = ""
    eintraege: list[AuswahleintragResponse] = []


class AuswahleintragResponse(BaseModel):
    projekt: str = ""
    darstellung: str = ""
    beschreibung: str = ""
