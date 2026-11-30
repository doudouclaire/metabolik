"""L'etat d'un quartier : les resultats des six modules, rassembles.

Premiere etape de la chaine (decoupage du 12 novembre 2026, sans changement
de resultat) : un jeu d'entrees et un profil entrent, chaque module calcule
ses propres resultats, et `DistrictState` les tient ensemble. Les etapes
suivantes sont dans `stocks.py`, `annual_flows.py` et `aggregation.py`.
"""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass

from .modules import agriculture, household_consumption
from .modules import buildings as building_module
from .modules import infrastructure
from .modules import transport, vegetation
from .modules.industry import production as industrial_production
from .profiles import Profile
from . import catalogue
from .balance import (
    AgriculturalTerms,
    compute_agricultural_terms,
)




# --------------------------------------------------------------------------
# L'etat d'un quartier : les resultats des modules, rassembles
# --------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class DistrictState:
    """Ce que les modules ont calcule, pour un quartier et un profil.

    Un module absent rend ses stocks non calculables, jamais nuls.
    """

    profile: Profile
    buildings: building_module.BuildingsResult | None = None
    infrastructures: infrastructure.InfrastructureResult | None = None
    vegetation: vegetation.VegetationResult | None = None
    consumption: household_consumption.ConsumptionResult | None = None
    transports: transport.TransportResult | None = None
    production: industrial_production.IndustrialProductionResult | None = None
    agriculture: agriculture.AgricultureResult | None = None
    # Les termes des bilans agricoles, calcules une fois (optimisation 5).
    agricultural_terms: AgriculturalTerms | None = None


def state_from_inputs(
    inputs,
    profile: Profile,
    *,
    reference_ratios: bool = False,
    reference_overrides=None,
) -> DistrictState:
    """Fait tourner les six modules sur un jeu d'entrees.

    C'est le point d'entree du moteur : un jeu d'entrees et un profil
    entrent, l'etat complet du quartier sort. Toutes les donnees du quartier
    viennent du jeu (S74) : les entrees du classeur d'origine,
    et les entrees propres a la V1, numerotees a partir de 300 (voir
    `catalogue.py`). Les batiments et l'agriculture y sont lus par le
    catalogue.

    `reference_ratios` doit etre demande explicitement. Il alimente les
    postes que le profil V1 ajoute et dont le classeur n'a aucune entree —
    aujourd'hui les emballages metalliques — avec les ratios de reference du
    profil, qui portent le statut **estimee**. Sans lui, ces postes restent
    non renseignes et le total des emballages non calculable : c'est le
    comportement par defaut, et il est voulu. Le moteur ne substitue jamais
    un ratio de reference en silence.
    """
    if not isinstance(profile, Profile):
        raise ValueError(
            f"profil inconnu : {profile!r}. Le profil doit etre explicite."
        )

    buildings = building_module.compute_buildings(
        catalogue.buildings_from_inputs(inputs), profile
    )

    infrastructures = infrastructure.compute_infrastructure(
        infrastructure.InfrastructureInput(
            roadways_m2=inputs.value(29),
            parkings_m2=inputs.value(30),
            impervious_spaces_m2=inputs.value(31),
            rails_length_m=inputs.value(32),
        ),
        profile,
    )

    green_spaces = vegetation.compute_vegetation(
        vegetation.VegetationInput(
            herbaceous_area_m2=inputs.value(41),
            shrub_area_m2=inputs.value(42),
            number_of_trees=inputs.value(43),
            trees_lifetime_years=inputs.value(44),
            trees_lifetime_override=(reference_overrides or {}).get(44),
            shrubs_lifetime_years=inputs.value(45),
            herbaceous_lifetime_years=inputs.value(46),
        ),
        profile,
    )

    consumption_rows = {
        p.ratio_row for p in household_consumption.ITEMS if p.ratio_row
    }
    consumption_rows |= {
        p.lifetime_row
        for p in household_consumption.ITEMS
        if p.lifetime_row
    }
    consumption_rows.add(household_consumption.WASTAGE_RATE_ROW)
    # `reference_ratios` demande les ratios REVISES du profil V1, et non
    # ceux du classeur. Jusqu'au 9 novembre 2026 ce drapeau n'alimentait que
    # les postes nouveaux en V1 -- les emballages metalliques -- et laissait la
    # chaine lire les ratios du classeur pour tout le reste. Les revisions
    # validees le 8 novembre, l'alimentation, le gaspillage et les emballages,
    # n'avaient donc AUCUN effet sur le metabolisme calcule. Elles en ont
    # desormais.
    #
    # Le drapeau reste obligatoire et par defaut a faux : le moteur ne
    # substitue jamais ses propres ratios a une donnee locale de lui-meme.
    consumption_input: household_consumption.ConsumptionInput
    if reference_ratios:
        residents = inputs.require(household_consumption.RESIDENTS_ROW)
        households = inputs.require(household_consumption.HOUSEHOLDS_ROW)
        consumption_input = (
            household_consumption.input_from_reference_ratios(
                residents, households, profile, reference_overrides
            )
        )
    else:
        consumption_input = household_consumption.ConsumptionInput(
            number_of_residents=inputs.value(household_consumption.RESIDENTS_ROW),
            number_of_households=inputs.value(household_consumption.HOUSEHOLDS_ROW),
            ratios={l: inputs.value(l) for l in sorted(consumption_rows)},
            ratios_v1=None,
        )

    consumption = household_consumption.compute_consumption(
        consumption_input,
        profile,
    )

    transport_rows = {p.unit_mass_row for p in transport.ITEMS}
    transport_rows |= {f.headcount_row for f in transport.FLEETS}
    transport_rows |= {f.lifetime_row for f in transport.FLEETS}
    transports = transport.compute_transport(
        transport.TransportInput(
            {l: inputs.value(l) for l in sorted(transport_rows)}
        ),
        profile,
    )

    agricultural_input = catalogue.agriculture_from_inputs(inputs)
    agricultural = (
        agriculture.compute_agriculture(agricultural_input)
        if agricultural_input is not None
        else None
    )

    production_rows = set(industrial_production.PRODUCTION_ROW.values())
    production_rows |= set(
        industrial_production.WASTE_RATE_ROW.values()
    )
    production = industrial_production.compute_production_waste(
        industrial_production.ProductionInput(
            {l: inputs.value(l) for l in sorted(production_rows)}
        ),
        profile,
    )

    state = DistrictState(
        profile=profile,
        buildings=buildings,
        infrastructures=infrastructures,
        vegetation=green_spaces,
        consumption=consumption,
        transports=transports,
        production=production,
        agriculture=agricultural,
    )
    if agricultural is None:
        return state
    return dataclasses.replace(
        state, agricultural_terms=compute_agricultural_terms(state)
    )


