"""Zerlegt Profil-Texte in Sätze."""

from __future__ import annotations

import re

# Abkürzungen, nach denen ein Punkt keinen Satz beendet.
_ABKUERZUNGEN = (
    "z. B.", "z.B.", "d. h.", "d.h.", "u. a.", "u.a.", "o. ä.", "o.ä.", "i. d. R.", "i.d.R.",
    "bzw.", "ca.", "inkl.", "ggf.", "etc.", "usw.", "vs.", "Dr.", "Prof.", "Nr.", "Dipl.",
)  # fmt: skip
_SATZENDE_RE = re.compile(r"(?<=[.!?])\s+(?=[A-ZÄÖÜ0-9„\"(])")


def teile_in_saetze(text: str | None) -> list[str]:
    """Teilt einen Text in Sätze, ohne an Abkürzungen oder Ordnungszahlen zu trennen."""
    if not text or not text.strip():
        return []
    geschuetzt = " ".join(text.split())
    for abk in _ABKUERZUNGEN:
        geschuetzt = geschuetzt.replace(abk, abk.replace(".", "\x00").replace(" ", "\x01"))
    # Zahl mit Punkt vor Kleinschreibung ("am 3. des Monats") und Initialen ("A. Muster")
    geschuetzt = re.sub(r"(?<=\d)\.(?= [a-zäöü])", "\x00", geschuetzt)
    geschuetzt = re.sub(r"\b([A-ZÄÖÜ])\.(?= )", "\\1\x00", geschuetzt)
    saetze = []
    for teil in _SATZENDE_RE.split(geschuetzt):
        satz = teil.replace("\x00", ".").replace("\x01", " ").strip()
        if satz:
            saetze.append(satz if satz[-1] in ".!?" else satz + ".")
    return saetze
