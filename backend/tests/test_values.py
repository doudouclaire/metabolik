"""Le type Valeur doit rendre impossible la confusion zero / inconnu / absent.

Ces tests verifient surtout ce que le type REFUSE de construire. C'est la
forme la plus solide de garantie : une regle qu'on ne peut pas enfreindre
vaut mieux qu'une regle ecrite dans un document.
"""

from __future__ import annotations

import dataclasses

import pytest

from backend.scientific.values import (
    InvalidData,
    Status,
    Value,
    declared,
    estimated,
    unknown,
    explicit_zero,
)


class TestIsAccepts:
    def test_declared_value_with_source(self):
        v = declared(7325, unit="habitants", source="BD IRIS Population APUR")
        assert v.number == 7325
        assert v.known
        assert v.documented

    def test_explicit_zero_carries_justification(self):
        v = explicit_zero("Not on site", unit="t/an")
        assert v.number == 0.0
        assert v.status is Status.EXPLICIT_ZERO
        assert v.known
        assert "Not on site" in v.source

    def test_number_unknown_na_no(self):
        v = unknown(number_in_workbook=0.0, unit="t/an")
        assert v.number is None
        assert not v.known

    def test_estimation_keeps_method(self):
        v = estimated(1579, estimation_method="volume x densite 0,8 t/m3")
        assert v.estimation_method


class TestIsRefuses:
    def test_zero_without_provenance_can_not_be_declared(self):
        """Le coeur de la regle : c'est une inconnue, pas un zero."""
        with pytest.raises(InvalidData, match="zero sans provenance"):
            declared(0)

    def test_unknown_can_not_carry_number(self):
        with pytest.raises(InvalidData):
            Value(status=Status.UNKNOWN, number=0.0)

    def test_declared_value_requires_number(self):
        with pytest.raises(InvalidData):
            Value(status=Status.DECLARED, number=None)

    def test_explicit_zero_must_hold_zero(self):
        with pytest.raises(InvalidData, match="doit valoir 0"):
            Value(status=Status.EXPLICIT_ZERO, number=12.0, source="x")

    def test_explicit_zero_must_be_justified(self):
        with pytest.raises(InvalidData, match="justification"):
            Value(status=Status.EXPLICIT_ZERO, number=0.0)

    def test_estimation_without_method_is_refused(self):
        with pytest.raises(InvalidData, match="methode"):
            Value(status=Status.ESTIMATED, number=3.0)


class TestImmutability:
    def test_value_can_not_be_modified(self):
        """Les etats sont immuables : une correction cree une nouvelle valeur."""
        v = declared(100, source="une source")
        with pytest.raises(dataclasses.FrozenInstanceError):
            v.number = 200  # type: ignore[misc]


