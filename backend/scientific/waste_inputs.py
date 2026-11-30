"""Ce que reçoit le module des déchets : flux par matière, taux de traitement, parts à taux propre.

Sorti d'`aggregation.py` le 26 novembre 2026 (audit du 24 novembre, point 22 ; « grand
rangement » du point 4 de la feuille de route), sans changement de résultat. Le paramètre
`profile`, que les deux premières préparations recevaient sans s'en servir depuis la suppression
du profil de compatibilité Excel, est retiré.
"""

from __future__ import annotations

from typing import Mapping

from .annual_flows import AnnualFlowsResult, FlowMaterial
from .balance import agricultural_terms
from .modules import household_consumption
from .modules import waste
from .state import DistrictState
from .values import declared, estimated

# La correspondance entre les matières de flux et celles du module déchets. Les flux annuels et
# les filières de déchets portent les mêmes noms, ceux du registre (materials.py) : la
# correspondance se fait par le nom, et un test vérifie qu'elle est complète.
WASTE_MODULE_MATERIAL: Mapping[FlowMaterial, waste.WasteMaterial] = {
    m: waste.WasteMaterial(m.value) for m in FlowMaterial
}


def waste_input(
    state: DistrictState,
    inputs,
    flows: AnnualFlowsResult,
    reference_ratios: bool,
    overrides=None,
) -> waste.WasteInput:
    """L'entrée complète du module des déchets, pour un quartier déjà calculé."""
    return waste.WasteInput(
        annual_flows_t={
            waste_material: (
                None
                if (value := flows.by_material(material)) is None
                else declared(
                    value,
                    unit="t/an",
                    source="agregation des modules du moteur",
                )
            )
            for material, waste_material in WASTE_MODULE_MATERIAL.items()
        },
        rate=treatment_rate(inputs, reference_ratios, overrides),
        shares_with_own_rate=shares_with_own_rate(state, reference_ratios),
    )


def treatment_rate(inputs, reference_ratios: bool, overrides=None) -> dict:
    """Les taux de traitement des dechets, lus dans le jeu.

    En V1, avec les ratios de reference, le compostage alimentaire prend le
    taux documente par le classeur, 3 % des dechets (S78) : son entree n° 177
    applique deux fois la part gaspillee.
    """
    rate = {row: inputs.value(row) for row in waste.ACTIVE_ROWS}
    if reference_ratios and overrides and waste.FOOD_COMPOSTING_ROW in overrides:
        # S91 : le visiteur remplace explicitement le taux documente du profil V1
        rate[waste.FOOD_COMPOSTING_ROW] = overrides[waste.FOOD_COMPOSTING_ROW]
    elif reference_ratios:
        rate[waste.FOOD_COMPOSTING_ROW] = estimated(
            waste.V1_FOOD_COMPOSTING_RATE,
            "taux de reference du profil V1, correction S78",
            unit="part",
            source=waste.V1_FOOD_COMPOSTING_SOURCE,
        )
    return rate


def shares_with_own_rate(
    state: DistrictState, reference_ratios: bool
) -> dict[waste.WasteMaterial, waste.ShareWithOwnRate]:
    """L'acier d'emballage, recycle a son propre taux en profil V1 (S61).

    Le taux de 92 % est un ratio de reference : il n'est fourni que si les
    ratios de reference sont demandes, comme le flux d'emballage lui-meme.
    Sans eux, il reste non renseigne, et le recyclage de l'acier non
    calculable -- le moteur ne substitue rien en silence.
    """
    item = (
        None
        if state.consumption is None
        else state.consumption.item("emballages_acier")
    )
    flows = None if item is None or not item.selected else item.annual_flow_t
    reference = household_consumption.V1_STEEL_PACKAGING_RECYCLING_RATE
    return {
        waste.WasteMaterial.STEEL: waste.ShareWithOwnRate(
            label="acier d'emballage",
            annual_flow_t=(
                None
                if flows is None
                else declared(
                    flows,
                    unit="t/an",
                    source="poste emballages_acier du module consommation",
                )
            ),
            upstream_rate=(
                estimated(
                    reference.value,
                    "ratio de reference du profil V1 (S61)",
                    unit=reference.unit,
                    source=reference.source,
                )
                if reference_ratios
                else None
            ),
        ),
        **harvest_losses_share(state, reference_ratios),
    }


def harvest_losses_share(state: DistrictState, reference_ratios: bool) -> dict:
    """Les pertes a la recolte, compostees a leur taux propre (S78)."""
    terms = agricultural_terms(state)
    if terms is None:
        return {}
    return {
        waste.WasteMaterial.ORGANIC_FOOD: waste.ShareWithOwnRate(
            label="pertes a la recolte",
            annual_flow_t=(
                None if terms.losses_t is None
                else declared(terms.losses_t, unit="t/an",
                              source="bilan des cultures, pertes a la recolte")
            ),
            upstream_rate=(
                estimated(
                    waste.V1_HARVEST_LOSSES_COMPOSTING_RATE,
                    "taux de reference du profil V1 (S78) ; "
                    + waste.V1_HARVEST_LOSSES_COMPOSTING_CAVEAT,
                    unit="part",
                    source=waste.V1_HARVEST_LOSSES_COMPOSTING_SOURCE,
                )
                if reference_ratios
                else None
            ),
        )
    }
