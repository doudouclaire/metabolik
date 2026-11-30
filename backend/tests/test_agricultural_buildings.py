"""Les batiments agricoles, decision S73 du 11 novembre 2026.

Un seul type : structure beton et charpente bois, couverture et bardage en
tole d'acier, hangar ferme, 40 ans de duree de vie. Masses deduites d'un
hangar type de 20 x 30 m valide par l'utilisatrice.
"""

from __future__ import annotations

import math

import pytest

from backend.scientific.aggregation import Origin, compute_metabolism
from backend.scientific.modules.buildings import agricultural as b
from backend.scientific.modules.buildings.agricultural import (
    AgriculturalBuildingAnomaly,
    AgriculturalBuildingInput,
    compute_agricultural_buildings,
    masses_per_m2,
)
from backend.scientific.profiles import Profile
from backend.scientific.sankey import build_sankey
from backend.scientific.values import declared, unknown
from backend.scientific.sample_districts import (
    RURAL_TOWN,
    BUSINESS_PARK,
    shared_parameters,
)

V1 = Profile.V1


def _input(area=1_000.0, share=1.0, m=1.0, r=0.0, d=0.0, state=0.9):
    def v(x, unit="share"):
        return None if x is None else declared(x, unit=unit, source="essai")

    return AgriculturalBuildingInput(
        ground_area_m2=v(area, "m2"),
        paved_share=v(share),
        maintenance=v(m),
        repurposing=v(r),
        demolition=v(d),
        condition=v(state, ""),
    )


class TestTypicalShed:
    def test_validated_dimensions(self):
        assert (b.WIDTH_M, b.LENGTH_M, b.HEIGHT_M) == (20.0, 30.0, 6.0)
        assert b.SLOPE_DEGREES == 15.0
        assert b.NUMBER_OF_POSTS == 12
        assert b.CLAD_SHARE == 1.0  # hangar ferme
        assert b.PAVING_THICKNESS_M == 0.12
        assert b.LIFETIME_YEARS == 40.0

    def test_concrete(self):
        expected_fixed = (12 * 0.8 * 2.5 + 12 * 0.09 * 6 * 2.5) / 600
        assert b.FIXED_CONCRETE_T_PER_M2 == pytest.approx(expected_fixed)
        assert masses_per_m2(1.0)["concrete"] == pytest.approx(0.300 + 0.067)
        assert masses_per_m2(0.0)["concrete"] == pytest.approx(0.067)

    def test_steel(self):
        cladding = 2 * 50 * 6 + 400 * math.tan(math.radians(15)) / 2
        sheet_metal = 7.18e-3 / math.cos(math.radians(15)) + 7.18e-3 * cladding / 600
        assert masses_per_m2(1.0)["steel"] == pytest.approx(
            sheet_metal + 0.0395 * 0.367
        )

    def test_wood(self):
        assert masses_per_m2(1.0)["wood"] == pytest.approx(
            0.025 * 0.42 / math.cos(math.radians(15))
        )

    def test_three_times_and_industrial_light_more_half(self):
        assert sum(masses_per_m2(1.0).values()) == pytest.approx(0.408, abs=0.001)

    def test_each_assumption_with_source(self):
        for name in ("TYPICAL_SHED_SOURCE", "PAVING_SOURCE", "SHEET_METAL_SOURCE",
                    "REINFORCEMENT_SOURCE", "FRAMING_SOURCE",
                    "WOOD_DENSITY_SOURCE", "LIFETIME_SOURCE"):
            assert len(getattr(b, name)) > 40, name


class TestCalculation:
    def test_stock(self):
        r = compute_agricultural_buildings(_input(area=1_000, share=0.5), V1)
        expected = masses_per_m2(0.5)
        for material, mass in r.stocks_t.items():
            assert mass == pytest.approx(1_000 * expected[material])
        assert r.rate.maintenance == 1.0
        assert r.anomalies == ()

    def test_no_building(self):
        r = compute_agricultural_buildings(AgriculturalBuildingInput.none_declared("rien"), V1)
        assert r.stock_total_t == 0.0
        assert r.rate is None
        assert r.anomalies == ()

    def test_unknown_area_is_not_zero(self):
        input_data = AgriculturalBuildingInput(ground_area_m2=unknown(unit="m2"))
        r = compute_agricultural_buildings(input_data, V1)
        assert r.stock_total_t is None
        assert AgriculturalBuildingAnomaly.MISSING_AREA in r.anomalies

    def test_paved_share_is_required(self):
        r = compute_agricultural_buildings(_input(share=None), V1)
        assert r.stock_total_t is None
        assert AgriculturalBuildingAnomaly.MISSING_PAVED_SHARE in r.anomalies

    def test_rate_are_required(self):
        r = compute_agricultural_buildings(_input(m=None), V1)
        assert r.rate is None
        assert AgriculturalBuildingAnomaly.MISSING_RATE in r.anomalies

    def test_state_with_three_values(self):
        r = compute_agricultural_buildings(_input(state=0.7), V1)
        assert AgriculturalBuildingAnomaly.UNKNOWN_STATE in r.anomalies


def _metabolism(district):
    return compute_metabolism(
        district.inputs(shared_parameters()), V1, reference_ratios=True,
    )


class TestInDistrict:
    def test_rural_town(self):
        m = _metabolism(RURAL_TOWN)
        building = m.state.buildings.agricultural
        assert building.stocks_t["concrete"] == pytest.approx(2_800 * masses_per_m2(0.8)["concrete"])
        concrete = next(f for f in m.flows.flows if f.key == "agricultural:concrete")
        # renouvellement : stock / (40 ans x etat moyen 0,9)
        assert concrete.annual_flow_t == pytest.approx(building.stocks_t["concrete"] / (40 * 0.9))
        assert concrete.annual_flow_t + concrete.remaining_stock_t == pytest.approx(
            building.stocks_t["concrete"]
        )
        assert m.balance.closed is True

    def test_district_without_agriculture(self):
        m = _metabolism(BUSINESS_PARK)
        assert m.state.buildings.agricultural.stock_total_t == 0.0
        assert m.balance.closed is True
        assert m.is_complete

    def test_sankey(self):
        m = _metabolism(RURAL_TOWN)
        g = build_sankey(m)
        edges = {(a.source, a.target): a.mass_t for a in g.edges}
        total = m.state.buildings.agricultural.stock_total_t
        assert edges[("agricultural-building", "agriculture")] == pytest.approx(total)
        assert edges[("concrete", "agricultural-building")] > 0
        assert edges[("steel", "agricultural-building")] > 0
        assert edges[("wood", "agricultural-building")] > 0
        assert ("agriculture", "maintenance") in edges
        assert g.imbalances() == {}

    def test_reference_districts_move_not(self):
        from backend.scientific.inputs import load_reference_sets

        input_sets = load_reference_sets()
        nc = compute_metabolism(input_sets["noisy_champ"], V1, reference_ratios=True)
        assert nc.stock_total_t == pytest.approx(558_677.168200, abs=1e-6)
        assert nc.stocks.by_origin(Origin.AGRICULTURAL_PRODUCTION) is None


def test_buildings_total_includes_agricultural_buildings():
    """S80 : le total des batiments compte les batiments agricoles."""
    from backend.scientific.sample_districts import RURAL_TOWN, shared_parameters

    m = compute_metabolism(
        RURAL_TOWN.inputs(shared_parameters()), V1, reference_ratios=True
    )
    b = m.state.buildings
    assert b.agricultural.stock_total_t > 0
    assert b.total_t == pytest.approx(
        b.floor_buildings_total_t + b.agricultural.stock_total_t
    )
