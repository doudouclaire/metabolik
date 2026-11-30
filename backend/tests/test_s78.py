"""Decision S78 du 12 novembre 2026 : cinq retouches avant la tache suivante.

1. compostage alimentaire a 3 % des dechets (le classeur appliquait deux fois
   la part gaspillee) ; 2. pertes de recolte compostees a 66 % ; 3. beton RASMI
   des batiments en brique et en bois (pas la meuliere) ; 4. le papier avec les
   materiaux dans le Sankey V1 ; 5. plus d'espaces verts au bourg rural.
"""

from __future__ import annotations

import pytest

from backend.scientific.aggregation import compute_metabolism
from backend.scientific.inputs import load_reference_sets
from backend.scientific.modules import buildings as b
from backend.scientific.modules import waste
from backend.scientific.modules.buildings import BuildingMaterial as MB, Typology
from backend.scientific.profiles import Profile
from backend.scientific.sankey import build_sankey
from backend.scientific.sample_districts import RURAL_TOWN, shared_parameters

V1 = Profile.V1


@pytest.fixture(scope="module")
def nc():
    inputs = load_reference_sets()["noisy_champ"]
    return inputs, compute_metabolism(inputs, V1, reference_ratios=True)


@pytest.fixture(scope="module")
def town():
    return compute_metabolism(
        RURAL_TOWN.inputs(shared_parameters()), V1, reference_ratios=True
    )


def test_1_food_composting_with_three_for_hundred(nc):
    inputs, m = nc
    assert inputs.value(177).number == pytest.approx(0.009)  # le classeur
    stream = m.fate.stream(waste.WasteMaterial.ORGANIC_FOOD)
    assert stream.upstream_rate == pytest.approx(0.03)
    assert stream.to(waste.Destination.COMPOSTING) == pytest.approx(
        0.03 * stream.annual_flow_t
    )


def test_1_without_reference_ratios_the_declared_rate_is_kept():
    inputs = load_reference_sets()["noisy_champ"]
    m = compute_metabolism(inputs, V1)
    stream = m.fate.stream(waste.WasteMaterial.ORGANIC_FOOD)
    assert stream.upstream_rate == pytest.approx(0.009)


def test_harvest_2_losses_with_sixty_six_for_hundred(town):
    stream = town.fate.stream(waste.WasteMaterial.ORGANIC_FOOD)
    assert stream.share_with_own_rate_t == pytest.approx(15.012)
    assert stream.own_rate == pytest.approx(0.66)
    remainder = stream.annual_flow_t - stream.share_with_own_rate_t
    assert stream.to(waste.Destination.COMPOSTING) == pytest.approx(
        0.03 * remainder + 0.66 * 15.012
    )
    assert stream.closed_balance is True


def test_variants_3_rasmi_concrete():
    assert b.INDIVIDUAL_MASONRY_CONCRETE_PER_M2 == pytest.approx(0.621)
    assert b.COLLECTIVE_MASONRY_CONCRETE_PER_M2 == pytest.approx(0.238)
    assert b.COMMERCIAL_MASONRY_CONCRETE_PER_M2 == pytest.approx(0.46524)
    assert b.INDIVIDUAL_TIMBER_FRAME_CONCRETE_PER_M2 == pytest.approx(0.343)
    assert b.COLLECTIVE_TIMBER_FRAME_CONCRETE_PER_M2 == pytest.approx(0.2185)
    assert b.COMMERCIAL_TIMBER_FRAME_CONCRETE_PER_M2 == pytest.approx(0.3735)
    assert "fondations" in b.VARIANTS_CONCRETE_CAVEAT


def test_3_concrete_follows_building_lifetime(town):
    durations = {
        f.key.split(":")[1]: f.transition.lifetime_years
        for f in town.flows.flows
        if f.key.startswith("V1:beton_") and f.transition
    }
    assert "beton_meuliere_residentiel" not in durations  # retire le 12 novembre
    assert durations["beton_brique_residentiel"] == 150.0
    assert durations["beton_bois_residentiel"] == 100.0


def test_concrete_3_no_for_millstone(town):
    """Retire a la demande de l'utilisatrice : une meuliere d'avant 1930 a
    rarement des dalles, et la mediane RASMI la doublait."""
    stocks = town.state.buildings.by_typology(Typology.RESIDENTIAL).stocks_t
    assert "concrete_millstone" not in {m.value for m in stocks}
    assert not hasattr(MB, "BETON_MEULIERE")
    # la brique du bourg, elle, porte son beton
    assert stocks[MB.BRICK_CONCRETE] > 0


def test_4_paper_with_materials(nc):
    _, m = nc
    sankey = build_sankey(m)
    edges = {(a.source, a.target) for a in sankey.edges}
    assert ("timber", "paper") in edges
    assert ("wood", "paper") not in edges
    assert sankey.column("paper") == sankey.column("wood") == 1



def test_green_spaces_5_more_to_town(town):
    vegetation = town.state.vegetation
    assert vegetation.tree_stock_t == pytest.approx(3_000 * 3.0)


def test_s86_rasmi_steel_of_the_variants():
    """S86 : l'acier RASMI des batiments en brique et en bois, medianes OECD_EU15."""
    from backend.scientific.modules.buildings import (
        BuildingsInput, BuildingMaterial, Typology, compute_buildings,
    )
    from backend.scientific.profiles import Profile
    from backend.scientific.values import declared, explicit_zero

    assert b.COLLECTIVE_MASONRY_STEEL_PER_M2 == pytest.approx(0.02165)
    assert b.INDIVIDUAL_MASONRY_STEEL_PER_M2 == pytest.approx(0.03621)
    assert b.COMMERCIAL_MASONRY_STEEL_PER_M2 == pytest.approx(0.0236)
    assert b.COLLECTIVE_TIMBER_FRAME_STEEL_PER_M2 == pytest.approx(0.0175)
    assert b.INDIVIDUAL_TIMBER_FRAME_STEEL_PER_M2 == pytest.approx(0.03409)
    # le commercial en bois prend le collectif en bois, comme son bois (S77)
    assert b.COMMERCIAL_TIMBER_FRAME_STEEL_PER_M2 == b.COLLECTIVE_TIMBER_FRAME_STEEL_PER_M2

    fields = [f for f in BuildingsInput.__dataclass_fields__ if f.endswith("_m2")]

    def steel_of(field):
        kw = {f: explicit_zero("x", unit="m2") for f in fields}
        kw[field] = declared(1000.0, unit="m2", source="essai")
        r = compute_buildings(BuildingsInput(**kw), Profile.V1)
        return sum(
            (t.stocks_t.get(m) or 0.0)
            for t in r.typologies
            for m in (BuildingMaterial.STEEL, BuildingMaterial.BRICK_STEEL,
                      BuildingMaterial.WOOD_STEEL)
        )

    assert steel_of("wood_collective_housing_m2") == pytest.approx(17.5)
    assert steel_of("brick_individual_housing_m2") == pytest.approx(36.21)
    # la meuliere n'a ni beton (S78) ni acier (S86)
    assert steel_of("millstone_individual_housing_m2") == 0.0
