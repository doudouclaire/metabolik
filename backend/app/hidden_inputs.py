"""Les masses par voiture : cachées dans la page, fournies par l'API (16 novembre 2026).

Ces quatre boîtes ne figurent pas dans les paramètres de référence (acier, plastique,
aluminium et caoutchouc par voiture). Le moteur les exige pour le stock des voitures : quand une
étude ne les porte pas (« Partir d'un quartier vide »), l'API y met les valeurs sourcées de
l'exemple d'accueil (worldsteel, investopedia, goodyear ; les mêmes dans Noisy Champ et République).
Aucune valeur n'est inventée ni recopiée à la main : elles sont lues dans le jeu de référence. Une
étude qui porte ses propres masses les garde.
"""

from __future__ import annotations

from functools import cache

from backend.scientific import catalogue
from backend.scientific.inputs import InputSet, load_reference_sets
from backend.scientific.values import Value

from .examples import HOME_EXAMPLE

VEHICLE_MASSES: tuple[str, ...] = tuple(
    i for i in catalogue.ROW_OF_IDENTIFIER
    if i.startswith("transport.cars.") and i.endswith("_per_vehicle")
)


@cache
def _defaults() -> dict[int, Value]:
    reference = load_reference_sets()[HOME_EXAMPLE]
    values = {i: reference.value(catalogue.row_of(i)) for i in VEHICLE_MASSES}
    absent = sorted(i for i, v in values.items() if v is None or v.number is None)
    if absent:
        # Le jeu de reference est incomplet : on le dit ici, plutot qu'une panne au milieu
        # d'un calcul (audit du 24 novembre 2026, point 12).
        raise RuntimeError(f"masses par voiture absentes du jeu de reference : {', '.join(absent)}")
    return {catalogue.row_of(i): v for i, v in values.items()}


def with_hidden_defaults(inputs: InputSet) -> InputSet:
    """Le jeu complété par les masses par voiture qui y manquent."""
    missing = {row: value for row, value in _defaults().items() if row not in inputs.values}
    if not missing:
        return inputs
    return InputSet(inputs.district, {**inputs.values, **missing}, inputs.labels)
