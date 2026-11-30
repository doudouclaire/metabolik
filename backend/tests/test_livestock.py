"""Production animale : des effectifs presents aux flux annuels.

Les tests portent surtout sur les decisions de perimetre du 7 novembre 2026 :
l'abattoir hors du quartier par defaut, l'eau d'abreuvement non representee,
l'aliment en vegetal importe, et l'empreinte eau tenue hors du bilan matiere.
"""

from __future__ import annotations

import dataclasses

import pytest

from backend.scientific.modules.agriculture.livestock import (
    LivestockAnomaly,
    LivestockType,
    DEFAULT_PARAMETERS,
    LivestockTypeResult,
    LivestockInput,
    compute_livestock_production,
)
from backend.scientific.values import declared, unknown

SOURCE = "recensement agricole du quartier, 2026"


def heads(number):
    return declared(number, unit="animaux", source=SOURCE)


class TestPresentIsNotProduct:
    """La regle centrale posee par l'utilisatrice."""

    def test_thousand_present_chickens_give_7200_chickens_per_year(self):
        r = compute_livestock_production(
            LivestockInput(headcounts={LivestockType.BROILER: heads(1000)})
        ).by_stream(LivestockType.BROILER)
        assert r.present_headcount == 1000
        assert r.animals_produced_per_year == pytest.approx(7200.0)
        assert r.animals_produced_per_year != r.present_headcount

    def test_cattle_220_places_give_165_animals_per_year(self):
        r = compute_livestock_production(
            LivestockInput(headcounts={LivestockType.BEEF_CATTLE: heads(220)})
        ).by_stream(LivestockType.BEEF_CATTLE)
        assert r.animals_produced_per_year == pytest.approx(165.0)
        # moins d'un animal par place et par an : un cycle dure 14 mois
        assert r.animals_produced_per_year < r.present_headcount


class TestWeight:
    def test_live_weight_and_pigs_carcass(self):
        r = compute_livestock_production(
            LivestockInput(headcounts={LivestockType.FATTENING_PIG: heads(100)})
        ).by_stream(LivestockType.FATTENING_PIG)
        assert r.animals_produced_per_year == pytest.approx(227.0)
        assert r.produced_live_weight_t == pytest.approx(27.7848)
        assert r.produced_carcass_weight_t == pytest.approx(21.67850)

    def test_cattle_weight(self):
        r = compute_livestock_production(
            LivestockInput(headcounts={LivestockType.BEEF_CATTLE: heads(220)})
        ).by_stream(LivestockType.BEEF_CATTLE)
        assert r.produced_live_weight_t == pytest.approx(107.25)
        assert r.produced_carcass_weight_t == pytest.approx(57.75)

    def test_chickens_carcass_is_known_now(self):
        """1,5 kg pret a cuire, retenu par l'utilisatrice le 9 novembre 2026."""
        r = compute_livestock_production(
            LivestockInput(headcounts={LivestockType.BROILER: heads(1000)})
        ).by_stream(LivestockType.BROILER)
        # 1 000 places x 7,2 rotations = 7 200 poulets, a 1,5 kg
        assert r.produced_carcass_weight_t == pytest.approx(10.8)
        assert LivestockAnomaly.NOT_COMPUTABLE_CARCASS not in r.anomalies

    def test_chicken_yield_is_top_and_caveat_says(self):
        """1,5 / 1,93 = 77,7 %, haut pour un pret a cuire.

        Les deux chiffres ne decrivent pas la meme population : 1,93 kg est le
        poids vif du standard a 35,7 jours, 1,5 kg le milieu d'une fourchette
        donnee pour des poulets de 42 a 110 jours.
        """
        p = DEFAULT_PARAMETERS[LivestockType.BROILER]
        crop_yield = p.carcass_weight_kg / p.live_weight_kg
        assert crop_yield == pytest.approx(0.777, abs=0.001)
        assert "les deux" in p.source and "populations ne coincident pas" in p.source


class TestFeedIsPlantImported:
    def test_chickens_feed(self):
        r = compute_livestock_production(
            LivestockInput(headcounts={LivestockType.BROILER: heads(1000)})
        ).by_stream(LivestockType.BROILER)
        assert r.total_imported_feed_t == pytest.approx(22.392)

    def test_cattle_total_is_not_returned(self):
        """Mais en matiere seche, paille et concentres en brut : pas de total."""
        r = compute_livestock_production(
            LivestockInput(headcounts={LivestockType.BEEF_CATTLE: heads(220)})
        ).by_stream(LivestockType.BEEF_CATTLE)
        assert r.total_imported_feed_t is None
        assert LivestockAnomaly.HETEROGENEOUS_UNITS_FEED in r.anomalies
        # le detail, lui, est bien rendu
        assert r.imported_feed_detail_t["mais_ensilage_matiere_seche"] == pytest.approx(457.875)
        assert r.imported_feed_detail_t["paille_brut"] == pytest.approx(21.45)

    def test_district_with_plant_imported_cattle_na_total_no(self):
        total = compute_livestock_production(
            LivestockInput(headcounts={
                LivestockType.BROILER: heads(1000),
                LivestockType.BEEF_CATTLE: heads(220),
            })
        ).plant_imported_t
        assert total is None

    def test_without_total_cattle_is_returned(self):
        total = compute_livestock_production(
            LivestockInput(headcounts={
                LivestockType.BROILER: heads(1000),
                LivestockType.FATTENING_PIG: heads(100),
            })
        ).plant_imported_t
        assert total == pytest.approx(22.392 + 50.394)


class TestSlaughterhouse:
    def test_outside_default_scope(self):
        input_data = LivestockInput(headcounts={LivestockType.FATTENING_PIG: heads(100)})
        assert input_data.slaughterhouse_in_scope is False

    def test_outside_animals_scope_leave_in_live_weight(self):
        r = compute_livestock_production(
            LivestockInput(headcounts={LivestockType.FATTENING_PIG: heads(100)})
        ).by_stream(LivestockType.FATTENING_PIG)
        assert r.district_output_t == pytest.approx(27.7848)
        assert "vivants" in r.output_nature
        assert LivestockAnomaly.NOT_COMPUTABLE_CO_PRODUCTS not in r.anomalies

    def test_in_output_scope_becomes_carcass(self):
        r = compute_livestock_production(
            LivestockInput(
                headcounts={LivestockType.FATTENING_PIG: heads(100)},
                slaughterhouse_in_scope=True,
            )
        ).by_stream(LivestockType.FATTENING_PIG)
        assert r.district_output_t == pytest.approx(21.67850)
        assert "carcasses" in r.output_nature

    def test_co_products_are_invented_never(self):
        r = compute_livestock_production(
            LivestockInput(
                headcounts={LivestockType.FATTENING_PIG: heads(100)},
                slaughterhouse_in_scope=True,
            )
        ).by_stream(LivestockType.FATTENING_PIG)
        assert r.slaughter_co_products_t is None  # surtout pas 0.0
        assert LivestockAnomaly.NOT_COMPUTABLE_CO_PRODUCTS in r.anomalies


class TestRemainderWaterFootprintOutsideBalance:
    """Decision du 7 novembre : indicateur separe, jamais un flux de matiere."""

    def test_cattle_footprint(self):
        r = compute_livestock_production(
            LivestockInput(headcounts={LivestockType.BEEF_CATTLE: heads(220)})
        ).by_stream(LivestockType.BEEF_CATTLE)
        # 57,75 t de carcasse x 15 415 L/kg
        assert r.water_footprint.metres_cubes == pytest.approx(890_216.25)

    def test_declared_outside_balance_and_carries_caveat(self):
        r = compute_livestock_production(
            LivestockInput(headcounts={LivestockType.FATTENING_PIG: heads(100)})
        ).by_stream(LivestockType.FATTENING_PIG)
        assert r.water_footprint.outside_material_balance is True
        assert "OiEau" in r.water_footprint.source
        assert "matiere" in r.water_footprint.caveat

    def test_watering_water_isolated_remainder(self):
        """Deux eaux, deux champs, et surtout deux statuts.

        L'empreinte eau est mondiale, majoritairement de pluie tombee hors du
        quartier : elle reste hors bilan. L'eau d'abreuvement est reellement
        consommee sur place : elle entre au bilan. Les confondre reviendrait a
        attribuer au territoire une eau consommee ailleurs.
        """
        field_names = {f.name for f in dataclasses.fields(LivestockTypeResult)}
        assert "water_footprint" in field_names
        assert "watering_water_t" in field_names
        r = compute_livestock_production(
            LivestockInput(headcounts={LivestockType.BEEF_CATTLE: heads(220)})
        ).by_stream(LivestockType.BEEF_CATTLE)
        assert r.water_footprint.outside_material_balance is True
        # et l'ordre de grandeur les separe : 890 216 m3 contre 4 015 t
        assert r.water_footprint.metres_cubes > 200 * r.watering_water_t

    def test_chicken_with_footprint_now(self):
        """Elle depend de la carcasse, qui est connue depuis le 9 novembre."""
        r = compute_livestock_production(
            LivestockInput(headcounts={LivestockType.BROILER: heads(1000)})
        ).by_stream(LivestockType.BROILER)
        # 10,8 t de carcasse x 4 325 L/kg
        assert r.water_footprint.metres_cubes == pytest.approx(46_710.0)
        assert r.water_footprint.outside_material_balance is True


class TestWateringWaterBetweenToBalance:
    """S37 du 9 novembre 2026. Par espece et par classe de poids."""

    def test_is_result_field(self):
        field_names = {f.name for f in dataclasses.fields(LivestockTypeResult)}
        assert "watering_water_t" in field_names

    def test_follows_present_headcount_and_products_animals_not(self):
        """Ce sont les betes en place qui boivent chaque jour de l'annee."""
        r = compute_livestock_production(
            LivestockInput(headcounts={LivestockType.BEEF_CATTLE: heads(220)})
        ).by_stream(LivestockType.BEEF_CATTLE)
        # 220 presents x 50 L/j x 365 j, et non 165 produits
        assert r.watering_water_t == pytest.approx(4_015.0)
        assert r.animals_produced_per_year == pytest.approx(165.0)

    @pytest.mark.parametrize(
        "stream,litres",
        [
            (LivestockType.BROILER, 0.28),
            (LivestockType.FATTENING_PIG, 9.0),
            (LivestockType.BEEF_CATTLE, 50.0),
        ],
    )
    def test_each_stream_with_value(self, stream, litres):
        """50 L/jour ne peut pas valoir pour un poulet de 1,93 kg."""
        p = DEFAULT_PARAMETERS[stream]
        assert p.day_per_animal_per_water_watering == litres
        r = compute_livestock_production(
            LivestockInput(headcounts={stream: heads(100)})
        ).by_stream(stream)
        assert r.watering_water_t == pytest.approx(100 * litres * 365 / 1000)

    def test_three_values_come_single_source(self):
        for p in DEFAULT_PARAMETERS.values():
            assert "Ontario" in p.source or "MAAARO" in p.source

    def test_missing_headcount_gives_not_litre_zero(self):
        """Absent n'est pas nul, ici comme ailleurs."""
        r = compute_livestock_production(
            LivestockInput(headcounts={})
        ).by_stream(LivestockType.BEEF_CATTLE)
        assert r.watering_water_t is None

    def test_remainder_module_balance_announces_not_closed(self):
        """L'aliment et l'eau entrent, les animaux sortent, le reste manque."""
        r = compute_livestock_production(LivestockInput(headcounts={}))
        assert any("non ferme" in e for e in r.explanations)
        assert any("effluents" in e for e in r.explanations)


class TestMissingHeadcountIsNotZeroHeadcount:
    def test_not_filled_stream(self):
        r = compute_livestock_production(LivestockInput(headcounts={}))
        chicken = r.by_stream(LivestockType.BROILER)
        assert chicken.present_headcount is None
        assert chicken.animals_produced_per_year is None  # surtout pas 0.0
        assert LivestockAnomaly.MISSING_HEADCOUNT in chicken.anomalies
        assert r.filled_streams == ()

    def test_unknown_declared_headcount(self):
        r = compute_livestock_production(
            LivestockInput(headcounts={LivestockType.FATTENING_PIG: unknown()})
        ).by_stream(LivestockType.FATTENING_PIG)
        assert r.produced_live_weight_t is None


class TestParametersTraceability:
    def test_each_stream_carries_source(self):
        for parameters in DEFAULT_PARAMETERS.values():
            assert parameters.source

    def test_parameters_are_validated_from_9_november(self):
        """S36 : l'utilisatrice a valide les trois filieres en connaissance."""
        for parameters in DEFAULT_PARAMETERS.values():
            assert parameters.validated_by_user is True
        r = compute_livestock_production(
            LivestockInput(headcounts={LivestockType.FATTENING_PIG: heads(100)})
        ).by_stream(LivestockType.FATTENING_PIG)
        assert LivestockAnomaly.NOT_VALIDATED_PARAMETERS not in r.anomalies

    def test_not_valid_parameters_inputs_raises_anomaly_always(self):
        """Le garde-fou reste : la validation n'est pas devenue implicite."""
        import dataclasses as dc

        provisional = dc.replace(
            DEFAULT_PARAMETERS[LivestockType.FATTENING_PIG],
            validated_by_user=False,
        )
        r = compute_livestock_production(
            LivestockInput(headcounts={LivestockType.FATTENING_PIG: heads(100)}),
            parameters={LivestockType.FATTENING_PIG: provisional},
        ).by_stream(LivestockType.FATTENING_PIG)
        assert LivestockAnomaly.NOT_VALIDATED_PARAMETERS in r.anomalies

    def test_cattle_feed_total_is_refuses_with_source(self):
        assert DEFAULT_PARAMETERS[LivestockType.BEEF_CATTLE].total_feed_per_cycle_kg is None
        assert DEFAULT_PARAMETERS[LivestockType.FATTENING_PIG].total_feed_per_cycle_kg == 222.0
