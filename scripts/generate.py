"""CLI: Generiert ein maßgeschneidertes Profil aus .profile und .req Dateien.

Aufruf:
    python scripts/generate.py <profil.profile> [<anforderungen.req>] [--output <datei>]
    python scripts/generate.py <profil.profile> [<anforderungen.req>] --format word
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from src.advisor import evaluate_offer
from src.data_loader import load_profile, load_requirements
from src.generators.markdown import generate_markdown
from src.graph_builder import build_graph
from src.knowledge_loader import default_knowledge_base
from src.pim_to_psm import transform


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
    args = parser.parse_args()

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
        from src.data_loader import Anforderungen

        anf = Anforderungen()
        stem = args.profil.stem

    g = build_graph(profil)
    psm = transform(g, anf)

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
