"""Module vegetation : bilan, valeurs propres a la V1 et refus de calculer.

Les entrees sont celles des deux quartiers de reference. La comparaison au
classeur se faisait avec le profil Excel, supprime le 12 novembre 2026
(etiquette `classeur-excel-reproduit`).
"""

from __future__ import annotations


import pytest

from backend.scientific.inputs import load_reference_sets
from backend.scientific.modules.vegetation import (
    VegetationAnomaly,
    COEFFICIENTS,
    VegetationInput,
    compute_vegetation,
)
from backend.scientific.profiles import Profile
from backend.scientific.values import declared, unknown

PRECISION = dict(rel=1e-9)


@pytest.fixture(scope="module")
def input_sets():
    return load_reference_sets()


def input_from(inputs) -> VegetationInput:
    """Les six entrees de la section GREEN SPACES."""
    return VegetationInput(
        herbaceous_area_m2=inputs.value(41),
        shrub_area_m2=inputs.value(42),
        number_of_trees=inputs.value(43),
        trees_lifetime_years=inputs.value(44),
        shrubs_lifetime_years=inputs.value(45),
        herbaceous_lifetime_years=inputs.value(46),
    )


class TestBalance:

    @pytest.mark.parametrize("district", ["noisy_champ", "republique"])
    def test_closed_balance(self, input_sets, district):
        r = compute_vegetation(
            input_from(input_sets[district]), Profile.V1
        )
        assert r.coherent_balance is True


class TestV1Values:
    def test_v1_profile_applies_3_t_by_tree(self, input_sets):
        r = compute_vegetation(
            input_from(input_sets["noisy_champ"]), Profile.V1
        )
        assert r.tree_stock_t == pytest.approx(27_168.0)  # 3 x 9 056
        assert r.stock_total_t == pytest.approx(27_911.524)  # S93 : 11 600 m2 x 1,64 kg/m2 d'arbustes


    def test_each_profile_carries_source(self):
        for coefficients in COEFFICIENTS.values():
            assert coefficients.source


class TestProfileIsRequired:
    def test_calculation_without_profile_is_refuses(self, input_sets):
        """Pas de valeur par defaut : c'est la protection contre le melange."""
        with pytest.raises(TypeError):
            compute_vegetation(input_from(input_sets["noisy_champ"]))  # type: ignore[call-arg]


class TestRefusalCompute:

    def test_number_of_unknown_trees_gives_not_zero(self):
        input_data = VegetationInput(
            herbaceous_area_m2=declared(1000, unit="m2", source="releve"),
            shrub_area_m2=declared(100, unit="m2", source="releve"),
            number_of_trees=unknown(),
            trees_lifetime_years=declared(100, unit="an", source="releve"),
            shrubs_lifetime_years=declared(25, unit="an", source="releve"),
            herbaceous_lifetime_years=declared(1, unit="an", source="releve"),
        )
        r = compute_vegetation(input_data, Profile.V1)
        assert r.tree_stock_t is None
        assert r.stock_total_t is None
        assert VegetationAnomaly.MISSING_DATA in r.anomalies
