"""CLI: Generiert ein maßgeschneidertes Profil aus .profile und .req Dateien.

Aufruf:
    python scripts/generate.py <profil.profile> [<anforderungen.req>] [--output <datei>]
    python scripts/generate.py <profil.profile> [<anforderungen.req>] --format word
    python scripts/generate.py <profil.profile> <anforderungen.req> --format word --dialog

Mit einer .req-Datei wird das Profil zugeschnitten: Es gilt die gespeicherte
Projektauswahl (<anforderungen>.auswahl), sonst der Vorschlag aus dem Abgleich.
"""

from __future__ import annotations

import argparse
import io
import sys
from pathlib import Path

import networkx as nx

from src.advisor import evaluate_offer
from src.auswahl_dialog import LABEL, fuehre_dialog
from src.data_loader import Anforderungen, Profil, load_profile, load_requirements
from src.dsl_writer import DslValidationError
from src.generators.markdown import generate_markdown
from src.graph_builder import build_graph
from src.knowledge_loader import default_knowledge_base
from src.pim_to_psm import transform
from src.projektauswahl import (
    Darstellung,
    auswahl_pfad,
    lade_auswahl,
    schlage_vor,
    schreibe_auswahl,
    vereine,
    wende_an,
)

# UTF-8-Ausgabe auch unter Windows (PowerShell)
if isinstance(sys.stdout, io.TextIOWrapper) and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")


def _schneide_zu(psm: nx.DiGraph[str], profil: Profil, req: Path, dialog: bool) -> nx.DiGraph[str]:
    """Bestimmt die Projektauswahl (gespeichert, sonst Vorschlag) und trägt sie ins PSM ein."""
    pfad = auswahl_pfad(req)
    vorschlaege = schlage_vor(psm, profil)
    try:
        gespeichert = lade_auswahl(pfad) if pfad.exists() else {}
    except DslValidationError as e:
        print(f"FEHLER: {e}", file=sys.stderr)
        sys.exit(1)
    auswahl, unbekannt = vereine(vorschlaege, gespeichert)
    if unbekannt:
        print(f"Hinweis: nicht mehr im Profil, wird ignoriert: {', '.join(unbekannt)}")
    quelle = f"gespeichert in {pfad}" if gespeichert else "Vorschlag, ändern mit --dialog"

    if dialog and vorschlaege:
        ergebnis = fuehre_dialog(vorschlaege, auswahl)
        if ergebnis is None:
            print("Abgebrochen. Es wurde nichts gespeichert und kein Profil erzeugt.")
            sys.exit(1)
        auswahl = ergebnis
        schreibe_auswahl(pfad, auswahl)
        quelle = f"gespeichert in {pfad}"

    werte = list(auswahl.values())
    zahlen = ", ".join(f"{werte.count(d)} {LABEL[d]}" for d in Darstellung)
    print(f"Projektauswahl:    {zahlen}  ({quelle})")
    return wende_an(psm, auswahl)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generiert ein maßgeschneidertes Profil")
    parser.add_argument("profil", type=Path, help="Pfad zur .profile Datei")
    parser.add_argument(
        "anforderungen",
        type=Path,
        nargs="?",
        default=None,
        help="Pfad zur .req Datei (optional)",
    )
    parser.add_argument("--output", "-o", type=Path, default=None, help="Ausgabedatei")
    parser.add_argument(
        "--format",
        "-f",
        choices=["markdown", "word"],
        default="markdown",
        help="Ausgabeformat (Standard: markdown)",
    )
    parser.add_argument(
        "--template",
        "-t",
        type=Path,
        default=None,
        help="Pfad zur Word-Vorlage (nur mit --format word)",
    )
    modus = parser.add_mutually_exclusive_group()
    modus.add_argument(
        "--dialog",
        "-d",
        action="store_true",
        help="Projektauswahl vor dem Erzeugen prüfen, ändern und zur Ausschreibung speichern",
    )
    modus.add_argument(
        "--alle-projekte",
        action="store_true",
        help="Alle Projekte ausführlich zeigen, ohne Zuschnitt",
    )
    args = parser.parse_args()
    if args.dialog and not args.anforderungen:
        parser.error("--dialog braucht eine .req-Datei")

    profil = load_profile(args.profil)

    if args.anforderungen:
        anf = load_requirements(args.anforderungen)
        # Dieselbe Bewertung wie scripts/advise.py — nur als Kurzfassung.
        result = evaluate_offer(profil, anf, default_knowledge_base())
        print(f"Match-Score: {result.score:.0%}  ({result.empfehlung})")
        print(f"Treffer must_have:  {', '.join(result.matched_must_have) or '—'}")
        if result.gaps:
            print(f"Fehlend must_have:  {', '.join(g.term for g in result.gaps)}")
        if result.voraussetzungen:
            print(f"Selbst zu prüfen:   {', '.join(t for t, _ in result.voraussetzungen)}")
        if result.matched_nice_to_have:
            print(f"Treffer nice_to_have: {', '.join(result.matched_nice_to_have)}")
        stem = args.anforderungen.stem
    else:
        anf = Anforderungen()
        stem = args.profil.stem

    g = build_graph(profil)
    psm = transform(g, anf)
    if args.anforderungen and not args.alle_projekte:
        psm = _schneide_zu(psm, profil, args.anforderungen, args.dialog)

    if args.format == "word":
        from src.generators.word import DEFAULT_TEMPLATE, generate_word_file

        template = args.template or DEFAULT_TEMPLATE
        if not template.exists():
            print(f"Vorlage nicht gefunden: {template}")
            print("Erstelle zuerst eine Vorlage mit: python scripts/create_template.py")
            sys.exit(1)
        out = args.output or Path(f"profil_{stem}.docx")
        generate_word_file(psm, profil, anf, out, template=template)
    else:
        out = args.output or Path(f"profil_{stem}.md")
        md = generate_markdown(psm, profil, anf)
        out.write_text(md, encoding="utf-8")

    print(f"\nProfil geschrieben: {out}")


if __name__ == "__main__":
    main()
