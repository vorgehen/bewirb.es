# 7. Verteilungssicht

Das System läuft lokal auf dem Arbeitsrechner. Es gibt keinen Server.

## Lokaler Betrieb

```
Arbeitsrechner (Windows 10/11)
├── Python 3.12 (.venv)
└── bewirb.es/ (dieses Repo)
    ├── grammar/            ← Metamodelle (M2)
    ├── knowledge/          ← Knowledge Layer
    ├── prompts/            ← Prompt-Templates
    ├── src/, scripts/      ← Core-Module und CLI
    ├── templates/          ← Word-Vorlage
    ├── data/example/       ← anonymisierte Demo-Daten
    ├── data/<name>/        ← eigenes Profil (gitignored)
    ├── angebote/           ← ein Ordner je Bewerbung (gitignored)
    ├── arbeitsdokumente/   ← Quelldokumente (gitignored)
    └── .env                ← ANTHROPIC_API_KEY (gitignored)
```

Alle Befehle laufen in PowerShell. Eine Netzverbindung braucht nur, was die Claude API
aufruft (`extract.py`, `import_profile.py`, `enrich_profile.py`).

## CI und Dokumentation

```
GitHub Actions
├── CI (jeder Push, jeder Pull Request)
│   ├── lint   ruff, ruff format, mypy, bandit, Codegen-Abgleich
│   ├── test   pytest ohne API-Key
│   └── docs   mkdocs build --strict
└── Docs (Push auf main)
    └── mkdocs gh-deploy → GitHub Pages
```

## Datentrennung

| Datei/Verzeichnis | Ort | Im Repo |
|---|---|---|
| `grammar/*.tx`, `knowledge/` | Repo | ja |
| `src/`, `scripts/`, `codegen/` | Repo | ja |
| `data/example/` | Repo | ja, nur anonymisierte oder historische Demo-Daten |
| eigene `.profile`- und `.req`-Dateien | lokal | **nein** (`.gitignore`) |
| `angebote/`, `arbeitsdokumente/`, `zertifikate/`, `images/` | lokal | **nein** (`.gitignore`) |
| `anonymize_config.yaml` | lokal | **nein**, Vorlage: `anonymize_config.yaml.example` |
| `.env` (API-Key) | lokal | **nein** (`.gitignore`) |

> **Sicherheitsprinzip:** Persönliche und vertrauliche Daten sind durch `.gitignore`
> strukturell ausgeschlossen. Das Repo ist öffentlich; reale Auftraggeber-Namen gehören
> deshalb weder in Code, Tests noch Commits.

## Geplant

Eine Web-App mit Profillinks (ADR-005) würde einen zweiten Betriebsmodus hinzufügen.
Sie ist noch nicht umgesetzt.
