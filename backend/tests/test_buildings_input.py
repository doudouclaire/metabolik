"""La saisie par usage x materiau d'enveloppe, decision S23 du 9 novembre 2026.

Le classeur croisait l'usage avec l'anciennete du batiment. Le modele croise
desormais l'usage avec le materiau de ses murs, parce que c'est le materiau
qui determine la masse. L'anciennete ne se perd pas : le materiau la porte, et
c'est par lui que chaque paire retrouve sa duree de vie.
"""

from __future__ import annotations

import pytest

from backend.scientific.aggregation import PAIRS
from backend.scientific.modules.buildings import (
    PAIR_FIELD,
    BRICK_LIFETIME_YEARS,
    V1_MATERIAL_LIFETIME,
    MILLSTONE_LIFETIME_YEARS,
    LIFETIME_ROW,
    MATERIALS_BY_USE,
    EnvelopeMaterial,
    InconsistentShares,
    BuildingsInput,
    BuildingUse,
    compute_buildings,
)
from backend.scientific.profiles import Profile
from backend.scientific.values import (
    Status,
    declared,
    unknown,
    explicit_zero,
)

U = BuildingUse
ME = EnvelopeMaterial


def surveyed(m2: float):
    return declared(m2, unit="m2", source="cadastre")


class TestTenPairs:
    def test_y_in_with_thirteen(self):
        """Dix paires, plus les trois constructions bois (S76)."""
        assert len(PAIR_FIELD) == 13

    def test_match_to_allowed_materials_by_use(self):
        expected = {
            (use, material)
            for use, materials in MATERIALS_BY_USE.items()
            for material in materials
        }
        assert set(PAIR_FIELD) == expected

    def test_each_pair_points_field_exists(self):
        empty = BuildingsInput()
        for field_name in PAIR_FIELD.values():
            assert hasattr(empty, field_name), field_name

    def test_four_uses_are_covered(self):
        assert set(MATERIALS_BY_USE) == set(BuildingUse)

    def test_industrial_n_is_in_concrete(self):
        assert MATERIALS_BY_USE[U.INDUSTRIAL] == (ME.CONCRETE,)

    def test_millstone_n_exists_for_house(self):
        for use, materials in MATERIALS_BY_USE.items():
            if use is not U.INDIVIDUAL_HOUSING:
                assert ME.MILLSTONE not in materials

    def test_limestone_n_exists_not_for_house(self):
        """Pas de pavillon en pierre de taille haussmannienne."""
        assert ME.LIMESTONE not in MATERIALS_BY_USE[U.INDIVIDUAL_HOUSING]


class TestLifetimeFollowsMaterial:
    def test_each_pair_with_lifetime(self):
        assert set(LIFETIME_ROW) == set(PAIR_FIELD)

    def test_workbook_pairs_point_rows_21_to_26(self):
        rows = {
            row for row in LIFETIME_ROW.values() if row is not None
        }
        assert rows == {21, 22, 23, 24, 25, 26}

    def test_pairs_without_row_are_v1(self):
        """La meuliere, la brique et le bois : le classeur n'a pas leur duree."""
        without_row = {
            material
            for (_, material), row in LIFETIME_ROW.items()
            if row is None
        }
        assert without_row == {ME.MILLSTONE, ME.BRICK, ME.WOOD}
        assert set(V1_MATERIAL_LIFETIME) == without_row

    def test_v1_values_are_validated(self):
        assert V1_MATERIAL_LIFETIME[ME.MILLSTONE] == 200.0
        assert V1_MATERIAL_LIFETIME[ME.BRICK] == 150.0
        assert MILLSTONE_LIFETIME_YEARS == 200.0
        assert BRICK_LIFETIME_YEARS == 150.0

    def test_can_not_derive_annualization_table(self):
        """Le garde-fou : deux endroits disent la duree, ils doivent s'accorder."""
        fixed = {
            p.name: p.fixed_duration_years
            for p in PAIRS
            if p.fixed_duration_years is not None
        }
        assert fixed["V1:meuliere_residentiel"] == (
            V1_MATERIAL_LIFETIME[ME.MILLSTONE]
        )
        assert fixed["V1:brique_residentiel"] == (
            V1_MATERIAL_LIFETIME[ME.BRICK]
        )
        assert fixed["V1:brique_commercial"] == (
            V1_MATERIAL_LIFETIME[ME.BRICK]
        )


class TestInputByShares:
    @staticmethod
    def district(**shares):
        default = {
            U.COLLECTIVE_HOUSING: {ME.CONCRETE: 1.0},
            U.INDIVIDUAL_HOUSING: {ME.CONCRETE: 1.0},
            U.COMMERCIAL_PUBLIC: {ME.CONCRETE: 1.0},
            U.INDUSTRIAL: {ME.CONCRETE: 1.0},
        }
        default.update(shares)
        return BuildingsInput.from_shares(
            areas_by_use={u: surveyed(1000) for u in BuildingUse},
            shares_by_use=default,
        )

    def test_shares_multiply_by_area(self):
        s = self.district(
            **{U.INDIVIDUAL_HOUSING: {ME.CONCRETE: 0.6, ME.BRICK: 0.4}}
        )
        concrete = s.area(U.INDIVIDUAL_HOUSING, ME.CONCRETE)
        brick = s.area(U.INDIVIDUAL_HOUSING, ME.BRICK)
        assert concrete.number == pytest.approx(600.0)
        assert brick.number == pytest.approx(400.0)

    def test_use_area_is_returned_with_identical(self):
        """Aucune perte : une part puis une somme doivent boucler."""
        s = self.district(
            **{
                U.INDIVIDUAL_HOUSING: {
                    ME.CONCRETE: 0.5,
                    ME.BRICK: 0.3,
                    ME.MILLSTONE: 0.2,
                }
            }
        )
        assert s.use_area(U.INDIVIDUAL_HOUSING) == pytest.approx(
            1000.0
        )

    def test_produced_areas_are_estimated_and_not_declared(self):
        """Le produit d'un releve et d'une repartition a vue n'est pas un releve."""
        s = self.district()
        v = s.area(U.INDUSTRIAL, ME.CONCRETE)
        assert v.status is Status.ESTIMATED
        assert "100.0%" in v.estimation_method
        assert "industriel" in v.estimation_method

    def test_zero_share_gives_explicit_zero(self):
        s = self.district()
        v = s.area(U.COLLECTIVE_HOUSING, ME.LIMESTONE)
        assert v.status is Status.EXPLICIT_ZERO
        assert v.number == 0.0

    def test_shares_omitted_material_is_explicit_zero(self):
        """Declarer une composition, c'est declarer ce qui n'y est pas."""
        s = self.district(**{U.COLLECTIVE_HOUSING: {ME.CONCRETE: 1.0}})
        assert (
            s.area(U.COLLECTIVE_HOUSING, ME.BRICK).status
            is Status.EXPLICIT_ZERO
        )

    def test_missing_use_not_filled_remainder(self):
        """Absent n'est ni zero ni inconnu : la troisieme situation."""
        s = BuildingsInput.from_shares(
            areas_by_use={U.INDUSTRIAL: surveyed(1000)},
            shares_by_use={U.INDUSTRIAL: {ME.CONCRETE: 1.0}},
        )
        assert s.area(U.INDUSTRIAL, ME.CONCRETE) is not None
        assert s.area(U.COLLECTIVE_HOUSING, ME.CONCRETE) is None

    def test_unknown_area_returns_unknown_pairs(self):
        """Et non nulles : le quartier n'a pas dit qu'il n'y en avait pas."""
        s = BuildingsInput.from_shares(
            areas_by_use={
                U.COLLECTIVE_HOUSING: unknown(unit="m2", source="?")
            },
            shares_by_use={},
        )
        for material in MATERIALS_BY_USE[U.COLLECTIVE_HOUSING]:
            v = s.area(U.COLLECTIVE_HOUSING, material)
            assert v.status is Status.UNKNOWN
            assert v.number is None

    def test_zero_area_passes_distribution(self):
        s = BuildingsInput.from_shares(
            areas_by_use={
                U.INDUSTRIAL: explicit_zero("aucune usine", unit="m2")
            },
            shares_by_use={},
        )
        assert s.area(U.INDUSTRIAL, ME.CONCRETE).status is Status.EXPLICIT_ZERO


class TestInputRefuses:
    def test_font_shares_not_hundred_for_hundred(self):
        with pytest.raises(InconsistentShares, match="pas 1"):
            BuildingsInput.from_shares(
                areas_by_use={U.INDUSTRIAL: surveyed(1000)},
                shares_by_use={U.INDUSTRIAL: {ME.CONCRETE: 0.9}},
            )

    def test_filled_area_without_no_distribution(self):
        with pytest.raises(InconsistentShares, match="sans aucune repartition"):
            BuildingsInput.from_shares(
                areas_by_use={U.INDUSTRIAL: surveyed(1000)},
                shares_by_use={},
            )

    def test_not_allowed_material_for_use(self):
        with pytest.raises(ValueError, match="non admis"):
            BuildingsInput.from_shares(
                areas_by_use={U.INDUSTRIAL: surveyed(1000)},
                shares_by_use={U.INDUSTRIAL: {ME.MILLSTONE: 1.0}},
            )

    def test_nonexistent_pair_with_reading(self):
        with pytest.raises(ValueError, match="paire inconnue"):
            BuildingsInput().area(U.INDUSTRIAL, ME.MILLSTONE)

    def test_floating_comma_tolerance_is_accepted(self):
        """Trois tiers ne font pas exactement 1, et c'est normal."""
        third = 1.0 / 3.0
        s = BuildingsInput.from_shares(
            areas_by_use={U.INDIVIDUAL_HOUSING: surveyed(900)},
            shares_by_use={
                U.INDIVIDUAL_HOUSING: {
                    ME.CONCRETE: third,
                    ME.BRICK: third,
                    ME.MILLSTONE: third,
                }
            },
        )
        assert s.use_area(U.INDIVIDUAL_HOUSING) == pytest.approx(
            900.0
        )


class TestInputByComputedShares:

    def test_distribution_with_hundred_for_hundred_concrete_equals_direct_input(
        self,
    ):
        """Le classeur est le cas particulier des parts a 100 %."""
        by_shares = BuildingsInput.from_shares(
            areas_by_use={
                U.COLLECTIVE_HOUSING: surveyed(150246),
                U.INDIVIDUAL_HOUSING: surveyed(75127),
                U.COMMERCIAL_PUBLIC: surveyed(27013),
                U.INDUSTRIAL: surveyed(39359),
            },
            shares_by_use={u: {ME.CONCRETE: 1.0} for u in BuildingUse},
        )
        nothing = explicit_zero("aucun", unit="m2")
        direct = BuildingsInput(
            residential_haussmannian_m2=nothing,
            collective_housing_concrete_m2=surveyed(150246),
            individual_housing_concrete_m2=surveyed(75127),
            millstone_individual_housing_m2=nothing,
            commercial_haussmannian_m2=nothing,
            commercial_concrete_m2=surveyed(27013),
            industrial_concrete_m2=surveyed(39359),
            brick_collective_housing_m2=nothing,
            brick_individual_housing_m2=nothing,
            commercial_brick_m2=nothing,
            wood_collective_housing_m2=nothing,
            wood_individual_housing_m2=nothing,
            commercial_wood_m2=nothing,
        )
        for profile in Profile:
            a = compute_buildings(by_shares, profile).total_t
            b = compute_buildings(direct, profile).total_t
            assert a == pytest.approx(b, rel=1e-12), profile
