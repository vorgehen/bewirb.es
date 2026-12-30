# ADR-014: Ein Matching-Baustein für Bewertung und Profil

**Status:** Akzeptiert
**Datum:** 2026-12-28

## Kontext

Ob eine Anforderung im Profil belegt ist, wurde an drei Stellen unterschiedlich
entschieden: im Advisor, in der PIM→PSM-Transformation und in `scripts/generate.py`
(über ein eigenes Modul `matcher`). Die Folgen:

- Für dieselbe Ausschreibung zeigten `advise.py` und `generate.py` verschiedene Scores.
- Teilstring-Suche erzeugte falsche Treffer: kurze Begriffe wie „Go“, „R“ oder „C“ fanden
  sich in beliebigen Wörtern.
- „A oder B“ galt nur als erfüllt, wenn die ganze Phrase im Profil stand.
- Das PSM markierte nur Wissensgebiete. Projekterfahrungen blieben unbewertet, obwohl
  genau ihre Auswahl das maßgeschneiderte Profil ausmacht.

## Entscheidung

Die Regel steht an genau einer Stelle, `src/matching.py`:

1. **Normalisierung** über die Taxonomie des Knowledge Layers (Name oder Alias → kanonischer Name).
2. **Wortgrenzen** statt Teilstrings; `C++` und `C#` bleiben eigene Begriffe.
3. **Alternativen** („oder“, „bzw.“, „/“ zwischen längeren Teilen): eine belegte Alternative genügt.
4. Nennt eine Anforderung mehrere bekannte Technologien ohne Alternative, müssen **alle** belegt sein.

Advisor, PSM und `generate.py` nutzen diesen Baustein. Das PSM bewertet zusätzlich jede
Projekterfahrung (`relevanz`, `treffer_must`, `treffer_nice`, `treffer_keywords`,
`branche_passt`). Das Modul `matcher` entfällt.

Die Schwellen der Empfehlung sind benannte Konstanten im Advisor. Eine strukturelle Lücke
begrenzt die Empfehlung auf „bedingt“, senkt sie aber nicht unter das, was der Score hergibt.
Ohne Pflichtanforderungen in der `.req` gibt es keine Empfehlung, sondern den Hinweis, die
Extraktion zu prüfen.

## Konsequenzen

- Ein Score, egal über welches Skript. Ein Test stellt sicher, dass PSM und Advisor übereinstimmen.
- Scores bestehender Ausschreibungen können sich ändern: falsche Treffer entfallen,
  Alternativen zählen jetzt.
- Die Word-Vorlage zeigt weiterhin alle Projekterfahrungen (überholt durch ADR-015). Die Relevanz steht im
  Template-Kontext bereit (`p.relevant`, `p.relevanz`, `p.treffer`); ob und wie die Vorlage
  danach filtert oder sortiert, ist eine Gestaltungsfrage des Profil-Inhabers.
- Die Qualität des Matchings hängt an der Pflege der Taxonomie. Begriffe außerhalb der
  Taxonomie werden wörtlich mit Wortgrenzen gesucht.
