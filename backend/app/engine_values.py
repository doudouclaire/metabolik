"""Les boîtes que le moteur V1 remplace par sa propre valeur (option A, 16 novembre 2026).

En V1, avec les ratios de référence (le mode de la page), le moteur n'utilise pas ce qu'on saisit
dans ces 28 boîtes : il prend ses ratios révisés et sourcés. La page les montre donc **en lecture
seule, avec la valeur réellement utilisée et sa source**, pour ne jamais afficher une valeur qui
n'est pas celle du calcul. Rien n'est recopié à la main : tout est lu dans le moteur.

- les 25 boîtes de Consommation : `household_consumption.REFERENCE_RATIOS[Profile.V1]` ;
- la durée de vie des arbres : 40 ans (S54) ;
- le compostage alimentaire : 3 % (S78) ;
- la part de production « autres » mise au rebut : non appliquée (S65, exportée sans déchet).

Un test vérifie que modifier ces boîtes ne change rien au calcul : si le moteur se met un jour à
les lire, le test échoue et cette liste est à revoir.
"""

from __future__ import annotations

from dataclasses import dataclass

from backend.scientific import catalogue
from backend.scientific.modules import waste
from backend.scientific.modules.household_consumption import REFERENCE_RATIOS
from backend.scientific.modules.industry.production import (
    EXPORTED_MATERIALS_WITHOUT_WASTE,
    WASTE_RATE_ROW,
)
from backend.scientific.modules.vegetation import (
    TREES_LIFETIME_SOURCE,
    URBAN_TREES_LIFETIME_YEARS,
)
from backend.scientific.profiles import Profile


@dataclass(frozen=True)
class EngineValue:
    # None : le moteur n'applique aucune valeur (la boîte n'a pas d'effet, par décision).
    number: float | None
    source: str
    note: str = ""


def _engine_values() -> dict[str, EngineValue]:
    values: dict[str, EngineValue] = {}
    for row, ratio in REFERENCE_RATIOS[Profile.V1].items():
        values[catalogue.identifier(row)] = EngineValue(
            number=ratio.value,
            source=ratio.source,
            note=f"ratio de référence du profil V1, {ratio.year}",
        )
    values["green_spaces.lifetime.trees"] = EngineValue(
        number=URBAN_TREES_LIFETIME_YEARS, source=TREES_LIFETIME_SOURCE,
        note="durée de vie des arbres urbains en V1 (S54)",
    )
    values[catalogue.identifier(waste.FOOD_COMPOSTING_ROW)] = EngineValue(
        number=waste.V1_FOOD_COMPOSTING_RATE, source=waste.V1_FOOD_COMPOSTING_SOURCE,
        note="taux documenté du profil V1 (S78)",
    )
    for material in EXPORTED_MATERIALS_WITHOUT_WASTE:
        values[catalogue.identifier(WASTE_RATE_ROW[material])] = EngineValue(
            number=None,
            source="décision S65 du 10 novembre 2026",
            note="non appliqué : la production « autres » est exportée sans déchet",
        )
    return values


ENGINE_VALUES: dict[str, EngineValue] = _engine_values()


# --- S91 : toute valeur est modifiable, sauf une (16 novembre 2026) ---
#
# Les 27 boîtes dont le moteur V1 a sa propre valeur restent préremplies par cette valeur, mais le
# visiteur peut la remplacer : le moteur reçoit alors sa valeur, explicitement
# (`compute_metabolism(..., reference_overrides=...)`). Une boîte vide garde la valeur du moteur.
# Seule exception, avec son argument : la part de production « autres » mise au rebut (S65), car
# cette production est exportée sans déchet, quoi qu'on saisisse.

from backend.scientific.inputs import InputSet  # noqa: E402
from backend.scientific.values import Value, estimated  # noqa: E402

OVERRIDE_ROWS: frozenset[int] = frozenset(
    catalogue.row_of(identifier)
    for identifier, value in ENGINE_VALUES.items()
    if value.number is not None
)
TREES_LIFETIME_ROW = 44


def split_reference_overrides(inputs: InputSet) -> tuple[InputSet, dict[int, Value]]:
    """Le jeu à donner au moteur, et les surcharges explicites du visiteur.

    Une valeur saisie dans une de ces boîtes est une surcharge. La durée de vie des arbres doit
    aussi être présente dans le jeu pour que le module de végétation calcule (il en lit la
    présence, puis impose sa valeur urbaine en V1) : si elle manque, on y met la valeur du moteur,
    qui est celle que la page montre.
    """
    overrides = {row: value for row, value in inputs.values.items() if row in OVERRIDE_ROWS}
    values = dict(inputs.values)
    if TREES_LIFETIME_ROW not in values:
        values[TREES_LIFETIME_ROW] = estimated(
            URBAN_TREES_LIFETIME_YEARS,
            estimation_method="valeur du moteur V1, durée de vie des arbres urbains (S54)",
            source=TREES_LIFETIME_SOURCE,
            unit="ans",
        )
    return InputSet(inputs.district, values, inputs.labels), overrides
