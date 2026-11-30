"""Module batiments : non-regression contre le classeur, les deux quartiers.

Le module reproduit le calcul des batiments du classeur. La comparaison materiau
par materiau au classeur d'origine se fait dans des tests a part, non publies.
"""

from __future__ import annotations


import pytest

from backend.scientific import catalogue
from backend.scientific.inputs import load_reference_sets
from backend.scientific.modules.buildings import (
    V1_INDIVIDUAL_STEEL_PER_M2,
    BuildingAnomaly,
    COEFFICIENTS,
    CONCRETE_DENSITY_T_PER_M3,
    MILLSTONE_DENSITY_T_PER_M3,
    CONCRETE_WALL_THICKNESS_M,
    MILLSTONE_WALL_THICKNESS_M,
    INDIVIDUAL_MILLSTONE_PER_M2,
    wall_coefficient_t_per_m2,
    BuildingMaterial as M,
    BuildingsInput,
    Typology,
    compute_buildings,
)
from backend.scientific.profiles import Profile
from backend.scientific.values import declared, unknown, explicit_zero

PRECISION = dict(rel=1e-9)


DISTRICTS = ["noisy_champ", "republique"]


@pytest.fixture(scope="module")
def input_sets():
    return load_reference_sets()


def input_from(inputs) -> BuildingsInput:
    """Les surfaces de la section CONSTRUCTION, par le seul formulaire V1 (S83)."""
    return catalogue.buildings_from_inputs(inputs)


class TestSliceLimestoneCoefficient:
    """0,74 retenu le 7 novembre, contre 0,63 dans la ligne resume du classeur."""

    def test_selected_value(self):
        for coefficients in COEFFICIENTS.values():
            assert coefficients.haussmannian_limestone == 0.74

    def test_effect_on_republique(self, input_sets):
        """393 080 m2 haussmanniens : l'ecart avec 0,63 vaudrait 43 238,8 t."""
        r = compute_buildings(
            input_from(input_sets["republique"]), Profile.V1
        ).by_typology(Typology.RESIDENTIAL)
        assert r.stock(M.LIMESTONE) == pytest.approx(290_879.2)
        with_063 = 393_080 * 0.63
        assert r.stock(M.LIMESTONE) - with_063 == pytest.approx(43_238.8)

    def test_noisy_champ_is_not_concerns(self, input_sets):
        """Aucune surface haussmannienne : le choix n'y change rien."""
        r = compute_buildings(
            input_from(input_sets["noisy_champ"]), Profile.V1
        ).by_typology(Typology.RESIDENTIAL)
        assert r.stock(M.LIMESTONE) == 0.0


class TestIndividualSteelRevision:
    """Mediane RASMI, retenue le 9 novembre 2026. V1 seulement.

    Le classeur appliquait 0,00395 t/m2, soit le ratio du collectif sur 10 %
    du parc. Le 8 novembre on a arme tout le parc a un quart du ratio
    collectif, soit 0,0079. Le 9 novembre la valeur cesse d'etre un facteur
    choisi : c'est la mediane RASMI du pavillon en beton arme en Europe de
    l'Ouest, 32,45 kg/m2.
    """


    def test_v1_selects_rasmi_median(self):
        v1 = COEFFICIENTS[Profile.V1]
        assert v1.individual_steel_per_m2 == V1_INDIVIDUAL_STEEL_PER_M2
        assert V1_INDIVIDUAL_STEEL_PER_M2 == 0.03245
        assert V1_INDIVIDUAL_STEEL_PER_M2 == 32.45 / 1000

    def test_is_in_rasmi_range(self):
        """Le quartile bas est a 17,1 kg/m2, le haut a 61,4."""
        assert 17.11 < V1_INDIVIDUAL_STEEL_PER_M2 * 1000 < 61.44

    def test_8_november_factor_4_was_under_bottom_quartile(self):
        """La raison de la revision : meme corrige, le classeur sous-estimait."""
        factor_4 = 0.8 * 0.0395 / 4
        assert factor_4 == pytest.approx(0.0079)
        assert factor_4 * 1000 < 17.11

    def test_collective_reinforcement_same_ratio(self):
        """Consequence a consigner : RASMI aligne le pavillon sur l'immeuble.

        Le classeur supposait une armature bien plus legere dans la maison.
        La litterature dit autre chose : rapporte au volume de beton, le
        pavillon arrive a 101 kg/m3 contre 99 pour le collectif.
        """
        v1 = COEFFICIENTS[Profile.V1]
        kg_per_m3 = (
            v1.individual_steel_per_m2 / v1.individual_concrete
        ) * 2.5 * 1000
        assert kg_per_m3 == pytest.approx(101.40625)
        collective = v1.collective_steel_per_t_concrete * 2.5 * 1000
        assert collective == pytest.approx(98.75)
        assert kg_per_m3 / collective == pytest.approx(1.027, abs=0.001)


class TestProfileIsRequired:
    def test_calculation_without_profile_is_refuses(self, input_sets):
        with pytest.raises(TypeError):
            compute_buildings(input_from(input_sets["noisy_champ"]))  # type: ignore[call-arg]


class TestMissingAreaIsNotZero:
    def test_not_filled_area(self):
        r = compute_buildings(BuildingsInput(), Profile.V1)
        residential = r.by_typology(Typology.RESIDENTIAL)
        assert residential.stock(M.CONCRETE) is None  # surtout pas 0.0
        assert residential.total_t is None
        assert BuildingAnomaly.MISSING_AREA in residential.anomalies
        assert r.total_t is None

    def test_unknown_declared_area(self):
        r = compute_buildings(
            BuildingsInput(industrial_concrete_m2=unknown()),
            Profile.V1,
        ).by_typology(Typology.INDUSTRIAL)
        assert r.stock(M.CONCRETE) is None
        assert r.stock(M.STEEL) is None

    def test_filled_typology_is_computed_same_if_others_are_missing(self):
        r = compute_buildings(
            BuildingsInput(
                industrial_concrete_m2=declared(39359, unit="m2", source="APUR")
            ),
            Profile.V1,
        )
        industrial = r.by_typology(Typology.INDUSTRIAL)
        assert industrial.total_t == pytest.approx(51_364.23298125)  # bois S89
        # mais le total general reste non calculable
        assert r.total_t is None


class TestIndustrialStockIsHereGood:
    def test_buildings_module_surveyed_industrial_building(self, input_sets):
        """Sa surface est dans la section CONSTRUCTION (ligne 18 du classeur, 303 en V1)."""
        r = compute_buildings(
            input_from(input_sets["noisy_champ"]), Profile.V1
        ).by_typology(Typology.INDUSTRIAL)
        assert r.stock(M.CONCRETE) == pytest.approx(49_198.75)
        assert r.stock(M.STEEL) == pytest.approx(1_943.350625)
        # S89 : 0,0134 m3/m2 (virgule du classeur corrigee) x 0,42 t/m3
        assert r.stock(M.WOOD) == pytest.approx(222.13235625)
        assert r.total_t == pytest.approx(51_364.23298125)


class TestHouseInMillstoneStone:
    """Variante du 8 novembre 2026 : memes tuiles, meme charpente, murs en pierre."""

    @staticmethod
    def house(area, millstone=False, brick=False):
        v = declared(area, unit="m2", source="releve de terrain")
        nothing = explicit_zero("aucune maison de ce type", unit="m2")
        concrete = not (millstone or brick)
        return BuildingsInput(
            residential_haussmannian_m2=explicit_zero("pas de haussmannien", unit="m2"),
            collective_housing_concrete_m2=explicit_zero("pas de collectif", unit="m2"),
            individual_housing_concrete_m2=v if concrete else nothing,
            millstone_individual_housing_m2=v if millstone else nothing,
            brick_individual_housing_m2=v if brick else nothing,
            commercial_haussmannian_m2=explicit_zero("aucun", unit="m2"),
            commercial_concrete_m2=explicit_zero("aucun", unit="m2"),
            industrial_concrete_m2=explicit_zero("aucun", unit="m2"),
            brick_collective_housing_m2=nothing,
            commercial_brick_m2=nothing,
            wood_collective_housing_m2=nothing,
            wood_individual_housing_m2=nothing,
            commercial_wood_m2=nothing,
        )

    def test_coefficient_follows_workbook_geometry(self):
        """0,40 x 6 x 30 x 2,0 / (55 x 2) = 1,309 t/m2."""
        k = COEFFICIENTS[Profile.V1]
        assert k.individual_millstone == INDIVIDUAL_MILLSTONE_PER_M2
        assert k.individual_millstone == pytest.approx(1.3090909090909091)
        assert k.individual_millstone == pytest.approx(
            wall_coefficient_t_per_m2(
                MILLSTONE_WALL_THICKNESS_M, MILLSTONE_DENSITY_T_PER_M3
            )
        )

    def test_walls_are_two_concrete_thick_more_times(self):
        assert MILLSTONE_WALL_THICKNESS_M == 0.40
        assert CONCRETE_WALL_THICKNESS_M == 0.20

    def test_method_restores_workbook_concrete_coefficient(self):
        """Controle de la methode : 0,818, que le classeur arrondit a 0,8."""
        assert wall_coefficient_t_per_m2(
            CONCRETE_WALL_THICKNESS_M, CONCRETE_DENSITY_T_PER_M3
        ) == pytest.approx(0.8181818181818182)

    def test_walls_are_in_stone_and_not_in_concrete(self):
        r = compute_buildings(
            self.house(1000, millstone=True), Profile.V1
        ).by_typology(Typology.RESIDENTIAL)
        assert r.stock(M.MILLSTONE) == pytest.approx(1_309.0909090909090)
        assert r.stock(M.CONCRETE) == pytest.approx(0.0)

    def test_roof_and_framing_are_houses_others(self):
        r = compute_buildings(
            self.house(1000, millstone=True), Profile.V1
        ).by_typology(Typology.RESIDENTIAL)
        assert r.stock(M.TERRACOTTA) == pytest.approx(45.0)   # 0,045 t/m2
        # S89 : bois propre a la meuliere, planchers en bois (65,5 dm3/m2)
        assert r.stock(M.WOOD) == pytest.approx(27.51)
        assert r.stock(M.GLASS) == pytest.approx(15.0)         # 0,015 t/m2

    def test_adds_nothing_no_steel(self):
        """Decision du 8 novembre 2026 : pas de structure acier en meuliere.

        Le ratio quatre fois plus faible que le collectif ne concerne que les
        pavillons en beton.
        """
        r = compute_buildings(
            self.house(1000, millstone=True), Profile.V1
        ).by_typology(Typology.RESIDENTIAL)
        assert r.stock(M.STEEL) == pytest.approx(0.0)

    def test_millstone_house_total(self):
        r = compute_buildings(
            self.house(1000, millstone=True), Profile.V1
        ).by_typology(Typology.RESIDENTIAL)
        # murs, tuiles, bois, verre ; pas de beton RASMI pour la meuliere (S78)
        assert r.total_t == pytest.approx(1_309.0909090909090 + 45 + 27.51 + 15)

    def test_weighs_times_and_house_half_in_concrete(self):
        """Murs deux fois plus epais, pierre un peu moins dense que le beton."""
        concrete = compute_buildings(
            self.house(1000), Profile.V1
        ).by_typology(Typology.RESIDENTIAL)
        stone = compute_buildings(
            self.house(1000, millstone=True), Profile.V1
        ).by_typology(Typology.RESIDENTIAL)
        assert concrete.total_t == pytest.approx(800 + 45 + 14.91 + 15 + 32.45)
        assert stone.total_t > concrete.total_t
        assert stone.total_t / concrete.total_t == pytest.approx(1.539, abs=0.001)

    def test_three_variants_add_up(self):
        """Un quartier peut avoir les trois sortes de maisons."""
        area = declared(1000, unit="m2", source="releve")
        nothing = explicit_zero("aucun", unit="m2")
        r = compute_buildings(
            BuildingsInput(
                residential_haussmannian_m2=nothing,
                collective_housing_concrete_m2=nothing,
                individual_housing_concrete_m2=area,
                millstone_individual_housing_m2=area,
                brick_individual_housing_m2=area,
                commercial_haussmannian_m2=nothing,
                commercial_concrete_m2=nothing,
                industrial_concrete_m2=nothing,
                brick_collective_housing_m2=nothing,
                commercial_brick_m2=nothing,
                wood_collective_housing_m2=nothing,
                wood_individual_housing_m2=nothing,
                commercial_wood_m2=nothing,
            ),
            Profile.V1,
        ).by_typology(Typology.RESIDENTIAL)
        assert r.stock(M.CONCRETE) == pytest.approx(800.0)
        assert r.stock(M.MILLSTONE) == pytest.approx(1_309.0909090909090)
        assert r.stock(M.BRICK) == pytest.approx(693.3333333333334)
        # tuiles, charpente et verre comptent les trois maisons
        assert r.stock(M.TERRACOTTA) == pytest.approx(135.0)
        # S89 : 27,51 pour la meuliere, 14,91 pour le beton et la brique
        assert r.stock(M.WOOD) == pytest.approx(57.33)
        assert r.stock(M.GLASS) == pytest.approx(45.0)
        # seule la maison en beton apporte de l'acier
        assert r.stock(M.STEEL) == pytest.approx(32.45)


class TestMissingMillstoneArea:

    def test_missing_millstone_area_returns_residential_not_computable(self):
        """La regle habituelle s'applique : absent n'est pas zero."""
        r = compute_buildings(
            BuildingsInput(
                individual_housing_concrete_m2=declared(
                    1000, unit="m2", source="releve"
                )
            ),
            Profile.V1,
        ).by_typology(Typology.RESIDENTIAL)
        assert r.stock(M.MILLSTONE) is None
        assert BuildingAnomaly.MISSING_AREA in r.anomalies
