"""Les noms francais des noeuds du Sankey, pour la version francaise de l'interface.

Affichage seulement : le graphe garde ses noms anglais (`sankey.py`), qui sont aussi ceux des
dessins valides (S82) et de la version anglaise. Un nom absent de la table
reste en anglais, jamais efface : `french_node` ne perd aucun noeud.

Les noeuds de detail (colonne 7) s'ecrivent `<matiere>_s`, `_w` ou `_c` : stock, dechets,
consomme. Leur nom francais est celui de la matiere suivi de ce devenir entre parentheses.

Table du 18 novembre 2026.
"""

from __future__ import annotations

from typing import Mapping

FRENCH_NODE_NAMES: Mapping[str, str] = {
    # 0 : matieres premieres
    "clay": "argile",
    "sand": "sable",
    "limestone": "calcaire",
    "granite": "granit",
    "metal": "métal",
    "oil": "pétrole",
    "timber": "bois brut",
    "plant": "végétal",
    "animal": "animal",
    "animal (production)": "animal (production)",
    "water": "eau",
    "others": "autres",
    "millstone": "meulière",
    "nitrogen": "azote",
    "bio-processes (in)": "bioprocessus",
    # 1 : materiaux
    "aggregate": "granulats",
    "cement": "ciment",
    "terracotta": "terre cuite",
    "glass": "verre",
    "steel": "acier",
    "aluminum": "aluminium",
    "iron": "fer",
    "iron (production)": "fer (production)",
    "zinc": "zinc",
    "wood": "bois",
    "paper": "papier",
    "plastic": "plastique",
    "rubber": "caoutchouc",
    "asphalt": "enrobé",
    "pavings": "pavés",
    "fertiliser": "engrais",
    # 2 : materiaux composes
    "concrete": "béton",
    # 3 : composants
    "residential-building": "logements",
    "com-pub-building": "bâtiments tertiaires et publics",
    "industrial-building": "bâtiments industriels",
    "agricultural-building": "bâtiments agricoles",
    "food-drinks": "aliments et boissons",
    "packages": "emballages",
    "furniture": "mobilier",
    "consumer-products": "biens de consommation",
    "clothing": "vêtements",
    "appliances": "électroménager",
    "industrial-production": "production industrielle",
    "roads": "routes",
    "parking lot": "parkings",
    "impermeable public space": "espaces publics imperméables",
    "railway": "voies ferrées",
    "cars": "voitures",
    "bus": "bus",
    "train": "trains",
    "crops": "cultures",
    "livestock": "élevage",
    # 4 : categories
    "residential": "résidentiel",
    "commercial-public": "tertiaire et public",
    "industrial": "industrie",
    "agriculture": "agriculture",
    "infrastructure-transport": "infrastructures et transports",
    "greenspace": "espaces verts",
    # 5 : devenir
    "maintenance": "entretien",
    "repurpose": "reconversion",
    "demolition": "démolition",
    # 6 : destinations
    "stock": "stock",
    "collected waste": "déchets collectés",
    "consumed": "consommé",
    # 7 : sorties du quartier
    "exported goods": "biens exportés",
    "exported food": "aliments exportés",
    "slaughter co-products": "coproduits d'abattage",
    "bio-processes": "bioprocessus",
    # 8 : traitement
    "recycled": "recyclé",
    "composted": "composté",
    "incinerated": "incinéré",
    "landfill": "enfoui",
    "exported waste": "déchets exportés",
}

# Les matieres des noeuds de detail qui ne sont pas deja dans la table.
DETAIL_FRENCH: Mapping[str, str] = {
    "drink": "boissons",
    "food": "aliments",
    "organic product": "produits organiques",
    "organic waste": "déchets organiques",
}

DETAIL_SUFFIX: Mapping[str, str] = {"_s": "stock", "_w": "déchets", "_c": "consommé"}

# Version abregee pour le dessin de la page (19 novembre 2026) : les noms trop
# longs pour l'espace entre deux colonnes, et les devenirs du detail en une lettre. Chaque
# abreviation est expliquee dans la note en bas du dessin (`SHORT_FOOTNOTE`).
SHORT_NAMES: Mapping[str, str] = {
    "com-pub-building": "bât. tertiaires",
    "industrial-building": "bât. industriels",
    "agricultural-building": "bât. agricoles",
    "food-drinks": "alim. et boissons",
    "consumer-products": "biens de conso.",
    "industrial-production": "prod. industrielle",
    "impermeable public space": "esp. publics imperm.",
    "commercial-public": "tertiaire, public",
    "infrastructure-transport": "infra. et transports",
    "slaughter co-products": "coprod. d'abattage",
}
SHORT_SUFFIX: Mapping[str, str] = {"_s": "s", "_w": "d", "_c": "c"}
SHORT_FOOTNOTE = (
    "s : stock · c : consommé · d : déchets · bât. : bâtiments · alim. : aliments · "
    "conso. : consommation · prod. : production · esp. : espaces · imperm. : imperméables · "
    "infra. : infrastructures · coprod. : coproduits"
)


def french_node(name: str) -> str:
    """Le nom francais d'un noeud ; son nom anglais s'il n'est pas dans la table."""
    if name in FRENCH_NODE_NAMES:
        return FRENCH_NODE_NAMES[name]
    suffix = name[-2:]
    if suffix in DETAIL_SUFFIX:
        material = name[:-2]
        french = DETAIL_FRENCH.get(material, FRENCH_NODE_NAMES.get(material, material))
        return f"{french} ({DETAIL_SUFFIX[suffix]})"
    return name


def french_node_short(name: str) -> str:
    """Le nom francais abrege d'un noeud, pour le dessin de la page (voir `SHORT_FOOTNOTE`)."""
    if name in SHORT_NAMES:
        return SHORT_NAMES[name]
    suffix = name[-2:]
    if name not in FRENCH_NODE_NAMES and suffix in SHORT_SUFFIX:
        material = name[:-2]
        french = DETAIL_FRENCH.get(material, FRENCH_NODE_NAMES.get(material, material))
        return f"{french} ({SHORT_SUFFIX[suffix]})"
    return french_node(name)
