"""Coefficients du module batiments : intensites materielles et durees de vie.

Toutes les valeurs du calcul des batiments a etage (logement, commercial et
public, industriel) sont ici, avec leur source et leur raisonnement : les
coefficients repris du classeur d'origine, les valeurs de RASMI et du CNDB,
les variantes V1 (meuliere, brique, bois) et les durees de vie propres a la
V1. Le calcul lui-meme est dans `buildings/__init__.py`, qui reexporte tous
ces noms. Le hangar agricole garde ses hypotheses dans `agricultural.py`.

Fichier separe le 28 novembre 2026 (rangement R4) : aucune valeur n'a change.
"""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType

from ...profiles import Profile
from .agricultural import WOOD_DENSITY_SOURCE, WOOD_DENSITY_T_PER_M3


@dataclass(frozen=True, slots=True)
class BuildingsCoefficients:
    """Intensites materielles, en tonnes par metre carre de surface de plancher.

    `collective_steel_per_t_concrete` et `individual_steel_per_m2` ne sont pas
    exprimes dans la meme unite, et c'est le classeur qui en decide ainsi :
    l'acier du collectif est une part du beton, celui de l'individuel une
    part de la surface. Les noms le disent pour qu'on ne les confonde pas.
    """

    # residentiel
    haussmannian_limestone: float
    collective_concrete: float
    individual_concrete: float
    individual_millstone: float
    collective_brick: float
    individual_brick: float
    collective_timber_frame: float
    individual_timber_frame: float
    collective_masonry_concrete: float
    individual_masonry_concrete: float
    collective_timber_frame_concrete: float
    individual_timber_frame_concrete: float
    collective_masonry_steel: float
    individual_masonry_steel: float
    collective_timber_frame_steel: float
    individual_timber_frame_steel: float
    individual_terracotta: float
    haussmannian_iron: float
    collective_steel_per_t_concrete: float
    individual_steel_per_m2: float
    haussmannian_zinc: float
    haussmannian_glass: float
    collective_glass: float
    individual_glass: float
    haussmannian_wood: float
    collective_wood: float
    individual_wood: float
    # le bois de la maison en meuliere, distinct depuis S89
    millstone_wood: float
    # commercial et public
    commercial_haussmannian_limestone: float
    commercial_concrete: float
    commercial_brick: float
    commercial_timber_frame: float
    commercial_masonry_concrete: float
    commercial_timber_frame_concrete: float
    commercial_masonry_steel: float
    commercial_timber_frame_steel: float
    commercial_haussmannian_iron: float
    commercial_steel_per_t_concrete: float
    commercial_haussmannian_glass: float
    commercial_glass: float
    commercial_haussmannian_wood: float
    commercial_wood: float
    # industriel
    industrial_concrete: float
    industrial_steel_per_t_concrete: float
    industrial_wood: float
    source: str


# --- maison individuelle en pierre meuliere, variante V1 ------------------
#
# Geometrie de la maison type, telle que la documentation du classeur la
# decrit : 6 m de hauteur, 30 m de perimetre, 55 m2 de plancher sur
# deux niveaux. Le classeur en tire le coefficient du beton avec un mur de
# 0,20 m :
#
#     0,20 x 6 x 30 x 2,5 / (55 x 2) = 0,818, qu'il arrondit a 0,8 t/m2
#
# La variante meuliere reprend cette geometrie, avec deux changements
# decides par l'utilisatrice :
#   - densite de la pierre meuliere : 2 000 kg/m3 (8 novembre 2026)
#   - epaisseur de mur : 0,40 m au lieu de 0,20 (8 novembre 2026), une
#     meuliere ayant des murs nettement plus epais qu'une maison en beton
#
#     0,40 x 6 x 30 x 2,0 / (55 x 2) = 1,309 t/m2
#
# La maison meuliere pese donc environ une fois et demie la maison en beton,
# ce qui est le sens attendu.
#
# Les toitures en tuile et le verre sont ceux des autres maisons, inchanges.
# Le bois, lui, est propre a la meuliere depuis S89 (planchers en bois).
HOUSE_HEIGHT_M = 6.0
HOUSE_PERIMETER_M = 30.0
HOUSE_FLOOR_AREA_M2 = 55.0
HOUSE_LEVELS = 2

CONCRETE_DENSITY_T_PER_M3 = 2.5
MILLSTONE_DENSITY_T_PER_M3 = 2.0

CONCRETE_WALL_THICKNESS_M = 0.20
MILLSTONE_WALL_THICKNESS_M = 0.40


def wall_coefficient_t_per_m2(thickness_m: float, density_t_per_m3: float) -> float:
    """Tonnes de mur par metre carre de plancher, methode du classeur."""
    wall_volume = thickness_m * HOUSE_HEIGHT_M * HOUSE_PERIMETER_M
    floor = HOUSE_FLOOR_AREA_M2 * HOUSE_LEVELS
    return wall_volume * density_t_per_m3 / floor


INDIVIDUAL_MILLSTONE_PER_M2 = wall_coefficient_t_per_m2(
    MILLSTONE_WALL_THICKNESS_M, MILLSTONE_DENSITY_T_PER_M3
)

# Controle : la meme methode appliquee au beton redonne bien le 0,818 que le
# classeur arrondit a 0,8. Le coefficient beton reste celui du classeur.
_INDIVIDUAL_CONCRETE_PER_M2 = 0.8
assert (
    abs(
        wall_coefficient_t_per_m2(CONCRETE_WALL_THICKNESS_M, CONCRETE_DENSITY_T_PER_M3)
        - 0.81818
    )
    < 1e-4
)

# --- intensites materielles de reference : RASMI ---------------------------
#
# RASMI est une base d'intensites materielles revue par les pairs : masse de
# chaque materiau par metre carre de plancher, croisee par region, par type de
# structure et par usage. Elle sert ici de deux facons, decidees le 9 novembre
# 2026 : elle fournit les coefficients que le classeur n'a pas, et elle
# corrobore ceux qu'il a.
#
# Region retenue : OECD_EU15, qui contient la France.
# Structures : M pour la maconnerie, C pour le beton arme.
# Usages : RS maison individuelle, RM logement collectif, NR non residentiel.
# Valeurs retenues : la mediane de la fourchette publiee.
#
# Ce que RASMI corrobore, et qu'on ne touche donc pas :
#
#     coefficient du classeur      valeur    mediane RASMI    ecart
#     beton collectif              1,00      0,93             +7 %
#     beton commercial             1,00      1,12             -10 %
#     beton industriel             1,25      1,12             +12 %
#     acier collectif              39,5      52,6             -25 %
#
# Les quatre sont dans la fourchette interquartile de RASMI. Les coefficients
# du classeur restent donc en place, avec leur derivation geometrique.
#
# Ce que RASMI ne couvre pas, et qui reste au classeur : il publie huit
# materiaux (beton, brique, bois, acier, verre, aluminium, cuivre, plastiques)
# et **ni pierre, ni zinc, ni fer**. Le calcaire haussmannien, la meuliere, le
# zinc des toitures et le fer des poutrelles n'en sortent pas. A Republique,
# ces trois matieres pesent 436 465 t sur 601 661 t, soit 72,5 % du stock
# bati : une adoption integrale de RASMI y effacerait les trois quarts du
# parc. C'est la raison du choix du 9 novembre 2026 de ne tirer de RASMI que
# la brique et l'acier du pavillon.
RASMI_SOURCE = (
    "Fishman, Mastrucci, Peled, Saxe, van Ruijven, RASMI: Global Ranges of "
    "Building Material Intensities Differentiated by Region, Structure, and "
    "Function, Scientific Data 11:418 (2024), "
    "https://doi.org/10.1038/s41597-024-03190-7 ; jeu de donnees "
    "https://doi.org/10.5281/zenodo.10782341, version 20230905, region "
    "OECD_EU15, medianes"
)

# Acier de la maison individuelle en beton arme : RASMI RS / C.
RASMI_INDIVIDUAL_STEEL_T_PER_M2 = 32.45 / 1000

# Durees de vie des variantes propres a la V1, decidees par l'utilisatrice le
# 9 novembre 2026. Le classeur n'en a aucune : ses entrees 21 a 26 ne
# connaissent que l'anciennete du batiment, pas la matiere de ses murs.
#   - la pierre meuliere : 200 ans, comme le haussmannien, une maison en
#     pierre massive ne vieillissant pas comme un pavillon en beton
#   - la brique : 150 ans, entre le beton et la pierre
# Ce sont des parametres V1, au meme titre que la densite de la meuliere, et
# non des valeurs mesurees. Ils deviendront saisissables quand l'interface
# portera la dimension du materiau.
MILLSTONE_LIFETIME_YEARS = 200.0
BRICK_LIFETIME_YEARS = 150.0

# --- la construction bois, variante V1 (S76, 11 novembre 2026) -------------
#
# Meme strategie que la brique : la geometrie des batiments est gardee (verre,
# tuiles, menuiseries et charpente de la typologie), et seule la structure
# change de matiere. Le bois de structure vient de RASMI, structure T (bois),
# region OECD_EU15, medianes du fichier MI_ranges_20230905.xlsx :
#
#     usage                  mediane     points de donnees reels
#     maison individuelle    110,25      27
#     logement collectif     149,0       13
#     non residentiel          5,0        1   <- non retenue, voir plus bas
#
# RASMI se concentre sur les « materiaux structurels principaux » (article de
# 2024, section methodes) et ne dit pas que son bois comprend menuiseries et
# finitions. Regle de l'utilisatrice : le bois RASMI s'AJOUTE donc au bois
# deja compte par la geometrie de la typologie, au lieu de le remplacer.
# Ce n'est plus le cas depuis S87 : la maison, l'immeuble et le commercial
# en bois prennent le bois total mesure par le CNDB (plus bas).
#
# A l'origine (S76), ni beton ni acier n'etaient ajoutes, comme pour la
# brique (strategie S32). Le beton l'a ete le 11 novembre (S78), l'acier le
# 13 novembre (S86) : voir plus bas.
# Les medianes RASMI de la maison et du collectif, remplacees le 13 novembre
# 2026 par les mesures francaises du CNDB (S87, plus bas). Celles du
# collectif reposent sur 13 immeubles suedois de 1880 a 1930 et des
# typologies nordiques, pas sur des immeubles bois modernes.
RASMI_INDIVIDUAL_TIMBER_FRAME_PER_M2 = 110.25 / 1000
RASMI_COLLECTIVE_TIMBER_FRAME_PER_M2 = 149.0 / 1000

# --- le bois des batiments en bois : CNDB (S87, 13 novembre 2026) ---------
#
# Decision : une source francaise remplace RASMI pour l'immeuble en
# bois. Le CNDB, « Retour d'experiences -- Logements collectifs bois » (2013),
# mesure le volume de bois de 8 operations francaises selon l'arrete du
# 13 septembre 2010, en dm3 par m2 de SHON :
#
#     Saint-Doulchard 137   Romainville 88    Dijon 45      Angers 116
#     Tourcoing 147         Grenoble 238      Veurey 169    Vertou 212
#
# Valeur retenue : 144 dm3/m2, la moyenne que retient le document lui-meme
# (mediane 142, etendue 45 a 238). En masse, avec 420 kg/m3 (EN 338, C24) :
# 60,5 kg/m2.
#
# Ce volume compte TOUT le bois du batiment (structure, menuiseries,
# bardages, isolants en fibre de bois). Option (a) : il REMPLACE
# donc a la fois la mediane RASMI (149 kg/m2) et le bois de la typologie du
# classeur (110 kg/m2), au lieu de s'y ajouter comme en S76. Le collectif en
# bois passe de 259 a 60,5 kg/m2 de bois.
#
#
# La maison en bois suit la meme regle avec la
# publication du CNDB consacree au logement individuel : « Construire avec le
# bois n° 3 -- Logement individuel » (2005), 4 operations, meme methode (tout
# le bois, en dm3 par m2 de SHON). Les tableaux de volumes donnent :
#
#     Reims (Cite Jardin du petit Betheny)    9 786 dm3 / 110 m2    89
#     Chalezeule (Les Pepinieres)            11 120 dm3 / 110 m2   101
#     Farges (Le Grand Pre)                  11 940 dm3 / 114 m2   105
#     Xonrupt (Les Saules)                   21 749 dm3 / 164 m2   133
#
# Le texte du document annonce 85 pour Chalezeule et Farges : il contredit
# ses propres tableaux. Valeur retenue : 107 dm3/m2, moyenne des quatre
# rapports recalcules depuis les volumes (106,9), arrondie. En masse :
# 44,9 kg/m2, a la place des 110 + 140 kg/m2.
#
# L'acier de S86 est garde, pour la maison comme pour l'immeuble : le CNDB
# n'en donne pas.
CNDB_COLLECTIVE_WOOD_DM3_PER_M2 = 144.0
COLLECTIVE_TIMBER_FRAME_PER_M2 = (
    CNDB_COLLECTIVE_WOOD_DM3_PER_M2 / 1000 * WOOD_DENSITY_T_PER_M3
)
CNDB_INDIVIDUAL_WOOD_DM3_PER_M2 = 107.0
INDIVIDUAL_TIMBER_FRAME_PER_M2 = (
    CNDB_INDIVIDUAL_WOOD_DM3_PER_M2 / 1000 * WOOD_DENSITY_T_PER_M3
)
CNDB_INDIVIDUAL_SOURCE = (
    "CNDB, « Construire avec le bois n° 3 -- Logement individuel », 2005 "
    "(J.-M. Pauget et J.-P. Cousin) : 4 operations de maisons bois ; 89, 101, "
    "105 et 133 dm3 de bois par m2 de SHON d'apres les tableaux de volumes, "
    "moyenne 107 ; https://www.cndb.org/site/wp-content/uploads/2018/10/"
    "etude-de-cas-3-logement_individuel-2005.pdf ; masse volumique : "
    + WOOD_DENSITY_SOURCE + " ; decision S87, 13 novembre 2026"
)
CNDB_INDIVIDUAL_CAVEAT = (
    "tout le bois de la maison (planchers, ossature, charpente, bardage, "
    "portes, escalier, parquet) : il remplace le bois de la typologie au lieu "
    "de s'y ajouter ; le texte du document annonce 85 dm3/m2 pour deux "
    "operations ou ses tableaux donnent 101 et 105 ; deux operations melent "
    "ossature bois et voiles beton ; operations de 2005, logements groupes "
    "pour trois d'entre elles"
)
CNDB_SOURCE = (
    "CNDB, « Retour d'experiences -- Logements collectifs bois », 2013 : "
    "144 dm3 de bois par m2 de SHON, moyenne retenue par le document sur "
    "8 operations (volume selon l'arrete du 13 septembre 2010) ; "
    "https://www.cndb.org/site/wp-content/uploads/2018/10/retour-dexperience-"
    "Logements-bois-2013.pdf ; masse volumique : " + WOOD_DENSITY_SOURCE
    + " ; decision S87, 13 novembre 2026"
)
CNDB_CAVEAT = (
    "tout le bois du batiment (structure, menuiseries, bardages, isolants en "
    "fibre de bois) : il remplace le bois de la typologie au lieu de s'y "
    "ajouter ; volume rapporte a la SHON, un peu plus grande que la surface "
    "de plancher ; 8 operations seulement, de 45 a 238 dm3/m2"
)
# Decision S77 de l'utilisatrice, 11 novembre 2026 : la mediane RASMI du
# non-residentiel (5 kg/m2) est « ultra faible » ; le commercial et public en
# bois prend la valeur du logement collectif en proxy. Depuis S87, c'est la
# valeur du CNDB, qui remplace la aussi le bois de la typologie.
RASMI_COMMERCIAL_TIMBER_FRAME_PER_M2 = 5.0 / 1000
COMMERCIAL_TIMBER_FRAME_PER_M2 = COLLECTIVE_TIMBER_FRAME_PER_M2
COMMERCIAL_TIMBER_FRAME_CAVEAT = (
    "proxy : bois du logement collectif en bois (CNDB, 60,5 kg/m2, tout le "
    "bois du batiment), decisions S77 et S87. La mediane RASMI du "
    "non-residentiel (5 kg/m2) n'est pas retenue : elle repose sur un seul "
    "point de donnees reel, complete par des donnees synthetiques d'autres "
    "regions"
)
TIMBER_FRAME_SOURCE = (
    "RASMI, structure T (bois), region OECD_EU15, medianes du fichier "
    "MI_ranges_20230905.xlsx (Zenodo 10.5281/zenodo.10782341), lu le "
    "11 novembre 2026"
)

# --- le beton des variantes V1 : RASMI (S78, 11 novembre 2026) -----------
#
# Demande de l'utilisatrice : ajouter le beton des fondations aux batiments en
# brique et en bois, qui n'en portaient pas (S32). Pas a la meuliere : une
# maison d'avant 1930 a des planchers en bois et rarement des dalles, et la
# mediane RASMI des maconneries la doublait (2,13 t/m2) ; retire a la demande
# de l'utilisatrice le 12 novembre 2026. RASMI publie le
# beton par structure, mais ne separe pas les fondations : c'est TOUT le beton
# du batiment (fondations, dalles, planchers). Medianes OECD_EU15 du fichier
# MI_ranges_20230905.xlsx, en kg/m2, avec le nombre de points reels :
#
#     structure        individuel (RS)   collectif (RM)   non residentiel (NR)
#     maconnerie (M)   621,0  (27)       238,0  (26)      465,24  (20)
#     bois (T)         343,0  (23)       218,5  (11)      373,5   (1)
#
# La brique est une maconnerie (M). L'acier qui arme ce beton n'etait pas
# ajoute en S78 ; il l'est depuis S86 (plus bas).
INDIVIDUAL_MASONRY_CONCRETE_PER_M2 = 621.0 / 1000
COLLECTIVE_MASONRY_CONCRETE_PER_M2 = 238.0 / 1000
COMMERCIAL_MASONRY_CONCRETE_PER_M2 = 465.24 / 1000
INDIVIDUAL_TIMBER_FRAME_CONCRETE_PER_M2 = 343.0 / 1000
COLLECTIVE_TIMBER_FRAME_CONCRETE_PER_M2 = 218.5 / 1000
COMMERCIAL_TIMBER_FRAME_CONCRETE_PER_M2 = 373.5 / 1000
VARIANTS_CONCRETE_SOURCE = (
    "RASMI, structures M (maconnerie) et T (bois), region OECD_EU15, "
    "medianes du fichier MI_ranges_20230905.xlsx (Zenodo 10.5281/zenodo."
    "10782341) ; decision S78 de l'utilisatrice, 11 novembre 2026"
)
VARIANTS_CONCRETE_CAVEAT = (
    "RASMI ne separe pas les fondations : c'est tout le beton du batiment "
    "(fondations, dalles, planchers) ; la mediane du non-residentiel en bois "
    "repose sur un seul point de donnees reel ; l'acier est compte a part "
    "depuis S86"
)

# --- l'acier des variantes V1 : RASMI (S86, 13 novembre 2026) ------------
#
# Un batiment en bois ou en brique dont les fondations et
# les dalles sont en beton a forcement de l'acier d'armature. RASMI publie
# l'acier par structure, comme le beton (S78) : c'est TOUT l'acier du batiment
# (armatures, connecteurs, structure). Les variantes n'en portaient aucun : il
# n'y a donc pas de double compte. Medianes OECD_EU15 du fichier
# MI_ranges_20230905.xlsx (empreinte MD5 7545b40c91df28ba2f4125d2e44e2864),
# lu le 13 novembre 2026, en kg/m2, avec le nombre de points reels :
#
#     structure        individuel (RS)   collectif (RM)   non residentiel (NR)
#     maconnerie (M)   36,21  (14)       21,65  (17)      23,60  (20)
#     bois (T)         34,09  (23)       17,50  (10)      29,02  (0)
#
# Le non-residentiel en bois ne repose sur aucun point reel : il prend la
# mediane du logement collectif en bois, comme son bois de structure (S77).
# Pas d'acier pour la meuliere, qui n'a pas de beton non plus (S78).
# L'acier suit la duree de vie de son batiment (150 ou 100 ans).
INDIVIDUAL_MASONRY_STEEL_PER_M2 = 36.21 / 1000
COLLECTIVE_MASONRY_STEEL_PER_M2 = 21.65 / 1000
COMMERCIAL_MASONRY_STEEL_PER_M2 = 23.60 / 1000
INDIVIDUAL_TIMBER_FRAME_STEEL_PER_M2 = 34.09 / 1000
COLLECTIVE_TIMBER_FRAME_STEEL_PER_M2 = 17.50 / 1000
RASMI_COMMERCIAL_TIMBER_FRAME_STEEL_PER_M2 = 29.02 / 1000
COMMERCIAL_TIMBER_FRAME_STEEL_PER_M2 = COLLECTIVE_TIMBER_FRAME_STEEL_PER_M2
VARIANTS_STEEL_SOURCE = (
    "RASMI, structures M (maconnerie) et T (bois), region OECD_EU15, "
    "medianes de l'acier du fichier MI_ranges_20230905.xlsx (Zenodo "
    "10.5281/zenodo.10782341) ; decision S86, 13 novembre 2026"
)
VARIANTS_STEEL_CAVEAT = (
    "RASMI ne separe pas les armatures : c'est tout l'acier du batiment ; le "
    "commercial et public en bois prend la mediane du logement collectif en "
    "bois (17,5 kg/m2), celle du non-residentiel (29,02 kg/m2) ne reposant sur "
    "aucun point de donnees reel ; pas d'acier pour la meuliere"
)

# Duree de vie : 100 ans, duree de vie de reference des structures bois
# retenue par le CODIFAB (etude preliminaire du FCBA, 2020, selon la serie
# ISO 15686), decision S76.
WOOD_LIFETIME_YEARS = 100.0
WOOD_LIFETIME_SOURCE = (
    "CODIFAB, « Etude preliminaire sur la duree de vie des structures bois "
    "dans le cadre de l'elaboration des FDES » (FCBA, 2020) : duree de vie de "
    "reference de 100 ans, d'apres une revue bibliographique et la serie "
    "ISO 15686 ; https://codifab.fr/uploads/media/61e091d7e4eaa/synthese-"
    "diffusable-evaluation-duree-de-vie-des-produits-de-structure-dans-les-"
    "fdes.pdf"
)

# Brique de maconnerie porteuse : RASMI, structure M, par usage.
INDIVIDUAL_BRICK_PER_M2 = 693.3333333333334 / 1000
COLLECTIVE_BRICK_PER_M2 = 639.5132743 / 1000
COMMERCIAL_BRICK_PER_M2 = 973.3597983 / 1000

# Controle de coherence : la geometrie du classeur appliquee a la brique, avec
# les valeurs que l'utilisatrice avait retenues le 9 novembre 2026 (mur de
# 0,30 m, 1 500 kg/m3, source conseils-thermiques.org), donne 0,7364 t/m2.
# La mediane RASMI du pavillon en maconnerie en est a 6 %. Les deux routes
# convergent ; c'est RASMI qui est retenue, pour que toute la ligne brique
# vienne d'une seule reference.
BRICK_WALL_THICKNESS_M = 0.30
BRICK_DENSITY_T_PER_M3 = 1.5
_GEOMETRIC_INDIVIDUAL_BRICK = wall_coefficient_t_per_m2(
    BRICK_WALL_THICKNESS_M, BRICK_DENSITY_T_PER_M3
)
assert abs(_GEOMETRIC_INDIVIDUAL_BRICK - 0.7364) < 1e-4
assert (
    abs(_GEOMETRIC_INDIVIDUAL_BRICK - INDIVIDUAL_BRICK_PER_M2)
    / INDIVIDUAL_BRICK_PER_M2
    < 0.07
)

_WORKBOOK_COEFFICIENTS = dict(
    haussmannian_limestone=0.74,
    collective_concrete=1.0,
    individual_concrete=0.8,
    individual_millstone=INDIVIDUAL_MILLSTONE_PER_M2,
    collective_brick=COLLECTIVE_BRICK_PER_M2,
    individual_brick=INDIVIDUAL_BRICK_PER_M2,
    collective_timber_frame=COLLECTIVE_TIMBER_FRAME_PER_M2,
    individual_timber_frame=INDIVIDUAL_TIMBER_FRAME_PER_M2,
    collective_masonry_concrete=COLLECTIVE_MASONRY_CONCRETE_PER_M2,
    individual_masonry_concrete=INDIVIDUAL_MASONRY_CONCRETE_PER_M2,
    collective_timber_frame_concrete=COLLECTIVE_TIMBER_FRAME_CONCRETE_PER_M2,
    individual_timber_frame_concrete=INDIVIDUAL_TIMBER_FRAME_CONCRETE_PER_M2,
    collective_masonry_steel=COLLECTIVE_MASONRY_STEEL_PER_M2,
    individual_masonry_steel=INDIVIDUAL_MASONRY_STEEL_PER_M2,
    collective_timber_frame_steel=COLLECTIVE_TIMBER_FRAME_STEEL_PER_M2,
    individual_timber_frame_steel=INDIVIDUAL_TIMBER_FRAME_STEEL_PER_M2,
    individual_terracotta=0.045,
    haussmannian_iron=0.054,
    collective_steel_per_t_concrete=0.0395,
    individual_steel_per_m2=0.00395,
    haussmannian_zinc=0.099,
    haussmannian_glass=0.043,
    collective_glass=0.015,
    individual_glass=0.015,
    haussmannian_wood=0.034,
    collective_wood=0.11,
    individual_wood=0.14,
    millstone_wood=0.14,
    commercial_haussmannian_limestone=0.98,
    commercial_concrete=1.0,
    commercial_brick=COMMERCIAL_BRICK_PER_M2,
    commercial_timber_frame=COMMERCIAL_TIMBER_FRAME_PER_M2,
    commercial_masonry_concrete=COMMERCIAL_MASONRY_CONCRETE_PER_M2,
    commercial_timber_frame_concrete=COMMERCIAL_TIMBER_FRAME_CONCRETE_PER_M2,
    commercial_masonry_steel=COMMERCIAL_MASONRY_STEEL_PER_M2,
    commercial_timber_frame_steel=COMMERCIAL_TIMBER_FRAME_STEEL_PER_M2,
    commercial_haussmannian_iron=0.054,
    commercial_steel_per_t_concrete=0.0395,
    commercial_haussmannian_glass=0.01,
    commercial_glass=0.0085,
    commercial_haussmannian_wood=0.016,
    commercial_wood=0.11,
    industrial_concrete=1.25,
    industrial_steel_per_t_concrete=0.0395,
    industrial_wood=0.113,
)

# --- revision V1 du 7 novembre 2026 : l'acier du logement individuel -----
#
# Le classeur justifie son coefficient autrement qu'on pourrait le croire.
# Sa documentation dit : "Individual : same but only 10% of houses get reinforced
# concrete". Son 0,00395 n'est donc PAS un ratio d'armature plus faible par
# maison : c'est le ratio du collectif, 98,75 kg/m3, applique a 10 % du parc
# seulement, les 90 % restants etant supposes sans beton arme du tout.
#
# Decision de l'utilisatrice du 8 novembre 2026 : on s'ecarte du classeur.
# TOUS les pavillons ont de l'acier, avec un ratio d'armature quatre fois
# plus faible que celui du logement collectif. C'est coherent avec les tables
# de reference : une maison n'a ni poutres (130 kg/m3) ni poteaux (80 kg/m3)
# fortement armes, la ou un immeuble en comporte.
#
# Premiere revision, 8 novembre 2026 : facteur 4 au lieu de 8, applique a
# la totalite du parc, soit 0,8 x 0,0395 / 4 = 0,0079 t/m2.
#
# Seconde revision, 9 novembre 2026 : la valeur ne vient plus d'un facteur
# choisi, mais de la litterature. RASMI donne pour la maison individuelle en
# beton arme d'Europe de l'Ouest une mediane de 32,45 kg d'acier par metre
# carre de plancher, pour une fourchette interquartile de 17,1 a 61,4. Les
# 0,0079 t/m2 du facteur 4 tombaient sous le quartile bas : meme corrige, le
# coefficient du classeur sous-estimait l'acier du pavillon.
#
# Valeur retenue en V1 : la mediane RASMI, soit 0,03245 t/m2. A Noisy Champ,
# l'ecart represente 1 844 t d'acier de plus.
#
# Le ratio du logement collectif n'est pas touche : les 39,5 kg/m2 que donne
# le classeur sont dans la fourchette RASMI du collectif, 31,8 a 97,0.
V1_INDIVIDUAL_STEEL_PER_M2 = RASMI_INDIVIDUAL_STEEL_T_PER_M2

# --- le bois des batiments en beton, en brique et en meuliere (S89) -------
#
# Decision du 13 novembre 2026 : diminuer le bois de ces typologies,
# avec des sources francaises. Deux constats sur la documentation du
# classeur (passage « Wood consumed in ... residential building ») :
#
#   - collectif post-1920 : « 0,13 x 870/1000 = 0,11 », le 0,13 m3/m2 venant
#     de « 16 million of sqm needs 215 000 m3 of timber » (ligne de
#     l'industriel). Or 215 000 / 16 000 000 = 0,0134 m3/m2 : erreur de
#     virgule, d'un facteur 10. Le commercial et l'industriel reprennent le
#     meme ratio errone ;
#   - individuel post-1920 : « 70 kg de charpente par m2 x 55 x 2 (toit 2
#     pentes) / 55 » = 0,14 t/m2. Les deux pans couvrent ensemble l'emprise :
#     le facteur 2 compte le toit deux fois, et la maison a deux niveaux.
#
# Methode retenue : les ratios forfaitaires de volume de bois par element
# d'ouvrage de la methode du ministere de l'Equipement pour la loi sur l'air
# (article 21-V), tels que le CNDB les applique dans « Construire avec le
# bois n° 3 -- Logement individuel » (2005), tableaux « Evaluation des
# cubages de bois utilises », en dm3 par unite :
WOOD_RATIO_DM3 = MappingProxyType({
    "plancher bois porteur (m2)": 50.0,
    "charpente traditionnelle (m2)": 40.0,
    "charpente industrielle (m2)": 30.0,
    "couverture a support discontinu (m2)": 5.0,
    "porte interieure (unite)": 25.0,
    "escalier en bois (ml)": 60.0,
    "parquet rapporte (m2)": 15.0,
})
WOOD_RATIO_SOURCE = (
    "ratios de volume de bois par element d'ouvrage (methode de classement du "
    "ministere de l'Equipement pour l'article 21-V de la loi sur l'air), tels "
    "qu'appliques par le CNDB, « Construire avec le bois n° 3 -- Logement "
    "individuel », 2005, tableaux « Evaluation des cubages de bois "
    "utilises » ; https://www.cndb.org/site/wp-content/uploads/2018/10/"
    "etude-de-cas-3-logement_individuel-2005.pdf ; masse volumique : "
    + WOOD_DENSITY_SOURCE + " ; decision S89, 13 novembre 2026"
)
# Hypotheses de quantite, reprises des operations du meme document : un toit
# de surface egale a l'emprise (Reims : 58 m2 de charpente pour 110 m2 de
# SHON sur deux niveaux), 6 portes interieures et 3 m d'escalier par maison.
HOUSE_ROOF_AREA_M2 = HOUSE_FLOOR_AREA_M2
HOUSE_INTERIOR_DOORS = 6
HOUSE_STAIRS_ML = 3.0
# Immeuble collectif R+4, haut de la fourchette des operations du CNDB 2013
# (R+2 a R+4) : le toit vaut un cinquieme de la surface de plancher. Les
# portes y sont aussi denses que dans la maison (6 pour 110 m2).
COLLECTIVE_LEVELS = 5


def _dm3_per_m2_house(floor_element: str | None, roof: str) -> float:
    r = WOOD_RATIO_DM3
    floor_area = HOUSE_FLOOR_AREA_M2 * HOUSE_LEVELS
    volume = (
        (HOUSE_FLOOR_AREA_M2 * r[floor_element] if floor_element else 0.0)
        + HOUSE_ROOF_AREA_M2 * r[roof]
        + HOUSE_ROOF_AREA_M2 * r["couverture a support discontinu (m2)"]
        + floor_area * r["parquet rapporte (m2)"]
        + HOUSE_INTERIOR_DOORS * r["porte interieure (unite)"]
        + HOUSE_STAIRS_ML * r["escalier en bois (ml)"]
    )
    return volume / floor_area


# Maison en meuliere : plancher bois a l'etage, charpente traditionnelle,
# parquet aux deux niveaux, portes, escalier : 65,5 dm3/m2.
MILLSTONE_WOOD_DM3_PER_M2 = _dm3_per_m2_house(
    "plancher bois porteur (m2)", "charpente traditionnelle (m2)"
)
# Maison en beton ou en brique : dalles en beton, charpente industrielle,
# parquet, portes, escalier bois : 35,5 dm3/m2.
INDIVIDUAL_WOOD_DM3_PER_M2 = _dm3_per_m2_house(None, "charpente industrielle (m2)")
# Collectif en beton ou en brique, R+4 : charpente et couverture rapportees
# aux cinq niveaux, parquet, portes : 23,4 dm3/m2.
COLLECTIVE_WOOD_DM3_PER_M2 = (
    (WOOD_RATIO_DM3["charpente industrielle (m2)"]
     + WOOD_RATIO_DM3["couverture a support discontinu (m2)"]) / COLLECTIVE_LEVELS
    + WOOD_RATIO_DM3["parquet rapporte (m2)"]
    + HOUSE_INTERIOR_DOORS * WOOD_RATIO_DM3["porte interieure (unite)"]
    / (HOUSE_FLOOR_AREA_M2 * HOUSE_LEVELS)
)
# Industriel : le ratio du classeur, virgule corrigee (215 000 m3 pour
# 16 millions de m2), avec la masse volumique du moteur.
INDUSTRIAL_WOOD_M3_PER_M2 = 215_000 / 16_000_000

V1_MILLSTONE_WOOD_PER_M2 = MILLSTONE_WOOD_DM3_PER_M2 / 1000 * WOOD_DENSITY_T_PER_M3
V1_INDIVIDUAL_WOOD_PER_M2 = INDIVIDUAL_WOOD_DM3_PER_M2 / 1000 * WOOD_DENSITY_T_PER_M3
V1_COLLECTIVE_WOOD_PER_M2 = COLLECTIVE_WOOD_DM3_PER_M2 / 1000 * WOOD_DENSITY_T_PER_M3
V1_INDUSTRIAL_WOOD_PER_M2 = INDUSTRIAL_WOOD_M3_PER_M2 * WOOD_DENSITY_T_PER_M3
WOOD_TYPOLOGY_CAVEAT = (
    "valeurs derivees : ratios forfaitaires francais appliques a une maison "
    "type (55 m2 au sol, deux niveaux, toit egal a l'emprise, 6 portes, 3 m "
    "d'escalier) et a un immeuble R+4 ; parquet suppose partout ; menuiseries "
    "exterieures non comptees (les ratios ne les donnent pas) ; l'industriel "
    "garde la source non tracee du classeur, corrigee de son erreur de "
    "virgule"
)

_COEFFICIENTS_V1 = dict(_WORKBOOK_COEFFICIENTS)
_COEFFICIENTS_V1["individual_steel_per_m2"] = V1_INDIVIDUAL_STEEL_PER_M2
# S89 : le bois des typologies en beton, en brique et en meuliere
_COEFFICIENTS_V1["collective_wood"] = V1_COLLECTIVE_WOOD_PER_M2
_COEFFICIENTS_V1["commercial_wood"] = V1_COLLECTIVE_WOOD_PER_M2
_COEFFICIENTS_V1["individual_wood"] = V1_INDIVIDUAL_WOOD_PER_M2
_COEFFICIENTS_V1["millstone_wood"] = V1_MILLSTONE_WOOD_PER_M2
_COEFFICIENTS_V1["industrial_wood"] = V1_INDUSTRIAL_WOOD_PER_M2

COEFFICIENTS: dict[Profile, BuildingsCoefficients] = {
    Profile.V1: BuildingsCoefficients(
        **_COEFFICIENTS_V1,
        source=(
            "coefficients du classeur, sauf l'acier du logement individuel : "
            "0,03245 t/m2 au lieu de 0,00395, mediane RASMI pour la maison "
            "individuelle en beton arme d'Europe de l'Ouest, retenue le "
            "9 novembre 2026. " + RASMI_SOURCE + " Bois des typologies en "
            "beton, en brique et en meuliere, et de l'industriel : decision "
            "S89. " + WOOD_RATIO_SOURCE
        ),
    ),
}
