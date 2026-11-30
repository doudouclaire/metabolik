"""Le dessin du Sankey : un SVG valide, fidele au graphe, et qui refuse
de dessiner ce qui n'est pas calculable."""

from __future__ import annotations

import xml.etree.ElementTree as ET

import pytest

from backend.scientific.aggregation import compute_metabolism
from backend.scientific.sankey_drawing import draw
from backend.scientific.profiles import Profile
from backend.scientific.sankey import build_sankey
from backend.scientific.sample_districts import (
    RURAL_TOWN,
    ALL_UNKNOWN,
    BUSINESS_PARK,
    shared_parameters,
)

SVG = "{http://www.w3.org/2000/svg}"


def _sankey(district):
    m = compute_metabolism(
        district.inputs(shared_parameters()),
        Profile.V1,
        reference_ratios=True,
    )
    return build_sankey(m)


@pytest.mark.parametrize("district", [RURAL_TOWN, BUSINESS_PARK], ids=lambda q: q.name)
def test_svg_is_valid_and_complete(district):
    sankey = _sankey(district)
    root = ET.fromstring(draw(sankey, district.name))
    texts = " ".join("".join(t.itertext()) for t in root.iter(f"{SVG}text"))
    not_zero = {
        name
        for a in sankey.edges
        if a.mass_t and a.mass_t > 1e-9
        for name in (a.source, a.target)
    }
    for name in not_zero:
        assert name in texts, name
    ribbons = list(root.iter(f"{SVG}path"))
    assert len(ribbons) == sum(
        1 for a in sankey.edges if a.mass_t and a.mass_t > 1e-9
    )


def test_nodes_hold_in_frame():
    root = ET.fromstring(draw(_sankey(BUSINESS_PARK), "essai"))
    height = float(root.get("height"))
    for rect in root.iter(f"{SVG}rect"):
        assert float(rect.get("y", 0)) + float(rect.get("height")) <= height


def test_not_computable_graph_is_not_draws():
    with pytest.raises(ValueError, match="non calculable"):
        draw(_sankey(ALL_UNKNOWN), "inconnu")


def test_nodes_show_absolute_values_without_percentage():
    """S82 : les etiquettes des noeuds ne portent que la masse, sans pourcentage."""
    root = ET.fromstring(draw(_sankey(BUSINESS_PARK), "essai"))
    for t in root.iter(f"{SVG}text"):
        assert "%" not in "".join(t.itertext())


def test_infrastructure_and_transport_form_a_single_category():
    """S82 : infrastructures et vehicules aboutissent a « infrastructure-transport »."""
    sankey = _sankey(RURAL_TOWN)
    names = {n for a in sankey.edges for n in (a.source, a.target)}
    assert "infrastructure-transport" in names
    assert not names & {"infrastructure", "transportation"}
    sources = {a.source for a in sankey.edges if a.target == "infrastructure-transport"}
    assert {"roads", "cars"} <= sources
