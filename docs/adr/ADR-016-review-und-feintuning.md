# ADR-016: Review vor dem Versand, Feintuning beim Menschen

**Status:** Akzeptiert
**Datum:** 2026-12-30

## Kontext

Profile werden beim Empfänger oft zuerst von einer KI oder in wenigen Sekunden von HR
geprüft. Phase 14 des Plans sieht deshalb eine simulierte Prüfung vor dem Versand vor.
Ein Prototyp bewertete nur das Kurzprofil, als Freitext und ohne Folgen für das Profil.

## Entscheidung

1. **Ein Schritt in `generate.py`:** `--review` prüft das zugeschnittene Profil, bevor es
   erzeugt wird. Ein eigenes Skript hätte den Ablauf aus ADR-015 unterbrochen.
2. **Zwei Quellen:** Eine lokale Stichwort-Analyse zählt die Begriffe der Ausschreibung.
   Ein Aufruf der Claude API bewertet aus drei Perspektiven (HR, fachliche Leitung,
   KI-Vorfilter) und macht höchstens sechs konkrete Vorschläge.
3. **Der Mensch entscheidet:** Jeder Vorschlag erscheint mit bisherigem und neuem Text.
   Verwerfen ist der Standard, ein eigener Text ist möglich. Nennt ein Vorschlag eine
   Technologie der Taxonomie, die im Profil nicht belegt ist, erscheint eine Warnung.
4. **Nur für diese Ausschreibung:** Übernommene Texte stehen in `<angebot>.auswahl`. Die
   `.profile`-Datei bleibt unverändert.
5. **Datensparsam:** Name, Kontakt und persönliche Daten gehen nicht an die API, Projekte
   tragen neutrale Kennungen. Fehlt bei einem Auftraggeber der Sektor-Begriff (`extern`)
   oder findet die Anonymisierung eine Stelle, fragt das Skript vor dem Senden nach.

## Konsequenzen

- `--review` braucht einen API-Key und kostet einen Aufruf je Lauf. Das Modell ist über
  `PROFIL_MODEL_REVIEW` umstellbar.
- Der Score ist das Urteil eines Modells und schwankt zwischen Läufen. Er ordnet ein, er
  gibt keine Zusage und sperrt nichts.
- Die Warnung erkennt nur Technologien der Taxonomie. Andere unbelegte Aussagen muss der
  Profil-Inhaber beim Lesen erkennen.
- Ändert sich später die Beschreibung im Profil, gilt für diese Ausschreibung weiter der
  angepasste Text, bis er aus der `.auswahl`-Datei entfernt wird.
