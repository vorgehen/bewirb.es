# CLAUDE.md — Projektkontext für KI-Assistenten

## Was ist dieses Projekt?
Python-basierter MDA-Profil-Generator für Freiberufler-Bewerbungen.
Input: Ausschreibungstext → Output: maßgeschneidertes Profil als Word oder Markdown (HTML/PDF geplant).
Das Repo selbst ist ein Principal-Level-Architektur-Showcase (ARC42 + ADRs).

## Vier Kernprinzipien
1. **DDD** — Ubiquitous Language (siehe `docs/ubiquitous_language.md`) ist bindend
2. **MDD** — `grammar/profile.tx`, `grammar/requirements.tx`, `grammar/knowledge.tx` und `grammar/auswahl.tx` sind die Quelle der Wahrheit
3. **TDD** — Jede neue Funktion hat Tests, bevor sie "fertig" ist
4. **AISE** — KI-Beiträge werden in Commits mit `Co-Authored-By` markiert

## Ubiquitous Language (bindend im gesamten Code)
- `Profil` (nicht: CV, Lebenslauf, Resume)
- `Projekterfahrung` (nicht: Job, Assignment)
- `Ausschreibung` (nicht: Stellenangebot, Job Posting)
- `Anforderungen` (nicht: Requirements, Specs)
- `Auftraggeber` (nicht: Client, Kunde)
- `MaßgeschneidertesProfil` (nicht: angepasster Lebenslauf)
- `Wissensgebiet` (nicht: Skill, Technologiekompetenz)
- `Profillink` (nicht: Share Link)

## Wichtige Strukturregeln
- Persönliche `.profile`-, `.req`- und `.auswahl`-Dateien gehören NICHT ins Repo (`.gitignore`)
- `data/example/` enthält nur anonymisierte oder historische Demo-Daten (Heinrich von Kleist)
- `src/models.py` und `src/graph_schema.py` sind AUTO-GENERATED von `codegen/codegen.py` — nicht manuell bearbeiten
- Alle Claude-API-Aufrufe laufen über `src/llm.py` und Prompt-Templates in `prompts/*.md`
- `.profile`-, `.req`- und `.auswahl`-Dateien werden nur über `src/dsl_writer.py` geschrieben (escaped, validiert, atomar)
- Ob eine Anforderung im Profil belegt ist, entscheidet nur `src/matching.py`
- Welche Projekterfahrung wie ausführlich erscheint, entscheidet nur `src/projektauswahl.py`
- Das Repo ist öffentlich: reale Auftraggeber-Namen gehören weder in Code, Tests, Doku noch Commits

## Verzeichnisstruktur (Kurzübersicht)
```
grammar/        # TextX-DSL-Grammatiken (profile.tx, requirements.tx, knowledge.tx, auswahl.tx)
knowledge/      # Knowledge Layer (Taxonomie, Rollen, Meinungsregeln)
codegen/        # Code-Generator aus Metamodell → src/models.py
src/            # Core-Module (data_loader, dsl_writer, matching, projektauswahl, auswahl_dialog, review, feintuning_dialog, advisor, pim_to_psm, llm, generators/)
scripts/        # CLI-Skripte (import_profile, enrich_profile, anonymize_doc, extract, advise, generate)
web/            # nur generierte Schemas; die Web-App ist geplant
prompts/        # Claude-API-Prompt-Templates
templates/      # Word-Vorlage
docs/           # ARC42 + ADRs + Methodik
data/example/   # Anonymisierte Demo-Daten
tests/          # pytest (unit, snapshot, end-to-end; integration und eval brauchen API-Key)
```

## Testausführung
```powershell
pytest tests/ -m "not integration and not eval"  # schnell, kein API-Key nötig
pytest tests/ -m integration                      # benötigt ANTHROPIC_API_KEY
```

## Code-Qualität
```powershell
ruff check .
ruff format --check .
mypy src/ web/ codegen/ scripts/ --ignore-missing-imports
bandit -r src/ web/ scripts/ codegen/
python codegen/codegen.py   # danach darf `git diff` nichts zeigen
```
