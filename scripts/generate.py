"""CLI: Generiert ein maßgeschneidertes Profil aus .profile und .req Dateien.

Aufruf:
    python scripts/generate.py <profil.profile> [<anforderungen.req>] [--output <datei>]
    python scripts/generate.py <profil.profile> [<anforderungen.req>] --format word
    python scripts/generate.py <profil.profile> <anforderungen.req> --format word --dialog --review

Mit einer .req-Datei wird das Profil zugeschnitten: Es gilt die gespeicherte
Projektauswahl (<anforderungen>.auswahl), sonst der Vorschlag aus dem Abgleich.
"""

from __future__ import annotations

import argparse
import io
import sys
from pathlib import Path

import anthropic
import networkx as nx

from src.advisor import evaluate_offer
from src.anonymizer import AnonymizeConfig, anonymize_text
from src.auswahl_dialog import LABEL, fuehre_dialog
from src.data_loader import Anforderungen, Profil, load_profile, load_requirements
from src.dsl_writer import DslValidationError
from src.feintuning_dialog import fuehre_feintuning
from src.generators.markdown import generate_markdown
from src.graph_builder import build_graph
from src.knowledge_loader import default_knowledge_base
from src.llm import MODEL_REVIEW, LlmAntwortFehler
from src.pim_to_psm import transform
from src.projektauswahl import (
    Auswahl,
    Darstellung,
    Texte,
    auswahl_pfad,
    lade_auswahl,
    schlage_vor,
    schreibe_auswahl,
    vereine,
    wende_an,
)
from src.review import (
    analysiere_stichworte,
    auftraggeber_im_klartext,
    bericht,
    profil_text,
    pruefe_profil,
    weggelassene_text,
)

ANONYMIZE_CONFIG = Path(__file__).parent.parent / "anonymize_config.yaml"

# UTF-8-Ausgabe auch unter Windows (PowerShell)
if isinstance(sys.stdout, io.TextIOWrapper) and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")


def _schneide_zu(
    psm: nx.DiGraph[str], profil: Profil, req: Path, dialog: bool
) -> tuple[Auswahl, Texte]:
    """Bestimmt Projektauswahl und angepasste Texte: gespeichert, sonst Vorschlag."""
    pfad = auswahl_pfad(req)
    vorschlaege = schlage_vor(psm, profil)
    gespeichert, texte = lade_auswahl(pfad) if pfad.exists() else ({}, Texte())
    auswahl, unbekannt = vereine(vorschlaege, gespeichert)
    if unbekannt:
        print(f"Hinweis: nicht mehr im Profil, wird ignoriert: {', '.join(unbekannt)}")
        texte.beschreibungen = {k: t for k, t in texte.beschreibungen.items() if k in auswahl}
    quelle = f"gespeichert in {pfad}" if gespeichert else "Vorschlag, ändern mit --dialog"

    if dialog and vorschlaege:
        ergebnis = fuehre_dialog(vorschlaege, auswahl)
        if ergebnis is None:
            print("Abgebrochen. Es wurde nichts gespeichert und kein Profil erzeugt.")
            sys.exit(1)
        auswahl = ergebnis
        schreibe_auswahl(pfad, auswahl, texte)
        quelle = f"gespeichert in {pfad}"

    werte = list(auswahl.values())
    zahlen = ", ".join(f"{werte.count(d)} {LABEL[d]}" for d in Darstellung)
    print(f"Projektauswahl:    {zahlen}  ({quelle})")
    if texte.anzahl:
        print(f"Feintuning:        {texte.anzahl} angepasste Texte aus {pfad}")
    return auswahl, texte


def _freigabe(profil: Profil, auswahl: Auswahl, text: str) -> bool:
    """Fragt nach, bevor Namen oder noch zu anonymisierende Stellen an die API gehen."""
    namen = auftraggeber_im_klartext(profil, auswahl)
    config = AnonymizeConfig.load(ANONYMIZE_CONFIG if ANONYMIZE_CONFIG.exists() else None)
    _, audit = anonymize_text(text, config)
    funde = list(dict.fromkeys(r.original for r in audit.replacements))
    if not namen and not funde:
        return True
    print("\nVor dem Review: Das zugeschnittene Profil enthält Angaben, die es so an die")
    print("Claude API und später an den Empfänger gibt:")
    if namen:
        print(f"  Auftraggeber ohne Sektor-Begriff (extern): {', '.join(namen)}")
    if funde:
        print(f"  Treffer der Anonymisierung: {', '.join(funde)}")
    try:
        return input("Trotzdem senden? [j/N] ").strip().lower() == "j"
    except (EOFError, KeyboardInterrupt):
        return False


def _review(
    psm: nx.DiGraph[str],
    profil: Profil,
    anf: Anforderungen,
    req: Path,
    auswahl: Auswahl,
    texte: Texte,
) -> tuple[Auswahl, Texte]:
    """Review über die Claude API, danach Feintuning im Dialog. Speichert das Ergebnis."""
    kb = default_knowledge_base()
    zugeschnitten = wende_an(psm, auswahl, texte)
    text = profil_text(zugeschnitten, profil, anf, auswahl)
    if not _freigabe(profil, auswahl, text + "\n" + weggelassene_text(profil, auswahl)):
        print("Kein Review: Es wurde nichts an die API gesendet und kein Profil erzeugt.")
        sys.exit(1)
    stichworte = analysiere_stichworte(text, profil, anf, kb)
    print(f"\nReview läuft ({MODEL_REVIEW}) …")
    review = pruefe_profil(text, stichworte, profil, anf, auswahl)
    ergebnis_text = bericht(review, stichworte)
    print("\n" + ergebnis_text)
    datei = req.with_name(f"{req.stem}_review.md")
    datei.write_text(ergebnis_text, encoding="utf-8")
    print(f"Review gespeichert: {datei}")

    ergebnis = fuehre_feintuning(review.vorschlaege, profil, auswahl, texte, kb)
    if ergebnis is None:
        print("Abgebrochen. Kein Vorschlag wurde gespeichert und kein Profil erzeugt.")
        sys.exit(1)
    if ergebnis != (auswahl, texte):
        schreibe_auswahl(auswahl_pfad(req), *ergebnis)
        print(f"\nFeintuning gespeichert: {auswahl_pfad(req)}")
    return ergebnis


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
    parser.add_argument(
        "--review",
        "-r",
        action="store_true",
        help="Profil über die Claude API aus Recruiter-Sicht prüfen, Vorschläge im Dialog "
        "übernehmen oder verwerfen (benötigt ANTHROPIC_API_KEY)",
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
    if (args.dialog or args.review) and not args.anforderungen:
        parser.error("--dialog und --review brauchen eine .req-Datei")
    if args.review and args.alle_projekte:
        parser.error("--review und --alle-projekte schließen sich aus")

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
        try:
            zuschnitt = _schneide_zu(psm, profil, args.anforderungen, args.dialog)
            if args.review:
                zuschnitt = _review(psm, profil, anf, args.anforderungen, *zuschnitt)
        except (DslValidationError, LlmAntwortFehler, anthropic.AnthropicError) as e:
            print(f"FEHLER: {e}", file=sys.stderr)
            sys.exit(1)
        psm = wende_an(psm, *zuschnitt)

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
