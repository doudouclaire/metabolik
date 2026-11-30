"""Noms français des familles d'écarts, pour les barres de la comparaison (affichage seulement).

La comparaison (`comparison_format.py`) rend des codes anglais stables ; la page affiche ces noms.
Les noms des matières viennent du registre unique (`materials.py`) ; ceux des origines et des
destinations sont écrits ici.
"""

from __future__ import annotations

from backend.scientific import materials
from backend.scientific.stocks import Origin
from backend.scientific.modules.waste import Destination

ORIGIN_NAMES: dict[str, str] = {
    Origin.BUILDINGS.value: "Bâtiments",
    Origin.INFRASTRUCTURE.value: "Infrastructures",
    Origin.VEGETATION.value: "Espaces verts",
    Origin.CONSUMPTION.value: "Consommation",
    Origin.TRANSPORT.value: "Transports",
    Origin.INDUSTRIAL_PRODUCTION.value: "Production industrielle",
    Origin.AGRICULTURAL_PRODUCTION.value: "Production agricole",
}

DESTINATION_NAMES: dict[str, str] = {
    Destination.RECYCLING.value: "Recyclage",
    Destination.COMPOSTING.value: "Compostage",
    Destination.INCINERATION.value: "Incinération",
    Destination.LANDFILL.value: "Enfouissement",
    Destination.EXPORT.value: "Export",
}


# Noms anglais.
ORIGIN_NAMES_EN: dict[str, str] = {
    Origin.BUILDINGS.value: "Buildings",
    Origin.INFRASTRUCTURE.value: "Infrastructure",
    Origin.VEGETATION.value: "Green spaces",
    Origin.CONSUMPTION.value: "Consumption",
    Origin.TRANSPORT.value: "Transport",
    Origin.INDUSTRIAL_PRODUCTION.value: "Industrial production",
    Origin.AGRICULTURAL_PRODUCTION.value: "Agricultural production",
}

DESTINATION_NAMES_EN: dict[str, str] = {
    Destination.RECYCLING.value: "Recycling",
    Destination.COMPOSTING.value: "Composting",
    Destination.INCINERATION.value: "Incineration",
    Destination.LANDFILL.value: "Landfill",
    Destination.EXPORT.value: "Export",
}


# Noms corrigés à la relecture (20 novembre 2026) ; les autres sont le nom du registre.
_MATERIAL_EN: dict[str, str] = {
    "steel_brick": "steel in brick buildings",
    "steel_timber": "steel in timber frame buildings",
    "concrete_brick": "concrete in brick buildings",
    "concrete_timber": "concrete in timber frame buildings",
}


def _english_material(name: str) -> str:
    """Le nom anglais d'une matière : corrigé s'il l'a été, sinon le nom du registre (`materials.py`) en
    mots (`organic_food_waste` -> « organic food waste »)."""
    return _MATERIAL_EN.get(name, name.replace("_", " "))


def group_names(lang: str = "fr") -> dict[str, dict[str, str]]:
    """Les noms par famille : `origin`, `material`, `destination`, en français (défaut) ou en anglais."""
    if lang == "en":
        return {
            "origin": dict(ORIGIN_NAMES_EN),
            "material": {name: _english_material(name) for name in sorted(materials.NAMES)},
            "destination": dict(DESTINATION_NAMES_EN),
        }
    return {
        "origin": dict(ORIGIN_NAMES),
        "material": {name: materials.french(name) for name in sorted(materials.NAMES)},
        "destination": dict(DESTINATION_NAMES),
    }
