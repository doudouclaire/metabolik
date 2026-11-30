"""Chargement des jeux d'entrees des deux quartiers de reference.

Ces tests portent sur les jeux que recoit le moteur (`load_reference_sets`,
formulaire V1, S83) : statuts, sources et distinction entre zero explicite,
inconnue et entree non renseignee. Le controle du fichier tire du classeur
(ses 151 entrees, lignes 9 a 18 comprises) se fait dans des tests a part,
non publies.
"""

from __future__ import annotations

import pytest

from backend.scientific.inputs import MissingInput, load_reference_sets
from backend.scientific.values import Status


@pytest.fixture(scope="module")
def input_sets():
    return load_reference_sets()


@pytest.mark.parametrize("district", ["noisy_champ", "republique"])
def test_engine_sets_no_longer_carry_rows_9_to_18(district):
    """S83 : le moteur recoit le formulaire V1, plus celui du classeur."""
    converted = load_reference_sets()[district]
    assert not any(converted.is_filled(row) for row in (9, 10, 11, 14, 15, 18))
    assert converted.is_filled(300) and converted.is_filled(303)


def test_both_districts_are_loads(input_sets):
    assert set(input_sets) == {"noisy_champ", "republique"}


class TestThreeSituationsOverlapNot:
    """Zero explicite, inconnue et non renseignee se distinguent bien."""

    def test_republique_explicit_zero(self, input_sets):
        # Entree n° 50 « Produced plant » : 0, avec la mention « Not on site ».
        v = input_sets["republique"].require(50)
        assert v.status is Status.EXPLICIT_ZERO
        assert v.number == 0.0
        assert "Not on site" in v.source

    def test_same_input_is_documented_now_with_noisy_champ(self, input_sets):
        """Validation du 9 novembre 2026 : le site ne produit pas de vegetal."""
        v = input_sets["noisy_champ"].require(50)
        assert v.status is Status.EXPLICIT_ZERO
        assert v.number == 0.0
        assert "9 novembre 2026" in v.source

    def test_noisy_champ_na_more_no_unknown_data(self, input_sets):
        """Apres les validations des 8 et 9 novembre 2026.

        Les cinq taux de transition et les cinq productions etaient les
        dernieres. Republique en garde une, son nombre de trains.
        """
        assert input_sets["noisy_champ"].rows_by_status(Status.UNKNOWN) == ()
        assert input_sets["republique"].rows_by_status(Status.UNKNOWN) == (117,)

    def test_unknown_remains_with_republique(self, input_sets):
        """Entree n° 117, le nombre de trains : zero sans provenance."""
        v = input_sets["republique"].require(117)
        assert v.status is Status.UNKNOWN
        assert v.number is None
        assert not v.documented

    def test_value_not_filled_input_na_no_all(self, input_sets):
        inputs = input_sets["noisy_champ"]
        assert not inputs.is_filled(9999)
        assert inputs.value(9999) is None
        with pytest.raises(MissingInput):
            inputs.require(9999)


class TestDataQuality:
    def test_inputs_without_source_are_identifiable(self, input_sets):
        """Elles ne bloquent rien, mais l'application devra les signaler."""
        assert len(input_sets["noisy_champ"].rows_without_source()) == 6
        assert len(input_sets["republique"].rows_without_source()) == 5

    def test_noisy_production_zeros_are_justified_now(
        self, input_sets
    ):
        """Validation du 9 novembre 2026 : le site ne produit pas ces matieres.

        Cinq productions portaient un zero sans provenance : vegetal, animal,
        aluminium, fer et bois. Elles sont desormais des zeros explicites.
        """
        zeros = input_sets["noisy_champ"].rows_by_status(Status.EXPLICIT_ZERO)
        for row in (50, 51, 52, 53, 55):
            assert row in zeros
            assert input_sets["noisy_champ"].require(row).documented

    def test_six_inputs_without_source_remain(self, input_sets):
        """La dette documentaire qui subsiste a Noisy Champ.

        Entrees 31 et 35 (surfaces de voirie), 66 (taux de gaspillage, remplace
        en V1 par une valeur ADEME), et 125, 129, 137 (les trois taux de
        maintenance, dont la valeur 1 n'est pas commentee).
        """
        assert input_sets["noisy_champ"].rows_without_source() == (
            31,
            35,
            66,
            125,
            129,
            137,
        )

    def test_input_set_is_immutable(self, input_sets):
        inputs = input_sets["noisy_champ"]
        with pytest.raises(TypeError):
            inputs.values[50] = None  # type: ignore[index]
