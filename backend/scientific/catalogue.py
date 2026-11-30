"""Le catalogue des entrees : tout ce que l'urbaniste saisit pour un quartier.

Decision S74 de l'utilisatrice, 11 novembre 2026 : une seule porte d'entree.
Jusque-la, le moteur lisait les donnees d'un quartier a trois endroits -- les
151 entrees du classeur d'origine, une saisie des batiments par
usage et materiau, et une saisie agricole -- et certaines lignes du classeur
etaient ignorees au profit des saisies. Tout passe desormais par le jeu
d'entrees, organise comme la future interface :

    Population, Construction, Infrastructures, Espaces verts, Production
    industrielle, Production agricole, Consommation, Transports,
    Renouvellement, Dechets

Les lignes du classeur gardent leur numero. Les entrees propres a la V1 sont
numerotees a partir de 300 :

    300-304   surfaces par usage : residentiel collectif, residentiel
              individuel, commercial et public, industriel, agricole (au sol)
    310-321   parts de chaque materiau d'enveloppe dans les trois usages qui
              en ont plusieurs (calcaire ou meuliere, brique, beton, bois :
              S76) ; l'industriel est en beton, l'agricole en beton et
              charpente bois (S73)
    325       part dallee des batiments agricoles (S73)
    330-337   production agricole : cultures, irrigation, cheptel, part de
              l'aliment issue des cultures du quartier, abattoir
    340-343   renouvellement des batiments agricoles : maintenance,
              reconversion, demolition, etat d'entretien (S73)

C'est la forme de la future interface : une surface par type de batiment,
puis un pourcentage par materiau.

**Un seul formulaire des batiments** (S83, 13 novembre 2026) : les quartiers
du classeur (Noisy Champ, Republique), decrits par les lignes 9 a 18, sont
convertis une fois pour toutes dans `data/reference_districts.json` (calcaire
pour l'haussmannien, beton pour le post-1920, comme depuis S23). Le moteur ne
lit plus que les lignes 300 et suivantes. Leurs cibles ne bougent pas.

**Supprimees en V1** (S74) : les lignes 50 et 51, production *industrielle*
de vegetal et d'animal, qu'on confondait avec les cultures et l'elevage.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from .french_labels import french
from .modules.agriculture import AgricultureInput
from .modules.agriculture.livestock import LivestockType, LivestockInput
from .modules.agriculture.crops import Crop, CropsInput
from .modules.buildings import (
    MATERIALS_BY_USE,
    EnvelopeMaterial as ME,
    InconsistentShares,
    AgriculturalBuildingInput,
    BuildingsInput,
    BuildingUse as U,
)
from .values import Status, Value, unknown

# --- les entrees propres a la V1 -------------------------------------------

AREA_ROW: dict[U, int] = {
    U.COLLECTIVE_HOUSING: 300,
    U.INDIVIDUAL_HOUSING: 301,
    U.COMMERCIAL_PUBLIC: 302,
    U.INDUSTRIAL: 303,
}
AGRICULTURAL_AREA_ROW = 304

SHARE_ROW: dict[tuple[U, ME], int] = {
    (U.COLLECTIVE_HOUSING, ME.LIMESTONE): 310,
    (U.COLLECTIVE_HOUSING, ME.BRICK): 311,
    (U.COLLECTIVE_HOUSING, ME.CONCRETE): 312,
    (U.COLLECTIVE_HOUSING, ME.WOOD): 313,
    (U.INDIVIDUAL_HOUSING, ME.MILLSTONE): 314,
    (U.INDIVIDUAL_HOUSING, ME.BRICK): 315,
    (U.INDIVIDUAL_HOUSING, ME.CONCRETE): 316,
    (U.INDIVIDUAL_HOUSING, ME.WOOD): 317,
    (U.COMMERCIAL_PUBLIC, ME.LIMESTONE): 318,
    (U.COMMERCIAL_PUBLIC, ME.BRICK): 319,
    (U.COMMERCIAL_PUBLIC, ME.CONCRETE): 320,
    (U.COMMERCIAL_PUBLIC, ME.WOOD): 321,
}
PAVED_SHARE_ROW = 325

CROP_ROW: dict[Crop, int] = {
    Crop.CEREALS: 330,
    Crop.FRUIT_VEGETABLES: 331,
}
IRRIGATED_AREA_ROW = 332
LIVESTOCK_TYPE_ROW: dict[LivestockType, int] = {
    LivestockType.BROILER: 333,
    LivestockType.FATTENING_PIG: 334,
    LivestockType.BEEF_CATTLE: 335,
}
LOCAL_FEED_SHARE_ROW = 336
SLAUGHTERHOUSE_ROW = 337

AGRICULTURAL_MAINTENANCE_ROW = 340
AGRICULTURAL_REPURPOSING_ROW = 341
AGRICULTURAL_DEMOLITION_ROW = 342
AGRICULTURAL_CONDITION_ROW = 343

V1_CONSTRUCTION_ROWS = (
    tuple(AREA_ROW.values()) + (AGRICULTURAL_AREA_ROW,)
    + tuple(SHARE_ROW.values()) + (PAVED_SHARE_ROW,)
)
AGRICULTURAL_ROWS = (
    (AGRICULTURAL_AREA_ROW, PAVED_SHARE_ROW)
    + tuple(CROP_ROW.values()) + (IRRIGATED_AREA_ROW,)
    + tuple(LIVESTOCK_TYPE_ROW.values())
    + (LOCAL_FEED_SHARE_ROW, SLAUGHTERHOUSE_ROW, AGRICULTURAL_MAINTENANCE_ROW,
       AGRICULTURAL_REPURPOSING_ROW, AGRICULTURAL_DEMOLITION_ROW,
       AGRICULTURAL_CONDITION_ROW)
)

# S90 (16 novembre 2026) : seules les quantites font entrer l'agriculture
# et les batiments agricoles dans le perimetre (surface au sol des batiments, surfaces cultivees
# et irriguees, troupeaux). Les reglages qui ne font que preciser une quantite n'y suffisent pas :
# l'abattoir (il ne dit que ce que deviennent les animaux ; non renseigne, il vaut deja « pas
# d'abattoir »), la part de l'aliment du betail issue du quartier, la part dallee, les taux de
# renouvellement et l'etat d'entretien des batiments agricoles. Remplis seuls, sans quantite, ils
# sont gardes dans le jeu mais sans effet, au lieu de rendre tout le quartier non calculable.
AGRICULTURAL_SETTING_ROWS = (
    SLAUGHTERHOUSE_ROW, LOCAL_FEED_SHARE_ROW, PAVED_SHARE_ROW,
    AGRICULTURAL_MAINTENANCE_ROW, AGRICULTURAL_REPURPOSING_ROW,
    AGRICULTURAL_DEMOLITION_ROW, AGRICULTURAL_CONDITION_ROW,
)
AGRICULTURE_TRIGGER_ROWS = tuple(l for l in AGRICULTURAL_ROWS if l not in AGRICULTURAL_SETTING_ROWS)

# Les lignes du classeur que la V1 remplace ou supprime.
WORKBOOK_AREA_ROWS = (9, 10, 11, 14, 15, 18)
REMOVED_ROWS_IN_V1 = (50, 51)


@dataclass(frozen=True, slots=True)
class V1Input:
    row: int
    section: str
    label: str
    unit: str


_NAME = {
    U.COLLECTIVE_HOUSING: "résidentiel collectif",
    U.INDIVIDUAL_HOUSING: "résidentiel individuel",
    U.COMMERCIAL_PUBLIC: "commercial et public",
    U.INDUSTRIAL: "industriel",
}
_MAT = {
    ME.LIMESTONE: "calcaire (pierre de taille)",
    ME.BRICK: "brique",
    ME.CONCRETE: "béton",
    ME.MILLSTONE: "pierre meulière",
    ME.WOOD: "bois (ossature)",
}

V1_INPUTS: tuple[V1Input, ...] = (
    *(V1Input(l, "Construction", f"Surface de plancher, {_NAME[u]}", "m2")
      for u, l in AREA_ROW.items()),
    V1Input(AGRICULTURAL_AREA_ROW, "Construction",
             "Surface au sol, bâtiments agricoles", "m2"),
    *(V1Input(l, "Construction", f"Part de {_MAT[m]}, {_NAME[u]}", "part")
      for (u, m), l in SHARE_ROW.items()),
    V1Input(PAVED_SHARE_ROW, "Construction",
             "Part dallée, bâtiments agricoles", "part"),
    V1Input(330, "Production agricole", "Surface de céréales", "ha"),
    V1Input(331, "Production agricole", "Surface de fruits et légumes", "ha"),
    V1Input(332, "Production agricole", "dont surface irriguée", "ha"),
    V1Input(333, "Production agricole", "Poulets de chair présents", "tetes"),
    V1Input(334, "Production agricole", "Porcs charcutiers présents", "tetes"),
    V1Input(335, "Production agricole", "Bovins viande présents", "tetes"),
    V1Input(336, "Production agricole",
             "Part de l'aliment du bétail issue des cultures du quartier", "part"),
    V1Input(337, "Production agricole",
             "Abattoir dans le périmètre (1 oui, 0 non)", ""),
    V1Input(340, "Renouvellement", "% de maintenance, bâtiments agricoles", "part"),
    V1Input(341, "Renouvellement", "% de reconversion, bâtiments agricoles", "part"),
    V1Input(342, "Renouvellement", "% de démolition, bâtiments agricoles", "part"),
    V1Input(343, "Renouvellement",
             "État d'entretien, bâtiments agricoles (1 ; 0,9 ; 0,8)", ""),
)
V1_INPUT_BY_ROW = {e.row: e for e in V1_INPUTS}

# Les sections de la V1, et les lignes du classeur qui y vont.
V1_SECTIONS: tuple[tuple[str, tuple[range, ...]], ...] = (
    ("Population", (range(1, 6),)),
    ("Construction", (range(6, 29),)),
    ("Infrastructures", (range(29, 40),)),
    ("Espaces verts", (range(40, 48),)),
    ("Production industrielle", (range(48, 61),)),
    ("Production agricole", ()),
    ("Consommation", (range(61, 99),)),
    ("Transports", (range(99, 123),)),
    ("Renouvellement", (range(123, 147),)),
    ("Déchets", (range(147, 215),)),
)


def section_v1(row: int) -> str:
    if row in V1_INPUT_BY_ROW:
        return V1_INPUT_BY_ROW[row].section
    for name, spans in V1_SECTIONS:
        if any(row in span for span in spans):
            return name
    return ""


def read_rows_in_v1(inputs) -> tuple[int, ...]:
    """Les lignes du catalogue V1 pour ce jeu, dans l'ordre des sections."""
    rows = set(inputs.values) | set(V1_CONSTRUCTION_ROWS)
    rows -= set(WORKBOOK_AREA_ROWS) | set(REMOVED_ROWS_IN_V1)
    if not any(l in inputs.values for l in AGRICULTURAL_ROWS):
        rows -= set(AGRICULTURAL_ROWS) - set(V1_CONSTRUCTION_ROWS)
    sections_order = [name for name, _ in V1_SECTIONS]
    return tuple(sorted(
        rows, key=lambda l: (sections_order.index(section_v1(l))
                               if section_v1(l) in sections_order else 99, l)
    ))


# --------------------------------------------------------------------------
# Les batiments
# --------------------------------------------------------------------------


def buildings_from_inputs(inputs) -> BuildingsInput:
    """La saisie par usage et materiau : le seul formulaire des batiments (S83)."""
    return replace(
        _buildings_by_use(inputs),
        agricultural=agricultural_buildings_from_inputs(inputs),
    )


def agricultural_buildings_from_inputs(inputs) -> AgriculturalBuildingInput | None:
    """Les batiments agricoles (S73), dans le module des batiments depuis S80.

    None si le quartier ne renseigne aucune entree agricole : ils sont alors
    hors perimetre, comme l'agriculture elle-meme. Un reglage seul n'y suffit pas (S90).
    """
    if not any(l in inputs.values for l in AGRICULTURE_TRIGGER_ROWS):
        return None
    return AgriculturalBuildingInput(
        ground_area_m2=inputs.value(AGRICULTURAL_AREA_ROW),
        paved_share=inputs.value(PAVED_SHARE_ROW),
        maintenance=inputs.value(AGRICULTURAL_MAINTENANCE_ROW),
        repurposing=inputs.value(AGRICULTURAL_REPURPOSING_ROW),
        demolition=inputs.value(AGRICULTURAL_DEMOLITION_ROW),
        condition=inputs.value(AGRICULTURAL_CONDITION_ROW),
    )


def _buildings_by_use(inputs) -> BuildingsInput:
    areas: dict[U, Value] = {}
    shares: dict[U, dict[ME, float]] = {}
    for use, row in AREA_ROW.items():
        area = inputs.value(row)
        if area is None:
            continue  # usage non renseigne : ses paires le restent
        distribution: dict[ME, float] = {}
        known = True
        materials = MATERIALS_BY_USE[use]
        if len(materials) == 1:
            if area.status is not Status.EXPLICIT_ZERO:
                distribution[materials[0]] = 1.0
        else:
            for material in materials:
                share = inputs.value(SHARE_ROW[(use, material)])
                if share is None or share.status is Status.UNKNOWN:
                    known = False
                elif share.number:
                    distribution[material] = share.number
        if not known and area.status is not Status.EXPLICIT_ZERO:
            area = unknown(
                unit="m2", source=area.source,
                comment=f"repartition par materiau de l'usage {french(use)} "
                "incomplete ou inconnue",
            )
        areas[use] = area
        shares[use] = distribution
    try:
        return BuildingsInput.from_shares(areas, shares)
    except InconsistentShares as error:
        # une repartition qui ne fait pas 100 % : les usages fautifs deviennent
        # inconnus, plutot que de faire planter le moteur
        for use, distribution in shares.items():
            if distribution and abs(sum(distribution.values()) - 1.0) > 1e-9:
                areas[use] = unknown(
                    unit="m2", source=areas[use].source,
                    comment=f"{error}",
                )
                shares[use] = {}
        return BuildingsInput.from_shares(areas, shares)


# --------------------------------------------------------------------------
# L'agriculture
# --------------------------------------------------------------------------


def agriculture_from_inputs(inputs) -> AgricultureInput | None:
    """None si le quartier ne renseigne aucune entree agricole : hors perimetre.

    Une entree omise parmi d'autres reste non renseignee, et le calcul
    correspondant non calculable : une culture omise ne se devine pas.
    L'abattoir non renseigne vaut « pas d'abattoir dans le perimetre ». Un reglage
    (abattoir, part d'aliment local, part dallee, renouvellement ou etat des batiments
    agricoles) renseigne sans aucune quantite agricole ne fait pas entrer l'agriculture
    dans le perimetre (S90) : il est garde dans le jeu, mais sans effet.
    """
    if not any(l in inputs.values for l in AGRICULTURE_TRIGGER_ROWS):
        return None
    slaughterhouse = inputs.value(SLAUGHTERHOUSE_ROW)
    return AgricultureInput(
        crops=CropsInput(
            areas={c: inputs.value(l) for c, l in CROP_ROW.items()},
            irrigated_area=inputs.value(IRRIGATED_AREA_ROW),
        ),
        livestock=LivestockInput(
            headcounts={f: inputs.value(l) for f, l in LIVESTOCK_TYPE_ROW.items()},
            slaughterhouse_in_scope=bool(
                slaughterhouse is not None and slaughterhouse.number
            ),
        ),
        feed_share_from_plot=inputs.value(LOCAL_FEED_SHARE_ROW),
    )


# --------------------------------------------------------------------------
# Les libelles francais des lignes du classeur (S76)
# --------------------------------------------------------------------------
#
# Le classeur range ses lignes sous des sous-titres (« Recycling rates »,
# « Landfill rates »...) que ses libelles ne repetent pas : « % steel »
# apparait ainsi trois fois, avec trois sens. Chaque ligne recoit ici un
# libelle complet, qui porte son sous-titre. C'est aussi le libelle de la
# future interface en francais.

_FR = {
    "paper": "papier", "plastic": "plastique", "aluminum": "aluminium",
    "iron": "fer", "steel": "acier", "zinc": "zinc", "limestone": "calcaire",
    "concrete": "béton", "terracotta": "terre cuite", "granite": "granit",
    "asphalt": "bitume", "wood": "bois", "glass": "verre",
    "clothing": "textile", "rubber": "caoutchouc",
}


def _block(rows_and_materials, template):
    return {l: template.format(_FR[m]) for l, m in rows_and_materials}


FRENCH_LABELS: dict[int, str] = {
    3: "Nombre d'habitants",
    4: "Nombre de ménages",
    21: "Durée de vie, résidentiel collectif en calcaire (haussmannien) (ans)",
    22: "Durée de vie, résidentiel collectif en béton (ans)",
    23: "Durée de vie, résidentiel individuel en béton (ans)",
    24: "Durée de vie, commercial et public en calcaire (haussmannien) (ans)",
    25: "Durée de vie, commercial et public en béton (ans)",
    26: "Durée de vie, industriel en béton (ans)",
    29: "Surface de chaussées (m²)",
    30: "Surface de parkings (m²)",
    31: "Surface d'espaces publics imperméables (m²)",
    32: "Longueur de rails (m)",
    35: "Durée de vie des chaussées (ans)",
    36: "Durée de vie des parkings (ans)",
    37: "Durée de vie des espaces publics imperméables (ans)",
    38: "Durée de vie des rails (ans)",
    41: "Surface de strate herbacée (m²)",
    42: "Surface de strate arbustive (m²)",
    43: "Nombre d'arbres",
    44: "Durée de vie des arbres (ans)",
    45: "Durée de vie de la strate arbustive (ans)",
    46: "Durée de vie de la strate herbacée (ans)",
    52: "Production industrielle d'aluminium (t/an)",
    53: "Production industrielle de fer (t/an)",
    54: "Production industrielle d'acier (t/an)",
    55: "Production industrielle de bois (t/an)",
    56: "Production industrielle de papier (t/an)",
    57: "Production industrielle de plastique (t/an)",
    58: "Production industrielle de verre (t/an)",
    59: "Production industrielle, autres (t/an)",
    63: "Alimentation d'origine végétale, par habitant (kg/an)",
    64: "Alimentation d'origine animale, par habitant (kg/an)",
    65: "Eau de boisson, par habitant (kg/an)",
    66: "Taux de gaspillage alimentaire",
    69: "Emballages en plastique, par habitant (kg/an)",
    70: "Emballages en papier, par habitant (kg/an)",
    71: "Emballages en verre, par habitant (kg/an)",
    74: "Plastique du mobilier, par habitant (kg)",
    75: "Bois du mobilier, par habitant (kg)",
    76: "Durée de vie du mobilier (ans)",
    79: "Plastique des produits courants, par habitant (kg)",
    80: "Papier des produits courants, par habitant (kg)",
    81: "Verre des produits courants, par habitant (kg)",
    82: "Durée de vie des produits courants en plastique (ans)",
    83: "Durée de vie des produits courants en papier (ans)",
    84: "Durée de vie des produits courants en verre (ans)",
    87: "Fibres végétales de l'habillement, par habitant (kg)",
    88: "Fibres animales de l'habillement, par habitant (kg)",
    89: "Fibres synthétiques de l'habillement, par habitant (kg)",
    90: "Autres matières de l'habillement, par habitant (kg)",
    91: "Durée de vie de l'habillement (ans)",
    94: "Acier du gros électroménager, par ménage (kg)",
    95: "Plastique du gros électroménager, par ménage (kg)",
    96: "Aluminium du gros électroménager, par ménage (kg)",
    97: "Durée de vie du gros électroménager (ans)",
    101: "Nombre de voitures",
    102: "Acier par voiture (kg)",
    103: "Plastique par voiture (kg)",
    104: "Aluminium par voiture (kg)",
    105: "Caoutchouc par voiture (kg)",
    106: "Durée de vie des voitures (ans)",
    109: "Nombre de bus (hors périmètre en V1)",
    110: "Acier par bus (t)",
    111: "Plastique par bus (t)",
    112: "Aluminium par bus (t)",
    113: "Caoutchouc par bus (t)",
    114: "Durée de vie des bus (ans)",
    117: "Nombre de trains (hors périmètre en V1)",
    118: "Acier par train (t)",
    119: "Plastique par train (t)",
    120: "Aluminium par train (t)",
    121: "Durée de vie des trains (ans)",
    125: "% de maintenance, résidentiel",
    126: "% de reconversion, résidentiel",
    127: "% de démolition, résidentiel",
    129: "% de maintenance, commercial et public",
    130: "% de reconversion, commercial et public",
    131: "% de démolition, commercial et public",
    133: "% de maintenance, industriel",
    134: "% de reconversion, industriel",
    135: "% de démolition, industriel",
    137: "% de maintenance, infrastructures",
    138: "% de démolition, infrastructures",
    140: "Part du stock mise au rebut lors d'une reconversion",
    142: "État d'entretien, résidentiel (1 ; 0,9 ; 0,8)",
    143: "État d'entretien, commercial et public (1 ; 0,9 ; 0,8)",
    144: "État d'entretien, industriel (1 ; 0,9 ; 0,8)",
    145: "État d'entretien, infrastructures (1 ; 0,9 ; 0,8)",
    **_block(
        [(149, "paper"), (150, "plastic"), (151, "aluminum"), (152, "iron"),
         (153, "steel"), (154, "zinc"), (155, "limestone"), (156, "concrete"),
         (157, "terracotta"), (158, "granite"), (159, "asphalt"),
         (160, "wood"), (161, "glass"), (162, "clothing"), (163, "rubber")],
        "Taux de recyclage — {}",
    ),
    166: "Part de la production industrielle mise au rebut — végétal et animal",
    **_block(
        [(167, "aluminum"), (168, "iron"), (169, "steel"), (170, "wood"),
         (171, "paper"), (172, "plastic"), (173, "glass")],
        "Part de la production industrielle mise au rebut — {}",
    ),
    174: "Part de la production industrielle mise au rebut — autres",
    177: "Taux de compostage — déchets alimentaires",
    178: "Taux de compostage — déchets verts",
    **_block(
        [(181, "paper"), (182, "plastic"), (183, "aluminum"), (184, "wood"),
         (185, "clothing"), (186, "rubber")],
        "Part incinérée du reste non recyclé — {}",
    ),
    **_block(
        [(189, "paper"), (190, "plastic"), (191, "aluminum"), (192, "steel"),
         (193, "iron"), (194, "zinc"), (195, "concrete"), (196, "limestone"),
         (197, "terracotta"), (198, "granite"), (199, "asphalt"),
         (200, "wood"), (201, "glass"), (202, "clothing"), (203, "rubber")],
        "Part enfouie du reste non recyclé — {}",
    ),
    **_block(
        [(206, "steel"), (207, "iron"), (208, "zinc"), (209, "concrete"),
         (210, "limestone"), (211, "terracotta"), (212, "granite"),
         (213, "asphalt")],
        "Part exportée du reste non recyclé — {}",
    ),
}


def label(row: int) -> str | None:
    """Le libelle francais d'une entree du catalogue, ou None."""
    if row in V1_INPUT_BY_ROW:
        return V1_INPUT_BY_ROW[row].label
    return FRENCH_LABELS.get(row)


# --------------------------------------------------------------------------
# Les identifiants texte stables (optimisation du 12 novembre 2026)
# --------------------------------------------------------------------------
#
# Le numero de ligne vient du classeur Excel ; la base de donnees et l'API ont
# besoin d'un identifiant qui dise ce qu'est l'entree et ne depende pas d'un
# tableur. Chaque entree recoit donc un identifiant anglais, en minuscules,
# par niveaux separes de points : section.grandeur.objet. Les numeros restent
# l'identifiant interne du moteur ; `identifier` et `row_of` passent de
# l'un a l'autre.

_ENGLISH_MATERIAL = {
    149: "paper", 150: "plastic", 151: "aluminum", 152: "iron", 153: "steel",
    154: "zinc", 155: "limestone", 156: "concrete", 157: "terracotta",
    158: "granite", 159: "asphalt", 160: "wood", 161: "glass",
    162: "clothing", 163: "rubber",
}


def _waste(base, rows_and_materials):
    return {l: f"waste.{base}.{m}" for l, m in rows_and_materials}


_ENGLISH_USE = {
    U.COLLECTIVE_HOUSING: "collective_housing",
    U.INDIVIDUAL_HOUSING: "individual_housing",
    U.COMMERCIAL_PUBLIC: "commercial_public",
    U.INDUSTRIAL: "industrial",
}

IDENTIFIERS: dict[int, str] = {
    3: "population.residents",
    4: "population.households",
    21: "construction.lifetime.collective_housing_limestone",
    22: "construction.lifetime.collective_housing_concrete",
    23: "construction.lifetime.individual_housing_concrete",
    24: "construction.lifetime.commercial_public_limestone",
    25: "construction.lifetime.commercial_public_concrete",
    26: "construction.lifetime.industrial_concrete",
    **{l: f"construction.floor_area.{_ENGLISH_USE[u]}"
       for u, l in AREA_ROW.items()},
    AGRICULTURAL_AREA_ROW: "construction.ground_area.agricultural",
    **{l: f"construction.material_share.{_ENGLISH_USE[u]}.{m.value}"
       for (u, m), l in SHARE_ROW.items()},
    PAVED_SHARE_ROW: "construction.paved_share.agricultural",
    29: "infrastructure.area.roads",
    30: "infrastructure.area.parking_lots",
    31: "infrastructure.area.impermeable_public_space",
    32: "infrastructure.length.rails",
    35: "infrastructure.lifetime.roads",
    36: "infrastructure.lifetime.parking_lots",
    37: "infrastructure.lifetime.impermeable_public_space",
    38: "infrastructure.lifetime.rails",
    41: "green_spaces.area.herbaceous",
    42: "green_spaces.area.shrub",
    43: "green_spaces.count.trees",
    44: "green_spaces.lifetime.trees",
    45: "green_spaces.lifetime.shrub",
    46: "green_spaces.lifetime.herbaceous",
    50: "industrial_production.legacy_output.plant",
    51: "industrial_production.legacy_output.animal",
    52: "industrial_production.output.aluminum",
    53: "industrial_production.output.iron",
    54: "industrial_production.output.steel",
    55: "industrial_production.output.wood",
    56: "industrial_production.output.paper",
    57: "industrial_production.output.plastic",
    58: "industrial_production.output.glass",
    59: "industrial_production.output.others",
    330: "agricultural_production.area.cereals",
    331: "agricultural_production.area.fruits_vegetables",
    332: "agricultural_production.area.irrigated",
    333: "agricultural_production.herd.broiler_chickens",
    334: "agricultural_production.herd.fattening_pigs",
    335: "agricultural_production.herd.beef_cattle",
    336: "agricultural_production.local_feed_share",
    337: "agricultural_production.slaughterhouse_on_site",
    63: "consumption.food.plant_per_capita",
    64: "consumption.food.animal_per_capita",
    65: "consumption.drinking_water_per_capita",
    66: "consumption.food_waste_rate",
    69: "consumption.packaging.plastic_per_capita",
    70: "consumption.packaging.paper_per_capita",
    71: "consumption.packaging.glass_per_capita",
    74: "consumption.furniture.plastic_per_capita",
    75: "consumption.furniture.wood_per_capita",
    76: "consumption.furniture.lifetime",
    79: "consumption.everyday_products.plastic_per_capita",
    80: "consumption.everyday_products.paper_per_capita",
    81: "consumption.everyday_products.glass_per_capita",
    82: "consumption.everyday_products.plastic_lifetime",
    83: "consumption.everyday_products.paper_lifetime",
    84: "consumption.everyday_products.glass_lifetime",
    87: "consumption.clothing.plant_per_capita",
    88: "consumption.clothing.animal_per_capita",
    89: "consumption.clothing.plastic_per_capita",
    90: "consumption.clothing.others_per_capita",
    91: "consumption.clothing.lifetime",
    94: "consumption.appliances.steel_per_household",
    95: "consumption.appliances.plastic_per_household",
    96: "consumption.appliances.aluminum_per_household",
    97: "consumption.appliances.lifetime",
    101: "transport.cars.count",
    102: "transport.cars.steel_per_vehicle",
    103: "transport.cars.plastic_per_vehicle",
    104: "transport.cars.aluminum_per_vehicle",
    105: "transport.cars.rubber_per_vehicle",
    106: "transport.cars.lifetime",
    109: "transport.buses.count",
    110: "transport.buses.steel_per_vehicle",
    111: "transport.buses.plastic_per_vehicle",
    112: "transport.buses.aluminum_per_vehicle",
    113: "transport.buses.rubber_per_vehicle",
    114: "transport.buses.lifetime",
    117: "transport.trains.count",
    118: "transport.trains.steel_per_vehicle",
    119: "transport.trains.plastic_per_vehicle",
    120: "transport.trains.aluminum_per_vehicle",
    121: "transport.trains.lifetime",
    125: "renewal.residential.maintenance_share",
    126: "renewal.residential.repurpose_share",
    127: "renewal.residential.demolition_share",
    129: "renewal.commercial_public.maintenance_share",
    130: "renewal.commercial_public.repurpose_share",
    131: "renewal.commercial_public.demolition_share",
    133: "renewal.industrial.maintenance_share",
    134: "renewal.industrial.repurpose_share",
    135: "renewal.industrial.demolition_share",
    137: "renewal.infrastructure.maintenance_share",
    138: "renewal.infrastructure.demolition_share",
    140: "renewal.repurpose_waste_share",
    142: "renewal.residential.maintenance_condition",
    143: "renewal.commercial_public.maintenance_condition",
    144: "renewal.industrial.maintenance_condition",
    145: "renewal.infrastructure.maintenance_condition",
    AGRICULTURAL_MAINTENANCE_ROW: "renewal.agricultural.maintenance_share",
    AGRICULTURAL_REPURPOSING_ROW: "renewal.agricultural.repurpose_share",
    AGRICULTURAL_DEMOLITION_ROW: "renewal.agricultural.demolition_share",
    AGRICULTURAL_CONDITION_ROW: "renewal.agricultural.maintenance_condition",
    **_waste("recycling_rate", _ENGLISH_MATERIAL.items()),
    166: "waste.industrial_scrap_rate.plant_animal",
    **_waste("industrial_scrap_rate", [
        (167, "aluminum"), (168, "iron"), (169, "steel"), (170, "wood"),
        (171, "paper"), (172, "plastic"), (173, "glass")]),
    174: "waste.industrial_scrap_rate.others",
    177: "waste.composting_rate.food",
    178: "waste.composting_rate.green",
    **_waste("incineration_share", [
        (181, "paper"), (182, "plastic"), (183, "aluminum"), (184, "wood"),
        (185, "clothing"), (186, "rubber")]),
    **_waste("landfill_share", [
        (189, "paper"), (190, "plastic"), (191, "aluminum"), (192, "steel"),
        (193, "iron"), (194, "zinc"), (195, "concrete"), (196, "limestone"),
        (197, "terracotta"), (198, "granite"), (199, "asphalt"),
        (200, "wood"), (201, "glass"), (202, "clothing"), (203, "rubber")]),
    **_waste("export_share", [
        (206, "steel"), (207, "iron"), (208, "zinc"), (209, "concrete"),
        (210, "limestone"), (211, "terracotta"), (212, "granite"),
        (213, "asphalt")]),
}

ROW_OF_IDENTIFIER: dict[str, int] = {v: k for k, v in IDENTIFIERS.items()}
assert len(ROW_OF_IDENTIFIER) == len(IDENTIFIERS), "identifiant en double"


def identifier(row: int) -> str:
    """L'identifiant texte stable d'une entree."""
    return IDENTIFIERS[row]


def row_of(text_identifier: str) -> int:
    """Le numero de ligne d'un identifiant texte."""
    return ROW_OF_IDENTIFIER[text_identifier]
