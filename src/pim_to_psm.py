from __future__ import annotations

from typing import Any

import networkx as nx

from src.data_loader import Anforderungen
from src.knowledge_loader import KnowledgeBase, default_knowledge_base
from src.matching import (
    ProfilIndex,
    build_index,
    contains_term,
    match_term,
    wissensgebiet_texte,
)
from src.zielgruppe import kategorien_fuer_zielgruppe


def _ordne_schluesselkompetenzen(
    sk: dict[str, list[str]], zielgruppe: str | None
) -> list[dict[str, Any]]:
    """Ordnet die vier Kategorien gemäß Zielgruppe und benennt sie um.

    Leere Kategorien werden ausgelassen — Reihenfolge folgt PROMINENZ[stil].
    """
    ordered: list[dict[str, Any]] = []
    for key, label in kategorien_fuer_zielgruppe(zielgruppe):
        items = sk.get(key, [])
        if items:
            ordered.append({"key": key, "label": label, "items": items})
    return ordered


def _wg_index(data: dict[str, Any], kb: KnowledgeBase) -> ProfilIndex:
    """Index über ein einzelnes Wissensgebiet (Titel, Architekturstil, alle Items)."""
    items = [i for kat in data.get("kategorien", []) or [] for i in kat.get("items", []) or []]
    texte = wissensgebiet_texte(data.get("titel", ""), data.get("architekturstil", ""), items)
    return build_index(texte, [], kb)


def _projekt_index(
    data: dict[str, Any], wg_indizes: list[ProfilIndex], kb: KnowledgeBase
) -> ProfilIndex:
    """Index über ein Projekt: eigene Texte plus die Technik seiner Wissensgebiete."""
    eigene = [
        data.get("title", ""),
        data.get("rolle", ""),
        data.get("description", ""),
        *(data.get("keywords") or []),
        *(data.get("achievements") or []),
    ]
    index = build_index([], [t for t in eigene if t], kb)
    for wg in wg_indizes:
        index.techs |= wg.techs
        index.tech_text = " | ".join(t for t in (index.tech_text, wg.tech_text) if t)
        index.full_text = " | ".join(t for t in (index.full_text, wg.tech_text) if t)
    return index


# Gewichte der Projekt-Relevanz: Pflichtanforderung vor Wunsch vor Schlagwort/Branche.
GEWICHT_MUST = 3
GEWICHT_NICE = 2
GEWICHT_KEYWORD = 1
GEWICHT_BRANCHE = 1


def transform(
    pim: nx.DiGraph[str], anf: Anforderungen, kb: KnowledgeBase | None = None
) -> nx.DiGraph[str]:
    """M2M: annotiert PIM-Graph mit Relevanz-Metadaten und Zielgruppen-Ableitung.

    - Wissensgebiet-Knoten: matched / nice_to_have / relevant
    - Projekterfahrung-Knoten: treffer_must / treffer_nice / treffer_keywords /
      branche_passt / relevanz (gewichtete Summe) / relevant
    - Person-Knoten: schluesselkompetenzen_ordered (zielgruppen-spezifisch
      geordnet und umbenannt)

    Abgeglichen wird mit den Regeln aus `src/matching.py` — denselben, die
    Matcher und Advisory Layer verwenden.
    """
    kb = kb or default_knowledge_base()
    psm: nx.DiGraph[str] = pim.copy()

    wg_indizes: dict[str, ProfilIndex] = {}
    for node, data in psm.nodes(data=True):
        if data.get("type") != "Wissensgebiet":
            continue
        index = wg_indizes[node] = _wg_index(data, kb)
        matched = any(match_term(t, index, kb).matched for t in anf.must_have)
        nice = any(match_term(t, index, kb).matched for t in anf.nice_to_have)
        psm.nodes[node]["matched"] = matched
        psm.nodes[node]["nice_to_have"] = nice
        psm.nodes[node]["relevant"] = matched or nice

    branchen = [b.lower() for b in anf.branchen if b]
    for node, data in psm.nodes(data=True):
        node_type = data.get("type")
        if node_type == "Projekterfahrung":
            index = _projekt_index(
                data, [wg_indizes[n] for n in psm.successors(node) if n in wg_indizes], kb
            )
            treffer_must = [t for t in anf.must_have if match_term(t, index, kb).matched]
            treffer_nice = [t for t in anf.nice_to_have if match_term(t, index, kb).matched]
            treffer_keywords = [k for k in anf.keywords if contains_term(k, index.full_text)]
            # Branche: Bezeichner (z. B. `Finanzsektor`) oder Label der Branche des Projekts
            branche_label = str(data.get("branche", "")).lower()
            branche_id = str(data.get("branche_id", "")).lower().replace("_", " ")
            branche_passt = any(
                b == branche_id
                or contains_term(b, branche_label)
                or contains_term(branche_label, b)
                for b in branchen
            )
            psm.nodes[node]["treffer_must"] = treffer_must
            psm.nodes[node]["treffer_nice"] = treffer_nice
            psm.nodes[node]["treffer_keywords"] = treffer_keywords
            psm.nodes[node]["branche_passt"] = branche_passt
            psm.nodes[node]["relevanz"] = (
                GEWICHT_MUST * len(treffer_must)
                + GEWICHT_NICE * len(treffer_nice)
                + GEWICHT_KEYWORD * len(treffer_keywords)
                + (GEWICHT_BRANCHE if branche_passt else 0)
            )
            psm.nodes[node]["relevant"] = bool(treffer_must or treffer_nice)
        elif node_type == "Person":
            sk = data.get("schluesselkompetenzen")
            if sk:
                psm.nodes[node]["schluesselkompetenzen_ordered"] = _ordne_schluesselkompetenzen(
                    sk, anf.zielgruppe
                )

    return psm
