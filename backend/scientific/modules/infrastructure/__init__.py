"""Module infrastructures : chaussees, parkings, espaces impermeables, rails.

Quatre composants, quatre coefficients, tous documentes dans le classeur
d'origine, et tous concordants avec ses formules actives. Aucun arbitrage n'a ete necessaire ici, contrairement au
module `buildings`.

Le calcul, comme dans le classeur (surfaces en m2, longueur en m) :

    chaussees asphalte     = surface des chaussees (entree n° 29) x 0,36
    parkings asphalte      = surface des parkings (entree n° 30) x 0,144
    espaces impermeables   = leur surface (entree n° 31) x 0,4      (granit)
    rails                  = longueur de voie (entree n° 32) x 60,3/1000 x 4   (acier)
    total                  = somme des quatre

Raisonnements du classeur :

  chaussees   15 cm d'epaisseur x 2,4 de densite de l'asphalte, moyenne
              entre autoroute et petite rue
  parkings    6 cm d'epaisseur x 2,4
  granit      1 x 0,15 m d'epaisseur de pave x 2,7 de densite
  rails       60,3 kg par metre, divise par 1000, multiplie par 4 car il y a
              deux rails par voie et deux voies

Les granulats sous l'enrobe, profil V1 (S88, 13 novembre 2026)

Le classeur ne compte que l'enrobe. Decision V1 : une couche de grave
non traitee (matiere « granulats », noeud `aggregate` du Sankey) sous les
chaussees et sous les parkings, d'apres le guide de Nantes Metropole :

  chaussees   25 cm de grave (couche de fondation, valeur centrale, sol PF2)
  parkings    15 cm de grave (couche de base des chaussees a faible trafic)
  densite     2,24 t/m3 de grave compactee en place (FHWA, tableau 44)

soit 0,56 t/m2 sous les chaussees et 0,336 t/m2 sous les parkings. Duree de
vie : 30 ans, haut de la duree de dimensionnement du guide (20 a 30 ans). En
fin de vie, les granulats suivent les taux de devenir du beton (meme regle
que la meuliere, qui suit le calcaire, S33) mais restent une matiere a part.

Deux limites de perimetre, consignees sans etre comblees.

Le ferroviaire ne compte que **l'acier des rails**. Ni ballast, ni traverses,
ni catenaire, ni quais ne figurent dans le classeur. Le perimetre V1 conserve
les infrastructures ferroviaires fixes, mais il faut savoir qu'elles s'y
reduisent aux rails.

Les durees de vie (entrees n° 35 a 38) ne servent pas aux stocks : elles
n'interviennent que dans les transitions, codees plus tard. Une incoherence
du classeur y est deja reperee : les chaussees, parkings et espaces
impermeables sont annualises avec le taux de maintenance (entree n° 137) et
l'etat d'entretien (entree n° 145), tandis que les rails le sont par un
simple 1 / duree de vie, sans l'un ni l'autre.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType
from typing import Mapping

from ...french_labels import french
from ...profiles import Profile
from ...values import Status, Value


class Component(str, Enum):
    ROADWAY = "roadway"
    PARKING = "parking"
    IMPERVIOUS_SPACE = "impervious_space"
    RAILS = "rails"
    # les granulats sous l'enrobe, profil V1 (S88)
    ROADWAY_AGGREGATE = "roadway_aggregate"
    PARKING_AGGREGATE = "parking_aggregate"


class InfrastructureMaterial(str, Enum):
    ASPHALT = "asphalt"
    GRANITE = "granite"
    STEEL = "steel"
    AGGREGATE = "aggregate"


COMPONENT_MATERIAL: Mapping[Component, InfrastructureMaterial] = MappingProxyType({
    Component.ROADWAY: InfrastructureMaterial.ASPHALT,
    Component.PARKING: InfrastructureMaterial.ASPHALT,
    Component.IMPERVIOUS_SPACE: InfrastructureMaterial.GRANITE,
    Component.RAILS: InfrastructureMaterial.STEEL,
    Component.ROADWAY_AGGREGATE: InfrastructureMaterial.AGGREGATE,
    Component.PARKING_AGGREGATE: InfrastructureMaterial.AGGREGATE,
})


class InfrastructureAnomaly(str, Enum):
    MISSING_DATA = "missing_data"
    NEGATIVE_QUANTITY = "negative_quantity"


@dataclass(frozen=True, slots=True)
class InfrastructureCoefficients:
    roadway_asphalt_t_per_m2: float
    parking_asphalt_t_per_m2: float
    granite_t_per_m2: float
    rails_steel_t_per_m: float
    roadway_aggregate_t_per_m2: float
    parking_aggregate_t_per_m2: float
    source: str


# --- les granulats sous l'enrobe : S88, 13 novembre 2026 ------------------
ROADWAY_AGGREGATE_THICKNESS_M = 0.25
PARKING_AGGREGATE_THICKNESS_M = 0.15
AGGREGATE_THICKNESS_SOURCE = (
    "Nantes Metropole, « Structures et revetements de voirie -- Guide "
    "technique » (2006, mis a jour en 2012), § 5-2.1 : couche de base en GNT "
    "de 15 cm pour les chaussees a faible trafic ; couche de fondation en "
    "GNT B de 15 cm sur PF3, 25 cm sur PF2, 45 cm sur PF1. Chaussees : 25 cm "
    "(couche de fondation, valeur centrale) ; parkings : 15 cm (couche de "
    "base). Decision S88, 13 novembre 2026"
)
# Moyenne des trois masses volumiques mesurees en place sur une couche de base
# en grave non traitee (dolomie concassee) : 133,7, 143,9 et 142,6 lb/ft3,
# soit 2,14, 2,31 et 2,28 t/m3, moyenne 2,244 t/m3, arrondie a 2,24.
UNBOUND_GRAVEL_DENSITY_T_PER_M3 = 2.24
UNBOUND_GRAVEL_DENSITY_SOURCE = (
    "FHWA, « Inverted Pavements Synthesis », rapport FHWA-HIF-24-023, "
    "fevrier 2024, tableau 44 (d'apres Qamhia, 2019) : masse volumique "
    "moyenne en place de la couche de base en grave non traitee des sections "
    "C3S2, C3S3 et C3S4 (133,7 ; 143,9 ; 142,6 lb/ft3), soit 2,24 t/m3 ; "
    "https://www.fhwa.dot.gov/pavement/pubs/hif24023.pdf ; decision S88, "
    "13 novembre 2026"
)
UNBOUND_GRAVEL_DENSITY_CAVEAT = (
    "mesures americaines sur une grave de dolomie (Illinois) : aucun guide "
    "francais consulte (Setra 2004, NF EN 13285, guide GNT de Nice Cote "
    "d'Azur) ne chiffre la masse volumique d'une GNT compactee, qui se mesure "
    "chantier par chantier ; la densite seche maximale Proctor du meme "
    "materiau vaut 2,11 t/m3"
)
AGGREGATE_LIFETIME_YEARS = 30.0
AGGREGATE_LIFETIME_SOURCE = (
    "Nantes Metropole, guide technique de voirie (2006, 2012) : duree de "
    "dimensionnement des chaussees de 20 a 30 ans ; haut de la fourchette "
    "retenu, decision S88, 13 novembre 2026"
)
AGGREGATE_LIFETIME_CAVEAT = (
    "duree de dimensionnement de la chaussee, appliquee a la grave : en "
    "pratique, l'assise dure souvent plus longtemps que l'enrobe, renouvele "
    "seul ; la duree retenue pese lourd sur les flux annuels"
)


# 60,3 kg par metre lineaire de rail, quatre rails : deux par voie, deux voies.
_RAILS_STEEL = (60.3 / 1000) * 4

_WORKBOOK_COEFFICIENTS = dict(
    roadway_asphalt_t_per_m2=0.36,
    parking_asphalt_t_per_m2=0.144,
    granite_t_per_m2=0.4,
    rails_steel_t_per_m=_RAILS_STEEL,
)

COEFFICIENTS: dict[Profile, InfrastructureCoefficients] = {
    Profile.V1: InfrastructureCoefficients(
        **_WORKBOOK_COEFFICIENTS,
        roadway_aggregate_t_per_m2=(
            ROADWAY_AGGREGATE_THICKNESS_M * UNBOUND_GRAVEL_DENSITY_T_PER_M3
        ),
        parking_aggregate_t_per_m2=(
            PARKING_AGGREGATE_THICKNESS_M * UNBOUND_GRAVEL_DENSITY_T_PER_M3
        ),
        source=(
            "enrobe, granit et rails repris a l'identique du classeur, qui "
            "les documente avec leur "
            "raisonnement ; aucun ecart entre documentation et formule "
            "active. Granulats sous l'enrobe : profil V1, decision S88 "
            "(epaisseurs du guide de Nantes Metropole, masse volumique FHWA)"
        ),
    ),
}


def _number(value: Value | None) -> float | None:
    if value is None or value.status is Status.UNKNOWN:
        return None
    return value.number


@dataclass(frozen=True, slots=True)
class InfrastructureInput:
    """Trois surfaces en metres carres, une longueur en metres."""

    roadways_m2: Value | None = None
    parkings_m2: Value | None = None
    impervious_spaces_m2: Value | None = None
    rails_length_m: Value | None = None


@dataclass(frozen=True, slots=True)
class InfrastructureResult:
    profile: Profile
    stocks_t: Mapping[Component, float | None]
    total_t: float | None
    coefficients: InfrastructureCoefficients
    anomalies: tuple[InfrastructureAnomaly, ...] = ()
    explanations: tuple[str, ...] = ()

    def stock(self, component: Component) -> float | None:
        return self.stocks_t.get(component)

    def by_material(self) -> Mapping[InfrastructureMaterial, float | None]:
        """Regroupe les composants par matiere.

        Rend None pour une matiere des qu'un de ses composants manque :
        l'asphalte des chaussees et celui des parkings ne se totalisent que
        si les deux sont connus.
        """
        totals: dict[InfrastructureMaterial, float | None] = {}
        for component, stock in self.stocks_t.items():
            material = COMPONENT_MATERIAL[component]
            if material not in totals:
                totals[material] = 0.0
            if stock is None or totals[material] is None:
                totals[material] = None
            else:
                totals[material] += stock
        return MappingProxyType(totals)


def compute_infrastructure(
    input_data: InfrastructureInput,
    profile: Profile,
) -> InfrastructureResult:
    """Calcule les stocks de materiaux des infrastructures fixes.

    `profile` est obligatoire, sans valeur par defaut.
    """
    k = COEFFICIENTS[profile]

    quantities = {
        Component.ROADWAY: (_number(input_data.roadways_m2), k.roadway_asphalt_t_per_m2),
        Component.PARKING: (_number(input_data.parkings_m2), k.parking_asphalt_t_per_m2),
        Component.IMPERVIOUS_SPACE: (
            _number(input_data.impervious_spaces_m2),
            k.granite_t_per_m2,
        ),
        Component.RAILS: (_number(input_data.rails_length_m), k.rails_steel_t_per_m),
        # la grave sous l'enrobe, sur les memes surfaces (S88)
        Component.ROADWAY_AGGREGATE: (
            _number(input_data.roadways_m2), k.roadway_aggregate_t_per_m2
        ),
        Component.PARKING_AGGREGATE: (
            _number(input_data.parkings_m2), k.parking_aggregate_t_per_m2
        ),
    }

    anomalies: list[InfrastructureAnomaly] = []
    explanations: list[str] = []
    stocks: dict[Component, float | None] = {}

    for component, (quantity, coefficient) in quantities.items():
        if quantity is None:
            anomalies.append(InfrastructureAnomaly.MISSING_DATA)
            explanations.append(
                f"{french(component)} : quantite non renseignee, "
                "stock non calculable"
            )
            stocks[component] = None
            continue
        if quantity < 0:
            anomalies.append(InfrastructureAnomaly.NEGATIVE_QUANTITY)
            explanations.append(
                f"{french(component)} : quantite negative, conservee et signalee"
            )
        stocks[component] = quantity * coefficient

    total = (
        None
        if any(s is None for s in stocks.values())
        else sum(s for s in stocks.values() if s is not None)
    )

    explanations.append(
        "ces quantites sont des STOCKS de materiaux, pas des flux annuels"
    )
    explanations.append(
        "le ferroviaire se reduit a l'acier des rails : ni ballast, ni "
        "traverses, ni catenaire ne figurent dans le classeur"
    )

    return InfrastructureResult(
        profile=profile,
        stocks_t=MappingProxyType(stocks),
        total_t=total,
        coefficients=k,
        anomalies=tuple(anomalies),
        explanations=tuple(explanations),
    )
