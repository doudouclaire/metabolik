"""Production vegetale : rendements, azote et irrigation.

Parametres valides par l'utilisatrice le 7 novembre 2026. Les tests verifient
surtout ses deux precautions : l'irrigation ne porte que sur les hectares
irrigues, et la production part entierement hors du quartier.
"""

from __future__ import annotations

import pytest

from backend.scientific.modules.agriculture import (
    CropAnomaly,
    Crop,
    PRODUCTION_DESTINATION,
    IRRIGATION_T_PER_HA_IRRIGATED,
    DEFAULT_PARAMETERS,
    CropParameters,
    CropsInput,
    HARVEST_WASTE_RATE,
    compute_crop_production,
)
from backend.scientific.values import declared, unknown

SOURCE = "releve de terrain 2026"


def ha(number):
    return declared(number, unit="ha", source=SOURCE)


class TestValidatedParameters:
    def test_four_confirmed_values(self):
        cereals = DEFAULT_PARAMETERS[Crop.CEREALS]
        vegetables = DEFAULT_PARAMETERS[Crop.FRUIT_VEGETABLES]
        assert cereals.yield_t_ha == 7.0
        assert cereals.nitrogen_t_ha == 0.15
        assert vegetables.yield_t_ha == 20.1
        assert vegetables.nitrogen_t_ha == 0.15

    def test_valid_irrigation_ratio(self):
        assert IRRIGATION_T_PER_HA_IRRIGATED == 1900.0

    def test_each_parameter_carries_source_and_date(self):
        for parameters in DEFAULT_PARAMETERS.values():
            assert parameters.source
            assert parameters.validated == "2026-11-09"

    def test_parameter_without_source_is_refuses(self):
        with pytest.raises(ValueError):
            CropParameters(
                yield_t_ha=7.0, nitrogen_t_ha=0.15, source="", validated="2026-11-07"
            )


class TestCalculations:
    def test_production_and_cereals_nitrogen(self):
        r = compute_crop_production(
            CropsInput(areas={Crop.CEREALS: ha(10)}, irrigated_area=ha(0))
        )
        cereals = r.by_crop(Crop.CEREALS)
        assert cereals.production_t == pytest.approx(70.0)   # 7 x 10
        assert cereals.nitrogen_t == pytest.approx(1.5)         # 0,15 x 10

    def test_production_and_fruits_nitrogen_and_vegetables(self):
        r = compute_crop_production(
            CropsInput(
                areas={Crop.FRUIT_VEGETABLES: ha(4)}, irrigated_area=ha(0)
            )
        )
        vegetables = r.by_crop(Crop.FRUIT_VEGETABLES)
        assert vegetables.production_t == pytest.approx(80.4)   # 25 x 4
        assert vegetables.nitrogen_t == pytest.approx(0.6)         # 0,12 x 4

    def test_total_production_adds_streams(self):
        r = compute_crop_production(
            CropsInput(
                areas={Crop.CEREALS: ha(10), Crop.FRUIT_VEGETABLES: ha(4)},
                irrigated_area=ha(6),
            )
        )
        assert r.total_production_t == pytest.approx(150.4)
        assert r.total_area_ha == pytest.approx(14.0)


class TestIrrigationCarriesOnIrrigatedAreas:
    """La precaution explicitement demandee par l'utilisatrice."""

    def test_ratio_applies_not_with_total_area(self):
        r = compute_crop_production(
            CropsInput(
                areas={Crop.CEREALS: ha(10), Crop.FRUIT_VEGETABLES: ha(4)},
                irrigated_area=ha(6),
            )
        )
        assert r.total_area_ha == pytest.approx(14.0)
        assert r.irrigation_water_t == pytest.approx(11_400.0)   # 1700 x 6
        # et surtout pas 1700 x 14 = 23 800
        assert r.irrigation_water_t != pytest.approx(23_800.0)

    def test_without_irrigated_area_water_is_not_computed(self):
        r = compute_crop_production(
            CropsInput(areas={Crop.CEREALS: ha(10)})
        )
        assert r.irrigation_water_t is None  # surtout pas la surface totale
        assert CropAnomaly.MISSING_IRRIGATED_AREA in r.anomalies

    def test_irrigated_area_above_total_is_flagged(self):
        r = compute_crop_production(
            CropsInput(
                areas={Crop.CEREALS: ha(5), Crop.FRUIT_VEGETABLES: ha(0)},
                irrigated_area=ha(8),
            )
        )
        assert (
            CropAnomaly.IRRIGATED_ABOVE_TOTAL_AREA in r.anomalies
        )
        # valeur conservee, pas plafonnee
        assert r.irrigation_water_t == pytest.approx(15_200.0)

    def test_check_is_impossible_if_area_is_unknown(self):
        """Comportement volontaire, et non un oubli.

        Si la surface de maraichage n'est pas renseignee, 8 ha irrigues pour
        5 ha de cereales connus n'a rien d'incoherent : le maraichage peut en
        occuper 10. Le moteur s'abstient donc de signaler une anomalie qu'il
        ne peut pas etablir.
        """
        r = compute_crop_production(
            CropsInput(areas={Crop.CEREALS: ha(5)}, irrigated_area=ha(8))
        )
        assert r.total_area_ha is None
        assert (
            CropAnomaly.IRRIGATED_ABOVE_TOTAL_AREA
            not in r.anomalies
        )
        assert r.irrigation_water_t == pytest.approx(15_200.0)


class TestMissingAreaIsNotZeroArea:
    def test_not_filled_area(self):
        r = compute_crop_production(
            CropsInput(areas={}, irrigated_area=ha(0))
        )
        cereals = r.by_crop(Crop.CEREALS)
        assert cereals.production_t is None   # surtout pas 0.0
        assert CropAnomaly.MISSING_AREA in cereals.anomalies

    def test_unknown_declared_area(self):
        r = compute_crop_production(
            CropsInput(
                areas={Crop.CEREALS: unknown()}, irrigated_area=ha(0)
            )
        )
        assert r.by_crop(Crop.CEREALS).production_t is None

    def test_total_production_refuses_total_partial(self):
        r = compute_crop_production(
            CropsInput(areas={Crop.CEREALS: ha(10)}, irrigated_area=ha(0))
        )
        assert r.total_production_t is None


class TestProductionDestination:
    def test_share_production_outside_district(self):
        """Decision du 7 novembre : pas de double compte avec l'alimentation."""
        r = compute_crop_production(
            CropsInput(areas={Crop.CEREALS: ha(10)}, irrigated_area=ha(0))
        )
        assert r.destination_production == PRODUCTION_DESTINATION
        assert "export" in r.destination_production


class TestLossesWithHarvest:
    """1 % de la production. Source SDES 2026, validee le 7 novembre 2026."""

    def test_selected_rate(self):
        assert HARVEST_WASTE_RATE == 0.01

    def test_losses_two_streams(self):
        r = compute_crop_production(
            CropsInput(
                areas={Crop.CEREALS: ha(10), Crop.FRUIT_VEGETABLES: ha(4)},
                irrigated_area=ha(6),
            )
        )
        # 70 t de cereales et 80,4 t de fruits et legumes
        assert r.by_crop(Crop.CEREALS).waste_t == pytest.approx(0.7)
        assert r.by_crop(Crop.FRUIT_VEGETABLES).waste_t == pytest.approx(0.804)
        assert r.plants_waste_t == pytest.approx(1.504)

    def test_losses_total_partial_is_not_returned(self):
        r = compute_crop_production(
            CropsInput(areas={Crop.CEREALS: ha(10)}, irrigated_area=ha(0))
        )
        assert r.plants_waste_t is None

    def test_unknown_area_gives_not_waste_zero(self):
        r = compute_crop_production(
            CropsInput(areas={}, irrigated_area=ha(0))
        )
        assert r.by_crop(Crop.CEREALS).waste_t is None


class TestLocalData:
    def test_local_data_replaces_national_parameter(self):
        local = CropParameters(
            yield_t_ha=9.2,
            nitrogen_t_ha=0.18,
            source="chambre d'agriculture, campagne 2025",
            validated="2026-11-07",
        )
        r = compute_crop_production(
            CropsInput(areas={Crop.CEREALS: ha(10)}, irrigated_area=ha(0)),
            parameters={Crop.CEREALS: local},
        )
        cereals = r.by_crop(Crop.CEREALS)
        assert cereals.production_t == pytest.approx(92.0)
        assert "chambre d'agriculture" in cereals.parameters.source
        # le parametre national n'est pas ecrase
        assert DEFAULT_PARAMETERS[Crop.CEREALS].yield_t_ha == 7.0


class TestAnimalProduction:
    """Le sous-module animal existe depuis le 7 novembre 2026.

    La garde a change de nature : elle ne verifie plus son absence, mais que
    ses parametres se declarent non valides tant que l'utilisatrice ne les a
    pas confirmes. Les tests du sous-module sont dans test_livestock.py.
    """

    def test_under_animal_module_is_accessible_from_module(self):
        import backend.scientific.modules.agriculture as agriculture

        assert hasattr(agriculture, "compute_livestock_production")
        assert hasattr(agriculture, "LivestockType")

    def test_parameters_are_validated_and_all_sources(self):
        from backend.scientific.modules.agriculture.livestock import (
            DEFAULT_PARAMETERS as LIVESTOCK_PARAMETERS,
        )

        for parameters in LIVESTOCK_PARAMETERS.values():
            assert parameters.validated_by_user is True, (
                "valides par l'utilisatrice le 9 novembre 2026, apres "
                "presentation des 21 reperes avec leur provenance"
            )
            assert parameters.source
