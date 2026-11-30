"""Entrees = sorties pour le quartier entier : la condition du Sankey.

Exigence de l'utilisatrice, 10 novembre 2026 : « le test input = output doit
obligatoirement etre implemente, car sinon le Sankey ne peut pas
fonctionner ».

Le controle reprend le controle de bouclage du classeur :

    stock total = flux annuels + stock restant + consomme + exporte

soit les quatre noeuds de droite des Sankey du classeur. Il est verifie sur
les deux quartiers de reference et sur les huit quartiers d'essai.

Avant le 10 novembre 2026, il aurait echoue sur tous les quartiers habites
en V1 : les emballages metalliques sortaient sans etre entres (S64).
"""

from __future__ import annotations


import pytest

from backend.scientific import balance
from backend.scientific.aggregation import (
    PRODUCTION_WASTE_MATERIAL,
    FlowMaterial,
    Origin,
    aggregate_annual_flows,
    aggregate_stocks,
    compute_metabolism,
    state_from_inputs,
)
from backend.scientific.inputs import load_reference_sets
from backend.scientific.modules import waste
from backend.scientific.modules.industry import IndustrialMaterial
from backend.scientific.profiles import Profile
from backend.scientific.sample_districts import (
    ALL,
    ALL_UNKNOWN,
    ALL_EXPLICIT_ZERO,
    SINGLE_BUILDING,
    BUSINESS_PARK,
    shared_parameters,
)

DISTRICTS = ["noisy_champ", "republique"]
V1 = Profile.V1
TOLERANCE = 1e-6


@pytest.fixture(scope="module")
def input_sets():
    return load_reference_sets()


@pytest.fixture(scope="module")
def metabolisms(input_sets):
    return {
        (q, p): compute_metabolism(
            input_sets[q], p, reference_ratios=(p is V1)
        )
        for q in DISTRICTS
        for p in Profile
    }


def _sample(district, profile):
    shared = shared_parameters()
    inputs = district.inputs(shared)
    state = state_from_inputs(
        inputs,
        profile,
        reference_ratios=True,
    )
    stocks = aggregate_stocks(state)
    flows = aggregate_annual_flows(state, inputs, stocks)
    return state, stocks, flows, balance.district_balance(state, stocks, flows)


# ==========================================================================
# Les quartiers de reference
# ==========================================================================


class TestReferenceDistrictsClose:
    @pytest.mark.parametrize("profile", list(Profile), ids=lambda p: p.value)
    @pytest.mark.parametrize("district", DISTRICTS)
    def test_inputs_equal_outputs(self, metabolisms, district, profile):
        b = metabolisms[(district, profile)].balance
        assert b.closed is True
        assert b.gap_t == pytest.approx(0.0, abs=TOLERANCE)


    def test_10_november_v1_targets(self, metabolisms):
        """Cibles revisees par S64 et S65."""
        nc = metabolisms[("noisy_champ", V1)]
        rep = metabolisms[("republique", V1)]
        assert nc.stock_total_t == pytest.approx(558_677.168200, abs=1e-6)
        assert nc.total_annual_flow_t == pytest.approx(17_446.829723, abs=1e-6)
        assert rep.stock_total_t == pytest.approx(646_723.470640, abs=1e-6)
        assert rep.total_annual_flow_t == pytest.approx(8_581.311927, abs=1e-6)


# ==========================================================================
# Les huit quartiers d'essai
# ==========================================================================


class TestSampleDistrictsClose:
    @pytest.mark.parametrize("district", ALL, ids=lambda q: q.name)
    def test_in_v1(self, district):
        """Tout quartier calculable boucle ; l'inconnu reste inconnu."""
        _, _, _, b = _sample(district, V1)
        if district is ALL_UNKNOWN:
            assert b.closed is None
            assert b.gap_t is None
        else:
            assert b.closed is True, (district.name, b.gap_t)

    def test_district_all_zero_equals_everywhere_zero(self):
        _, _, _, b = _sample(ALL_EXPLICIT_ZERO, V1)
        for term in (
            b.inputs_t, b.annual_flows_t, b.remaining_stock_t,
            b.consumed_t, b.exported_t,
        ):
            assert term == 0.0

    def test_single_consumed_building_nor_does_not_export(self):
        _, _, _, b = _sample(SINGLE_BUILDING, V1)
        assert b.consumed_t == 0.0
        assert b.exported_t == 0.0
        assert b.closed is True


# ==========================================================================
# Les deux defauts trouves le 10 novembre 2026 (S64)
# ==========================================================================


class TestMetalPackagingEnterAndLeave:
    """S64 : ils sortaient en dechets sans etre jamais entres dans le stock."""

    @pytest.mark.parametrize("district", DISTRICTS)
    def test_v1_stock_carries_packaging(self, metabolisms, district):
        m = metabolisms[(district, V1)]
        for key in ("emballages_acier", "emballages_aluminium"):
            stock = next(a for a in m.stocks.stocks if a.source.key == key)
            item = m.state.consumption.item(key)
            assert stock.selected is True
            assert stock.value_t == pytest.approx(item.mass_t)
            # tout ce qui entre sort dans l'annee
            assert item.annual_flow_t == pytest.approx(item.mass_t)


    def test_5135_kg_per_resident(self, metabolisms, input_sets):
        """6,5 % de 79 kg : la masse qui manquait a chaque quartier."""
        m = metabolisms[("noisy_champ", V1)]
        packaging = sum(
            a.value_t
            for a in m.stocks.stocks
            if a.source.key in ("emballages_acier", "emballages_aluminium")
        )
        residents = input_sets["noisy_champ"].value(3).number
        assert packaging / residents * 1000 == pytest.approx(5.135)


class TestProductionWasteEnterInFlow:
    """S64 et S65 : calcules depuis le 9 novembre, ils n'etaient repris par
    aucune ligne de l'agregation."""

    def test_streams_table(self):
        # « autres » est exportee sans dechet (S65) ; le vegetal et l'animal
        # ne sont plus des productions industrielles en V1 (S74)
        assert set(PRODUCTION_WASTE_MATERIAL) == set(IndustrialMaterial) - {
            IndustrialMaterial.OTHERS,
            IndustrialMaterial.PLANT,
            IndustrialMaterial.ANIMAL,
        }

    def test_noisy_champ(self, metabolisms):
        m = metabolisms[("noisy_champ", V1)]
        production = m.state.production
        assert production.total_collected_waste_t == pytest.approx(383.973)
        assert m.flows.by_origin(Origin.INDUSTRIAL_PRODUCTION) == (
            pytest.approx(383.973)
        )
        # exporte = production moins ses dechets, « autres » en entier
        assert m.balance.exported_t == pytest.approx(3_060.7 - 383.973)

    def test_join_waste_module(self, metabolisms):
        """Le papier de production est oriente avec le papier du quartier."""
        m = metabolisms[("noisy_champ", V1)]
        paper = m.fate.stream(waste.WasteMaterial.PAPER)
        without_production = sum(
            f.annual_flow_t
            for f in m.flows.flows
            if f.material is FlowMaterial.PAPER
            and f.selected
            and f.origin is not Origin.INDUSTRIAL_PRODUCTION
        )
        assert paper.annual_flow_t == pytest.approx(without_production + 299.88)
        assert m.fate.closed_balance is True

    def test_business_park(self):
        state, _, flows, b = _sample(BUSINESS_PARK, V1)
        assert state.production.total_collected_waste_t == pytest.approx(552.0)
        assert flows.by_origin(Origin.INDUSTRIAL_PRODUCTION) == (
            pytest.approx(552.0)
        )
        assert b.exported_t == pytest.approx(4_510.0 - 552.0)
        assert b.closed is True


class TestBalanceMasksNothing:
    def test_unknown_term_returns_not_computable_balance(self):
        b = balance.DistrictBalance(
            inputs_t=100.0,
            annual_flows_t=10.0,
            remaining_stock_t=None,
            consumed_t=0.0,
            exported_t=0.0,
        )
        assert b.outputs_t is None
        assert b.closed is None

    def test_gap_is_failure(self):
        b = balance.DistrictBalance(
            inputs_t=100.0,
            annual_flows_t=10.0,
            remaining_stock_t=80.0,
            consumed_t=5.0,
            exported_t=0.0,
        )
        assert b.gap_t == pytest.approx(5.0)
        assert b.closed is False
