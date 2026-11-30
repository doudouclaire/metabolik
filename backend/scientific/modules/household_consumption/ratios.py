"""Les ratios de consommation : ceux du classeur, ceux du profil V1, et leurs
sources.

Optimisation 6 (11 novembre 2026) : des donnees, separees du calcul. Chaque
ratio porte sa source, son annee et ses reserves.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum
from typing import Mapping

from ...profiles import Profile

from .items import *  # noqa: F401,F403
from .items import ConsumptionMaterial, ITEMS, BY_KEY  # noqa: F401

# Les ratios tels qu'ils figurent dans le classeur pour les deux quartiers de
# reference. Ils y sont identiques, et aucune source bibliographique ne les
# accompagne. Ce ne sont donc pas des coefficients valides : ils sont offerts
# comme point de depart explicite, jamais appliques en silence.
WORKBOOK_RATIOS: Mapping[int, float] = {
    63: 182.5,
    64: 84.5,
    65: 547.5,
    66: 0.3,
    69: 31.5,
    70: 69.4,
    71: 85.9,
    74: 5.2,
    75: 17.0,
    76: 20.0,
    79: 8.4,
    80: 66.6,
    81: 50.0,
    82: 6.0,
    83: 2.0,
    84: 2.0,
    87: 2.3,
    88: 0.11,
    89: 4.8,
    90: 2.0,
    91: 5.0,
    94: 140.0,
    95: 56.0,
    96: 11.200000000000001,
    97: 12.0,
}

WORKBOOK_RATIOS_SOURCE = (
    "valeurs saisies dans le classeur d'origine, identiques pour Noisy Champ "
    "et Republique. Leur source et leur mode de calcul y sont documentes "
    "entree par entree, et reportes dans les donnees des quartiers de "
    "reference. Vingt-quatre des vingt-cinq entrees sont ainsi sourcees ; "
    "seule l'entree n° 66 ne l'est pas."
)

# La seule entree de la section qui ne porte aucune source dans le classeur,
# ni a Noisy Champ ni a Republique : le taux de gaspillage alimentaire de 30 %.
RATIOS_WITHOUT_SOURCE_IN_WORKBOOK: tuple[int, ...] = (66,)

NO_SOURCE_CAVEAT = (
    "aucune source ni commentaire dans le classeur, pour aucun des deux "
    "quartiers : le taux de 30 % est une valeur de travail non documentee"
)


# --------------------------------------------------------------------------
# Les ratios alimentaires du profil V1
# --------------------------------------------------------------------------
# Source retenue par l'utilisatrice le 8 novembre 2026 : ministere de
# l'Agriculture et de la Souverainete alimentaire, infographie « La
# consommation alimentaire », publiee en juin 2026, chiffres 2023-2024.
#
#     https://agriculture.gouv.fr/infographie-la-consommation-alimentaire
#
# Elle cite elle-meme Agreste, Graph'Agri 2025, et l'Agence Bio, Chiffres Bio
# 2024. Les quantites sont donnees par habitant et par an, « frais +
# transforme », la viande en equivalent carcasse.
#
# L'infographie ne distingue pas alimentation vegetale et animale : la
# recomposition est faite ici, categorie par categorie, pour qu'elle soit
# verifiable a la main.
#
# Ces trois lignes ne sont pas reprises parce que le classeur n'aurait pas de
# source : il en a une pour chacune. Elles le sont pour deux raisons.
#
# Le PERIMETRE d'abord. Les 84,5 kg d'alimentation animale du classeur
# viennent d'un article sur la consommation de viande : ils ne couvrent que la
# viande. Les 88 kg de viande publies par le ministere les confirment a 4 %
# pres. Mais l'alimentation animale comprend aussi 119 kg de produits laitiers
# et 14 kg d'oeufs, absents du compte. De meme les 182,5 kg vegetaux sont un
# forfait de 500 g par jour, la ou l'infographie detaille sept categories.
#
# La QUALITE de la source ensuite : Agreste, service statistique du ministere,
# contre une page de salon professionnel et un article d'association.

FOOD_CONSUMPTION_SOURCE = (
    "ministere de l'Agriculture et de la Souverainete alimentaire, infographie "
    "« La consommation alimentaire », juin 2026, chiffres 2023-2024, d'apres "
    "Agreste Graph'Agri 2025 ; "
    "https://agriculture.gouv.fr/infographie-la-consommation-alimentaire"
)


class FoodOrigin(str, Enum):
    PLANT_BASED = "plant_based"
    ANIMAL = "animal"
    DRINK = "drink"


@dataclass(frozen=True, slots=True)
class FoodCategory:
    label: str
    quantity: float
    unit: str
    origin: FoodOrigin
    note: str = ""


# Les onze categories publiees, dans l'ordre de l'infographie, puis les
# deux ajouts du 9 novembre 2026 qui n'en viennent pas.
FOOD_CONSUMPTION: tuple[FoodCategory, ...] = (
    FoodCategory(
        "produits laitiers", 119.0, "kg", FoodOrigin.ANIMAL,
        "fromages et laits compris ; masse brute, eau du lait incluse",
    ),
    FoodCategory("cereales", 112.0, "kg", FoodOrigin.PLANT_BASED,
                         "pain et produits transformes compris"),
    FoodCategory(
        "viandes", 88.0, "kg", FoodOrigin.ANIMAL,
        "equivalent carcasse, et non masse achetee par le menage",
    ),
    FoodCategory("pommes de terre", 48.0, "kg", FoodOrigin.PLANT_BASED),
    FoodCategory(
        "vins", 35.0, "l", FoodOrigin.DRINK,
        "ajoutee a l'eau de boisson sur decision du 8 novembre 2026 : la "
        "nomenclature ne connait que vegetal, animal et boisson, et le vin "
        "entre reellement dans le quartier. 1 litre compte pour 1 kg.",
    ),
    FoodCategory("sucre", 28.0, "kg", FoodOrigin.PLANT_BASED),
    FoodCategory("pommes", 24.0, "kg", FoodOrigin.PLANT_BASED),
    FoodCategory("tomates", 24.0, "kg", FoodOrigin.PLANT_BASED),
    FoodCategory("oranges", 21.0, "kg", FoodOrigin.PLANT_BASED),
    FoodCategory("oeufs", 14.0, "kg", FoodOrigin.ANIMAL),
    FoodCategory("huiles", 11.0, "kg", FoodOrigin.PLANT_BASED),
    # --- les deux postes ajoutes le 9 novembre 2026, decision S22 ---------
    #
    # L'infographie du ministere ne les contient PAS : elle n'a que onze
    # categories, et ni le poisson ni les legumes secs n'y figurent. Son seul
    # chiffre sur le poisson est une part de depense, 4,3 %, non une quantite.
    # Il a donc fallu deux autres sources.
    FoodCategory(
        "poissons et produits de la mer", 33.3, "kg", FoodOrigin.ANIMAL,
        "ajoute le 9 novembre 2026 a la demande de l'utilisatrice. "
        "FranceAgriMer, « Peche et aquaculture, fiche filiere », edition de "
        "janvier 2023 : 33,3 kg EQUIVALENT POIDS VIF par habitant et par an "
        "en 2019. Decision S49 (a) de l'utilisatrice : on prend la valeur "
        "telle que publiee, avec sa reserve.",
    ),
    FoodCategory(
        "legumes secs", 1.6, "kg", FoodOrigin.PLANT_BASED,
        "ajoute le 9 novembre 2026 a la demande de l'utilisatrice. Etude "
        "Nutrimetrie 2024, menee par C-Ways et financee par treize "
        "interprofessions via le CLIAA, relayee par Terres Univia : 1,6 kg "
        "par an et par ADULTE, sur 2 200 adultes tenant un carnet "
        "alimentaire de trois jours. 13 % des Francais en ont consomme au "
        "moins une fois pendant ces trois jours.",
    ),
)

# --- les reserves des deux ajouts du 9 novembre 2026 ---------------------
FISH_CAVEAT = (
    "les 33,3 kg sont un EQUIVALENT POIDS VIF : l'animal entier, aretes et "
    "visceres compris, quand une bonne part de cette masse n'entre jamais "
    "dans un logement. La categorie animale melange donc desormais trois "
    "bases -- equivalent carcasse pour la viande, equivalent poids vif pour "
    "le poisson, poids de produit pour les laitages et les oeufs. "
    "L'utilisatrice l'a accepte le 9 novembre 2026 (S49 a) : c'est la seule "
    "valeur publiee, et la reserve pesait deja sur le reste de la categorie."
)
PULSES_CAVEAT = (
    "les 1,6 kg sont une moyenne par ADULTE et non par habitant : les "
    "enfants ne sont pas dans l'echantillon, et le chiffre est donc "
    "legerement surestime rapporte a la population entiere. L'etude ne dit "
    "pas non plus s'il s'agit de poids sec ou de poids cuit, ce qui change "
    "la masse d'un facteur deux a trois. Le poste est petit -- 0,6 % de "
    "l'alimentation vegetale -- donc l'incertitude ne porte pas loin."
)


def _total_food(origin: FoodOrigin) -> float:
    return sum(
        c.quantity for c in FOOD_CONSUMPTION if c.origin is origin
    )


# 112 + 48 + 28 + 24 + 24 + 21 + 11 + 1,6 de legumes secs
PLANT_FOOD_KG_PER_RESIDENT = _total_food(FoodOrigin.PLANT_BASED)
# 119 + 88 + 14 + 33,3 de poisson
ANIMAL_FOOD_KG_PER_RESIDENT = _total_food(FoodOrigin.ANIMAL)

# Les 35 litres de vin de l'infographie. 1 litre compte pour 1 kg.
WINE_KG_PER_RESIDENT = _total_food(FoodOrigin.DRINK)

# L'eau de boisson du classeur (entree n° 65), soit 1,5 litre par jour.
# L'infographie n'en parle pas : ce terme reste sans source.
WORKBOOK_DRINK_WATER_KG_PER_RESIDENT = 547.5

# Decision du 8 novembre 2026 : la nomenclature alimentaire ne connait que
# vegetal, animal et boisson. Le vin rejoint donc l'eau dans la boisson.
DRINK_KG_PER_RESIDENT = (
    WORKBOOK_DRINK_WATER_KG_PER_RESIDENT + WINE_KG_PER_RESIDENT
)

# Avant le 9 novembre 2026 : 268,0 et 221,0, sans le poisson ni les legumes
# secs. L'ajout du poisson leve la categorie animale de 15,1 %.
assert abs(PLANT_FOOD_KG_PER_RESIDENT - 269.6) < 1e-9
assert abs(ANIMAL_FOOD_KG_PER_RESIDENT - 254.3) < 1e-9
assert WINE_KG_PER_RESIDENT == 35.0
assert DRINK_KG_PER_RESIDENT == 582.5

# Trois reserves, qui doivent accompagner ces deux chiffres partout.
INCOMPLETE_SCOPE_CAVEAT = (
    "perimetre incomplet : l'infographie ne publie que onze categories. "
    "Poissons et produits de la mer, legumes autres que tomates et pommes de "
    "terre, fruits autres que pommes et oranges, legumes secs et matieres "
    "grasses autres que les huiles n'y figurent pas. Les deux totaux sont "
    "donc des planchers, non des totaux complets."
)
CARCASS_EQUIVALENT_CAVEAT = (
    "les 88 kg de viande sont un equivalent carcasse, qui inclut os et "
    "parties non consommees. La masse reellement entree dans les logements "
    "est inferieure. Aucun rendement de conversion n'est applique ici : il "
    "faudrait une source propre."
)
MIXED_PROVENANCE_DRINK_CAVEAT = (
    "les 582,5 kg de boisson melangent deux provenances : 547,5 kg d'eau "
    "reprise du classeur, qui ne porte aucune source et vaut 1,5 litre par "
    "jour, et 35 kg de vin issus de l'infographie du ministere. Le terme "
    "d'eau reste donc a sourcer."
)


# --------------------------------------------------------------------------
# Le taux de gaspillage alimentaire du profil V1
# --------------------------------------------------------------------------
# Source fournie par l'utilisatrice le 8 novembre 2026 : ADEME, dossier
# « Gaspillage alimentaire », economie-circulaire.ademe.fr. Chiffres 2021
# d'apres Eurostat : 8 764 000 t de gaspillage alimentaire en France, dont
# 4 083 000 t imputables aux menages, soit 47 %, soit **60 kg par habitant et
# par an**, comestible et non comestible confondus.
#
# C'est une quantite, la ou le classeur attend un taux. Le taux V1 est donc
# obtenu en divisant cette quantite par l'alimentation solide du profil V1.
# Ce quotient est mon calcul, il n'est publie nulle part.

FOOD_WASTAGE_SOURCE = (
    "ADEME, dossier « Gaspillage alimentaire », chiffres 2021 d'apres "
    "Eurostat : 4 083 000 t pour les menages, soit 60 kg par habitant et par "
    "an ; https://economie-circulaire.ademe.fr/gaspillage-alimentaire"
)

HOUSEHOLDS_WASTAGE_KG_PER_RESIDENT = 60.0

DERIVED_RATE_CAVEAT = (
    "taux calcule et non publie : 60 kg de gaspillage menager divises par "
    "l'alimentation solide du profil V1. Le denominateur compte la viande en "
    "equivalent carcasse, donc plus lourde que la masse entree dans les "
    "logements : le taux en ressort plutot sous-estime."
)

# Le taux de gaspillage V1 : 60 kg de gaspillage menager rapportes a
# l'alimentation solide du profil V1. 60 / 523,9 = 11,45 %, contre 30 % dans le
# classeur, qui n'y attachait aucune source.
#
# Revise le 9 novembre 2026 par l'ajout du poisson et des legumes secs : le
# denominateur passe de 489,0 a 523,9 kg, et le taux de 12,27 a 11,45 %.
V1_WASTAGE_RATE = HOUSEHOLDS_WASTAGE_KG_PER_RESIDENT / (
    PLANT_FOOD_KG_PER_RESIDENT + ANIMAL_FOOD_KG_PER_RESIDENT
)

assert abs(V1_WASTAGE_RATE - 0.11452) < 1e-5


# --------------------------------------------------------------------------
# Les ratios d'emballages du profil V1
# --------------------------------------------------------------------------
# France Strategie, « Emballages menagers : quel cadre d'organisation ? »,
# note d'analyse n° 131, janvier 2024. Elle retient **79 kg par habitant** en
# 2021, d'apres le rapport d'activite 2021 de Citeo et Adelphe, et donne la
# repartition par materiau pour 2018, hors restauration, calculee a partir de
# SYDEREP (ADEME, 2022) et des annexes de la Strategie 3R.
#
# Controle de coherence : Citeo annonce 58 kg tries par habitant en 2023, dont
# 33 kg de verre, pour un taux de recyclage de 67 %. Les deux chiffres
# s'accordent : 58 tries sur 79 mis en marche font 73 % de captage.
#
# Le classeur, lui, totalise 186,8 kg d'emballages par habitant. Il les a
# derives de consommations nationales de matiere multipliees par une part
# d'emballage (« 136 kg de papier par habitant x 51 % »), ce qui melange les
# flux industriels et les emballages menagers.

PACKAGING_SOURCE = (
    "France Strategie, « Emballages menagers : quel cadre d'organisation ? », "
    "note d'analyse n° 131, janvier 2024, d'apres Citeo et Adelphe, Rapport "
    "d'activite 2021 (79 kg/habitant en 2021) et SYDEREP (ADEME, 2022) pour "
    "la repartition par materiau ; "
    "https://www.strategie-plan.gouv.fr/publications/emballages-menagers-cadre-dorganisation"
)

PACKAGING_KG_PER_RESIDENT = 79.0

# Parts 2018, hors restauration. Elles totalisent 99,5 % dans la note, et non
# 100 % : l'ecart est conserve tel quel plutot que redistribue.
PACKAGING_MATERIALS_SHARE: Mapping[str, float] = {
    "verre": 0.494,
    "papier_carton": 0.218,
    "plastique": 0.218,
    "metal": 0.065,
}

# Decision du 8 novembre 2026 : le metal est ajoute au profil V1.
#
# France Strategie donne 6,5 % de metal sans separer l'acier de l'aluminium.
# Citeo precise que l'acier represente **4,5 % des emballages menagers mis sur
# le marche**, soit environ 241 000 t, avec un taux de recyclage de 92 %.
# L'aluminium s'en deduit par soustraction : 6,5 - 4,5 = 2,0 %. Cette
# soustraction est mon calcul, elle n'est publiee nulle part.
#
# Controle de coherence : 241 000 t pour 4,5 % donnent un total de 5,36 Mt,
# soit 78,3 kg par habitant pour 68,4 millions d'habitants. Les 79 kg de
# France Strategie sont retrouves par une voie entierement independante.

STEEL_PACKAGING_SOURCE = (
    "Citeo, « Emballages en acier : tri, reemploi et recyclage » : l'acier "
    "represente 4,5 % des emballages menagers mis sur le marche en France, "
    "soit environ 241 000 t, recyclees a 92 % ; "
    "https://citoyens.citeo.com/le-mag/emballages-en-acier-tout-savoir-sur-leur-recyclage/"
)

STEEL_SHARE_IN_PACKAGING = 0.045
ALUMINUM_SHARE_IN_PACKAGING = (
    PACKAGING_MATERIALS_SHARE["metal"] - STEEL_SHARE_IN_PACKAGING
)

assert abs(ALUMINUM_SHARE_IN_PACKAGING - 0.020) < 1e-9

DERIVED_ALUMINUM_SHARE_CAVEAT = (
    "part de l'aluminium obtenue par soustraction : 6,5 % de metal au total "
    "selon France Strategie, moins 4,5 % d'acier selon Citeo. Ce 2,0 % n'est "
    "publie nulle part en l'etat."
)

PACKAGING_METAL_FATE_CAVEAT = (
    "devenir du metal d'emballage dans la chaine des dechets. Depuis la "
    "decision S61 du 10 novembre 2026, l'acier d'emballage est recycle a 92 % "
    "selon Citeo en profil V1, et non plus aux 62 % de l'acier du bati et des "
    "vehicules : le module dechets lui reconnait une part a taux propre. "
    "L'aluminium d'emballage suit encore le taux de l'aluminium, 59 %, faute "
    "de taux d'emballage retenu pour lui."
)


@dataclass(frozen=True, slots=True)
class ReferenceRatio:
    """Un ratio propose par defaut, avec sa provenance et ses reserves."""

    value: float
    unit: str
    source: str
    year: str
    caveats: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.source:
            raise ValueError("un ratio de reference doit porter sa source")
        if not self.year:
            raise ValueError("un ratio de reference doit porter son annee")


def _workbook_ratios() -> dict[int, ReferenceRatio]:
    return {
        row: ReferenceRatio(
            value=value,
            unit="kg/habitant/an ou an",
            source=WORKBOOK_RATIOS_SOURCE,
            year="non datee",
            caveats=(
                (NO_SOURCE_CAVEAT,)
                if row in RATIOS_WITHOUT_SOURCE_IN_WORKBOOK
                else ()
            ),
        )
        for row, value in WORKBOOK_RATIOS.items()
    }


def ratio_source(inputs, row: int) -> str:
    """La source et le calcul que le classeur documente pour cette entree.

    Documentes dans le classeur d'origine, et reportes dans les donnees des
    quartiers de reference. Chaine vide si rien n'est documente, ce qui
    n'arrive que pour l'entree n° 66.
    """
    value = inputs.value(row)
    if value is None:
        return ""
    pieces = [p for p in (value.comment, value.source) if p]
    return " — ".join(pieces)


def reference_ratios_from_inputs(
    inputs, profile: Profile
) -> dict[int, ReferenceRatio]:
    """Le jeu de ratios du profil, enrichi des sources reelles du classeur.

    Les lignes revues en V1 gardent leur propre source, plus recente et de
    meilleure qualite. Toutes les autres recoivent la source et le calcul que
    le classeur documente pour elles.
    """
    table = dict(REFERENCE_RATIOS[profile])
    for row, ratio in list(table.items()):
        if row in SOURCED_ROWS_IN_V1:
            continue
        source = ratio_source(inputs, row)
        if source:
            table[row] = replace(ratio, source=source, caveats=())
    return table


# --- la duree de vie du gros electromenager, decision S53 (b) -----------
#
# Le classeur saisit 12 ans (entree n° 97), avec pour source une page
# d'europe1.fr. Or le rapport de HOP sur le lave-linge (2019) demonte les
# trois chiffres que l'on confond :
#
#   7 a 8 ans   la duree MESUREE, barometres du Labo Fnac Darty 2018-2019
#               (10 ans en 2010 selon le GIFAM : une chute de plus de 30 %
#               en moins de dix ans)
#   10 ans      l'hypothese de travail de l'ACV de l'ADEME (2018)
#   12 ans      l'ATTENTE MOYENNE DECLAREE par les consommateurs
#
# Les 12 ans du classeur sont donc l'attente, non la mesure.
#
# Valeur retenue en V1 le 9 novembre 2026 : 10 ans, l'hypothese de l'ADEME.
# Les 7 a 8 ans ne valent que pour le lave-linge, alors que cette ligne couvre
# tout le gros electromenager, refrigerateurs compris, qui durent plus
# longtemps. Le classeur retenait 12 ans.
V1_APPLIANCES_LIFETIME_YEARS = 10.0
APPLIANCES_LIFETIME_SOURCE = (
    "hypothese de l'analyse de cycle de vie de l'ADEME (2018), 10 ans, citee "
    "par HOP, « Lave-linge : une durabilite qui prend l'eau ? », 2019. Le meme "
    "rapport donne 7 a 8 ans de duree mesuree pour le lave-linge (barometres "
    "du Labo Fnac Darty 2018-2019, contre 10 ans en 2010 selon le GIFAM) et "
    "signale que les 12 ans du classeur sont l'attente moyenne declaree par "
    "les consommateurs, non une mesure. Retenu le 9 novembre 2026"
)
APPLIANCES_LIFETIME_CAVEAT = (
    "les 7 a 8 ans mesures ne concernent que le lave-linge, quand cette ligne "
    "couvre tout le gros electromenager : un refrigerateur dure plus "
    "longtemps. Les 10 ans de l'ADEME sont retenus comme compromis, et non "
    "parce qu'ils seraient mesures"
)

# --- les sept durees de vie que la recherche n'a pas pu etayer -----------
#
# Decision S54 de l'utilisatrice du 9 novembre 2026 : on les garde telles
# quelles, en les marquant pour ce qu'elles sont. Les inventer serait pire,
# et la recherche du 9 novembre n'a rien trouve de publie en francais :
# l'etat de l'art ADEME / Eco-mobilier sur l'ameublement ne donne aucune
# duree de vie, et l'etude ADEME-Obsoco 2025 sur le textile donne les stocks
# dormants et les 42 articles neufs par personne et par an, jamais une duree
# en annees.
RESEARCHER_ASSUMPTION_MENTION = (
    "hypothese sur la base d'observations des chercheurs ; aucune source "
    "bibliographique publiee n'a pu etre trouvee pour cette duree de vie"
)
LIFETIME_ROWS_WITHOUT_SOURCE: tuple[int, ...] = (76, 82, 83, 84, 91)


def _ratios_v1() -> dict[int, ReferenceRatio]:
    """Le classeur, sauf les lignes revues les 8 et 9 novembre 2026."""
    inputs = _workbook_ratios()
    inputs[63] = ReferenceRatio(
        value=PLANT_FOOD_KG_PER_RESIDENT,
        unit="kg/habitant/an",
        source=FOOD_CONSUMPTION_SOURCE,
        year="2023-2024",
        caveats=(INCOMPLETE_SCOPE_CAVEAT,),
    )
    inputs[64] = ReferenceRatio(
        value=ANIMAL_FOOD_KG_PER_RESIDENT,
        unit="kg/habitant/an",
        source=FOOD_CONSUMPTION_SOURCE,
        year="2023-2024",
        caveats=(INCOMPLETE_SCOPE_CAVEAT, CARCASS_EQUIVALENT_CAVEAT),
    )
    inputs[66] = ReferenceRatio(
        value=V1_WASTAGE_RATE,
        unit="part de l'alimentation solide",
        source=FOOD_WASTAGE_SOURCE,
        year="2021",
        caveats=(DERIVED_RATE_CAVEAT,),
    )
    for row, material in (
        (69, "plastique"),
        (70, "papier_carton"),
        (71, "verre"),
    ):
        inputs[row] = ReferenceRatio(
            value=PACKAGING_KG_PER_RESIDENT
            * PACKAGING_MATERIALS_SHARE[material],
            unit="kg/habitant/an",
            source=PACKAGING_SOURCE,
            year="2021 pour le total, 2018 pour la repartition",
            caveats=(PACKAGING_METAL_FATE_CAVEAT,),
        )
    inputs[97] = ReferenceRatio(
        value=V1_APPLIANCES_LIFETIME_YEARS,
        unit="ans",
        source=APPLIANCES_LIFETIME_SOURCE,
        year="2018 pour l'ACV de l'ADEME, 2018-2019 pour la mesure",
        caveats=(APPLIANCES_LIFETIME_CAVEAT,),
    )
    for row in LIFETIME_ROWS_WITHOUT_SOURCE:
        inputs[row] = replace(
            inputs[row],
            caveats=inputs[row].caveats + (RESEARCHER_ASSUMPTION_MENTION,),
        )
    inputs[65] = ReferenceRatio(
        value=DRINK_KG_PER_RESIDENT,
        unit="kg/habitant/an",
        source=(
            "eau : 1,5 litre par jour x 365, d'apres passeportsante.net, "
            "source du classeur pour l'entree n° 65 ; vin : "
            + FOOD_CONSUMPTION_SOURCE
        ),
        year="2023-2024 pour le vin, non datee pour l'eau",
        caveats=(MIXED_PROVENANCE_DRINK_CAVEAT,),
    )
    return inputs


# Les vingt-deux autres ratios restent ceux du classeur, avec les sources
# qu'il documente : ADEME pour l'habillement, INSEE et materialflows.eu pour
# l'electromenager, CITEO et le rapport de la filiere papier-carton pour les
# emballages, eco-mobilier pour le mobilier. Leur revision eventuelle releve
# d'un arbitrage de qualite, non d'un manque.
REFERENCE_RATIOS: Mapping[Profile, Mapping[int, ReferenceRatio]] = {
    Profile.V1: _ratios_v1(),
}

SOURCED_ROWS_IN_V1: tuple[int, ...] = (63, 64, 65, 66, 69, 70, 71, 97)

# Les postes qui n'existent que dans le profil V1, repertories par leur cle
# puisqu'ils n'ont aucune entree dans le classeur.
NEW_ITEMS_IN_V1: tuple[str, ...] = (
    "emballages_acier",
    "emballages_aluminium",
)

# Decision S61 de l'utilisatrice, 10 novembre 2026 : « Recyclage : reprends
# Citeo ». Elle revient sur la decision du 8 novembre, qui gardait un seul
# taux par matiere, et ne vaut que pour l'acier d'emballage et le profil V1.
# La source ne precise pas l'annee du chiffre.
V1_STEEL_PACKAGING_RECYCLING_RATE = ReferenceRatio(
    value=0.92,
    unit="fraction du flux",
    source="taux de recyclage de l'acier d'emballage : " + STEEL_PACKAGING_SOURCE,
    year="non precisee par la source",
    caveats=(
        "le reste non recycle suit la filiere de l'acier du classeur "
        "(enfouissement et export, taux des entrees n° 192 et 206)",
    ),
)

NEW_V1_RATIOS: Mapping[str, ReferenceRatio] = {
    "emballages_acier": ReferenceRatio(
        value=PACKAGING_KG_PER_RESIDENT * STEEL_SHARE_IN_PACKAGING,
        unit="kg/habitant/an",
        source=PACKAGING_SOURCE + " ; part de l'acier : " + STEEL_PACKAGING_SOURCE,
        year="2021 pour le total, 2018 pour la repartition",
        caveats=(PACKAGING_METAL_FATE_CAVEAT,),
    ),
    "emballages_aluminium": ReferenceRatio(
        value=PACKAGING_KG_PER_RESIDENT * ALUMINUM_SHARE_IN_PACKAGING,
        unit="kg/habitant/an",
        source=(
            PACKAGING_SOURCE
            + " ; part de l'aluminium deduite de celle de l'acier : "
            + STEEL_PACKAGING_SOURCE
        ),
        year="2021 pour le total, 2018 pour la repartition",
        caveats=(
            DERIVED_ALUMINUM_SHARE_CAVEAT,
            PACKAGING_METAL_FATE_CAVEAT,
        ),
    ),
}
