"""Dialog im Terminal: Der Profil-Inhaber prüft und ändert die vorgeschlagene Projektauswahl."""

from __future__ import annotations

import re
from collections.abc import Callable

from src.projektauswahl import Auswahl, Darstellung, Vorschlag, auswahl_aus

LABEL = {
    Darstellung.AUSFUEHRLICH: "ausführlich",
    Darstellung.GEKUERZT: "gekürzt",
    Darstellung.WEGLASSEN: "weggelassen",
}
_KUERZEL = {
    "a": Darstellung.AUSFUEHRLICH,
    "k": Darstellung.GEKUERZT,
    "w": Darstellung.WEGLASSEN,
}
HILFE = (
    "Ändern: Nummern und Kürzel, z. B. `3 k` oder `1,4-6 w`\n"
    "        a = ausführlich, k = gekürzt, w = weglassen\n"
    "Enter = übernehmen und speichern, v = zurück zum Vorschlag, q = abbrechen"
)
_BEFEHL_RE = re.compile(r"([\d\s,-]+?)\s*([akw])", re.IGNORECASE)


def _nummern(text: str, anzahl: int) -> list[int]:
    """Löst `1,4-6` in Nummern auf. ValueError bei Unlesbarem oder unbekannter Nummer."""
    result: list[int] = []
    for teil in re.split(r"[,\s]+", re.sub(r"\s*-\s*", "-", text.strip())):
        if not teil:
            continue
        von, _, bis = teil.partition("-")
        start, ende = int(von), int(bis) if "-" in teil else int(von)
        if not 1 <= start <= ende <= anzahl:
            raise ValueError(teil)
        result.extend(range(start, ende + 1))
    if not result:
        raise ValueError(text)
    return result


def zeige(vorschlaege: list[Vorschlag], auswahl: Auswahl) -> str:
    """Übersicht der Auswahl; Abweichungen vom Vorschlag sind mit * markiert."""
    zeilen = []
    for i, v in enumerate(vorschlaege, 1):
        p = v.projekt
        gewaehlt = auswahl[p.name]
        geaendert = gewaehlt != v.darstellung
        ende = "heute" if p.end == "today" else p.end
        marke = "*" if geaendert else " "
        zeilen.append(f"{i:3d} {marke}{LABEL[gewaehlt]:<12} {p.start} bis {ende}  {p.title}")
        hinweis = f" (Vorschlag: {LABEL[v.darstellung]})" if geaendert else ""
        zeilen.append(f"{'':18}{v.grund}{hinweis}")
    return "\n".join(zeilen)


def fuehre_dialog(
    vorschlaege: list[Vorschlag],
    auswahl: Auswahl,
    eingabe: Callable[[str], str] = input,
    ausgabe: Callable[[str], None] = print,
) -> Auswahl | None:
    """Lässt die Auswahl ändern. Gibt None zurück, wenn der Profil-Inhaber abbricht."""
    auswahl = dict(auswahl)
    ausgabe("\nProjektauswahl für diese Ausschreibung:\n")
    ausgabe(zeige(vorschlaege, auswahl))
    ausgabe("\n" + HILFE)
    while True:
        try:
            befehl = eingabe("\n> ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            return None
        if befehl == "q":
            return None
        if befehl == "":
            if all(d == Darstellung.WEGLASSEN for d in auswahl.values()):
                ausgabe("Mindestens ein Projekt muss im Profil bleiben.")
                continue
            return auswahl
        if befehl == "v":
            auswahl = auswahl_aus(vorschlaege)
        else:
            m = _BEFEHL_RE.fullmatch(befehl)
            try:
                if m is None:
                    raise ValueError(befehl)
                nummern = _nummern(m.group(1), len(vorschlaege))
            except ValueError:
                ausgabe(f"Nicht verstanden: {befehl!r}\n{HILFE}")
                continue
            for n in nummern:
                auswahl[vorschlaege[n - 1].projekt.name] = _KUERZEL[m.group(2)]
        ausgabe("\n" + zeige(vorschlaege, auswahl))
