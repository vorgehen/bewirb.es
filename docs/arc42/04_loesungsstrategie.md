# 4. Lösungsstrategie

## Kernentscheidung: Model-Driven Architecture (MDA)

Das System ist selbst ein Beispiel für den Ansatz, den es demonstriert: **Modelle sind erstklassige Artefakte — Code ist abgeleitet, nicht primär.**

```
M2: METAMODELLE
  profile.tx (Profil) + requirements.tx (Anforderungen) + knowledge.tx (Knowledge Layer)
       │
       └── codegen.py generiert → src/models.py, src/graph_schema.py, web/schemas.py

M1: MODELLE
  mein.profile (PIM, plattformunabhängig) + job_xyz.req (Anforderungen)
       │
       └── M2M-Transformation: PIM × Anforderungen → PSM (Graph im Speicher)

M0: AUSGABEN (M2T-Generatoren)
  generators/word.py      → .docx
  generators/markdown.py  → .md
  geplant: HTML, PDF, Kurzprofil-Seite, Anschreiben
```

## Vier tragende Prinzipien

| Prinzip | Umsetzung im System |
|---|---|
| **DDD** | Ubiquitous Language in `docs/ubiquitous_language.md` ist bindend in Code, DSL und Dokumentation. TextX-Grammatik *ist* das Domänenmodell. |
| **MDD** | `profile.tx`, `requirements.tx` und `knowledge.tx` sind die Quelle der Wahrheit. `codegen.py` leitet Code automatisch ab. Grammatikänderung → einmal `codegen.py` ausführen → alle Klassen aktuell. |
| **TDD** | Jede neue Funktion hat Tests vor "fertig". Testebenen: Grammatik, Codegen, Loader, Matching und M2M, Generatoren (Snapshot), CLI (End-to-End). CI läuft bei jedem Push. |
| **AISE** | Claude API im Produkt für Extraktion und Textgenerierung. Claude Code im Prozess für Implementierung. KI-Beiträge in Commits transparent markiert. |

## Hybride KI-Strategie

KI wird gezielt eingesetzt — nicht pauschal für alles:

| Aufgabe | Mechanismus | Begründung |
|---|---|---|
| Anforderungsextraktion | Claude API | Freitext → strukturierte `.req`-Datei — schlecht regelbasiert |
| Profil-Import | Claude API | Bestehende Word-Dokumente → `.profile`-Entwurf |
| Anreicherung (Kurzprofil, Projekt) | Claude API | Fließtext — KI-Stärke; Mensch prüft den Vorschlag vor `--apply` |
| Matching und Advisory | Regeln in `src/matching.py` + Knowledge Layer | Deterministisch, nachvollziehbar, ohne API testbar |
| Generatoren (Word/Markdown) | docxtpl-Vorlage, Python | Reine Transformation, kein KI-Bedarf |
| Anonymisierung | Regeln, lokal | Kundendokumente verlassen den Rechner nur als geprüfter Extrakt |

Alle API-Aufrufe laufen über `src/llm.py` und die Templates in `prompts/`.

## Technologie-Entscheidungen (Kurzform)

| Entscheidung | Wahl | ADR |
|---|---|---|
| Sprache | Python 3.12 | ADR-001 |
| DSL-Framework | TextX | ADR-002 |
| Zwei DSLs statt einer | `profile.tx` + `requirements.tx` getrennt | ADR-003 |
| KI-Einsatz | Hybrid (Graph + Claude) | ADR-004 |
| Web-Framework (geplant) | FastAPI | ADR-005 |
| Knowledge Layer als DSL | `knowledge.tx` | ADR-012 |
| Entwicklungsprozess | AISE | ADR-006 |
| Domänenmodell | DDD | ADR-007 |
