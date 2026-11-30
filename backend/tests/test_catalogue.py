"""Le catalogue unique des entrees, decision S74 du 11 novembre 2026."""

from __future__ import annotations

import pytest

from backend.scientific import catalogue as cat
from backend.scientific.aggregation import compute_metabolism
from backend.scientific.inputs import InputSet, load_reference_sets
from backend.scientific.modules.buildings import EnvelopeMaterial as ME
from backend.scientific.modules.buildings import BuildingUse as U
from backend.scientific.profiles import Profile
from backend.scientific.values import Status, estimated
from backend.scientific.sample_districts import (
    RURAL_TOWN,
    OLD_BRICK_SUBURB,
    PLAUSIBLE,
    shared_parameters,
)

V1 = Profile.V1


@pytest.fixture(scope="module")
def input_sets():
    return load_reference_sets()


class TestNumbering:
    def test_v1_inputs_start_with_300_and_are_unique(self):
        rows = [e.row for e in cat.V1_INPUTS]
        assert len(rows) == len(set(rows))
        assert min(rows) >= 300

    def test_each_input_with_interface_section(self):
        sections = {name for name, _ in cat.V1_SECTIONS}
        for e in cat.V1_INPUTS:
            assert e.section in sections

    def test_rows_50_and_51_are_read_more_in_v1(self, input_sets):
        read = cat.read_rows_in_v1(input_sets["noisy_champ"])
        assert 50 not in read and 51 not in read
        for row in cat.WORKBOOK_AREA_ROWS:
            assert row not in read


class TestBuildings:

    def test_sample_districts_pass_by_shares(self):
        inputs = OLD_BRICK_SUBURB.inputs(shared_parameters())
        input_data = cat.buildings_from_inputs(inputs)
        assert input_data.brick_collective_housing_m2.number == pytest.approx(96_000)
        assert input_data.brick_collective_housing_m2.status is Status.ESTIMATED


    def test_font_shares_not_hundred_for_hundred(self):
        """L'usage fautif devient inconnu : le moteur ne plante pas."""
        inputs = OLD_BRICK_SUBURB.inputs(shared_parameters())
        values = dict(inputs.values)
        values[cat.SHARE_ROW[(U.COLLECTIVE_HOUSING, ME.CONCRETE)]] = estimated(
            0.5, estimation_method="essai", source="essai"
        )
        false = InputSet(district="faux", values=values, labels=inputs.labels)
        input_data = cat.buildings_from_inputs(false)
        assert input_data.brick_collective_housing_m2.status is Status.UNKNOWN
        m = compute_metabolism(false, V1, reference_ratios=True)
        assert m.stock_total_t is None


class TestAgriculture:
    def test_outside_scope_without_no_input(self, input_sets):
        assert cat.agriculture_from_inputs(input_sets["noisy_champ"]) is None

    def test_rural_town(self):
        inputs = RURAL_TOWN.inputs(shared_parameters())
        input_data = cat.agriculture_from_inputs(inputs)
        # les batiments agricoles sont lus avec les batiments (S80)
        buildings = cat.agricultural_buildings_from_inputs(inputs)
        assert buildings.ground_area_m2.number == 2_800
        assert input_data.livestock.slaughterhouse_in_scope is False

    @pytest.mark.parametrize("number", [0, 1])
    def test_slaughterhouse_alone_keeps_the_district_computable(self, input_sets, number):
        # S90 : « abattoir : non » (ou « oui ») sans culture ni troupeau ni batiment agricole
        # laisse l'agriculture hors perimetre ; tout le reste se calcule, comme sans reponse.
        from backend.scientific.values import declared, explicit_zero

        base = input_sets["noisy_champ"]
        answer = (
            explicit_zero("reponse « non » du visiteur") if number == 0
            else declared(1, source="reponse « oui » du visiteur")
        )
        values = dict(base.values)
        values[cat.SLAUGHTERHOUSE_ROW] = answer
        inputs = InputSet(base.district, values, base.labels)
        assert cat.agriculture_from_inputs(inputs) is None
        assert cat.agricultural_buildings_from_inputs(inputs) is None
        with_answer = compute_metabolism(inputs, V1, reference_ratios=True)
        without = compute_metabolism(base, V1, reference_ratios=True)
        assert with_answer.stock_total_t == pytest.approx(without.stock_total_t, abs=1e-6)
        assert with_answer.total_annual_flow_t == pytest.approx(
            without.total_annual_flow_t, abs=1e-6)

    @pytest.mark.parametrize(
        "row",
        [r for r in cat.AGRICULTURAL_SETTING_ROWS if r != cat.SLAUGHTERHOUSE_ROW],
        ids=cat.identifier,
    )
    def test_any_setting_alone_keeps_the_district_computable(self, input_sets, row):
        # S90 étendue : un réglage agricole rempli sans aucune quantité agricole est sans effet.
        from backend.scientific.values import declared

        base = input_sets["noisy_champ"]
        number = 0.9 if row == cat.AGRICULTURAL_CONDITION_ROW else 0.5
        values = dict(base.values)
        values[row] = declared(number, source="essai")
        inputs = InputSet(base.district, values, base.labels)
        assert cat.agriculture_from_inputs(inputs) is None
        assert cat.agricultural_buildings_from_inputs(inputs) is None
        with_setting = compute_metabolism(inputs, V1, reference_ratios=True)
        without = compute_metabolism(base, V1, reference_ratios=True)
        assert with_setting.stock_total_t == pytest.approx(without.stock_total_t, abs=1e-6)
        assert with_setting.total_annual_flow_t == pytest.approx(
            without.total_annual_flow_t, abs=1e-6)

    def test_quantities_still_bring_agriculture_in(self, input_sets):
        from backend.scientific.values import declared

        base = input_sets["noisy_champ"]
        for row in cat.AGRICULTURE_TRIGGER_ROWS:
            values = dict(base.values)
            values[row] = declared(10, source="essai")
            inputs = InputSet(base.district, values, base.labels)
            assert (cat.agriculture_from_inputs(inputs) is not None
                    and cat.agricultural_buildings_from_inputs(inputs) is not None), row

    def test_another_agricultural_input_still_brings_agriculture_in(self, input_sets):
        from backend.scientific.values import declared

        base = input_sets["noisy_champ"]
        values = dict(base.values)
        values[cat.CROP_ROW[next(iter(cat.CROP_ROW))]] = declared(10, source="essai")
        assert cat.agriculture_from_inputs(InputSet(base.district, values, base.labels))

    @pytest.mark.parametrize("district", PLAUSIBLE, ids=lambda q: q.name)
    def test_each_declared_sample_agriculture_district(self, district):
        assert cat.agriculture_from_inputs(
            district.inputs(shared_parameters())
        ) is not None


class TestFrenchLabels:
    """S76 : chaque ligne lue en V1 a un libelle francais, sans doublon."""

    @pytest.mark.parametrize("district", ["noisy_champ", "republique"])
    def test_complete_and_unique(self, input_sets, district):
        rows = cat.read_rows_in_v1(input_sets[district])
        labels = [cat.label(l) for l in rows]
        assert None not in labels
        assert len(set(labels)) == len(labels)

    def test_three_steel_direction(self):
        assert cat.label(153) == "Taux de recyclage — acier"
        assert cat.label(192) == "Part enfouie du reste non recyclé — acier"
        assert cat.label(206) == "Part exportée du reste non recyclé — acier"


class TestTextIdentifiers:
    """Optimisation du 12 novembre 2026 : un identifiant anglais stable par
    entree, pour la base de donnees et l'API."""

    def test_each_input_sets_input_and_catalogue_in_with(self, input_sets):
        rows = set(input_sets["noisy_champ"].values) | set(input_sets["republique"].values)
        rows |= {e.row for e in cat.V1_INPUTS}
        assert rows <= set(cat.IDENTIFIERS)

    def test_unique_and_reversible(self):
        assert len(set(cat.IDENTIFIERS.values())) == len(cat.IDENTIFIERS)
        for row, text in cat.IDENTIFIERS.items():
            assert cat.row_of(text) == row

    def test_form(self):
        import re

        for text in cat.IDENTIFIERS.values():
            assert re.fullmatch(r"[a-z0-9_]+(\.[a-z0-9_]+)+", text), text

    def test_examples(self):
        assert cat.identifier(153) == "waste.recycling_rate.steel"
        assert cat.identifier(192) == "waste.landfill_share.steel"
        assert cat.identifier(317) == "construction.material_share.individual_housing.wood"


class TestWorkbookFormConversion:
    """S83 : un seul formulaire des batiments ; le classeur converti au chargement."""

    # Les resultats d'avant la conversion, au bit pres (13 novembre 2026),
    # mis a jour avec les granulats (S88) et le bois des typologies (S89).
    BEFORE = {
        "noisy_champ": (558677.1681998869, 17446.829723197563),
        "republique": (646723.4706399998, 8581.311926599417),
    }

    @pytest.mark.parametrize("district", ["noisy_champ", "republique"])
    def test_results_identical_to_the_bit(self, input_sets, district):
        m = compute_metabolism(input_sets[district], V1, reference_ratios=True)
        assert (m.stock_total_t, m.total_annual_flow_t) == self.BEFORE[district]


    def test_zero_area_becomes_explicit_zero(self):
        converted = load_reference_sets()["republique"]
        assert converted.value(301).status is Status.EXPLICIT_ZERO
        assert converted.value(303).status is Status.EXPLICIT_ZERO
