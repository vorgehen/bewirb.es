from __future__ import annotations

from pathlib import Path

import pytest

from src.data_loader import Anforderungen, load_profile, load_requirements
from src.generators.word import _build_context, create_default_template, generate_word_file
from src.graph_builder import build_graph
from src.pim_to_psm import transform

pytestmark = pytest.mark.unit

_DATA = Path(__file__).parent.parent.parent.parent / "data" / "example"
EXAMPLE_PROFILE = _DATA / "example.profile"
EXAMPLE_REQ = _DATA / "example_job.req"


@pytest.fixture(scope="module")
def template_path(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("templates") / "profil.docx"
    create_default_template(path)
    return path


def test_create_default_template_creates_file(tmp_path: Path) -> None:
    tmpl = tmp_path / "test_template.docx"
    create_default_template(tmpl)
    assert tmpl.exists()
    assert tmpl.stat().st_size > 0


def test_build_context_has_required_keys() -> None:
    profil = load_profile(EXAMPLE_PROFILE)
    anf = load_requirements(EXAMPLE_REQ)
    g = build_graph(profil)
    psm = transform(g, anf)
    ctx = _build_context(psm, profil, anf)
    expected = (
        "person_title",
        "person_name",
        "person_qualifikation",
        "wissensgebiete",
        "projekte",
        "ausbildungen",
        "schluesselkompetenzen_kategorien",
        "werdegang",
        "zertifikate",
        "sprachen",
        "publikationen",
        "persoenliche_daten_liste",
        "kurzprofil_saetze",
        "contact_email",
        "zielrolle",
    )
    for key in expected:
        assert key in ctx


def test_build_context_kurzprofil_aus_profil() -> None:
    profil = load_profile(EXAMPLE_PROFILE)
    anf = load_requirements(EXAMPLE_REQ)
    g = build_graph(profil)
    psm = transform(g, anf)
    ctx = _build_context(psm, profil, anf)
    assert len(ctx["kurzprofil_saetze"]) >= 1
    assert all(s != "" for s in ctx["kurzprofil_saetze"])


def test_build_context_schluesselkompetenzen_kategorien_geordnet() -> None:
    """Aus example.profile + leerer Zielgruppe → Standard-Reihenfolge."""
    profil = load_profile(EXAMPLE_PROFILE)
    anf = Anforderungen()
    g = build_graph(profil)
    psm = transform(g, anf)
    ctx = _build_context(psm, profil, anf)
    kats = ctx["schluesselkompetenzen_kategorien"]
    assert len(kats) >= 1
    for kat in kats:
        assert "key" in kat and "label" in kat and "eintraege" in kat
        assert len(kat["eintraege"]) >= 1


def test_build_context_werdegang_und_zertifikate() -> None:
    profil = load_profile(EXAMPLE_PROFILE)
    anf = load_requirements(EXAMPLE_REQ)
    g = build_graph(profil)
    psm = transform(g, anf)
    ctx = _build_context(psm, profil, anf)
    assert len(ctx["werdegang"]) >= 1
    assert len(ctx["zertifikate"]) >= 1
    assert len(ctx["sprachen"]) >= 2


def test_build_context_auftraggeber_extern_hat_vorrang(tmp_path: Path) -> None:
    """Wenn auftraggeber.extern gesetzt ist, nutzt _build_context diesen Wert
    statt des internen label."""
    content = """
    branche IT { label: "IT" }
    auftraggeber Echt {
        label: "Echte Firma AG"
        extern: "Bundesoberbehörde"
    }
    wissensgebiet wg_java { titel: "Java" reihenfolge: 1 Sprache: ["Java"] }
    person P { title: "Dev" contact { email: "x@x.de" } }
    projekt Proj {
        title: "Test"
        auftraggeber: Echt
        branche: IT
        periode: 2024-01 to today
        rolle: "Architekt"
    }
    """
    f = tmp_path / "p.profile"
    f.write_text(content, encoding="utf-8")
    profil = load_profile(f)
    anf = Anforderungen()
    g = build_graph(profil)
    psm = transform(g, anf)
    ctx = _build_context(psm, profil, anf)
    proj_label = ctx["projekte"][0]["auftraggeber_label"]
    assert proj_label == "Bundesoberbehörde"
    assert "Echte Firma" not in proj_label


def test_build_context_persoenliche_daten_label_value() -> None:
    profil = load_profile(EXAMPLE_PROFILE)
    anf = load_requirements(EXAMPLE_REQ)
    g = build_graph(profil)
    psm = transform(g, anf)
    ctx = _build_context(psm, profil, anf)
    pd_liste = ctx["persoenliche_daten_liste"]
    assert len(pd_liste) >= 1
    for pd in pd_liste:
        assert "label" in pd and "value" in pd


def test_build_context_wissensgebiete_sorted_by_reihenfolge() -> None:
    profil = load_profile(EXAMPLE_PROFILE)
    anf = Anforderungen()
    g = build_graph(profil)
    psm = transform(g, anf)
    ctx = _build_context(psm, profil, anf)
    reihenfolgen = [int(w["reihenfolge"]) for w in ctx["wissensgebiete"]]
    assert reihenfolgen == sorted(reihenfolgen)


def test_build_context_projekte_have_required_fields() -> None:
    profil = load_profile(EXAMPLE_PROFILE)
    anf = Anforderungen()
    g = build_graph(profil)
    psm = transform(g, anf)
    ctx = _build_context(psm, profil, anf)
    for p in ctx["projekte"]:
        assert "title" in p
        assert "start" in p
        assert "end" in p
        assert "rolle" in p
        assert "achievements_str" in p


def test_generate_word_creates_docx(tmp_path: Path, template_path: Path) -> None:
    profil = load_profile(EXAMPLE_PROFILE)
    anf = load_requirements(EXAMPLE_REQ)
    g = build_graph(profil)
    psm = transform(g, anf)
    out = tmp_path / "profil_test.docx"
    generate_word_file(psm, profil, anf, out, template=template_path)
    assert out.exists()
    assert out.stat().st_size > 0


def _profil_mit_foto(tmp_path: Path, foto: str) -> Path:
    f = tmp_path / "foto.profile"
    f.write_text(
        f'person P {{ title: "Dev" foto: "{foto}" contact {{ email: "x@x.de" }} }}',
        encoding="utf-8",
    )
    return f


def _media_files(docx: Path) -> list[str]:
    import zipfile

    with zipfile.ZipFile(docx) as z:
        return [n for n in z.namelist() if n.startswith("word/media/")]


def test_generate_word_bettet_foto_ein(tmp_path: Path, template_path: Path) -> None:
    import struct
    import zlib

    def chunk(typ: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + typ + data + struct.pack(">I", zlib.crc32(typ + data))

    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", 3, 4, 8, 0, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(b"\x00\x80\x80\x80" * 4))
        + chunk(b"IEND", b"")
    )
    (tmp_path / "ich.png").write_bytes(png)
    profil = load_profile(_profil_mit_foto(tmp_path, "ich.png"))
    anf = Anforderungen()
    psm = transform(build_graph(profil), anf)
    out = tmp_path / "mit_foto.docx"
    generate_word_file(psm, profil, anf, out, template=template_path)
    assert len(_media_files(out)) == 1


def test_generate_word_ohne_foto_kein_bild(tmp_path: Path, template_path: Path) -> None:
    profil = load_profile(EXAMPLE_PROFILE)
    anf = Anforderungen()
    psm = transform(build_graph(profil), anf)
    out = tmp_path / "ohne_foto.docx"
    generate_word_file(psm, profil, anf, out, template=template_path)
    assert _media_files(out) == []


def test_generate_word_fehlendes_foto_bricht_ab(tmp_path: Path, template_path: Path) -> None:
    profil = load_profile(_profil_mit_foto(tmp_path, "gibtsnicht.jpg"))
    anf = Anforderungen()
    psm = transform(build_graph(profil), anf)
    with pytest.raises(FileNotFoundError, match="Foto"):
        generate_word_file(psm, profil, anf, tmp_path / "x.docx", template=template_path)


def test_generate_word_generic_no_req(tmp_path: Path, template_path: Path) -> None:
    profil = load_profile(EXAMPLE_PROFILE)
    anf = Anforderungen()
    g = build_graph(profil)
    psm = transform(g, anf)
    out = tmp_path / "profil_generic.docx"
    generate_word_file(psm, profil, anf, out, template=template_path)
    assert out.exists()
    assert out.stat().st_size > 0


def _docx_text(docx: Path) -> str:
    from docx import Document

    doc = Document(str(docx))
    parts = [p.text for p in doc.paragraphs]
    parts += [c.text for t in doc.tables for r in t.rows for c in r.cells]
    return "\n".join(parts)


def test_generate_word_erhaelt_sonderzeichen(tmp_path: Path, template_path: Path) -> None:
    """`&`, `<` und `>` dürfen im Word-Profil nicht verloren gehen (XML-Escaping)."""
    quelle = EXAMPLE_PROFILE.read_text(encoding="utf-8")
    assert 'rolle: "Senior Java Architekt"' in quelle
    profil_datei = tmp_path / "sonderzeichen.profile"
    quelle = quelle.replace(
        'rolle: "Senior Java Architekt"', 'rolle: "F&E-Leitung <Architektur>"', 1
    ).replace("Latenz um 40% reduziert", "Latenz & Durchsatz verbessert", 1)
    profil_datei.write_text(quelle, encoding="utf-8")
    profil = load_profile(profil_datei)
    anf = load_requirements(EXAMPLE_REQ)
    out = tmp_path / "out.docx"
    generate_word_file(
        transform(build_graph(profil), anf), profil, anf, out, template=template_path
    )
    text = _docx_text(out)
    assert "F&E-Leitung <Architektur>" in text
    # Wissensgebiet-Titel der Demo-Daten tragen ein `&`
    assert "Microservices & Cloud" in text
    # Aufzählungen (docxtpl.Listing) bleiben erhalten und werden nicht doppelt escaped
    assert "Latenz & Durchsatz verbessert" in text
    assert "&amp;" not in text


def test_kurzprofil_saetze_trennt_nicht_an_abkuerzungen() -> None:
    from src.generators.word import _kurzprofil_saetze

    text = "Architekt für Plattformen, z. B. Kubernetes bzw. OpenShift. Seit 2015 freiberuflich"
    assert _kurzprofil_saetze(text) == [
        "Architekt für Plattformen, z. B. Kubernetes bzw. OpenShift.",
        "Seit 2015 freiberuflich.",
    ]
    assert _kurzprofil_saetze("") == []
    assert _kurzprofil_saetze("Wirklich? Ja! Fertig.") == ["Wirklich?", "Ja!", "Fertig."]


def test_fmt_geburtstag_vertraegt_andere_schreibweisen() -> None:
    from src.generators.word import _fmt_geburtstag, _geburt_zeile

    assert _fmt_geburtstag("1980-05-17") == "17.05.1980"
    assert _fmt_geburtstag("17.05.1980") == "17.05.1980"
    assert _fmt_geburtstag("1980") == "1980"
    assert _fmt_geburtstag(None) == ""
    assert _geburt_zeile("1980-05-17", "Musterstadt") == (
        "Geburtsdatum",
        "17.05.1980 in Musterstadt",
    )
    assert _geburt_zeile("", "Musterstadt") == ("Geburtsort", "Musterstadt")
    assert _geburt_zeile("", "") == ("Geburtsdatum", "")
