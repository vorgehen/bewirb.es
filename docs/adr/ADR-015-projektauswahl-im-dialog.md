# ADR-015: Projektauswahl als Vorschlag mit Bestätigung im Dialog

**Status:** Akzeptiert
**Datum:** 2026-12-29

## Kontext

Seit ADR-014 bewertet das PSM jede Projekterfahrung, die Ausgabe zeigte aber weiterhin
alle Projekte. Zwei gegensätzliche Ausschreibungen ergaben dadurch inhaltlich dasselbe
Word-Profil. Was ein Profil zeigt, ist zugleich eine Entscheidung des Profil-Inhabers:
Regeln können sie vorbereiten, aber nicht abnehmen. Änderungen im fertigen
Word-Dokument wären beim nächsten Erzeugen verloren.

## Entscheidung

1. **Vorschlag:** `src/projektauswahl.py` leitet aus der Relevanz je Projekterfahrung eine
   Darstellung ab und begründet sie:

    | Darstellung | Wann | Im Profil |
    |---|---|---|
    | ausführlich | mindestens die Hälfte der höchsten Relevanz | alles |
    | gekürzt | weniger Bezug, oder kein Bezug und in den letzten fünf Jahren beendet | erster Satz der Beschreibung, keine Ergebnisse |
    | weggelassen | kein Bezug und älter | nichts |

    Belegt kein Projekt eine Anforderung, bleiben alle ausführlich.
2. **Dialog:** `generate.py --dialog` zeigt den Vorschlag im Terminal vor dem Erzeugen;
   der Profil-Inhaber übernimmt oder ändert ihn.
3. **Speichern:** Die Auswahl liegt als `<angebot>.auswahl` neben der `.req`-Datei, mit
   eigener Grammatik `grammar/auswahl.tx`. Sie steht nicht in der `.req`, weil eine erneute
   Extraktion diese überschreibt.
4. **Ohne Dialog** gilt die gespeicherte Auswahl, sonst der Vorschlag. `--alle-projekte`
   schaltet den Zuschnitt ab.

Die Auswahl wird ins PSM eingetragen. Die Generatoren erhalten nur die zu zeigenden
Projekte, bestehende Word-Vorlagen funktionieren unverändert weiter.

## Konsequenzen

- `generate.py` mit `.req` zeigt ab jetzt nicht mehr automatisch alle Projekte.
- Die Regeln sind deterministisch und brauchen keinen API-Key.
- Ein neues Projekt im Profil erscheint bei gespeicherter Auswahl mit seinem Vorschlag;
  Einträge zu entfernten Projekten werden gemeldet und ignoriert.
- Review und Feintuning (Evaluator-Hinweise übernehmen oder verwerfen) sollen auf diesem
  Dialog aufbauen und sind noch nicht umgesetzt.
