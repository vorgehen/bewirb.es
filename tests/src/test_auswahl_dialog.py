from __future__ import annotations

from collections.abc import Callable

import pytest

from src.auswahl_dialog import fuehre_dialog
from src.models import Auftraggeber, Branche, Projekterfahrung
from src.projektauswahl import Auswahl, Darstellung, Vorschlag, auswahl_aus

pytestmark = pytest.mark.unit

A, K, W = Darstellung.AUSFUEHRLICH, Darstellung.GEKUERZT, Darstellung.WEGLASSEN


def _vorschlaege() -> list[Vorschlag]:
    return [
        Vorschlag(
            Projekterfahrung(
                name=f"P{i}",
                title=f"Projekt {i}",
                auftraggeber=Auftraggeber(),
                branche=Branche(),
                start="2020-01",
                end="today",
            ),
            A,
            f"Grund {i}",
        )
        for i in range(1, 5)
    ]


def _eingaben(*zeilen: str) -> Callable[[str], str]:
    it = iter(zeilen)

    def lies(_: str) -> str:
        try:
            return next(it)
        except StopIteration:
            raise EOFError from None

    return lies


def _dialog(*zeilen: str) -> tuple[Auswahl | None, str]:
    texte: list[str] = []
    v = _vorschlaege()
    return fuehre_dialog(v, auswahl_aus(v), _eingaben(*zeilen), texte.append), "\n".join(texte)


def test_enter_uebernimmt_den_vorschlag_mit_begruendung() -> None:
    auswahl, text = _dialog("")
    assert auswahl == {"P1": A, "P2": A, "P3": A, "P4": A}
    assert "Grund 3" in text and "bis heute" in text


@pytest.mark.parametrize(
    ("befehl", "erwartet"),
    [
        ("2 k", [A, K, A, A]),
        ("2k", [A, K, A, A]),
        ("1,3-4 W", [W, A, W, W]),
        ("1 3 k", [K, A, K, A]),
        ("2 - 3 k", [A, K, K, A]),
    ],
)
def test_aenderung(befehl: str, erwartet: list[Darstellung]) -> None:
    auswahl, text = _dialog(befehl, "")
    assert auswahl is not None
    assert list(auswahl.values()) == erwartet
    assert "(Vorschlag: ausführlich)" in text


@pytest.mark.parametrize("befehl", ["5 k", "0 k", "3-2 k", "2", "k", "2 x", "-k", "1-2-3 k", ", k"])
def test_unverstaendliche_eingabe_aendert_nichts(befehl: str) -> None:
    auswahl, text = _dialog(befehl, "")
    assert auswahl is not None and set(auswahl.values()) == {A}
    assert "Nicht verstanden" in text


def test_zurueck_zum_vorschlag() -> None:
    auswahl, _ = _dialog("1-4 k", "v", "")
    assert auswahl is not None and set(auswahl.values()) == {A}


def test_abbruch() -> None:
    assert _dialog("1 w", "q")[0] is None
    assert _dialog("1 w")[0] is None  # Eingabe endet


def test_mindestens_ein_projekt_bleibt() -> None:
    auswahl, text = _dialog("1-4 w", "", "2 k", "")
    assert auswahl == {"P1": W, "P2": K, "P3": W, "P4": W}
    assert "Mindestens ein Projekt" in text
