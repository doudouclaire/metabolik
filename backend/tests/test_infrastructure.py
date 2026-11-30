"""Module infrastructures : valeurs de Noisy Champ, regroupement par matiere, refus.

La non-regression contre le classeur d'origine, deux quartiers, se fait dans
des tests a part, non publies.
"""

from __future__ import annotations


import pytest

from backend.scientific.inputs import load_reference_sets
from backend.scientific.modules.infrastructure import (
    InfrastructureAnomaly,
    Component,
    InfrastructureMaterial,
    InfrastructureInput,
    compute_infrastructure,
)
from backend.scientific.profiles import Profile
from backend.scientific.values import declared, unknown


@pytest.fixture(scope="module")
def input_sets():
    return load_reference_sets()


def input_from(inputs) -> InfrastructureInput:
    return InfrastructureInput(
        roadways_m2=inputs.value(29),
        parkings_m2=inputs.value(30),
        impervious_spaces_m2=inputs.value(31),
        rails_length_m=inputs.value(32),
    )


class TestNoisyChampValues:
    def test_detail(self, input_sets):
        r = compute_infrastructure(
            input_from(input_sets["noisy_champ"]), Profile.V1
        )
        assert r.stock(Component.ROADWAY) == pytest.approx(73_676.16)
        assert r.stock(Component.PARKING) == pytest.approx(4_540.464)
        assert r.stock(Component.IMPERVIOUS_SPACE) == pytest.approx(2_000.0)
        assert r.stock(Component.RAILS) == pytest.approx(361.8)
        # S88 : 25 cm de grave sous les chaussees, 15 sous les parkings
        assert r.stock(Component.ROADWAY_AGGREGATE) == pytest.approx(73_676.16 / 0.36 * 0.56)
        assert r.stock(Component.PARKING_AGGREGATE) == pytest.approx(4_540.464 / 0.144 * 0.336)
        assert r.total_t == pytest.approx(80_578.424 + 125_201.776)

    def test_rails_equal_60_3_kg_by_metre_and_by_rail(self, input_sets):
        """1 500 m de voie, quatre rails : 1 500 x 4 x 60,3 kg = 361,8 t."""
        r = compute_infrastructure(
            input_from(input_sets["noisy_champ"]), Profile.V1
        )
        assert r.stock(Component.RAILS) == pytest.approx(1500 * 4 * 60.3 / 1000)


class TestRailwayRepubliqueNaNo:
    def test_rails_y_are_zero(self, input_sets):
        r = compute_infrastructure(
            input_from(input_sets["republique"]), Profile.V1
        )
        assert r.stock(Component.RAILS) == 0.0
        assert r.total_t == pytest.approx(16_559.312 + 22_255.408)  # granulats S88


class TestGroupingByMaterial:
    def test_both_asphalt_add_up(self, input_sets):
        r = compute_infrastructure(
            input_from(input_sets["noisy_champ"]), Profile.V1
        )
        by_material = r.by_material()
        assert by_material[InfrastructureMaterial.ASPHALT] == pytest.approx(
            73_676.16 + 4_540.464
        )
        assert by_material[InfrastructureMaterial.GRANITE] == pytest.approx(2_000.0)
        assert by_material[InfrastructureMaterial.STEEL] == pytest.approx(361.8)

    def test_missing_asphalt_returns_not_computable_material(self):
        r = compute_infrastructure(
            InfrastructureInput(
                roadways_m2=declared(1000, unit="m2", source="BD Topo")
            ),
            Profile.V1,
        )
        assert r.by_material()[InfrastructureMaterial.ASPHALT] is None


class TestProfileIsRequired:
    def test_calculation_without_profile_is_refuses(self, input_sets):
        with pytest.raises(TypeError):
            compute_infrastructure(input_from(input_sets["noisy_champ"]))  # type: ignore[call-arg]


class TestMissingQuantityIsNotZero:
    def test_not_filled(self):
        r = compute_infrastructure(
            InfrastructureInput(), Profile.V1
        )
        assert r.stock(Component.ROADWAY) is None  # surtout pas 0.0
        assert r.total_t is None
        assert InfrastructureAnomaly.MISSING_DATA in r.anomalies

    def test_declared_unknown(self):
        r = compute_infrastructure(
            InfrastructureInput(rails_length_m=unknown()),
            Profile.V1,
        )
        assert r.stock(Component.RAILS) is None

    def test_zero_explicit_zero_remainder(self, input_sets):
        """Republique declare 0 m de rails : c'est un vrai zero, pas une absence."""
        r = compute_infrastructure(
            input_from(input_sets["republique"]), Profile.V1
        )
        assert r.stock(Component.RAILS) == 0.0
        assert r.total_t is not None
