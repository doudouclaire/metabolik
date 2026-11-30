"""Module agricole, sous-module production vegetale.

Specification et parametres valides par l'utilisatrice le 7 novembre 2026.

    Production annuelle (t/an) = rendement (t/ha/an) x surface (ha)
    Engrais azote (t/an)       = dose (t/ha/an)      x surface (ha)
    Eau d'irrigation (t/an)    = 1 900 x surface IRRIGUEE (ha)   (S50 b, SDES 2024)

Convention : 1 m3 d'eau = 1 tonne.

Deux precautions explicites de l'utilisatrice sont encodees ici.
L'irrigation ne s'applique qu'aux hectares effectivement irrigues, jamais a la
totalite de la surface agricole. Et la production agricole part entierement
hors du quartier : elle n'alimente pas la consommation des habitants, ce qui
evite tout double compte avec l'alimentation importee.

Le sous-module **production animale n'est pas implemente** : ses vingt et un
coefficients ne sont pas valides.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Mapping

from ...values import Status, Value

# 1 m3 d'eau pese 1 tonne. Le ratio s'applique a l'hectare IRRIGUE.
#
# Revise le 9 novembre 2026, decision S50 (b) : 1 900 m3/ha au lieu des 1 700
# de travail, qui etaient 10,5 % plus bas que la seule valeur publiee trouvee.
IRRIGATION_T_PER_HA_IRRIGATED = 1900.0
IRRIGATION_SOURCE = (
    "SDES, « L'irrigation des surfaces agricoles : evolution entre 2010 et "
    "2020 », Datalab Essentiel, fevrier 2024 : 1 900 m3 par hectare irrigue "
    "en 2020, contre 1 920 en 2010, sur 1,8 million d'hectares irrigues en "
    "France metropolitaine. Retenu le 9 novembre 2026"
)

# Part de la recolte perdue au stade de la production primaire.
# Source : SDES, "Dechets et gaspillage alimentaires en France en 2024",
# publie le 29 septembre 2026. Le chiffre y designe une part de la RECOLTE
# perdue, et non une part du total des dechets alimentaires.
# Deux limites a conserver : il couvre les pertes ALIMENTAIRES et non les
# residus de culture comme la paille, qui est un produit a part entiere ;
# et c'est une moyenne nationale tous produits, non ventilee entre cereales
# et maraichage, ou les pertes au champ sont generalement plus elevees.
HARVEST_WASTE_RATE = 0.01

# La production agricole quitte entierement le quartier (decision du
# 7 novembre 2026). Elle ne reduit donc pas les importations alimentaires des
# habitants, et le module consommation reste inchange.
PRODUCTION_DESTINATION = "export hors quartier"

TOLERANCE_HA = 1e-9


class Crop(str, Enum):
    CEREALS = "cereals"
    FRUIT_VEGETABLES = "fruit_vegetables"


class CropAnomaly(str, Enum):
    MISSING_AREA = "missing_area"
    MISSING_IRRIGATED_AREA = "missing_irrigated_area"
    IRRIGATED_ABOVE_TOTAL_AREA = "irrigated_above_total_area"
    NEGATIVE_AREA = "negative_area"


@dataclass(frozen=True, slots=True)
class CropParameters:
    """Un parametre national de reference, avec sa tracabilite."""

    yield_t_ha: float
    nitrogen_t_ha: float
    source: str
    validated: str

    def __post_init__(self) -> None:
        if not self.source:
            raise ValueError("un parametre doit porter sa source")


# Parametres nationaux de reference. Remplacables par des donnees locales
# documentees, avec indication de la source et de l'annee.
# --- les sources trouvees le 9 novembre 2026 -----------------------------
#
# Les six parametres vegetaux etaient des valeurs de travail sans source
# bibliographique. La recherche en a source cinq, et la decision S50 (b) de
# l'utilisatrice a tranche : on garde ses valeurs la ou l'ecart a la source
# est faible, et on adopte les sourcees la ou il est net.
CEREALS_YIELD_SOURCE = (
    "Agreste, Statistique agricole annuelle 2022, chiffres definitifs, "
    "« Chiffres et donnees » n. 19, decembre 2023 : 60 633 266 t sur "
    "9 005 013 ha en 2022, soit 67 q/ha, et 67 632 378 t sur 9 317 739 ha en "
    "2021, soit 72,6 q/ha. La moyenne des deux annees fait 69,8 q/ha, soit "
    "les 7 t/ha retenus a 0,3 % pres. Par culture en 2022 : ble tendre "
    "71 q/ha, orge 66, mais grain 76"
)
CEREALS_NITROGEN_SOURCE = (
    "Agreste, « Enquete Pratiques culturales en grandes cultures 2021, "
    "principaux resultats », Chiffres et donnees n. 13, septembre 2024, azote "
    "mineral seul : ble tendre 166,2 kg/ha, mais grain 143,0, orge d'hiver "
    "130,2, orge de printemps 118,2. Les 150 kg/ha retenus tombent au milieu "
    "de cette fourchette"
)
FRUIT_VEGETABLES_YIELD_SOURCE = (
    "FranceAgriMer, « Les chiffres-cles de la filiere Fruits & Legumes frais "
    "et transformes en 2024 » : legumes 5 938 410 t sur 272 621 ha, soit "
    "21,8 t/ha, et fruits 2 578 186 t sur 150 509 ha, soit 17,1 t/ha. "
    "L'utilisatrice a confirme le 9 novembre 2026 que sa categorie couvre les "
    "fruits : l'ensemble donne 8 516 596 t sur 423 130 ha, soit 20,1 t/ha. "
    "C'est cette valeur qui est retenue, au lieu des 25 t/ha de travail"
)
FRUIT_VEGETABLES_NITROGEN_SOURCE = (
    "aucune moyenne nationale n'existe pour l'azote des cultures legumieres. "
    "Le CTIFL le constate lui-meme dans « Fertilisation azotee des cultures "
    "legumieres », INFOSCTIFL hors-serie n. 11, novembre 2021, coordonne par "
    "F. Lecompte (INRAE) : la publication ne donne aucune moyenne d'ensemble, "
    "et ses plafonds regionaux vont de 20 kg N/ha pour le navet en "
    "Ile-de-France a 750 pour la tomate sous abri en Occitanie. Decision S52 "
    "de l'utilisatrice du 9 novembre 2026 : on prend la dose cerealiere en "
    "proxy, soit 0,15 t/ha"
)
FRUIT_VEGETABLES_NITROGEN_CAVEAT = (
    "proxy, non une mesure. Les valeurs par espece que le CTIFL cite "
    "encadrent ce proxy sans le confirmer : 70 kg N/ha pour la mache, 100 "
    "pour la laitue sous abri, dont le prelevement reel n'est que de 50 a 80, "
    "mais jusqu'a 300 de plafond pour la courgette dans trois regions"
)

DEFAULT_PARAMETERS: Mapping[Crop, CropParameters] = {
    Crop.CEREALS: CropParameters(
        yield_t_ha=7.0,
        nitrogen_t_ha=0.15,
        source=CEREALS_YIELD_SOURCE + " ; " + CEREALS_NITROGEN_SOURCE,
        validated="2026-11-09",
    ),
    Crop.FRUIT_VEGETABLES: CropParameters(
        yield_t_ha=20.1,
        nitrogen_t_ha=0.15,
        source=(
            FRUIT_VEGETABLES_YIELD_SOURCE
            + " ; "
            + FRUIT_VEGETABLES_NITROGEN_SOURCE
            + " ; "
            + FRUIT_VEGETABLES_NITROGEN_CAVEAT
        ),
        validated="2026-11-09",
    ),
}


def _number(value: Value | None) -> float | None:
    if value is None or value.status is Status.UNKNOWN:
        return None
    return value.number


@dataclass(frozen=True, slots=True)
class CropsInput:
    """Ce que l'utilisateur renseigne. La surface irriguee est globale."""

    areas: Mapping[Crop, Value | None]
    irrigated_area: Value | None = None


@dataclass(frozen=True, slots=True)
class CropResult:
    crop: Crop
    area_ha: float | None
    production_t: float | None
    nitrogen_t: float | None
    waste_t: float | None
    parameters: CropParameters
    anomalies: tuple[CropAnomaly, ...]
    explanations: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class CropsResult:
    crops: tuple[CropResult, ...]
    total_area_ha: float | None
    irrigated_area_ha: float | None
    irrigation_water_t: float | None
    anomalies: tuple[CropAnomaly, ...]
    explanations: tuple[str, ...]
    destination_production: str = PRODUCTION_DESTINATION

    def by_crop(self, crop: Crop) -> CropResult:
        for result in self.crops:
            if result.crop is crop:
                return result
        raise KeyError(f"culture absente du resultat : {crop}")

    @property
    def total_production_t(self) -> float | None:
        total = 0.0
        for result in self.crops:
            if result.production_t is None:
                return None
            total += result.production_t
        return total

    @property
    def plants_waste_t(self) -> float | None:
        """Pertes a la recolte, a 1 % de la production.

        Rend None des qu'une culture n'est pas calculable : un total partiel
        presente comme complet serait trompeur.
        """
        total = 0.0
        for result in self.crops:
            if result.waste_t is None:
                return None
            total += result.waste_t
        return total

    @property
    def is_coherent(self) -> bool:
        return not self.anomalies and not any(c.anomalies for c in self.crops)


def _compute_crop(
    crop: Crop,
    area: Value | None,
    parameters: CropParameters,
) -> CropResult:
    area_ha = _number(area)
    anomalies: list[CropAnomaly] = []
    explanations: list[str] = []

    if area_ha is None:
        anomalies.append(CropAnomaly.MISSING_AREA)
        explanations.append(
            "surface non renseignee ou inconnue : production non calculable. "
            "Une surface absente n'est pas une surface nulle."
        )
        return CropResult(
            crop=crop,
            area_ha=None,
            production_t=None,
            nitrogen_t=None,
            waste_t=None,
            parameters=parameters,
            anomalies=tuple(anomalies),
            explanations=tuple(explanations),
        )

    if area_ha < 0:
        anomalies.append(CropAnomaly.NEGATIVE_AREA)
        explanations.append("surface negative : valeur conservee et signalee")

    return CropResult(
        crop=crop,
        area_ha=area_ha,
        production_t=area_ha * parameters.yield_t_ha,
        nitrogen_t=area_ha * parameters.nitrogen_t_ha,
        waste_t=area_ha * parameters.yield_t_ha * HARVEST_WASTE_RATE,
        parameters=parameters,
        anomalies=tuple(anomalies),
        explanations=tuple(explanations),
    )


def compute_crop_production(
    input_data: CropsInput,
    parameters: Mapping[Crop, CropParameters] | None = None,
) -> CropsResult:
    """Calcule production, azote et irrigation pour une annee.

    `parameters` permet de substituer des donnees locales documentees aux
    valeurs nationales par defaut, sans toucher au moteur.
    """
    inputs = dict(DEFAULT_PARAMETERS)
    if parameters:
        inputs.update(parameters)

    results = tuple(
        _compute_crop(crop, input_data.areas.get(crop), inputs[crop])
        for crop in Crop
    )

    anomalies: list[CropAnomaly] = []
    explanations: list[str] = []

    known_areas = [r.area_ha for r in results if r.area_ha is not None]
    total_area = (
        sum(known_areas) if len(known_areas) == len(results) else None
    )

    irrigated_area = _number(input_data.irrigated_area)

    if irrigated_area is None:
        anomalies.append(CropAnomaly.MISSING_IRRIGATED_AREA)
        explanations.append(
            "surface irriguee non renseignee : eau d'irrigation non calculable. "
            "Le ratio ne doit pas etre applique a la surface totale."
        )
        water = None
    else:
        if (
            total_area is not None
            and irrigated_area > total_area + TOLERANCE_HA
        ):
            anomalies.append(
                CropAnomaly.IRRIGATED_ABOVE_TOTAL_AREA
            )
            explanations.append(
                f"surface irriguee ({irrigated_area} ha) superieure a la surface "
                f"agricole totale ({total_area} ha) : incoherence signalee, "
                "valeur conservee sans correction"
            )
        water = irrigated_area * IRRIGATION_T_PER_HA_IRRIGATED
        explanations.append(
            f"irrigation calculee sur {irrigated_area} ha irrigues, "
            "et non sur la surface agricole totale"
        )

    explanations.append(
        "production entierement exportee hors du quartier : elle ne reduit pas "
        "les importations alimentaires des habitants"
    )
    explanations.append(
        "pertes a la recolte estimees a 1 % de la production "
        "(SDES, dechets et gaspillage alimentaires en France en 2024)"
    )

    return CropsResult(
        crops=results,
        total_area_ha=total_area,
        irrigated_area_ha=irrigated_area,
        irrigation_water_t=water,
        anomalies=tuple(anomalies),
        explanations=tuple(explanations),
    )
