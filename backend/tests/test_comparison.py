"""La comparaison de deux metabolismes (S84) : trois regles, et ecarts coherents."""

from __future__ import annotations

import pytest

from backend.app.examples import seven_districts
from backend.scientific.aggregation import compute_metabolism
from backend.scientific.comparison import Delta, compare_metabolisms
from backend.scientific.profiles import Profile
from backend.scientific.sample_districts import ALL_UNKNOWN, shared_parameters
from backend.scientific.values import declared

V1 = Profile.V1
DISTRICTS = seven_districts()


def metabolism(inputs, ratios=True):
    return compute_metabolism(inputs, V1, reference_ratios=ratios)


# --- les trois regles ------------------------------------------------------


def test_difference_and_relative():
    d = Delta(100.0, 125.0)
    assert d.difference == 25.0 and d.relative == 0.25


def test_unknown_side_makes_the_difference_unknown():
    for d in (Delta(None, 5.0), Delta(5.0, None), Delta(None, None)):
        assert d.difference is None and d.relative is None


def test_relative_on_a_zero_base_is_null_but_difference_is_kept():
    d = Delta(0.0, 50.0)
    assert d.difference == 50.0 and d.relative is None


def test_known_and_equal_is_a_real_zero():
    d = Delta(7.0, 7.0)
    assert d.difference == 0.0 and d.relative == 0.0


# --- sur de vrais calculs --------------------------------------------------


@pytest.mark.parametrize("name", list(DISTRICTS))
def test_a_district_compared_with_itself_has_only_zero_differences(name):
    m = metabolism(DISTRICTS[name])
    c = compare_metabolisms(m, m)
    deltas = [
        c.stock_total, c.flow_total,
        *c.stocks_by_material.values(), *c.stocks_by_origin.values(),
        *c.flows_by_material.values(), *c.flows_by_origin.values(),
        *c.waste_by_destination.values(), *(e.delta for e in c.sankey_edges),
    ]
    assert all(d.difference == 0.0 for d in deltas)
    assert c.base_balance_closed is c.scenario_balance_closed is True


def scenario_inputs(base, **changes):
    from types import MappingProxyType
    from backend.scientific.inputs import InputSet

    values = dict(base.values)
    for row, number in changes.items():
        values[int(row[1:])] = declared(number, source="essai")
    return InputSet(base.district, MappingProxyType(dict(sorted(values.items()))), base.labels)


def test_a_change_moves_stock_and_the_breakdowns_add_up():
    base = DISTRICTS["noisy_champ"]
    bigger = scenario_inputs(base, r30=base.value(30).number + 5_000)  # parkings
    c = compare_metabolisms(metabolism(base), metabolism(bigger))
    assert c.stock_total.difference > 0
    by_material = sum(d.difference for d in c.stocks_by_material.values())
    by_origin = sum(d.difference for d in c.stocks_by_origin.values())
    assert by_material == pytest.approx(c.stock_total.difference)
    assert by_origin == pytest.approx(c.stock_total.difference)
    assert sum(d.difference for d in c.flows_by_origin.values()) == pytest.approx(
        c.flow_total.difference
    )
    assert c.base_balance_closed and c.scenario_balance_closed


def test_not_computable_side_gives_null_differences():
    base = metabolism(DISTRICTS["noisy_champ"])
    unknown_side = metabolism(ALL_UNKNOWN.inputs(shared_parameters()))
    c = compare_metabolisms(base, unknown_side)
    assert c.stock_total.scenario is None
    assert c.stock_total.difference is None and c.stock_total.relative is None
    assert c.scenario_balance_closed is None
    # un diagramme non calculable : ses aretes inconnues donnent un ecart inconnu,
    # et ses aretes absentes restent inconnues (pas nulles) ; seule une arete
    # connue des deux cotes garde un ecart.
    unknown_edges = [e for e in c.sankey_edges if e.delta.difference is None]
    assert len(unknown_edges) >= len(c.sankey_edges) - 2
    assert all(
        e.delta.difference is not None
        for e in c.sankey_edges
        if e.delta.base is not None and e.delta.scenario is not None
    )


def test_an_edge_missing_from_a_computable_sankey_is_a_zero():
    base = DISTRICTS["noisy_champ"]
    changed = scenario_inputs(base, r30=0.0)
    from backend.scientific.values import explicit_zero
    from types import MappingProxyType
    from backend.scientific.inputs import InputSet

    values = dict(base.values)
    values[30] = explicit_zero("plus de parking", unit="m2")
    scenario = InputSet(base.district, MappingProxyType(values), base.labels)
    c = compare_metabolisms(metabolism(base), metabolism(scenario))
    assert all(e.delta.base is not None and e.delta.scenario is not None
               for e in c.sankey_edges)
    assert any(e.delta.difference not in (None, 0.0) for e in c.sankey_edges)


def test_group_without_any_source_is_zero_but_unknown_source_is_unknown():
    """Regle 4 : pas d'agriculture = zero d'azote ; une source inconnue = ecart inconnu."""
    from backend.scientific.comparison import _group_total

    assert _group_total([]) == 0.0
    assert _group_total([1.5, None]) is None


def test_adding_a_farm_shows_its_effect_instead_of_a_null():
    """Noisy Champ n'a pas d'agriculture : un scenario qui en ajoute doit s'y lire."""
    from types import MappingProxyType

    from backend.scientific.inputs import InputSet
    from backend.scientific.sample_districts import RURAL_TOWN
    from backend.scientific.stocks import Origin, StockMaterial

    farmless = metabolism(DISTRICTS["noisy_champ"])
    farm = metabolism(RURAL_TOWN.inputs(shared_parameters()))
    c = compare_metabolisms(farmless, farm)
    assert c.stocks_by_origin[Origin.AGRICULTURAL_PRODUCTION].base == 0.0
    assert c.stocks_by_origin[Origin.AGRICULTURAL_PRODUCTION].difference is not None
