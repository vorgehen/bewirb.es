# 6. Laufzeitsicht

Alle Szenarien beschreiben den Ist-Stand.

## Szenario 1: Bewerben — von der Ausschreibung zum Profil

```mermaid
sequenceDiagram
    actor Nutzer
    participant EX as extract.py
    participant LLM as llm (Claude API)
    participant DSL as dsl_writer
    participant AD as advise.py
    participant GEN as generate.py

    Nutzer->>EX: Ausschreibung (Text, HTML oder .eml)
    EX->>LLM: Prompt extract_requirements.md
    LLM-->>EX: JSON (Rolle, must_have, nice_to_have, Keywords)
    EX->>DSL: Werte escapen, gegen requirements.tx prüfen
    DSL-->>Nutzer: angebot.req

    Nutzer->>AD: mein.profile + angebot.req
    AD-->>Nutzer: Score, Lücken, Empfehlung

    Nutzer->>GEN: mein.profile + angebot.req
    GEN->>GEN: Graph bauen, PIM → PSM, Relevanz je Projekt
    GEN-->>Nutzer: Vorschlag zur Projektauswahl (mit --dialog)
    Nutzer->>GEN: übernehmen oder ändern
    GEN->>DSL: angebot.auswahl speichern
    opt mit --review
        GEN->>LLM: Prompt review_profil.md (ohne Name und Kontakt)
        LLM-->>GEN: Bewertung und Vorschläge
        Nutzer->>GEN: je Vorschlag übernehmen oder verwerfen
        GEN->>DSL: angebot.auswahl speichern
    end
    GEN-->>Nutzer: Profil als Markdown oder Word
```

Ohne `--dialog` gilt die gespeicherte Auswahl, sonst der Vorschlag (ADR-015).

Bewertung und Generierung laufen ohne API, nur `--review` ruft sie auf (ADR-016). Beide nutzen dieselben Matching-Regeln
(`src/matching.py`), deshalb zeigt `generate.py` denselben Score wie `advise.py`.

Ist die Antwort der API abgeschnitten oder abgelehnt, bricht die Extraktion mit einer
Fehlermeldung ab. Verletzt das Ergebnis die Grammatik, wird keine Datei geschrieben.

## Szenario 2: Pflegen — Projekt aus Kundendokumenten anreichern

```mermaid
sequenceDiagram
    actor Nutzer
    participant AN as anonymize_doc.py
    participant EN as enrich_profile.py
    participant LLM as llm (Claude API)
    participant DSL as dsl_writer

    Nutzer->>AN: Kundendokumente
    AN-->>Nutzer: anonymisierter Extrakt + Audit-Log
    Nutzer->>EN: mein.profile, Projekt-ID, Extrakt
    EN->>EN: Extrakt erneut prüfen
    alt Extrakt enthält noch Treffer der Anonymisierung
        EN-->>Nutzer: Abbruch vor jedem API-Aufruf
    else Extrakt ist sauber
        EN->>LLM: Prompt enrich_projekt.md
        LLM-->>EN: Vorschlag (Beschreibung, Ergebnisse)
        EN-->>Nutzer: Vorschlag zur Durchsicht
        Nutzer->>EN: --apply
        EN->>DSL: Block ersetzen, gegen profile.tx prüfen, atomar schreiben
    end
```

## Szenario 3: Code-Generierung (Entwicklerpfad)

```mermaid
sequenceDiagram
    actor Entwickler
    participant CG as codegen.py
    participant TX as TextX
    participant FS as Dateisystem

    Entwickler->>CG: python codegen/codegen.py
    CG->>TX: profile.tx, requirements.tx, knowledge.tx
    TX-->>CG: Metamodelle (Klassen, Attribute, Referenzen)
    CG->>FS: src/models.py
    CG->>FS: src/graph_schema.py
    CG->>FS: web/schemas.py
```

Die CI führt denselben Lauf aus und vergleicht das Ergebnis mit dem eingecheckten Stand.
