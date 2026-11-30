"""Le metabolisme complet d'un quartier : le point d'entree du moteur.

`compute_metabolism(inputs, profile)` enchaine les etapes, chacune dans son
fichier depuis le decoupage du 12 novembre 2026 (sans changement de resultat) :

    state.py         les six modules calculent : `DistrictState`
    stocks.py        les stocks par matiere et par origine, et leur total
    annual_flows.py  les flux annuels sortants, et leur total
    waste_inputs.py  ce que recoit le module des dechets
    aggregation.py   l'orientation des dechets et `Metabolism`

Les noms publics des trois premiers fichiers restent importables depuis ce
module, comme avant le decoupage.
"""

from __future__ import annotations

from dataclasses import dataclass

from .modules import waste
from .profiles import Profile
from .balance import district_balance
from .waste_inputs import WASTE_MODULE_MATERIAL, waste_input  # noqa: F401


from .state import DistrictState, state_from_inputs  # noqa: F401
# Reexportes : les noms d'avant le decoupage restent importables d'ici.
from .stocks import (  # noqa: F401
    WORKBOOK_MATERIALS,
    NEW_MATERIALS_IN_V1,
    SOURCES,
    AggregationAnomaly,
    StockMaterial,
    Origin,
    AggregationResult,
    StockSource,
    aggregate_stocks,
)
from .annual_flows import (  # noqa: F401
    WORKBOOK_FLOW_MATERIALS,
    MODULE_FLOWS,
    NEW_FLOWS_IN_V1,
    PRODUCTION_WASTE_MATERIAL,
    DOUBLE_RATE_APPLICATION_REASON,
    PAIRS,
    WORKBOOK_PAIRS,
    NEW_PAIRS_IN_V1,
    FlowMaterial,
    AnnualFlowsResult,
    aggregate_annual_flows,
)


# --------------------------------------------------------------------------
# Le metabolisme complet
# --------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Metabolism:
    """Le metabolisme d'un quartier : stocks, flux annuels et devenir."""

    profile: Profile
    state: DistrictState
    stocks: AggregationResult
    flows: AnnualFlowsResult
    fate: waste.WasteResult

    @property
    def stock_total_t(self) -> float | None:
        """Le stock total du quartier."""
        return self.stocks.total_t

    @property
    def total_annual_flow_t(self) -> float | None:
        """Le total des flux annuels sortants."""
        return self.flows.total_t

    @property
    def balance(self):
        """Entrees = sorties pour le quartier entier (controle de bouclage du classeur)."""
        return district_balance(self.state, self.stocks, self.flows)

    @property
    def is_complete(self) -> bool:
        """Vrai si rien n'est reste non calculable, destinations des dechets comprises.

        Les anomalies d'une filiere (un taux de traitement manquant) ne remontent
        pas a `fate.anomalies` : on regarde donc aussi que chaque tonne a une
        destination calculee (audit du 24 novembre 2026, point 6).
        """
        return not (
            self.stocks.not_computable_sources
            or self.flows.not_computable_sources
            or self.fate.anomalies
            or self.fate.total_directed_t is None
        )


def compute_metabolism(
    inputs,
    profile: Profile,
    *,
    reference_ratios: bool = False,
    reference_overrides=None,
) -> Metabolism:
    """Le metabolisme complet d'un quartier, d'un bout a l'autre.

    Un jeu d'entrees et un profil entrent. En sortent les stocks par matiere,
    les flux annuels sortants et leur devenir entre les cinq destinations.
    C'est le point d'entree que l'API appellera.

    Chaine complete : les six modules, puis l'annualisation des stocks batis,
    puis l'agregation par matiere, puis l'orientation des dechets.

    `reference_overrides` (S91) : un dictionnaire ligne -> Value par lequel l'appelant remplace
    EXPLICITEMENT un ratio de reference (consommation des menages, duree de vie des arbres, taux
    de compostage alimentaire). Absent, rien ne change : les ratios de reference s'appliquent et
    la saisie correspondante du jeu est ignoree, comme avant.
    """
    state = state_from_inputs(
        inputs,
        profile,
        reference_ratios=reference_ratios,
        reference_overrides=reference_overrides,
    )
    stocks = aggregate_stocks(state)
    flows = aggregate_annual_flows(state, inputs, stocks)

    fate = waste.compute_waste(
        waste_input(state, inputs, flows, reference_ratios, reference_overrides),
        profile,
    )

    return Metabolism(
        profile=profile,
        state=state,
        stocks=stocks,
        flows=flows,
        fate=fate,
    )

