# 5. Bausteinsicht

Diese Sicht beschreibt den **Ist-Stand** des Repositorys. Geplante Bausteine stehen
getrennt am Ende und sind als solche gekennzeichnet.

## Ebene 1 — Container

```mermaid
flowchart LR
    nutzer([Profil-Inhaber])

    subgraph repo["Profile Generator"]
        cli["CLI-Skripte<br>scripts/*.py"]
        core["Core-Module<br>src/"]
        codegen["Code-Generator<br>codegen/codegen.py"]
        grammar[("Metamodelle<br>grammar/*.tx")]
        knowledge[("Knowledge Layer<br>knowledge/*.knowledge")]
        prompts[("Prompt-Templates<br>prompts/*.md")]
    end

    dateien[("Lokale Dateien<br>.profile, .req, Angebotsordner")]
    claude[["Claude API"]]

    nutzer -->|PowerShell| cli
    cli --> core
    core -->|liest und schreibt| dateien
    core -->|validiert gegen| grammar
    core -->|liest| knowledge
    core -->|liest| prompts
    core -->|HTTPS| claude
    codegen -->|liest| grammar
    codegen -->|schreibt models.py| core
```

Es gibt keinen Server und keine Datenbank. Alles läuft lokal als Kommandozeilen-Werkzeug;
einzige externe Abhängigkeit zur Laufzeit ist die Claude API, und nur für Extraktion,
Import, Anreicherung und Review.

## Ebene 2 — Bausteine in `src/`

```mermaid
flowchart TB
    subgraph pflegen["Pflegen"]
        importer[profile_importer]
        enricher[profile_enricher]
        anonymizer[anonymizer]
    end

    subgraph bewerben["Bewerben"]
        extractor[extractor]
        advisor[advisor]
        psm[pim_to_psm]
        wahl["projektauswahl<br>auswahl_dialog"]
        rev["review<br>feintuning_dialog"]
        gen["generators<br>markdown, word"]
    end

    subgraph basis["Gemeinsame Basis"]
        llm[llm]
        dsl[dsl_writer]
        loader[data_loader]
        kloader[knowledge_loader]
        matching[matching]
        gb[graph_builder]
        models["models<br>generiert"]
        ziel[zielgruppe]
    end

    importer --> llm
    enricher --> llm
    extractor --> llm
    importer --> dsl
    enricher --> dsl
    extractor --> dsl
    loader --> dsl
    kloader --> dsl
    loader --> models
    advisor --> matching
    psm --> matching
    matching --> kloader
    gb --> loader
    psm --> gb
    wahl --> psm
    rev --> wahl
    rev --> gen
    rev --> llm
    rev --> matching
    wahl --> dsl
    gen --> wahl
    gen --> ziel
```

## Baustein-Beschreibungen

| Baustein | Datei | Verantwortung |
|---|---|---|
| Modelle | `src/models.py` | Pydantic-Klassen aller Grammatik-Entitäten, **generiert** aus den vier Grammatiken. |
| DSL-Schreiber | `src/dsl_writer.py` | Einziger Weg, `.profile`-, `.req`- und `.auswahl`-Dateien zu schreiben: Werte escapen, gegen die Grammatik prüfen, erst dann atomar ersetzen. Hält die geladenen Metamodelle vor. |
| Loader | `src/data_loader.py` | `.profile` und `.req` parsen und in Modelle überführen. Meldet doppelte Bezeichner und unmögliche Zeiträume. |
| Knowledge-Loader | `src/knowledge_loader.py` | `knowledge/*.knowledge` laden: Technologie-Taxonomie mit Aliasen, Beziehungen, Rollenprofile, Meinungsregeln. |
| Matching | `src/matching.py` | Die eine Regel, wann eine Anforderung im Profil belegt ist: Normalisierung über die Taxonomie, Wortgrenzen, Alternativen („A oder B“). Advisor und PSM nutzen sie gemeinsam. |
| Advisor | `src/advisor.py` | Bewertet eine Ausschreibung gegen das Profil: Score, Lücken nach Art, Empfehlung. |
| Graph | `src/graph_builder.py` | Profil → NetworkX-Graph (PIM). |
| PIM → PSM | `src/pim_to_psm.py` | M2M-Transformation: markiert Wissensgebiete und Projekterfahrungen, die zu den Anforderungen passen, und bewertet deren Relevanz. |
| Projektauswahl | `src/projektauswahl.py` | Schlägt je Projekterfahrung ausführlich, gekürzt oder weggelassen vor, lädt und speichert die Auswahl zur Ausschreibung (`.auswahl`) und liefert den Generatoren die zu zeigenden Projekte. |
| Auswahl-Dialog | `src/auswahl_dialog.py` | Zeigt den Vorschlag im Terminal und nimmt Änderungen entgegen. |
| Review | `src/review.py` | Stichwort-Analyse und Bewertung des zugeschnittenen Profils über die Claude API, ohne Name, Kontakt und persönliche Daten. |
| Feintuning-Dialog | `src/feintuning_dialog.py` | Legt jeden Vorschlag des Reviews zur Entscheidung vor. |
| Generatoren | `src/generators/markdown.py`, `word.py` | M2T: PSM → Markdown und Word (docxtpl-Vorlage `templates/profil.docx`). |
| Zielgruppe | `src/zielgruppe.py` | Reihenfolge und Benennung der Schlüsselkompetenzen je Angebotsstil. |
| Claude-Zugang | `src/llm.py` | Einziger Zugang zur Claude API: Modellwahl, Prompt-Templates, Prüfung der Antwort (abgeschnitten, abgelehnt, leer). |
| Extraktion | `src/extractor.py` | Ausschreibungstext → `.req`. |
| Import | `src/profile_importer.py` | Bestehende Word-Dokumente → `.profile`-Entwurf. |
| Anreicherung | `src/profile_enricher.py` | Kurzprofil erzeugen, Projekt aus anonymisiertem Extrakt verbessern. |
| Anonymisierung | `src/anonymizer.py` | Regelbasierte lokale Anonymisierung mit Audit-Log; Vorstufe jeder Übergabe von Kundendokumenten an die API. |
| Code-Generator | `codegen/codegen.py` | Liest die Grammatiken und schreibt `src/models.py`, `src/graph_schema.py`, `web/schemas.py`. |

## CLI-Skripte

| Skript | Aufgabe | Claude API |
|---|---|---|
| `scripts/import_profile.py` | Word-Dokumente als `.profile` importieren | ja |
| `scripts/enrich_profile.py` | Kurzprofil oder Projekt anreichern | ja |
| `scripts/anonymize_doc.py` | Dokumente lokal anonymisieren | nein |
| `scripts/extract.py` | Ausschreibung → `.req` | ja |
| `scripts/advise.py` | Ausschreibung bewerten, Portfolio durchsuchen | nein |
| `scripts/generate.py` | Maßgeschneidertes Profil als Markdown oder Word | nur mit `--review` |
| `scripts/create_template.py` | Word-Vorlage neu erzeugen | nein |

> **Invariante:** `src/models.py` und `src/graph_schema.py` werden ausschließlich von
> `codegen.py` geschrieben. Die CI bricht ab, wenn der eingecheckte Stand nicht zu den
> Grammatiken passt.

## Geplant, noch nicht im Repository

- Web-App mit Profillinks (FastAPI, ADR-005). `web/schemas.py` wird dafür bereits generiert,
  eine Anwendung gibt es noch nicht.
- Weitere Ausgaben: HTML, PDF, Kurzprofil-Seite, Anschreiben.
- KI-gestützte Textverfeinerung im PSM.
