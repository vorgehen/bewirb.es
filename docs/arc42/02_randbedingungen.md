# 2. Randbedingungen

## Technische Randbedingungen

| Randbedingung | Begründung |
|---|---|
| **Python 3.12** | Modernes Python mit vollständigem Typsystem (PEP 695), breite Bibliotheksunterstützung für alle benötigten Komponenten. |
| **Windows-kompatibel** | Primäre Arbeitsumgebung des Profil-Inhabers ist Windows. Die CI läuft unter Linux, der Code ist auf beiden lauffähig. |
| **Kein Datenbankserver** | Keine Infrastruktur-Abhängigkeit. Profile und Anforderungen liegen als Dateien im Dateisystem. Läuft ohne Serverinstallation. |
| **Claude API (Anthropic)** | KI-gestützte Extraktion und Textverfassung. API-Key wird lokal in `.env` gespeichert, nie ins Repo committed. |
| **TextX als DSL-Framework** | Python-natives Äquivalent zu Xtext. EBNF-ähnliche Grammatiksyntax, direkte Python-Objektinstantiierung. |
| **NetworkX für Graph** | Bewährte Python-Bibliothek für Graphen. Kein externer Graph-Datenbankserver nötig. |

## Organisatorische Randbedingungen

| Randbedingung | Begründung |
|---|---|
| **Persönliche Daten nicht im Repo** | `.profile`-Dateien, Ausschreibungen und generierte Profile enthalten persönliche und vertrauliche Informationen. `.gitignore` schützt diese Dateien strukturell. |
| **`data/example/` nur anonymisiert** | Demo-Daten im Repo sind anonymisiert und fiktiv — kein Rückschluss auf lebende Personen oder heutige Auftraggeber möglich. Ausnahme ist das historische Beispiel Heinrich von Kleist. |
| **KI-Beiträge transparent** | Commits mit KI-Unterstützung werden mit einer `Co-Authored-By`-Zeile markiert. AISE-Ansatz ist dokumentiert, nicht versteckt. |
| **Design-First** | ARC42-Dokumentation und ADRs sind Voraussetzung für jede Implementierung (DoR Phase 2). |

## Konventionen

| Konvention | Geltungsbereich |
|---|---|
| **Ubiquitous Language** | Alle Bezeichner in Code, DSL, Tests und Dokumentation verwenden die in `docs/ubiquitous_language.md` definierten Begriffe. |
| **AUTO-GENERATED** | `src/models.py` und `src/graph_schema.py` werden nie manuell bearbeitet — sie sind Ausgabe von `codegen/codegen.py`. |
| **Prompt-Templates** | Alle Claude-API-Aufrufe laufen über `src/llm.py` und verwenden Templates in `prompts/*.md` mit `{{platzhalter}}` — keine Inline-Prompts im Code. |
