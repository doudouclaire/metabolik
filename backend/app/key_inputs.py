"""Les boîtes clés : les données propres au projet d'urbanisme.

Liste arrêtée le 16 novembre 2026 (64 boîtes sur 173). Ce sont les boîtes que la page
montre en haut, à remplir. Toutes les autres sont des paramètres de littérature ou de région,
préremplis, modifiables, rangés en fin de liste et en gris (les huit durées de vie de
Consommation, les masses, tout Déchets…). Les bus et les trains (hors périmètre en V1) sont
cachés. Les éléments sont des identifiants texte du catalogue (`catalogue.IDENTIFIERS`) ; un test
vérifie qu'ils existent tous.
"""

KEY_INPUTS: frozenset[str] = frozenset({
    # Population
    "population.residents",
    "population.households",
    # Construction
    "construction.floor_area.collective_housing",
    "construction.floor_area.individual_housing",
    "construction.floor_area.commercial_public",
    "construction.floor_area.industrial",
    "construction.ground_area.agricultural",
    "construction.material_share.collective_housing.limestone",
    "construction.material_share.collective_housing.brick",
    "construction.material_share.collective_housing.concrete",
    "construction.material_share.collective_housing.wood",
    "construction.material_share.individual_housing.millstone",
    "construction.material_share.individual_housing.brick",
    "construction.material_share.individual_housing.concrete",
    "construction.material_share.individual_housing.wood",
    "construction.material_share.commercial_public.limestone",
    "construction.material_share.commercial_public.brick",
    "construction.material_share.commercial_public.concrete",
    "construction.material_share.commercial_public.wood",
    "construction.paved_share.agricultural",
    # Infrastructures
    "infrastructure.area.roads",
    "infrastructure.area.parking_lots",
    "infrastructure.area.impermeable_public_space",
    "infrastructure.length.rails",
    # Espaces verts
    "green_spaces.area.herbaceous",
    "green_spaces.area.shrub",
    "green_spaces.count.trees",
    # Production industrielle
    "industrial_production.output.aluminum",
    "industrial_production.output.iron",
    "industrial_production.output.steel",
    "industrial_production.output.wood",
    "industrial_production.output.paper",
    "industrial_production.output.plastic",
    "industrial_production.output.glass",
    "industrial_production.output.others",
    # Production agricole
    "agricultural_production.area.cereals",
    "agricultural_production.area.fruits_vegetables",
    "agricultural_production.area.irrigated",
    "agricultural_production.herd.broiler_chickens",
    "agricultural_production.herd.fattening_pigs",
    "agricultural_production.herd.beef_cattle",
    "agricultural_production.local_feed_share",
    "agricultural_production.slaughterhouse_on_site",
    # Transports
    "transport.cars.count",
    # Renouvellement
    "renewal.residential.maintenance_share",
    "renewal.residential.repurpose_share",
    "renewal.residential.demolition_share",
    "renewal.commercial_public.maintenance_share",
    "renewal.commercial_public.repurpose_share",
    "renewal.commercial_public.demolition_share",
    "renewal.industrial.maintenance_share",
    "renewal.industrial.repurpose_share",
    "renewal.industrial.demolition_share",
    "renewal.infrastructure.maintenance_share",
    "renewal.infrastructure.demolition_share",
    "renewal.repurpose_waste_share",
    "renewal.residential.maintenance_condition",
    "renewal.commercial_public.maintenance_condition",
    "renewal.industrial.maintenance_condition",
    "renewal.infrastructure.maintenance_condition",
    "renewal.agricultural.maintenance_share",
    "renewal.agricultural.repurpose_share",
    "renewal.agricultural.demolition_share",
    "renewal.agricultural.maintenance_condition",
})
