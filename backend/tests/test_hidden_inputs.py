"""Les masses par voiture fournies par l'API existent bien (audit du 24 novembre 2026, point 12)."""

from __future__ import annotations

import pytest

from backend.app import hidden_inputs
from backend.scientific.inputs import InputSet


@pytest.fixture(autouse=True)
def fresh_cache():
    hidden_inputs._defaults.cache_clear()
    yield
    hidden_inputs._defaults.cache_clear()


def test_the_four_car_masses_are_in_the_reference_set():
    assert len(hidden_inputs.VEHICLE_MASSES) == 4
    values = hidden_inputs._defaults().values()
    assert len(values) == 4
    assert all(value.number > 0 for value in values)


def test_a_missing_mass_is_named(monkeypatch):
    home = hidden_inputs.HOME_EXAMPLE
    empty = InputSet("vide", {}, {})
    monkeypatch.setattr(hidden_inputs, "load_reference_sets", lambda: {home: empty})
    with pytest.raises(RuntimeError, match="transport.cars."):
        hidden_inputs._defaults()
