"""Das Kleist-Beispiel hält, was docs/beispiel_kleist.md zeigt."""

from datetime import date
from pathlib import Path

import pytest
from docx import Document

from src.advisor import EMPFOHLEN, NICHT_EMPFOHLEN, evaluate_offer
from src.data_loader import load_profile, load_requirements
from src.generators.word import generate_word_file
from src.graph_builder import build_graph
from src.knowledge_loader import default_knowledge_base
from src.pim_to_psm import transform
from src.projektauswahl import Darstellung, auswahl_aus, schlage_vor, wende_an

pytestmark = pytest.mark.unit

BEISPIEL = Path(__file__).parent.parent.parent / "data" / "example"
A, G, W = Darstellung.AUSFUEHRLICH, Darstellung.GEKUERZT, Darstellung.WEGLASSEN
PROJEKTE = [
    "Berliner_Abendblaetter",
    "Phoebus",
    "Erzaehlungen",
    "Hermannsschlacht",
    "Der_zerbrochne_Krug",
]


@pytest.mark.parametrize(
    ("req", "empfehlung", "score", "darstellungen"),
    [
        ("kleist_chefredaktion.req", EMPFOHLEN, 1.0, [A, G, G, W, W]),
        ("kleist_java_architekt.req", NICHT_EMPFOHLEN, 0.0, [A, A, A, A, A]),
    ],
)
def test_kleist_beispiel(
    tmp_path: Path, req: str, empfehlung: str, score: float, darstellungen: list[Darstellung]
) -> None:
    profil = load_profile(BEISPIEL / "kleist.profile")
    anf = load_requirements(BEISPIEL / req)
    ergebnis = evaluate_offer(profil, anf, default_knowledge_base())
    assert (ergebnis.empfehlung, ergebnis.score) == (empfehlung, score)

    psm = transform(build_graph(profil), anf)
    auswahl = auswahl_aus(schlage_vor(psm, profil, date(2027, 1, 1)))
    assert auswahl == dict(zip(PROJEKTE, darstellungen, strict=True))

    out = tmp_path / "kleist.docx"
    vorlage = BEISPIEL / "kleist_vorlage.docx"
    generate_word_file(wende_an(psm, auswahl), profil, anf, out, template=vorlage)
    doc = Document(str(out))
    ueberschriften = [p.text for p in doc.paragraphs]
    assert "Fachwissen" in ueberschriften and "IT-Know-How" not in ueberschriften
    zellen = "\n".join(c.text for t in doc.tables for r in t.rows for c in r.cells)
    assert "{{" not in zellen and "{%" not in zellen
    assert ("Die Hermannsschlacht" in zellen) == (W not in darstellungen)
