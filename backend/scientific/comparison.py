"""La comparaison de deux metabolismes : l'existant et son scenario (S79, S84).

Comparer un quartier existant et un scenario d'amenagement, c'est calculer
deux jeux d'entrees et soustraire deux regimes de croisiere. La phase de
travaux n'est pas modelisee : ni les materiaux apportes pour construire, ni
les deblais d'une demolition ponctuelle.

Quatre regles, validees le 13 novembre 2026 (S84) :

  1. un cote inconnu rend l'ecart inconnu (None), jamais zero : « pas de
     difference » ne s'ecrit que si les deux cotes sont connus et egaux ;
  2. un ecart relatif sur une base nulle n'existe pas (None) : passer de 0 a
     50 t n'est pas « +l'infini % », seul l'ecart en tonnes compte ;
  3. une arete du Sankey absente d'un diagramme calculable vaut zero : le
     Sankey ne contient que les aretes non nulles. Absente d'un diagramme non
     calculable, elle reste inconnue ;
  4. une matiere ou une origine qui n'a AUCUNE source dans le perimetre d'un
     cote (par exemple pas d'agriculture) vaut zero de ce cote : il n'y a rien
     a y calculer. Une source dont la valeur est inconnue, elle, rend l'ecart
     inconnu. Sans cette regle, un scenario qui ajoute une exploitation
     agricole montrerait un ecart inconnu sur l'azote et sur l'origine
     agricole, et cacherait son effet principal.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from .aggregation import Metabolism
from .annual_flows import FlowMaterial
from .modules.waste import Destination
from .sankey import Sankey, build_sankey
from .stocks import Origin, StockMaterial


@dataclass(frozen=True, slots=True)
class Delta:
    """Une grandeur des deux cotes, et ce qui les separe."""

    base: float | None
    scenario: float | None

    @property
    def difference(self) -> float | None:
        """Scenario moins base ; None si l'un des deux cotes est inconnu."""
        if self.base is None or self.scenario is None:
            return None
        return self.scenario - self.base

    @property
    def relative(self) -> float | None:
        """Difference rapportee a la base ; None si inconnue ou si la base vaut 0."""
        difference = self.difference
        if difference is None or self.base == 0:
            return None
        return difference / self.base


@dataclass(frozen=True, slots=True)
class EdgeDelta:
    source: str
    target: str
    delta: Delta


@dataclass(frozen=True, slots=True)
class Comparison:
    stock_total: Delta
    flow_total: Delta
    stocks_by_material: Mapping[StockMaterial, Delta]
    stocks_by_origin: Mapping[Origin, Delta]
    flows_by_material: Mapping[FlowMaterial, Delta]
    flows_by_origin: Mapping[Origin, Delta]
    waste_by_destination: Mapping[Destination, Delta]
    # Entrees = sorties, de chaque cote : None si non calculable.
    base_balance_closed: bool | None
    scenario_balance_closed: bool | None
    sankey_edges: tuple[EdgeDelta, ...]


def _edge_masses(sankey: Sankey) -> dict[tuple[str, str], float | None]:
    return {(a.source, a.target): a.mass_t for a in sankey.edges}


def _edge_deltas(base: Sankey, scenario: Sankey) -> tuple[EdgeDelta, ...]:
    base_masses, scenario_masses = _edge_masses(base), _edge_masses(scenario)
    # Une arete absente d'un diagramme calculable est un vrai zero (regle 3).
    absent_base = 0.0 if base.is_computable else None
    absent_scenario = 0.0 if scenario.is_computable else None
    keys = list(base_masses) + [k for k in scenario_masses if k not in base_masses]
    return tuple(
        EdgeDelta(
            source,
            target,
            Delta(
                base_masses.get((source, target), absent_base),
                scenario_masses.get((source, target), absent_scenario),
            ),
        )
        for source, target in keys
    )


def _group_total(values: list[float | None]) -> float | None:
    """Somme d'un groupe de sources ; 0 si le groupe est vide (regle 4), None si l'une est inconnue.

    L'addition suit l'ordre des sources, comme `AggregationResult._sum` : la
    valeur d'un groupe non vide est identique a celle du moteur.
    """
    total = 0.0
    for value in values:
        if value is None:
            return None
        total += value
    return total


def _stocks_of(m: Metabolism, attribute: str, key) -> float | None:
    return _group_total([
        a.value_t for a in m.stocks.stocks
        if a.selected and getattr(a.source, attribute) is key
    ])


def _flows_of(m: Metabolism, attribute: str, key) -> float | None:
    return _group_total([
        f.annual_flow_t for f in m.flows.flows
        if f.selected and getattr(f, attribute) is key
    ])


def compare_metabolisms(base: Metabolism, scenario: Metabolism) -> Comparison:
    """Les ecarts, scenario moins base, sur tout ce que le moteur calcule."""
    return Comparison(
        stock_total=Delta(base.stock_total_t, scenario.stock_total_t),
        flow_total=Delta(base.total_annual_flow_t, scenario.total_annual_flow_t),
        stocks_by_material={
            m: Delta(_stocks_of(base, "material", m), _stocks_of(scenario, "material", m))
            for m in StockMaterial
        },
        stocks_by_origin={
            o: Delta(_stocks_of(base, "origin", o), _stocks_of(scenario, "origin", o))
            for o in Origin
        },
        flows_by_material={
            m: Delta(_flows_of(base, "material", m), _flows_of(scenario, "material", m))
            for m in FlowMaterial
        },
        flows_by_origin={
            o: Delta(_flows_of(base, "origin", o), _flows_of(scenario, "origin", o))
            for o in Origin
        },
        waste_by_destination={
            d: Delta(base.fate.to(d), scenario.fate.to(d)) for d in Destination
        },
        base_balance_closed=base.balance.closed,
        scenario_balance_closed=scenario.balance.closed,
        sankey_edges=_edge_deltas(build_sankey(base), build_sankey(scenario)),
    )
