"""CLI: Extrahiert Anforderungen aus einem Ausschreibungstext via Claude API.

Aufruf:
    python scripts/extract.py <ausschreibung.txt|.html|.eml> [--output <name.req>] [--name JOB_ID]

Die Quelldatei wird danach in den Unterordner done/ verschoben.
"""

from __future__ import annotations

import argparse
import email
import re
from email import policy
from email.message import EmailMessage
from pathlib import Path
from typing import cast

from src.extractor import extract_and_write_req


def _read_text(path: Path) -> str:
    """Liest die Ausschreibung als Text: Klartext, HTML oder E-Mail (.eml).

    Bei .eml wird der text/plain-Teil bevorzugt, sonst der HTML-Teil in Text
    umgewandelt; ohne Textteil ergibt sich "".
    """
    if path.suffix.lower() == ".eml":
        # Mit policy.default liefert der Parser EmailMessage (inkl. get_content)
        msg = cast(EmailMessage, email.message_from_bytes(path.read_bytes(), policy=policy.default))
        parts = list(msg.walk())
        for part in parts:
            if part.get_content_type() == "text/plain":
                return str(part.get_content())
        for part in parts:
            if part.get_content_type() == "text/html":
                return _strip_html(str(part.get_content()))
        return ""
    raw = path.read_text(encoding="utf-8")
    return _strip_html(raw) if re.search(r"<[a-zA-Z][^>]*>", raw) else raw


def _strip_html(html: str) -> str:
    import html2text

    h = html2text.HTML2Text()
    h.ignore_links = True
    h.ignore_images = True
    return str(h.handle(html))


def main() -> None:
    parser = argparse.ArgumentParser(description="Extrahiert .req aus Ausschreibungstext")
    parser.add_argument("ausschreibung", type=Path, help="Textdatei mit der Ausschreibung")
    parser.add_argument("--output", "-o", type=Path, default=None, help="Ausgabe .req Datei")
    parser.add_argument("--name", "-n", type=str, default=None, help="Name/ID der Anforderung")
    args = parser.parse_args()

    text = _read_text(args.ausschreibung)
    name = args.name or args.ausschreibung.stem.replace("-", "_").replace(" ", "_")
    out = args.output or args.ausschreibung.with_suffix(".req")

    anf = extract_and_write_req(text, out, name=name)

    print(f"Rolle:      {anf.rolle}")
    print(f"must_have:  {', '.join(anf.must_have)}")
    if anf.nice_to_have:
        print(f"nice_to_have: {', '.join(anf.nice_to_have)}")
    print(f"\nReq-Datei geschrieben: {out}")

    done_dir = args.ausschreibung.parent / "done"
    done_dir.mkdir(exist_ok=True)
    dest = done_dir / args.ausschreibung.name
    args.ausschreibung.rename(dest)
    print(f"Quelle verschoben:     {dest}")


if __name__ == "__main__":
    main()
