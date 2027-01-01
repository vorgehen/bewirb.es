# Profile Generator (bewirb.es)

**Bewerbungs-Lifecycle-Tool — Profile pflegen und Bewerbungen ableiten.**

Dieses Repository ist gleichzeitig ein **Principal-Level-Architektur-Showcase**:
vollständige ARC42-Dokumentation, Architecture Decision Records und eine
[COMPETENCIES.md](COMPETENCIES.md), die die abstrahierten Kernkompetenzen hinter
dem System beschreibt.

> *Die Invarianten bleiben. Die Werkzeuge werden besser.*

**Zum Ansehen:** [Heinrich von Kleist bewirbt sich](docs/beispiel_kleist.md). Ein Profil, zwei
Ausschreibungen, einmal „bewerben“ und einmal „lassen“, jeweils mit Begründung.

---

## Was es ist

Kein Ein-Schritt-Generator, sondern ein **Lifecycle-Tool mit zwei gleichwertigen Aktivitäten**:

```
╔══════════════════════════════╗   ╔══════════════════════════════╗
║  PFLEGEN (kontinuierlich)    ║   ║  BEWERBEN (pro Angebot)      ║
║                              ║   ║                              ║
║  Import → Vervollständigen   ║   ║  Advisory → Positionieren    ║
║  Anreichern → Anonymisieren  ║   ║  Zielgruppe → Generieren     ║
╚══════════════╤═══════════════╝   ╚══════════════╤═══════════════╝
               │                                  │
               └──────────┬───────────────────────┘
                          ↓
                  .profile + Knowledge Layer
                  (gemeinsamer Zustand)
```

Beide Aktivitäten lesen und schreiben auf denselben gemeinsamen Zustand und
informieren sich gegenseitig: *Pflegen* liefert den Rohstoff, *Bewerben* zeigt
was beim Pflegen fehlt oder besser formuliert werden muss.

---

## Kernprinzipien

| Prinzip | Rolle im Projekt |
|---|---|
| **DDD** — Domain-Driven Design | Fundament: Ubiquitous Language, Bounded Contexts, Aggregates |
| **MDD** — Model-Driven Development | Vier TextX-DSLs → NetworkX-Graph → M2M/M2T-Transformationen |
| **TDD** — Test-Driven Development | Tests parallel zur Implementierung, CI bei jedem Push |

→ Ausführlich: [COMPETENCIES.md](COMPETENCIES.md)

---

## Stand & Roadmap

### M1 — Abgeschlossen
Repository, ARC42-Dokumentation, TextX-Grammatiken, Core-Pipeline
(Markdown + Word Generator, Extractor).

### M2 — Abgeschlossen (28.12.2026, Tag `m2`): Lifecycle-Tool-MVP

```
7.5 ✓ Knowledge Layer (Stufe 1, handgefertigte YAML-Daten)
7.6 ✓ Knowledge Layer als DSL (grammar/knowledge.tx, ADR-012)
8   ✓ Metamodell-Erweiterung (Persönliche Daten, Sprachen, Zertifikate,
        Werdegang, Schlüsselkompetenzen, Zielgruppe, Auftraggeber.extern)
8b  ✓ Wissensgebiete statt Technologiekompetenzen (Projekte verweisen auf
        Wissensgebiete; IT-Know-How im Word pro Gebiet), Bewerbungsfoto
9   ✓ Import-Tool (.docx → .profile DSL, scripts/import_profile.py)
10  ✓ Datenbasis vervollständigen
8a  ✓ Advisory Layer (Bewerbungsempfehlung, Portfolio-Scan)
11  ✓ KI-Anreicherung (Modi kurzprofil/projekt)
11a ✓ Anonymisierungs-Utility (Level 1, lokal und regelbasiert)
```

**Done-Kriterium erfüllt:** `advise.py --scan angebote/` rankt alle vorhandenen
Angebote, und das erste maßgeschneiderte Profil ist versendet.

Offen aus M2 (nicht blockierend): Web-Recherche für die Anreicherung,
LLM-gestützte Anonymisierung (Level 2/3), Job-Aggregator, ESCO als
Begriffsquelle, schärfere Advisory-Treffer.

Operativer Spickzettel mit allen CLI-Befehlen nach Szenarien:
**[docs/kochbuch.md](docs/kochbuch.md)**.

### M3 — Als Nächstes: Intelligence & Positioning
Umgesetzt: Projektauswahl im Dialog (ADR-015) sowie Review und Feintuning vor dem
Versand (Phase 14, ADR-016). Empfohlene weitere Reihenfolge: Agent-Ready Output (JSON-LD für AI-Recruiter-Bots) → Style Learning
aus Nutzer-Korrekturen → AI Governance als erstklassige Kompetenz im Metamodell.

### M4 — Geplant: Web-App, HTML-Output & Multi-User

**Eigene Web-Oberfläche** für den gesamten Lifecycle (Skeleton bereits unter `web/`):
- FastAPI-Backend + Monaco-Editor für direkte `.profile`/`.req`-Bearbeitung
- HTML-Generator als drittes Ausgabeformat — responsive, druckbar,
  als Profillink teilbar (zeitlich begrenzte Sichtbarkeit)
- Live-Preview während der Bearbeitung

**Multi-User-Architektur:**
- Pro-Nutzer-Datenisolation: jeder hat eigenen `.profile`, eigenen `.style`,
  eigene `corrections/`-Korrektur-Historie
- Eigene Stil-Präferenzen als portable `.style`-Datei (exportierbar, DSGVO-Portabilität)
- Opt-in Community-Pool: anonymisierte **Stil-Muster** aus Korrekturen
  (nicht Profilinhalt) fließen in einen gemeinsamen Knowledge Layer
- Strikte Trennung von persönlichem und universellem Wissen (siehe Plan,
  Querschnittsaspekt *Datenstrategie & Kollektives Lernen*)

---

## Architektur

```
grammar/profile.tx       ← M2-Metamodell für die Datenbasis
grammar/requirements.tx  ← M2-Metamodell für Stellenanforderungen
grammar/knowledge.tx     ← M2-Metamodell für Knowledge Layer (Phase 7.6, ADR-012)
grammar/auswahl.tx       ← M2-Metamodell für die Projektauswahl (ADR-015)
        │
        ▼ codegen/codegen.py
src/models.py (auto-generiert)
        │
data/<name>/<name>.profile  ×  angebote/<angebot>/<angebot>.req  ×  knowledge/*.knowledge
        │
        ▼ src/pim_to_psm.py (M2M: Graph-Transformation)
PSM (maßgeschneidertes Profil)
        │
        ▼ src/projektauswahl.py (Vorschlag, im Dialog anpassbar)
PSM mit Projektauswahl
        │
   ┌────┼────┐
   ▼    ▼    ▼
Markdown Word HTML (M4)
```

Vollständige Architekturdokumentation: [docs/arc42/](docs/arc42/)
Architecture Decision Records: [docs/adr/](docs/adr/)

---

## Schnellstart

```powershell
# Umgebung einrichten
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e .
copy .env.example .env   # ANTHROPIC_API_KEY eintragen

# Codegen (nach jeder Grammatik-Änderung)
python codegen/codegen.py

# Word-Vorlage initial erstellen
python scripts/create_template.py

# Word-Profil aus Demo-Daten generieren
python scripts/generate.py data/example/example.profile data/example/example_job.req `
    --format word --output mein_profil.docx
```

Pro Bewerbung gibt es einen Ordner `angebote/<angebot>/` mit Ausschreibung,
`.req`, Profil und Anschreiben. Die Ausschreibung darf Text, HTML oder eine
E-Mail (`.eml`) sein:

```powershell
python scripts/extract.py angebote/<angebot>/<angebot>.txt   # → <angebot>.req
python scripts/advise.py data/<name>/<name>.profile angebote/<angebot>/<angebot>.req
python scripts/generate.py data/<name>/<name>.profile angebote/<angebot>/<angebot>.req `
    --format word --dialog --review   # Projekte auswählen, Review, Feintuning, Word-Profil
```

Alle weiteren Befehle (Import, Anreichern, Advisory, Anonymisierung) nach
Arbeitsablauf gegliedert: **[docs/kochbuch.md](docs/kochbuch.md)**.

---

## Tests

```powershell
# Schnelle Unit-Tests (kein API-Key nötig)
pytest tests/ -m "not integration and not eval"

# Mit Claude-API (benötigt ANTHROPIC_API_KEY)
pytest tests/ -m integration
```

Die Suite läuft ohne API-Key. Die CI prüft bei jedem Push Lint, Formatierung, Typen, den generierten Code, die Tests und den Bau der Dokumentation.

---

## Datenhoheit & Anonymisierung

- Persönliche `.profile`-, `.req`- und `.auswahl`-Dateien gehören **nicht** ins Repo
  — `.gitignore` schützt sie aktiv
- `data/example/` enthält nur anonymisierte oder historische Demo-Daten (Heinrich von Kleist)
- Ebenfalls gitignored: `arbeitsdokumente/` (Quelldokumente, Auftraggeber-NDA-Material),
  `angebote/` (Bewerbungen), `zertifikate/` (Zeugnisse), `images/` (Fotos) und die
  echte `anonymize_config.yaml` (Vorlage: `anonymize_config.yaml.example`)
- `src/models.py` und `src/graph_schema.py` sind **auto-generiert** von
  `codegen/codegen.py` — nicht manuell bearbeiten
- Alle Claude-API-Aufrufe laufen über `src/llm.py` und Prompt-Templates in
  `prompts/*.md`; die Templates nennen keine realen Auftraggeber (ein Test prüft
  das gegen die lokale `anonymize_config.yaml`)
- Hat ein Auftraggeber im Profil einen Sektor-Begriff (`extern`), geht an die
  API nur dieser Begriff, nicht der Name

`scripts/anonymize_doc.py` führt eine regelbasierte Lokal-Anonymisierung
(Phase 11a Level 1) durch — Wörterbuch-Replace, striktes Telefon-Pattern,
`public_domain`-Schutzliste — und schreibt ein Audit-Log mit allen
Ersetzungen. Pflicht-Vorstufe für `enrich_profile.py --mode projekt`, das
Kundendokumente nur als anonymisiertes Extrakt akzeptiert (`--preprocess`).
LLM-gestützte Level 2/3 (semantische Bereinigung, strukturiertes Extrakt)
sind in der Roadmap.

---

## Entwickelt mit

- [TextX](https://textx.github.io/textX/) — DSL-Framework (Python-Äquivalent zu Xtext)
- [NetworkX](https://networkx.org/) — Graph-Datenstruktur und Traversierung
- [Pydantic](https://docs.pydantic.dev/) — typisierte Domain-Modelle aus Codegen
- [Claude API](https://docs.anthropic.com/) — Extraktion, Anreicherung, Advisory
- [python-docx / docxtpl](https://python-docx.readthedocs.io/) — Word-Generierung
- [FastAPI](https://fastapi.tiangolo.com/) — Web-API (M4)
- [MkDocs Material](https://squidfunk.github.io/mkdocs-material/) — Dokumentation

