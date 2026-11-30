"""Les flux annuels agreges, et le metabolisme complet d'un bout a l'autre.

Le test le plus important du depot : un jeu d'entrees entre, les six modules
tournent, les stocks sont annualises, les flux sont rassembles par matiere et
oriente vers les cinq destinations — et tout doit retrouver le classeur.
"""

from __future__ import annotations


import pytest

from backend.scientific import transitions
from backend.scientific.annual_flows import AGRICULTURAL_PAIRS
from backend.scientific.aggregation import (
    MODULE_FLOWS,
    WASTE_MODULE_MATERIAL,
    DOUBLE_RATE_APPLICATION_REASON,
    FlowMaterial,
    Origin,
    SOURCES,
    PAIRS,
    WORKBOOK_PAIRS,
    NEW_PAIRS_IN_V1,
    aggregate_annual_flows,
    compute_metabolism,
)
from backend.scientific.inputs import load_reference_sets
from backend.scientific.modules import waste
from backend.scientific.inputs import InputSet
from backend.scientific.profiles import Profile

DISTRICTS = ["noisy_champ", "republique"]
V1 = Profile.V1

REFERENCE_FLOW = {
    "noisy_champ": 16_118.4984352163,
    "republique": 8_938.34002482546,
}
REFERENCE_STOCKS = {
    "noisy_champ": 527_586.243091667,
    "republique": 635_893.378266667,
}


@pytest.fixture(scope="module")
def input_sets():
    return load_reference_sets()


@pytest.fixture(scope="module")
def metabolisms(input_sets):
    return {
        (district, V1): compute_metabolism(input_sets[district], V1)
        for district in DISTRICTS
    } | {
        (district, V1): compute_metabolism(
            input_sets[district], V1, reference_ratios=True
        )
        for district in DISTRICTS
    }


# --------------------------------------------------------------------------


class TestFlowTable:
    def test_twenty_four_annualized_pairs(self):
        # 30 jusqu'a S85, plus quatre paires d'acier des variantes (S86),
        # plus deux paires de granulats (S88)
        assert len(PAIRS) == 36
        assert len({p.key for p in PAIRS}) == 36
        assert len({p.stock for p in PAIRS}) == 36

    def test_twenty_and_come_workbook_and_three_v1(self):
        """Les murs en brique, residentiel et commercial, et la meuliere."""
        assert len(WORKBOOK_PAIRS) == 21
        assert len(NEW_PAIRS_IN_V1) == 15
        assert {p.name for p in NEW_PAIRS_IN_V1} - {
            p.name for p in NEW_PAIRS_IN_V1
            if p.name.startswith(("V1:beton_", "V1:acier_", "V1:granulats_"))
        } == {
            "V1:brique_residentiel",
            "V1:brique_commercial",
            "V1:meuliere_residentiel",
            "V1:bois_residentiel",
            "V1:bois_commercial",
        }
        durations = {p.name: p.fixed_duration_years for p in NEW_PAIRS_IN_V1}
        assert durations["V1:brique_residentiel"] == 150.0
        assert durations["V1:brique_commercial"] == 150.0
        assert durations["V1:meuliere_residentiel"] == 200.0
        assert durations["V1:bois_residentiel"] == 100.0  # CODIFAB (S76)
        assert durations["V1:bois_commercial"] == 100.0
        assert durations["V1:granulats_chaussees"] == 30.0  # S88
        assert durations["V1:granulats_parkings"] == 30.0
        # et aucune paire du classeur ne porte de duree fixe
        assert all(p.duration_rows for p in WORKBOOK_PAIRS)
        assert all(p.fixed_duration_years is None for p in WORKBOOK_PAIRS)

    def test_all_building_stock_is_annualized_now(self):
        """La meuliere n'en avait aucune jusqu'au 9 novembre 2026."""
        # les batiments agricoles sont des batiments depuis S80
        annualized = {p.stock for p in PAIRS + AGRICULTURAL_PAIRS}
        forgotten = [
            s.key
            for s in SOURCES
            if s.origin is Origin.BUILDINGS
            and s.key not in annualized
        ]
        assert forgotten == []

    def test_share_millstone_in_limestone_flow(self):
        """Decision S33 (a) : les deux sont des pierres de construction."""
        millstone = next(
            p for p in PAIRS if p.name == "V1:meuliere_residentiel"
        )
        assert millstone.material is FlowMaterial.LIMESTONE

    def test_four_transition_categories_are_covered(self):
        # la categorie agricole (S73) a ses propres saisies, hors classeur
        assert {p.category for p in PAIRS} == set(
            transitions.WORKBOOK_CATEGORIES
        )


    def test_twenty_six_flow_come_modules_without_annualization(self):
        assert len(MODULE_FLOWS) == 26
        keys = [k for _, _, k in MODULE_FLOWS]
        assert len(set(keys)) == len(keys)

    def test_mapping_with_waste_module_is_explicit(self):
        """Les noms coincident, mais on ne s'appuie pas sur la coincidence."""
        assert set(WASTE_MODULE_MATERIAL) == set(FlowMaterial)
        assert set(WASTE_MODULE_MATERIAL.values()) == set(waste.WasteMaterial)


class TestAnnualFlowAreFound:

    @pytest.mark.parametrize("district", DISTRICTS)
    def test_every_flow_is_computable(
        self, metabolisms, district
    ):
        flows = metabolisms[(district, V1)].flows
        assert flows.not_computable_sources == ()


class TestEndCompleteMetabolismWithOther:
    """Le test qui vaut tous les autres."""


    @pytest.mark.parametrize("district", DISTRICTS)
    def test_closed_fate_on_flow(self, metabolisms, district):
        m = metabolisms[(district, V1)]
        assert m.fate.closed_balance is True
        assert m.fate.total_directed_t == pytest.approx(
            m.total_annual_flow_t, rel=1e-12
        )

    @pytest.mark.parametrize("district", DISTRICTS)
    def test_no_anomaly(self, metabolisms, district):
        m = metabolisms[(district, V1)]
        assert m.fate.anomalies == ()
        assert m.stocks.anomalies == ()


class TestV1Profile:
    def test_computed_republique_entirely(self, metabolisms):
        m = metabolisms[("republique", V1)]
        assert m.stock_total_t == pytest.approx(646_723.470640, rel=1e-9)
        assert m.total_annual_flow_t == pytest.approx(8_581.312, abs=0.001)
        assert m.is_complete is True

    def test_computed_noisy_champ_entirely_from_9_november(
        self, metabolisms
    ):
        """Les cinq productions ont ete confirmees par l'utilisatrice."""
        m = metabolisms[("noisy_champ", V1)]
        assert m.stock_total_t == pytest.approx(558_677.168, abs=0.01)
        assert m.total_annual_flow_t == pytest.approx(17_446.830, abs=0.01)
        assert m.is_complete is True

    def test_both_districts_compute_entirely(
        self, metabolisms
    ):
        """L'etat atteint le 9 novembre 2026 : plus aucun blocage."""
        for key, m in metabolisms.items():
            assert m.stock_total_t is not None, key
            assert m.total_annual_flow_t is not None, key
            assert m.is_complete is True, key

    def test_metal_packaging_enter_in_flow(
        self, metabolisms
    ):
        """Les deux postes ajoutes en V1 rejoignent l'acier et l'aluminium."""
        m = metabolisms[("noisy_champ", V1)]
        steel = [
            f
            for f in m.flows.flows
            if f.key == "emballages_acier" and f.selected
        ]
        assert len(steel) == 1
        assert steel[0].annual_flow_t == pytest.approx(26.04, abs=0.01)
        assert steel[0].material is FlowMaterial.STEEL


    def test_bus_and_trains_are_outside_scope(self, metabolisms):
        m = metabolisms[("republique", V1)]
        for key in ("bus_steel", "trains_steel", "bus_rubber", "bus_aluminum", "trains_aluminum"):
            assert m.flows.flow(key).selected is False
        # et cela ne rend pas le total non calculable
        assert m.flows.total_t is not None

    def test_reference_ratios_must_be_requested(self, input_sets):
        """Sans la demande explicite, le metal reste non renseigne."""
        excluding = compute_metabolism(input_sets["republique"], V1)
        assert excluding.total_annual_flow_t is None
        including = compute_metabolism(
            input_sets["republique"], V1, reference_ratios=True
        )
        assert including.total_annual_flow_t is not None


class TestTransitionRateDoubleApplication:
    """Constat sur le classeur, consigne et non corrige."""

    def test_reason_is_records(self, metabolisms):
        flows = metabolisms[("noisy_champ", V1)].flows
        assert DOUBLE_RATE_APPLICATION_REASON in flows.explanations


    def test_stake_is_thirteen_for_thousand(self, input_sets):
        """0,987 applique deux fois : 1,3 % de moins sur le flux commercial."""
        inputs = input_sets["noisy_champ"]
        rate = transitions.rate_from_inputs(
            inputs, transitions.Category.COMMERCIAL_PUBLIC, V1
        )
        assert 1 - rate.maintenance == pytest.approx(0.013)


class TestRefusalCompute:
    def test_state_without_module_gives_not_zero(self, input_sets):
        from backend.scientific.aggregation import DistrictState

        state = DistrictState(profile=V1)
        flows = aggregate_annual_flows(state, input_sets["noisy_champ"])
        assert flows.total_t is None

    def test_profile_is_required(self, input_sets):
        with pytest.raises(TypeError):
            compute_metabolism(input_sets["noisy_champ"])  # type: ignore[call-arg]

    def test_chain_is_not_profile(self, input_sets):
        with pytest.raises(ValueError):
            compute_metabolism(input_sets["noisy_champ"], "v1")  # type: ignore[arg-type]

    def test_missing_key_raises_error(self, metabolisms):
        with pytest.raises(KeyError):
            metabolisms[("noisy_champ", V1)].flows.flow("flux_absent")


class TestFlowCompositionByOrigin:
    @pytest.mark.parametrize("district", DISTRICTS)
    def test_origins_sum_equals_total(self, metabolisms, district):
        flows = metabolisms[(district, V1)].flows
        subtotal = sum(
            v for o in Origin if (v := flows.by_origin(o)) is not None
        )
        assert subtotal == pytest.approx(flows.total_t, rel=1e-12)

    def test_infrastructures_dominate_noisy_champ_flow(
        self, metabolisms
    ):
        """Les chaussees se renouvellent tous les quinze ans."""
        flows = metabolisms[("noisy_champ", V1)].flows
        share = flows.by_origin(Origin.INFRASTRUCTURE) / flows.total_t
        assert share > 0.3


class TestPackagingSteelToCiteoRate:
    """S61, 10 novembre 2026 : de bout en bout, l'acier d'emballage est
    recycle a 92 % en profil V1, et le reste de l'acier au taux du classeur."""

    @pytest.mark.parametrize("district", DISTRICTS)
    def test_share_is_packaging_item(self, input_sets, district):
        m = compute_metabolism(input_sets[district], V1, reference_ratios=True)
        steel = m.fate.stream(waste.WasteMaterial.STEEL)
        item = m.state.consumption.item("emballages_acier")
        assert steel.share_with_own_rate_t == pytest.approx(item.annual_flow_t)
        assert steel.own_rate == 0.92
        rate = input_sets[district].value(153).number
        assert steel.to(waste.Destination.RECYCLING) == pytest.approx(
            rate * (steel.annual_flow_t - item.annual_flow_t)
            + 0.92 * item.annual_flow_t
        )
        assert m.fate.closed_balance is True
        assert m.is_complete

    @pytest.mark.parametrize(
        "district, stock, flows",
        [
            ("noisy_champ", 558_677.168200, 17_446.829723),
            ("republique", 646_723.470640, 8_581.311927),
        ],
    )
    def test_v1_targets_move_not(self, input_sets, district, stock, flows):
        """Le taux oriente les dechets ; il ne change ni stock ni flux."""
        m = compute_metabolism(input_sets[district], V1, reference_ratios=True)
        assert m.stock_total_t == pytest.approx(stock, abs=1e-6)
        assert m.total_annual_flow_t == pytest.approx(flows, abs=1e-6)
        assert m.fate.total_directed_t == pytest.approx(flows, abs=1e-6)

    def test_recycling_gain_with_noisy_champ(self, input_sets):
        """Environ 7,8 t par an de plus, l'ordre de grandeur annonce."""
        m = compute_metabolism(
            input_sets["noisy_champ"], V1, reference_ratios=True
        )
        steel = m.fate.stream(waste.WasteMaterial.STEEL)
        single_rate = 0.62 * steel.annual_flow_t
        gain = steel.to(waste.Destination.RECYCLING) - single_rate
        assert gain == pytest.approx(0.30 * steel.share_with_own_rate_t)
        assert gain == pytest.approx(7.8, abs=0.1)

    def test_without_reference_steel_ratios_is_not_computable(self, input_sets):
        m = compute_metabolism(input_sets["noisy_champ"], V1)
        steel = m.fate.stream(waste.WasteMaterial.STEEL)
        assert steel.to(waste.Destination.RECYCLING) is None
        assert waste.WasteAnomaly.MISSING_RATE in steel.anomalies
        assert not m.is_complete


    def test_not_computable_flows_are_named_even_without_a_workbook_cell(self, input_sets):
        """Point 11 de l'audit : sans ratios de reference, des flux V1 manquent ; aucun `None`."""
        m = compute_metabolism(input_sets["noisy_champ"], V1)
        names = m.flows.not_computable_sources
        assert names
        assert all(isinstance(name, str) and name for name in names)

    def test_one_missing_waste_rate_makes_the_district_incomplete(self, input_sets):
        """Point 6 de l'audit : stocks et flux complets, mais un taux de dechets absent."""
        base = input_sets["noisy_champ"]
        full = compute_metabolism(base, V1, reference_ratios=True)
        row = waste.STREAMS[0].upstream_row
        values = {k: v for k, v in base.values.items() if k != row}
        m = compute_metabolism(
            InputSet(base.district, values, base.labels), V1, reference_ratios=True
        )
        assert full.is_complete
        assert m.flows.not_computable_sources == ()
        assert m.fate.total_directed_t is None
        assert not m.is_complete


    def test_aluminum_keeps_stream_rate(self, input_sets):
        m = compute_metabolism(
            input_sets["noisy_champ"], V1, reference_ratios=True
        )
        assert m.fate.stream(
            waste.WasteMaterial.ALUMINUM
        ).share_with_own_rate_t is None


class TestMaterialsRegistry:
    """Optimisation 1 (11 novembre 2026) : un seul nom par matiere, en anglais."""

    def test_all_nomenclatures_draw_in_registry(self):
        from backend.scientific import aggregation, compositions, materials
        from backend.scientific.modules import (
            buildings, household_consumption, industry, infrastructure,
            transport,
        )
        from backend.scientific.modules import waste as w

        enums = (
            aggregation.StockMaterial, aggregation.FlowMaterial, w.WasteMaterial,
            transport.TransportMaterial, industry.IndustrialMaterial, buildings.BuildingMaterial,
            buildings.EnvelopeMaterial, household_consumption.ConsumptionMaterial,
            infrastructure.InfrastructureMaterial,
            compositions.RawMaterial, compositions.CompositeMaterial,
        )
        for enum in enums:
            for member in enum:
                assert member.value in materials.NAMES, (enum.__name__, member)

    def test_each_material_with_french_label(self):
        from backend.scientific import materials

        assert set(materials.FRENCH_LABEL) == set(materials.Material)
        assert materials.french("concrete") == "béton"
