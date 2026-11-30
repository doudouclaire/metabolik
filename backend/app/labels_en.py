"""Libellés anglais des entrées du catalogue, pour l'interface en anglais.

Relus le 16 novembre 2026 : 157 libellés validés, 2 corrigés (poulets, porcs),
3 sans réponse (gardés tels quels). Ce fichier
ne sert qu'à l'affichage : le moteur ne le lit jamais. Une entrée absente d'ici s'affiche avec son
libellé français (`english_label` renvoie None, l'API retombe sur le français).

Les clés sont les identifiants texte du catalogue (`catalogue.IDENTIFIERS`).
"""

from __future__ import annotations

_MATERIAL = {
    "paper": "paper", "plastic": "plastic", "aluminum": "aluminium", "iron": "iron",
    "steel": "steel", "zinc": "zinc", "limestone": "limestone", "concrete": "concrete",
    "terracotta": "terracotta", "granite": "granite", "asphalt": "asphalt", "wood": "wood",
    "glass": "glass", "clothing": "textiles", "rubber": "rubber",
    "plant_animal": "plant and animal", "others": "others",
}

_USE = {
    "residential": "residential",
    "collective_housing": "collective housing",
    "individual_housing": "individual housing",
    "commercial_public": "commercial and public",
    "industrial": "industrial",
    "infrastructure": "infrastructure",
    "agricultural": "agricultural buildings",
}

_FIXED: dict[str, str] = {
    "population.residents": "Number of residents",
    "population.households": "Number of households",
    "construction.lifetime.collective_housing_limestone":
        "Lifetime, limestone collective housing (Haussmann-style) (years)",
    "construction.lifetime.collective_housing_concrete":
        "Lifetime, concrete collective housing (years)",
    "construction.lifetime.individual_housing_concrete":
        "Lifetime, concrete individual housing (years)",
    "construction.lifetime.commercial_public_limestone":
        "Lifetime, limestone commercial and public buildings (Haussmann-style) (years)",
    "construction.lifetime.commercial_public_concrete":
        "Lifetime, concrete commercial and public buildings (years)",
    "construction.lifetime.industrial_concrete": "Lifetime, concrete industrial buildings (years)",
    "infrastructure.area.roads": "Road area (m²)",
    "infrastructure.area.parking_lots": "Parking area (m²)",
    "infrastructure.area.impermeable_public_space": "Impermeable public space area (m²)",
    "infrastructure.length.rails": "Rail length (m)",
    "infrastructure.lifetime.roads": "Lifetime of roads (years)",
    "infrastructure.lifetime.parking_lots": "Lifetime of parking areas (years)",
    "infrastructure.lifetime.impermeable_public_space":
        "Lifetime of impermeable public spaces (years)",
    "infrastructure.lifetime.rails": "Lifetime of rails (years)",
    "green_spaces.area.herbaceous": "Herbaceous layer area (m²)",
    "green_spaces.area.shrub": "Shrub layer area (m²)",
    "green_spaces.count.trees": "Number of trees",
    "green_spaces.lifetime.trees": "Lifetime of trees (years)",
    "green_spaces.lifetime.shrub": "Lifetime of the shrub layer (years)",
    "green_spaces.lifetime.herbaceous": "Lifetime of the herbaceous layer (years)",
    "industrial_production.output.others": "Industrial production, others (t/yr)",
    "consumption.food.plant_per_capita": "Plant-based food, per resident (kg/yr)",
    "consumption.food.animal_per_capita": "Animal-based food, per resident (kg/yr)",
    "consumption.drinking_water_per_capita": "Drinking water, per resident (kg/yr)",
    "consumption.food_waste_rate": "Food waste rate",
    "consumption.packaging.plastic_per_capita": "Plastic packaging, per resident (kg/yr)",
    "consumption.packaging.paper_per_capita": "Paper packaging, per resident (kg/yr)",
    "consumption.packaging.glass_per_capita": "Glass packaging, per resident (kg/yr)",
    "consumption.furniture.plastic_per_capita": "Plastic in furniture, per resident (kg)",
    "consumption.furniture.wood_per_capita": "Wood in furniture, per resident (kg)",
    "consumption.furniture.lifetime": "Lifetime of furniture (years)",
    "consumption.everyday_products.plastic_per_capita":
        "Plastic in everyday products, per resident (kg)",
    "consumption.everyday_products.paper_per_capita":
        "Paper in everyday products, per resident (kg)",
    "consumption.everyday_products.glass_per_capita":
        "Glass in everyday products, per resident (kg)",
    "consumption.everyday_products.plastic_lifetime":
        "Lifetime of plastic everyday products (years)",
    "consumption.everyday_products.paper_lifetime": "Lifetime of paper everyday products (years)",
    "consumption.everyday_products.glass_lifetime": "Lifetime of glass everyday products (years)",
    "consumption.clothing.plant_per_capita": "Plant fibres in clothing, per resident (kg)",
    "consumption.clothing.animal_per_capita": "Animal fibres in clothing, per resident (kg)",
    "consumption.clothing.plastic_per_capita": "Synthetic fibres in clothing, per resident (kg)",
    "consumption.clothing.others_per_capita": "Other clothing materials, per resident (kg)",
    "consumption.clothing.lifetime": "Lifetime of clothing (years)",
    "consumption.appliances.steel_per_household": "Steel in large appliances, per household (kg)",
    "consumption.appliances.plastic_per_household":
        "Plastic in large appliances, per household (kg)",
    "consumption.appliances.aluminum_per_household":
        "Aluminium in large appliances, per household (kg)",
    "consumption.appliances.lifetime": "Lifetime of large appliances (years)",
    "transport.cars.count": "Number of cars",
    "transport.cars.lifetime": "Lifetime of cars (years)",
    "transport.buses.count": "Number of buses (outside the V1 scope)",
    "transport.buses.lifetime": "Lifetime of buses (years)",
    "transport.trains.count": "Number of trains (outside the V1 scope)",
    "transport.trains.lifetime": "Lifetime of trains (years)",
    "renewal.repurpose_waste_share": "Share of the stock discarded during a conversion",
    "waste.composting_rate.food": "Composting rate — food waste",
    "waste.composting_rate.green": "Composting rate — green waste",
    "construction.floor_area.collective_housing": "Floor area, collective housing",
    "construction.floor_area.individual_housing": "Floor area, individual housing",
    "construction.floor_area.commercial_public": "Floor area, commercial and public",
    "construction.floor_area.industrial": "Floor area, industrial",
    "construction.ground_area.agricultural": "Ground area, agricultural buildings",
    "construction.paved_share.agricultural": "Paved share, agricultural buildings",
    "agricultural_production.area.cereals": "Cereal area",
    "agricultural_production.area.fruits_vegetables": "Fruit and vegetable area",
    "agricultural_production.area.irrigated": "of which irrigated area",
    "agricultural_production.herd.broiler_chickens": "Chickens on site",
    "agricultural_production.herd.fattening_pigs": "Pigs on site",
    "agricultural_production.herd.beef_cattle": "Beef cattle on site",
    "agricultural_production.local_feed_share":
        "Share of livestock feed grown in the district",
    "agricultural_production.slaughterhouse_on_site":
        "Slaughterhouse within the perimeter (1 yes, 0 no)",
}

_VEHICLE = {"cars": ("car", "kg"), "buses": ("bus", "t"), "trains": ("train", "t")}
_MATERIAL_SHARE = {
    "limestone": "limestone (cut stone)", "brick": "brick", "concrete": "concrete",
    "wood": "wood (frame)", "millstone": "millstone",
}
_RENEWAL = {
    "maintenance_share": "Maintenance share", "repurpose_share": "Conversion share",
    "demolition_share": "Demolition share",
}
_WASTE = {
    "recycling_rate": "Recycling rate",
    "industrial_scrap_rate": "Share of industrial production scrapped",
    "incineration_share": "Incinerated share of non-recycled residue",
    "landfill_share": "Landfilled share of non-recycled residue",
    "export_share": "Exported share of non-recycled residue",
}


def english_label(identifier: str) -> str | None:
    """Le libellé anglais (brouillon) d'une entrée, ou None s'il n'y en a pas."""
    if identifier in _FIXED:
        return _FIXED[identifier]
    parts = identifier.split(".")
    match parts:
        case ["industrial_production", "output", material] if material in _MATERIAL:
            return f"Industrial production of {_MATERIAL[material]} (t/yr)"
        case ["transport", vehicles, rest] if vehicles in _VEHICLE and rest.endswith(
            "_per_vehicle"
        ):
            name, unit = _VEHICLE[vehicles]
            material = _MATERIAL.get(rest.removesuffix("_per_vehicle"))
            return f"{material.capitalize()} per {name} ({unit})" if material else None
        case ["renewal", use, "maintenance_condition"] if use in _USE:
            return f"Maintenance condition, {_USE[use]} (1; 0.9; 0.8)"
        case ["renewal", use, kind] if use in _USE and kind in _RENEWAL:
            return f"{_RENEWAL[kind]}, {_USE[use]}"
        case ["waste", kind, material] if kind in _WASTE and material in _MATERIAL:
            return f"{_WASTE[kind]} — {_MATERIAL[material]}"
        case ["construction", "material_share", use, material] if (
            use in _USE and material in _MATERIAL_SHARE
        ):
            return f"Share of {_MATERIAL_SHARE[material]}, {_USE[use]}"
    return None
