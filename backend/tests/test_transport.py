"""Module transports : bilan, unites, et le retrait des bus et des trains en V1.

Ce retrait est la decision la plus lourde de consequence du projet : 90,9 % du
stock de transport de Noisy Champ.
"""

from __future__ import annotations


import pytest

from backend.scientific.inputs import load_reference_sets
from backend.scientific.modules.transport import (
    TransportAnomaly,
    FLEETS,
    Fleet,
    TransportMaterial,
    BY_FLEET,
    ITEMS,
    TransportInput,
    Unit,
    compute_transport,
)
from backend.scientific.profiles import Profile
from backend.scientific.values import declared, unknown

PRECISION = dict(rel=1e-9)
DISTRICTS = ["noisy_champ", "republique"]
V1 = Profile.V1


@pytest.fixture(scope="module")
def input_sets():
    return load_reference_sets()


def section_rows() -> set[int]:
    rows = {p.unit_mass_row for p in ITEMS}
    for fleet in FLEETS:
        rows.add(fleet.headcount_row)
        rows.add(fleet.lifetime_row)
    return rows


def input_from(inputs) -> TransportInput:
    return TransportInput(
        entries={row: inputs.value(row) for row in sorted(section_rows())}
    )


def result(inputs, profile=V1):
    return compute_transport(input_from(inputs), profile)


# --------------------------------------------------------------------------


class TestItemsTable:
    def test_eleven_items_and_three_fleets(self):
        assert len(ITEMS) == 11
        assert len(FLEETS) == 3
        assert {f.fleet for f in FLEETS} == set(Fleet)

    def test_ten_seven_inputs(self):
        """3 effectifs + 11 masses unitaires + 3 durees de vie."""
        assert len(section_rows()) == 17

    def test_keys_are_unique(self):
        values = [p.key for p in ITEMS]
        assert len(set(values)) == len(values)

    def test_cars_are_in_others_kilograms_in_tonnes(self):
        """Le piege d'unites du classeur, encode explicitement."""
        assert BY_FLEET[Fleet.CARS].unit is Unit.KILOGRAM_PER_VEHICLE
        assert BY_FLEET[Fleet.BUS].unit is Unit.TONNE_PER_VEHICLE
        assert BY_FLEET[Fleet.TRAINS].unit is Unit.TONNE_PER_VEHICLE
        assert Unit.KILOGRAM_PER_VEHICLE.factor_to_tonne == 0.001
        assert Unit.TONNE_PER_VEHICLE.factor_to_tonne == 1.0

    def test_trains_have_no_rubber_no(self):
        """Le classeur additionne le caoutchouc des voitures et des bus seuls."""
        train_materials = {
            p.material for p in ITEMS if p.fleet is Fleet.TRAINS
        }
        assert TransportMaterial.RUBBER not in train_materials
        assert len(train_materials) == 3
        rubber = [p for p in ITEMS if p.material is TransportMaterial.RUBBER]
        assert {p.fleet for p in rubber} == {Fleet.CARS, Fleet.BUS}
        assert all(p.material_aggregate == "rubber" for p in rubber)

    def test_cars_and_bus_have_four_materials(self):
        for fleet in (Fleet.CARS, Fleet.BUS):
            materials = {p.material for p in ITEMS if p.fleet is fleet}
            assert materials == set(TransportMaterial), fleet


class TestGlobalBalance:

    @pytest.mark.parametrize("district", DISTRICTS)
    def test_closed_global_balance(self, input_sets, district):
        assert result(input_sets[district]).closed_balance is True


class TestUnitsTrap:

    def test_read_kilograms_as_tonnes_would_give_thousand_too_times(
        self, input_sets
    ):
        r = result(input_sets["noisy_champ"]).item("cars_steel")
        naive = r.unit_mass * r.headcount
        assert naive == pytest.approx(1000 * r.stock_t)


class TestBusRemovalAndTrainsInV1:
    """Decision du 8 novembre : ils ne font que traverser le quartier."""


    @pytest.mark.parametrize("district", DISTRICTS)
    def test_in_v1_single_cars_count(self, input_sets, district):
        r = result(input_sets[district], V1)
        assert r.selected_fleets == (Fleet.CARS,)
        for item in r.items:
            if item.definition.fleet is Fleet.CARS:
                assert item.selected is True
                assert item.stock_t is not None
            else:
                assert item.selected is False
                assert item.stock_t is None


    @pytest.mark.parametrize("district", DISTRICTS)
    def test_removed_fleet_is_flagged_and_not_ignored(self, input_sets, district):
        """Un effectif renseigne hors profil doit se voir."""
        r = result(input_sets[district], V1)
        bus = r.item("bus_steel")
        if bus.headcount:
            assert TransportAnomaly.OUTSIDE_V1_PROFILE in bus.anomalies
            assert any("ne font que" in e for e in bus.explanations)

    def test_zero_headcount_outside_profile_raises_nothing(self, input_sets):
        """A Republique il n'y a aucun train : rien a signaler."""
        r = result(input_sets["republique"], V1)
        train = r.item("trains_steel")
        assert TransportAnomaly.OUTSIDE_V1_PROFILE not in train.anomalies

    def test_rubber_comes_cars_more(self, input_sets):
        r = result(input_sets["noisy_champ"], V1)
        by_material = r.stock_by_material_t()
        assert by_material[TransportMaterial.RUBBER] == pytest.approx(508.8)
        assert r.item("cars_rubber").stock_t == pytest.approx(508.8)
        assert r.item("bus_rubber").stock_t is None
        assert any("pneus de voiture" in e for e in r.explanations)

    def test_removal_reason_is_records(self, input_sets):
        r = result(input_sets["noisy_champ"], V1)
        assert any("ne lui sont pas attaches" in e for e in r.explanations)
        assert any("infrastructure" in e for e in r.explanations)


class TestDistributionByMaterial:
    @pytest.mark.parametrize("district", DISTRICTS)
    def test_sum_by_material_restores_total(self, input_sets, district):
        r = result(input_sets[district])
        assert sum(r.stock_by_material_t().values()) == pytest.approx(
            r.stock_total_t, **PRECISION
        )


class TestRefusalCompute:
    def test_missing_headcount_is_not_zero_headcount(self, input_sets):
        inputs = input_sets["noisy_champ"]
        entries = {l: inputs.value(l) for l in section_rows()}
        del entries[101]  # nombre de voitures
        r = compute_transport(TransportInput(entries), V1)
        car = r.item("cars_steel")
        assert car.stock_t is None  # surtout pas 0.0
        assert car.annual_flow_t is None
        assert TransportAnomaly.MISSING_HEADCOUNT in car.anomalies
        assert r.stock_total_t is None  # un total partiel n'est pas un total

    def test_unknown_unit_mass_gives_not_zero_in_v1(self, input_sets):
        inputs = input_sets["noisy_champ"]
        entries = {l: inputs.value(l) for l in section_rows()}
        entries[102] = unknown(number_in_workbook=900.0)
        r = compute_transport(TransportInput(entries), V1)
        car = r.item("cars_steel")
        assert car.stock_t is None  # surtout pas 0.0
        assert (
            TransportAnomaly.MISSING_UNIT_MASS in car.anomalies
        )


    def test_zero_lifetime_gives_not_zero(self, input_sets):
        inputs = input_sets["noisy_champ"]
        entries = {l: inputs.value(l) for l in section_rows()}
        entries[106] = declared(0, unit="an", source="cas de test")
        r = compute_transport(TransportInput(entries), V1)
        car = r.item("cars_steel")
        assert TransportAnomaly.INVALID_LIFETIME in car.anomalies
        assert car.annual_flow_t is None  # surtout pas 0.0
        assert car.remaining_stock_t is None
        # le stock, lui, reste calculable
        assert car.stock_t == pytest.approx(2_160.0)

    def test_negative_headcount_is_flags(self, input_sets):
        inputs = input_sets["noisy_champ"]
        entries = {l: inputs.value(l) for l in section_rows()}
        entries[101] = declared(-100, unit="voitures", source="cas de test")
        r = compute_transport(TransportInput(entries), V1)
        assert TransportAnomaly.NEGATIVE_HEADCOUNT in r.item(
            "cars_steel"
        ).anomalies

    def test_computed_empty_input_nothing(self):
        r = compute_transport(TransportInput(), V1)
        assert r.stock_total_t is None
        for item in r.items:
            assert item.stock_t is None

    def test_missing_item_raises_error(self, input_sets):
        r = result(input_sets["noisy_champ"])
        with pytest.raises(KeyError):
            r.item("trains_rubber")


class TestProfileIsRequired:
    def test_calculation_without_profile_is_refuses(self, input_sets):
        with pytest.raises(TypeError):
            compute_transport(input_from(input_sets["noisy_champ"]))  # type: ignore[call-arg]

    def test_chain_is_not_profile(self, input_sets):
        with pytest.raises(ValueError):
            compute_transport(
                input_from(input_sets["noisy_champ"]), "v1"  # type: ignore[arg-type]
            )


class TestAnnualizationPassesByCommonPiece:
    def test_regime_is_without_transition(self, input_sets):
        """Un vehicule n'est pas un parc bati que l'on entretient."""
        r = result(input_sets["noisy_champ"])
        assert any("sans transition" in e for e in r.explanations)

    def test_flow_is_stock_divides_by_lifetime(self, input_sets):
        r = result(input_sets["noisy_champ"]).item("cars_steel")
        assert r.annual_flow_t == pytest.approx(2_160.0 / 9.1)

