"""Der Loader meldet widersprüchliche Profil-Dateien, statt still etwas zu verwerfen."""

from pathlib import Path

import pytest

from src.data_loader import load_profile
from src.knowledge_loader import load_knowledge_base

EXAMPLE_PROFILE = Path(__file__).parent.parent.parent / "data" / "example" / "example.profile"


def _profil_mit(tmp_path: Path, alt: str, neu: str) -> Path:
    text = EXAMPLE_PROFILE.read_text(encoding="utf-8")
    assert alt in text, f"Anker {alt!r} fehlt in den Demo-Daten"
    ziel = tmp_path / "test.profile"
    ziel.write_text(text.replace(alt, neu, 1), encoding="utf-8")
    return ziel


def _erster_zeitraum() -> str:
    for zeile in EXAMPLE_PROFILE.read_text(encoding="utf-8").splitlines():
        if zeile.strip().startswith("periode:"):
            return zeile.strip()
    raise AssertionError("keine periode in den Demo-Daten")


def test_monat_13_wird_abgelehnt(tmp_path: Path) -> None:
    pfad = _profil_mit(tmp_path, _erster_zeitraum(), "periode: 2020-13 to 2021-01")
    with pytest.raises(ValueError, match="kein gültiger Monat"):
        load_profile(pfad)


def test_ende_vor_beginn_wird_abgelehnt(tmp_path: Path) -> None:
    pfad = _profil_mit(tmp_path, _erster_zeitraum(), "periode: 2021-05 to 2020-01")
    with pytest.raises(ValueError, match="liegt vor dem Beginn"):
        load_profile(pfad)


def test_doppelte_branche_wird_abgelehnt(tmp_path: Path) -> None:
    text = EXAMPLE_PROFILE.read_text(encoding="utf-8")
    ziel = tmp_path / "test.profile"
    ziel.write_text(
        text + '\nbranche Doppelt { label: "A" }\nbranche Doppelt { label: "B" }\n',
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="mehrfach definiert"):
        load_profile(ziel)


def test_demo_profil_bleibt_ladbar() -> None:
    assert load_profile(EXAMPLE_PROFILE).projekte


def test_rollen_tragen_sfia_spanne_und_abgrenzung() -> None:
    rollen = load_knowledge_base().roles
    assert any(r.sfia_min and r.sfia_max and r.sfia_min <= r.sfia_max for r in rollen)
    assert any(r.abgrenzung for r in rollen)
