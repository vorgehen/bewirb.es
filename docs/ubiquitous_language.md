# Ubiquitous Language — Glossar

Dieses Glossar ist **bindend** in Code, DSL, Tests, Dokumentation und Gespräch.  
Abweichungen sind Bugs, keine Stilfragen.

## Kernbegriffe

| Begriff | Definition | Nicht verwenden |
|---|---|---|
| `Profil` | Die vollständige Menge aller Berufserfahrungen einer Person (PIM — Platform-Independent Model). Entspricht `profile.tx`-Instanz. | CV, Lebenslauf, Resume |
| `Projekterfahrung` | Ein konkretes abgeschlossenes oder laufendes Projekt mit Auftraggeber, Zeitraum, Rolle und eingesetzten Technologien. | Job, Assignment, Einsatz |
| `Ausschreibung` | Ein konkretes Stellenangebot eines Auftraggebers für eine Freiberufler-Rolle. | Job Posting, Stelle, Anzeige |
| `Anforderungen` | Die aus einer Ausschreibung extrahierten strukturierten Kriterien (MustHave, NiceToHave, Rolle, Branche). Entspricht `requirements.tx`-Instanz. | Requirements, Specs, Kriterien |
| `Auftraggeber` | Die Person oder Organisation, die eine Ausschreibung veröffentlicht. | Client, Customer, Kunde |
| `MaßgeschneidertesProfil` | Das PSM (Platform-Specific Model) — gefiltertes und gewichtetes Profil für eine konkrete Ausschreibung. | Angepasster Lebenslauf, tailored CV |
| `Wissensgebiet` | Ein Themenfeld des Profils (z. B. Programmiersprachen) mit Subkategorien und den dort belegten Technologien. Projekterfahrungen verweisen mit `uses` darauf. | Skill, Technology Stack, Technologiekompetenz |
| `Schlüsselkompetenzen` | Die Kernaussagen des Profils in Kategorien (Methoden-, Fach-, Führungskompetenz, Technologie, Spezialgebiet). | Skills, Highlights |
| `Angebotsstil` | Die Zielgruppe einer Ausschreibung (z. B. Behoerde, Consultant, StartUp); bestimmt Reihenfolge und Benennung der Schlüsselkompetenzen. | Tonalität, Style |
| `Profillink` | Ein zeitlich begrenzter, individueller Link für einen Auftraggeber zum Abrufen des MaßgeschneidertenProfils. (Geplant, noch nicht umgesetzt.) | Share Link, Link, URL |
| `Profil-Inhaber` | Die Person, deren Profil im System verwaltet wird. Nutzer des CLI/Web. | User, Kandidat, Bewerber |

## MDA-Begriffe

| Begriff | Definition |
|---|---|
| `PIM` | Platform-Independent Model — das vollständige Profil (`mein.profile`), plattform- und jobunabhängig |
| `PSM` | Platform-Specific Model — das MaßgeschneidertesProfil für eine konkrete Ausschreibung |
| `M2M` | Model-to-Model-Transformation — PIM × Anforderungen → PSM |
| `M2T` | Model-to-Text-Transformation — PSM → Ausgabedatei (Word, Markdown) |
| `Metamodell` | Die TextX-Grammatik (`profile.tx`, `requirements.tx`, `knowledge.tx`, `auswahl.tx`) — definiert, was ein gültiges Modell ist |

## Knowledge Layer

Die Begriffe des Knowledge Layers folgen der Grammatik `knowledge.tx` und sind dort englisch benannt.

| Begriff | Definition |
|---|---|
| `Technology` | Eine Technologie der Taxonomie mit kanonischem Namen, Kategorie und Aliasen. Grundlage der Normalisierung beim Matching. |
| `TechnologyRelation` | Beziehung zwischen Technologien: `benoetigt`, `ueberschneidet_sich_mit`, `erweitert`, `impliziert`. |
| `RoleProfile` | Eine Rolle mit SFIA-Stufe, erwarteten Kompetenzen und Abgrenzung zu Nachbarrollen. |
| `Opinions` | Meinungsregeln: Präferenzen, Warn-, Boost- und Zurückstufungs-Regeln für die Bewertung von Ausschreibungen. |

## Bewertung einer Ausschreibung

| Begriff | Definition |
|---|---|
| `Treffer` | Eine Anforderung, die im Profil belegt ist. Die Regel dafür steht an genau einer Stelle (`src/matching.py`). |
| `Lücke` | Eine Pflichtanforderung ohne Beleg, eingeordnet nach Art (strukturell, schließbar, nur nicht formuliert). |
| `Relevanz` | Gewichtete Zahl der Treffer einer Projekterfahrung für eine Ausschreibung; steht im PSM. |
| `Projektauswahl` | Festlegung je Ausschreibung, ob eine Projekterfahrung ausführlich, gekürzt oder gar nicht im MaßgeschneidertenProfil erscheint. Vorschlag aus der Relevanz, Entscheidung beim Profil-Inhaber. |
| `Review` | Prüfung des MaßgeschneidertenProfils vor dem Versand aus Sicht der Empfänger: Score, Stärken, Lücken, Vorschläge. |
| `Feintuning` | Entscheidung des Profil-Inhabers über jeden Vorschlag des Reviews. Gilt nur für die jeweilige Ausschreibung. |
| `Empfehlung` | Ergebnis der Bewertung: empfohlen, bedingt oder nicht empfohlen. |

## Bausteine je Bounded Context

| Context | Baustein | Aufgabe |
|---|---|---|
| Profile | `data_loader`, `dsl_writer`, `profile_importer`, `profile_enricher` | `.profile` laden, validiert schreiben, importieren, anreichern |
| Requirements | `extractor`, `data_loader` | Ausschreibung → `.req`, `.req` laden |
| Knowledge | `knowledge_loader` | Taxonomie, Rollen und Meinungsregeln laden |
| Matching | `matching`, `advisor`, `pim_to_psm`, `projektauswahl`, `auswahl_dialog`, `review`, `feintuning_dialog` | Treffer bestimmen, Ausschreibung bewerten, PIM → PSM, Projekte auswählen |
| Generation | `generators/markdown`, `generators/word` | PSM → Ausgabedatei |
| Privacy | `anonymizer` | Dokumente vor jeder Weitergabe lokal anonymisieren |
| Sharing (geplant) | — | Profillinks |
