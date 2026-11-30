"""Module espaces vegetalises : strate herbacee, strate arbustive, arbres.

La V1 s'y ecarte du classeur, et l'ecart est considerable : 30 790,4 t sur
le seul stock de Noisy Champ.

Le calcul du classeur :

    strate herbacee  (t) = surface herbacee (entree n° 41, m2) / 1000
    strate arbustive (t) = 0,01 x surface arbustive (entree n° 42, m2) / 3
    biomasse arboree (t) = 6,4 x nombre d'arbres (entree n° 43)
    stock total      (t) = somme des trois

    renouvellement annuel = somme, par strate, de son stock / sa duree de vie
                            (entrees n° 44 a 46)
    stock restant         = somme, par strate, de son stock x (1 - 1 / duree de vie)

Les coefficients de l'herbace et de l'arbustif SONT documentes dans le
classeur d'origine : 1 kg d'herbe par m2 par observation de
terrain, conserve tel quel, et pour l'arbustif une surface moyenne de 3 m2 par
arbuste pesant 0,01 t. Ce dernier calcul ne retombe pas sur sa valeur : la V1
retient a la place 1,64 kg/m2, valeur publiee (decision S93, voir plus bas).

La meme documentation explique aussi le 6,4 t par arbre, et son raisonnement eclaire
la decision V1 : 0,3 x 0,3 x 3,14 (tronc de 0,6 m de diametre) x 15 m de
hauteur x 1,5 de densite. Le tronc y est traite comme un cylindre plein sur
toute la hauteur, et la densite de 1,5 t/m3 depasse largement celle d'un bois,
meme vert. Le forfait de 3 t retenu en V1 corrige donc une surestimation que
le calcul d'origine rend visible.

Deux coefficients s'ecartent du classeur : la biomasse par arbre, 6,4 t dans
la formule historique, 3 t en V1 (hypothese moyenne, pas une mesure
geometrique), et la strate arbustive, 3,33 kg/m2 dans le classeur, 1,64 kg/m2
en V1 (S93). Ce sont des STOCKS, pas des flux annuels.

La strate herbacee a une duree de vie d'un an : elle se renouvelle donc
integralement chaque annee et ne laisse aucun stock residuel. C'est voulu
par le classeur, et le calcul le reproduit.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType
from typing import Mapping

from ...french_labels import french
from ...profiles import Profile
from ...values import Status, Value, estimated


class VegetationAnomaly(str, Enum):
    MISSING_DATA = "missing_data"
    ZERO_LIFETIME = "zero_lifetime"
    NEGATIVE_AREA = "negative_area"


@dataclass(frozen=True, slots=True)
class VegetationCoefficients:
    biomass_by_tree_t: float
    herbaceous_biomass_t_per_m2: float
    shrub_biomass_t_per_m2: float
    source: str
    trees_lifetime_years: float | None = None
    trees_lifetime_source: str = ""


# --- la duree de vie des arbres, decision S53 (b) du 9 novembre 2026 ------
#
# Le classeur saisit 100 ans (entree n° 44), avec pour seule source une page
# sur les Champs-Elysees. Or 100 ans est la duree de vie d'un arbre qui se
# developpe LIBREMENT, hors ville.
#
# La « Charte de l'arbre » de Grenoble-Alpes Metropole, guide technique de
# gestion du patrimoine arbore publie en 2019, est explicite : « un arbre en
# ville vit en moyenne 40 ans », 40 a 50 ans ailleurs dans le document, et
# « ne depasse guere 80 ans » sous le microclimat urbain. Elle donne les
# 100 ans pour un arbre hors ville, en comparaison.
#
# Le modele decrit des quartiers : c'est donc la valeur urbaine qui
# s'applique. L'ecart est d'un facteur 2 a 2,5, et il n'est pas mince : a
# Noisy Champ, qui compte 9 056 arbres, le flux annuel V1 du quartier monte
# de 3,1 %.
URBAN_TREES_LIFETIME_YEARS = 40.0
TREES_LIFETIME_SOURCE = (
    "Grenoble-Alpes Metropole, « Charte de l'arbre : guide technique en faveur "
    "de la protection et du developpement du patrimoine arbore sur les espaces "
    "publics », 2019 : « un arbre en ville vit en moyenne 40 ans », 40 a 50 ans "
    "ailleurs dans le document, maximum d'environ 80 ans sous le microclimat "
    "urbain, contre au moins 100 ans pour un arbre se developpant librement "
    "hors ville. Les 100 ans du classeur sont cette derniere valeur. Retenu le "
    "9 novembre 2026"
)


# --- la biomasse de la strate arbustive, decision S93 du 20 novembre 2026 ---
#
# La formule du classeur compte 0,01 t par arbuste de 3 m2, soit 3,33 kg/m2.
# Le calcul qu'il documente ne compte que le
# tronc, 0,03 x 0,015 x 3,14 x 0,5 x 1,5, en multipliant le diametre par le
# rayon au lieu du rayon au carre : il donne 0,5 a 1 kg par arbuste, et ne
# retombe pas sur 0,01 t. Decision V1 : une valeur publiee, mesuree sur
# des arbustes, a la place des deux.
SHRUB_BIOMASS_T_PER_M2 = 1.64 / 1000
SHRUB_BIOMASS_SOURCE = (
    "Poley, Laskin et McDermid, « Quantifying Aboveground Biomass of Shrubs "
    "Using Spectral and Structural Metrics Derived from UAS Imagery », Remote "
    "Sensing 12(14), 2199 (2020), https://doi.org/10.3390/rs12142199 : environ "
    "17 600 kg de biomasse aerienne sur environ 10 800 m2 couverts d'arbustes "
    "(bouleaux et saules de moins de 2 m, prairie de montagne du parc national "
    "de Banff), soit 1,64 kg par m2 de surface couverte. Mesure hors ville ; "
    "l'article ne precise pas s'il s'agit de masse seche. Decision S93, "
    "20 novembre 2026"
)

COEFFICIENTS: dict[Profile, VegetationCoefficients] = {
    Profile.V1: VegetationCoefficients(
        biomass_by_tree_t=3.0,
        herbaceous_biomass_t_per_m2=0.001,
        shrub_biomass_t_per_m2=SHRUB_BIOMASS_T_PER_M2,
        source=(
            "biomasse arboree : hypothese moyenne de 3 t par arbre validee le "
            "7 novembre 2026, a affiner selon essences, diametres et hauteurs ; "
            "coefficient herbace repris du classeur (1 kg/m2, observation de "
            "terrain) ; strate arbustive : " + SHRUB_BIOMASS_SOURCE
        ),
        trees_lifetime_years=URBAN_TREES_LIFETIME_YEARS,
        trees_lifetime_source=TREES_LIFETIME_SOURCE,
    ),
}

# Les durees de vie que le classeur saisit sans source solide, et que la
# recherche du 9 novembre 2026 n'a pas pu etayer. Decision S54 de
# l'utilisatrice : on les garde telles quelles, en les marquant pour ce
# qu'elles sont.
ASSUMPTION_MENTION = (
    "hypothese sur la base d'observations des chercheurs ; aucune source "
    "bibliographique publiee n'a pu etre trouvee pour cette duree de vie"
)
LIFETIMES_WITHOUT_SOURCE: Mapping[str, str] = MappingProxyType(
    {
        "arbustes": ASSUMPTION_MENTION,
        "herbace": ASSUMPTION_MENTION,
    }
)


def _number(value: Value | None) -> float | None:
    if value is None or value.status is Status.UNKNOWN:
        return None
    return value.number


@dataclass(frozen=True, slots=True)
class VegetationInput:
    herbaceous_area_m2: Value | None = None
    shrub_area_m2: Value | None = None
    number_of_trees: Value | None = None
    trees_lifetime_years: Value | None = None
    # S91 : durée de vie des arbres choisie EXPLICITEMENT par l'appelant, à la place de la valeur
    # urbaine du profil V1 (40 ans).
    trees_lifetime_override: Value | None = None
    shrubs_lifetime_years: Value | None = None
    herbaceous_lifetime_years: Value | None = None


@dataclass(frozen=True, slots=True)
class VegetationResult:
    profile: Profile
    herbaceous_stock_t: float | None
    shrub_stock_t: float | None
    tree_stock_t: float | None
    stock_total_t: float | None
    annual_renewal_t: float | None
    remaining_stock_t: float | None
    coefficients: VegetationCoefficients
    anomalies: tuple[VegetationAnomaly, ...] = ()
    explanations: tuple[str, ...] = ()

    @property
    def coherent_balance(self) -> bool | None:
        """Renouvellement + restant doit redonner le stock total."""
        if (
            self.stock_total_t is None
            or self.annual_renewal_t is None
            or self.remaining_stock_t is None
        ):
            return None
        gap = self.stock_total_t - (
            self.annual_renewal_t + self.remaining_stock_t
        )
        return abs(gap) < 1e-6


def compute_vegetation(
    input_data: VegetationInput,
    profile: Profile,
) -> VegetationResult:
    """Calcule les stocks de biomasse et leur renouvellement annuel.

    `profile` est obligatoire et sans valeur par defaut : c'est voulu.
    """
    coefficients = COEFFICIENTS[profile]
    anomalies: list[VegetationAnomaly] = []
    explanations: list[str] = []

    herbaceous = _number(input_data.herbaceous_area_m2)
    shrub = _number(input_data.shrub_area_m2)
    trees = _number(input_data.number_of_trees)

    for name, value in (
        ("surface herbacee", herbaceous),
        ("surface arbustive", shrub),
        ("nombre d'arbres", trees),
    ):
        if value is None:
            anomalies.append(VegetationAnomaly.MISSING_DATA)
            explanations.append(f"{name} non renseigne : stock non calculable")
        elif value < 0:
            anomalies.append(VegetationAnomaly.NEGATIVE_AREA)
            explanations.append(f"{name} negatif : valeur conservee et signalee")

    herbaceous_stock = (
        None if herbaceous is None else herbaceous * coefficients.herbaceous_biomass_t_per_m2
    )
    shrub_stock = (
        None
        if shrub is None
        else shrub * coefficients.shrub_biomass_t_per_m2
    )
    tree_stock = (
        None if trees is None else trees * coefficients.biomass_by_tree_t
    )

    layers = (herbaceous_stock, shrub_stock, tree_stock)
    stock_total = None if any(s is None for s in layers) else sum(layers)

    # --- renouvellement annuel : chaque strate divisee par sa duree de vie ---
    # La duree de vie des arbres est surchargee en V1 : voir
    # URBAN_TREES_LIFETIME_YEARS.
    trees_duration = input_data.trees_lifetime_years
    if input_data.trees_lifetime_override is not None:
        trees_duration = input_data.trees_lifetime_override
        explanations.append(
            "duree de vie des arbres : valeur choisie par l'appelant, a la place "
            f"des {coefficients.trees_lifetime_years:g} ans du profil V1"
        )
    elif coefficients.trees_lifetime_years is not None:
        trees_duration = (
            None
            if trees_duration is None
            else estimated(
                coefficients.trees_lifetime_years,
                estimation_method=(
                    "duree de vie des arbres URBAINS, surchargee en profil V1 ; "
                    f"le classeur saisit {_number(input_data.trees_lifetime_years)} "
                    "ans, qui est la valeur hors ville"
                ),
                unit="ans",
                source=coefficients.trees_lifetime_source,
            )
        )
        explanations.append(
            "duree de vie des arbres : "
            f"{coefficients.trees_lifetime_years:g} ans en profil V1, "
            "valeur urbaine, au lieu des "
            f"{_number(input_data.trees_lifetime_years)} ans du classeur qui sont "
            "la valeur hors ville"
        )

    durations = (
        ("arbres", trees_duration, tree_stock),
        ("arbustes", input_data.shrubs_lifetime_years, shrub_stock),
        ("herbace", input_data.herbaceous_lifetime_years, herbaceous_stock),
    )

    renewal = 0.0
    remaining = 0.0
    computable = True

    for name, value_duration, stock in durations:
        duration = _number(value_duration)
        if duration is None or stock is None:
            computable = False
            if duration is None:
                anomalies.append(VegetationAnomaly.MISSING_DATA)
                explanations.append(
                    f"duree de vie des {name} non renseignee : "
                    "renouvellement annuel non calculable"
                )
            continue
        if duration == 0:
            computable = False
            anomalies.append(VegetationAnomaly.ZERO_LIFETIME)
            explanations.append(
                f"duree de vie des {name} nulle : le renouvellement serait une "
                "division par zero. Resultat non calculable, et surtout pas zero."
            )
            continue
        renewal += stock / duration
        remaining += stock * (1 - 1 / duration)

    if not computable:
        final_renewal = None
        remaining_final = None
    else:
        final_renewal = renewal
        remaining_final = remaining

    explanations.append(
        f"profil {french(profile)} : {coefficients.biomass_by_tree_t} t de "
        "biomasse par arbre"
    )
    explanations.append(
        "ces quantites sont des STOCKS de biomasse, pas des flux annuels ; "
        "seul le renouvellement est un flux"
    )

    return VegetationResult(
        profile=profile,
        herbaceous_stock_t=herbaceous_stock,
        shrub_stock_t=shrub_stock,
        tree_stock_t=tree_stock,
        stock_total_t=stock_total,
        annual_renewal_t=final_renewal,
        remaining_stock_t=remaining_final,
        coefficients=coefficients,
        anomalies=tuple(anomalies),
        explanations=tuple(explanations),
    )
