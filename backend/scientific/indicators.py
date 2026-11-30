"""Les indicateurs de circularite d'un quartier, pour la comparaison de l'existant et des scenarios.

Ce module ne calcule aucune masse : il divise des resultats du moteur (`Metabolism`). Definitions
(19 novembre 2026) :

- renouvellement annuel = flux annuel total / stock total (part du stock renouvelee chaque annee) ;
- duree de vie apparente du stock = stock total / flux annuel total, en annees (l'inverse du
  renouvellement ; ajoutee le 19 novembre) ;
- part recyclee, part compostee = dechets recycles (ou composts) / total des dechets, toutes
  destinations comprises (recyclage, compostage, incineration, enfouissement, export) ;
- stock et flux par habitant = totaux / nombre d'habitants (entree 3).

Un indicateur dont une donnee est inconnue vaut None, jamais 0 ; un denominateur nul aussi (une
division par zero n'a pas de sens, et 0 ferait croire a une valeur mesuree).
"""

from __future__ import annotations

from dataclasses import dataclass

from .modules.waste import Destination

RESIDENTS_ROW = 3


@dataclass(frozen=True)
class CircularityIndicators:
    renewal_rate: float | None
    apparent_lifetime_years: float | None
    recycled_share: float | None
    composted_share: float | None
    stock_per_resident_t: float | None
    flow_per_resident_t: float | None


def _ratio(numerator: float | None, denominator: float | None) -> float | None:
    if numerator is None or denominator is None or denominator == 0:
        return None
    return numerator / denominator


def circularity_indicators(metabolism, residents: float | None) -> CircularityIndicators:
    stock = metabolism.stock_total_t
    flow = metabolism.total_annual_flow_t
    by_destination = {d: metabolism.fate.to(d) for d in Destination}
    waste = (
        None if any(v is None for v in by_destination.values())
        else sum(by_destination.values())
    )
    return CircularityIndicators(
        renewal_rate=_ratio(flow, stock),
        apparent_lifetime_years=_ratio(stock, flow),
        recycled_share=_ratio(by_destination[Destination.RECYCLING], waste),
        composted_share=_ratio(by_destination[Destination.COMPOSTING], waste),
        stock_per_resident_t=_ratio(stock, residents),
        flow_per_resident_t=_ratio(flow, residents),
    )
