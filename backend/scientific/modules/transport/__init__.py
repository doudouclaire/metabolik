"""Module transports : les vehicules presents dans le quartier.

Trois flottes, onze postes. Chaque poste est le produit d'une masse unitaire
par un effectif de vehicules.

Le calcul du classeur, flotte par flotte :

    voitures particulieres   acier, plastique, aluminium, caoutchouc
    bus                      acier, plastique, aluminium, caoutchouc
    trains                   acier, plastique, aluminium

Chaque flotte est la somme de ses postes, et le total des transports la somme
des trois flottes. Par exemple, l'acier des voitures est la masse d'acier par
voiture (entree n° 102, en kg) divisee par 1000 et multipliee par le nombre de
voitures (entree n° 101).

**Attention aux unites, c'est un piege du classeur.** Les masses unitaires des
voitures sont en **kilogrammes par vehicule**, donc divisees par mille. Celles
des bus et des trains sont en **tonnes par vehicule**, et ne le sont pas. Les
libelles le disent, mais rien dans la structure ne l'impose : chaque poste
porte donc ici son unite, et un controle verifie la coherence.

Les trains n'ont **pas de poste caoutchouc**, alors que la documentation du
classeur en decrit un. Le classeur ne l'a jamais ecrit, et son total du
caoutchouc le confirme : il n'additionne que les voitures et les bus. Ce module ne l'invente pas.

L'annualisation passe par la piece commune `transitions`, en regime **sans
transition** : un simple `1/duree de vie`, sans taux de maintenance ni etat
d'entretien. C'est bien ce que fait le classeur pour les vehicules, et cela se
defend — un vehicule n'est pas un parc bati que l'on entretient.

    flux annuel   = stock / duree de vie
    stock restant = stock x (1 - 1/duree de vie)

**Decision de l'utilisatrice, et son motif.** Le profil V1 ne retient que les
**voitures particulieres**. Les bus et les trains ne font que passer dans un
quartier : ils ne lui sont pas attaches. Les infrastructures fixes, elles,
restent — chaussees, parkings et rails sont dans le sol, et le module
`infrastructure` les porte. Les voitures particulieres sont associees aux
logements du quartier, donc conservees.

Le **caoutchouc reste dans la nomenclature**, alimente par les seuls pneus de
voiture. Ce n'est pas une regle supplementaire mais la consequence du retrait
des bus : les trains n'en avaient deja pas.

L'enjeu est considerable. A Noisy Champ, bus et trains pesent 35 405,4 t, soit
**90,9 % du stock de transport** et 6,7 % du metabolisme total du classeur.

Deux effectifs du classeur portent un calcul non documente dans leur champ de
saisie : 1 398 + 1 002 pour les voitures (entree n° 101) et 2/3 x 183 pour les
trains (entree n° 117), dont le facteur deux tiers reste inexplique.

A **Republique**, le nombre de trains (entree n° 117) est enregistre comme **inconnu**
avec un zero dans le classeur. Le profil V1 refuserait de calculer, mais la
question ne se pose pas puisqu'il ne compte pas les trains.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Mapping

from ...french_labels import french
from ...profiles import Profile
from ...transitions import Regime, annualize
from ...values import Status, Value

TOLERANCE = 1e-9


class Fleet(str, Enum):
    CARS = "cars"
    BUS = "bus"
    TRAINS = "trains"


class TransportMaterial(str, Enum):
    STEEL = "steel"
    PLASTIC = "plastic"
    ALUMINUM = "aluminum"
    RUBBER = "rubber"


class Unit(str, Enum):
    """L'unite de la masse unitaire, qui change d'une flotte a l'autre."""

    KILOGRAM_PER_VEHICLE = "kg/vehicle"
    TONNE_PER_VEHICLE = "t/vehicle"

    @property
    def factor_to_tonne(self) -> float:
        return 0.001 if self is Unit.KILOGRAM_PER_VEHICLE else 1.0


class TransportAnomaly(str, Enum):
    MISSING_HEADCOUNT = "missing_headcount"
    NEGATIVE_HEADCOUNT = "negative_headcount"
    MISSING_UNIT_MASS = "missing_unit_mass"
    NEGATIVE_UNIT_MASS = "negative_unit_mass"
    MISSING_LIFETIME = "missing_lifetime"
    INVALID_LIFETIME = "invalid_lifetime"
    OUTSIDE_V1_PROFILE = "outside_v1_profile"


@dataclass(frozen=True, slots=True)
class FleetDefinition:
    """Une flotte, et les entrees de son effectif et de sa duree de vie."""

    fleet: Fleet
    label: str
    headcount_row: int
    lifetime_row: int
    unit: Unit

    @property
    def unit_name(self) -> str:
        return french(self.unit)


FLEETS: tuple[FleetDefinition, ...] = (
    FleetDefinition(
        Fleet.CARS,
        "voitures particulieres",
        headcount_row=101,
        lifetime_row=106,
        unit=Unit.KILOGRAM_PER_VEHICLE,
    ),
    FleetDefinition(
        Fleet.BUS,
        "bus",
        headcount_row=109,
        lifetime_row=114,
        unit=Unit.TONNE_PER_VEHICLE,
    ),
    FleetDefinition(
        Fleet.TRAINS,
        "trains et metros",
        headcount_row=117,
        lifetime_row=121,
        unit=Unit.TONNE_PER_VEHICLE,
    ),
)

BY_FLEET: Mapping[Fleet, FleetDefinition] = {f.fleet: f for f in FLEETS}



@dataclass(frozen=True, slots=True)
class ItemDefinition:
    """Une matiere d'une flotte, et l'entree de sa masse unitaire."""

    fleet: Fleet
    material: TransportMaterial
    unit_mass_row: int

    @property
    def material_aggregate(self) -> str:
        """La matiere de stock sous laquelle le classeur additionne le poste."""
        return self.material.value

    @property
    def key(self) -> str:
        return f"{self.fleet.value}_{self.material.value}"


# Les onze postes, dans l'ordre du classeur. `material_aggregate` donne la
# matiere de stock ou le poste est additionne.
ITEMS: tuple[ItemDefinition, ...] = (
    # --- voitures particulieres, masses en kg ---
    ItemDefinition(
        Fleet.CARS, TransportMaterial.STEEL, 102
    ),
    ItemDefinition(
        Fleet.CARS, TransportMaterial.PLASTIC, 103
    ),
    ItemDefinition(
        Fleet.CARS, TransportMaterial.ALUMINUM, 104
    ),
    ItemDefinition(
        Fleet.CARS, TransportMaterial.RUBBER, 105
    ),
    # --- bus, masses en tonnes ---
    ItemDefinition(Fleet.BUS, TransportMaterial.STEEL, 110),
    ItemDefinition(
        Fleet.BUS, TransportMaterial.PLASTIC, 111
    ),
    ItemDefinition(
        Fleet.BUS, TransportMaterial.ALUMINUM, 112
    ),
    ItemDefinition(
        Fleet.BUS, TransportMaterial.RUBBER, 113
    ),
    # --- trains et metros, masses en tonnes, sans caoutchouc ---
    ItemDefinition(
        Fleet.TRAINS, TransportMaterial.STEEL, 118
    ),
    ItemDefinition(
        Fleet.TRAINS, TransportMaterial.PLASTIC, 119
    ),
    ItemDefinition(
        Fleet.TRAINS, TransportMaterial.ALUMINUM, 120
    ),
)

BY_KEY: Mapping[str, ItemDefinition] = {p.key: p for p in ITEMS}


# Decision du 8 novembre 2026. Les bus et les trains ne font que passer dans
# un quartier ; les voitures particulieres sont associees a ses logements. Les
# infrastructures fixes restent, elles, et relevent du module infrastructure.
PROFILE_FLEETS: Mapping[Profile, tuple[Fleet, ...]] = {
    Profile.V1: (Fleet.CARS,),
}

V1_REMOVAL_REASON = (
    "bus et trains retires du profil V1 : ils ne font que traverser le "
    "quartier et ne lui sont pas attaches, contrairement aux voitures "
    "particulieres, associees aux logements. Les infrastructures fixes — "
    "chaussees, parkings, rails — restent comptees par le module "
    "infrastructure."
)


def _number(value: Value | None) -> float | None:
    if value is None or value.status is Status.UNKNOWN:
        return None
    return value.number


def _read(input_data: TransportInput, row: int) -> float | None:
    """Lit une entree. Une donnee inconnue rend le calcul non calculable."""
    value = input_data.value(row)
    if value is None:
        return None
    return _number(value)


@dataclass(frozen=True, slots=True)
class TransportInput:
    """Les dix-sept entrees de la section TRANSPORT.

    Les cles sont les numeros d'entree : trois
    effectifs, onze masses unitaires, trois durees de vie.
    """

    entries: Mapping[int, Value | None] | None = None

    def value(self, row: int) -> Value | None:
        if self.entries is None:
            return None
        return self.entries.get(row)


@dataclass(frozen=True, slots=True)
class ItemResult:
    definition: ItemDefinition
    unit_mass: float | None
    headcount: float | None
    stock_t: float | None
    annual_flow_t: float | None
    remaining_stock_t: float | None
    selected: bool
    anomalies: tuple[TransportAnomaly, ...] = ()
    explanations: tuple[str, ...] = ()

    @property
    def key(self) -> str:
        return self.definition.key

    @property
    def closed_balance(self) -> bool | None:
        if (
            self.stock_t is None
            or self.annual_flow_t is None
            or self.remaining_stock_t is None
        ):
            return None
        return abs(self.stock_t - (self.annual_flow_t + self.remaining_stock_t)) < 1e-6


@dataclass(frozen=True, slots=True)
class TransportResult:
    profile: Profile
    items: tuple[ItemResult, ...]
    selected_fleets: tuple[Fleet, ...]
    anomalies: tuple[TransportAnomaly, ...] = ()
    explanations: tuple[str, ...] = ()

    def item(self, key: str) -> ItemResult:
        for result in self.items:
            if result.key == key:
                return result
        raise KeyError(f"poste absent du resultat : {key}")

    def by_fleet(self, fleet: Fleet) -> tuple[ItemResult, ...]:
        return tuple(r for r in self.items if r.definition.fleet is fleet)

    @staticmethod
    def _sum(values) -> float | None:
        total = 0.0
        for value in values:
            if value is None:
                return None
            total += value
        return total

    def fleet_stock_t(self, fleet: Fleet) -> float | None:
        """None si la flotte n'est pas retenue par le profil : elle n'est pas
        nulle, elle est hors perimetre. Utiliser `selected_fleets` pour le
        savoir."""
        return self._sum(r.stock_t for r in self.by_fleet(fleet))

    @property
    def stock_total_t(self) -> float | None:
        return self._sum(r.stock_t for r in self.items if r.selected)

    @property
    def total_annual_flow_t(self) -> float | None:
        return self._sum(r.annual_flow_t for r in self.items if r.selected)

    @property
    def total_remaining_stock_t(self) -> float | None:
        return self._sum(r.remaining_stock_t for r in self.items if r.selected)

    def stock_by_material_t(self) -> dict[TransportMaterial, float | None]:
        totals: dict[TransportMaterial, float | None] = {}
        for result in self.items:
            if not result.selected:
                continue
            material = result.definition.material
            if material not in totals:
                totals[material] = 0.0
            if totals[material] is None or result.stock_t is None:
                totals[material] = None
            else:
                totals[material] += result.stock_t
        return totals

    @property
    def closed_balance(self) -> bool | None:
        if self.stock_total_t is None or self.total_annual_flow_t is None:
            return None
        if self.total_remaining_stock_t is None:
            return None
        gap = self.stock_total_t - (
            self.total_annual_flow_t + self.total_remaining_stock_t
        )
        return abs(gap) < 1e-6


def _compute_item(
    definition: ItemDefinition,
    input_data: TransportInput,
    profile: Profile,
) -> ItemResult:
    fleet = BY_FLEET[definition.fleet]
    selected = definition.fleet in PROFILE_FLEETS[profile]

    anomalies: list[TransportAnomaly] = []
    explanations: list[str] = []

    mass = _read(input_data, definition.unit_mass_row)
    headcount = _read(input_data, fleet.headcount_row)
    duration = _read(input_data, fleet.lifetime_row)

    if not selected:
        if headcount is not None and headcount != 0:
            anomalies.append(TransportAnomaly.OUTSIDE_V1_PROFILE)
            explanations.append(
                f"{fleet.label} : {headcount:g} vehicules renseignes, mais "
                f"cette flotte n'est pas retenue par le profil {french(profile)}. "
                + V1_REMOVAL_REASON
            )
        return ItemResult(
            definition=definition,
            unit_mass=mass,
            headcount=headcount,
            stock_t=None,
            annual_flow_t=None,
            remaining_stock_t=None,
            selected=False,
            anomalies=tuple(anomalies),
            explanations=tuple(explanations),
        )

    if mass is None:
        anomalies.append(TransportAnomaly.MISSING_UNIT_MASS)
        explanations.append(
            f"masse unitaire (entree n° {definition.unit_mass_row}) non "
            "renseignee : stock non calculable. Une masse absente n'est pas "
            "une masse nulle."
        )
    elif mass < 0:
        anomalies.append(TransportAnomaly.NEGATIVE_UNIT_MASS)
        explanations.append("masse unitaire negative : conservee et signalee")

    if headcount is None:
        anomalies.append(TransportAnomaly.MISSING_HEADCOUNT)
        explanations.append(
            f"effectif (entree n° {fleet.headcount_row}) non renseigne : "
            f"stock de {fleet.label} non calculable"
        )
    elif headcount < 0:
        anomalies.append(TransportAnomaly.NEGATIVE_HEADCOUNT)
        explanations.append("effectif negatif : conserve et signale")

    stock = (
        None
        if (mass is None or headcount is None)
        else mass * fleet.unit.factor_to_tonne * headcount
    )

    if duration is None:
        anomalies.append(TransportAnomaly.MISSING_LIFETIME)
        explanations.append(
            f"duree de vie (entree n° {fleet.lifetime_row}) non "
            "renseignee : renouvellement non calculable"
        )
    elif duration <= 0:
        anomalies.append(TransportAnomaly.INVALID_LIFETIME)
        explanations.append(
            f"duree de vie de {duration} ans : l'annualisation serait une "
            "division par zero ou par un nombre negatif. Non calculable, et "
            "surtout pas zero."
        )

    # L'annualisation passe par la piece commune, en regime sans transition :
    # un vehicule n'est pas un parc bati que l'on entretient.
    annualization = annualize(
        stock_t=stock,
        lifetime_years=duration,
        rate=None,
        regime=Regime.NO_TRANSITION,
    )

    explanations.append(
        f"{fleet.label} : masse unitaire en {fleet.unit_name}"
    )

    return ItemResult(
        definition=definition,
        unit_mass=mass,
        headcount=headcount,
        stock_t=stock,
        annual_flow_t=annualization.annual_flow_t,
        remaining_stock_t=annualization.remaining_stock_t,
        selected=True,
        anomalies=tuple(anomalies),
        explanations=tuple(explanations),
    )


def compute_transport(
    input_data: TransportInput, profile: Profile
) -> TransportResult:
    """Calcule les stocks et flux annuels des flottes retenues par le profil.

    `profile` est obligatoire et sans valeur par defaut. Il decide ici des
    flottes comptees : les seules voitures particulieres en V1.
    """
    if not isinstance(profile, Profile):
        raise ValueError(
            f"profil inconnu : {profile!r}. Le profil doit etre explicite."
        )

    items = tuple(_compute_item(p, input_data, profile) for p in ITEMS)
    selected = PROFILE_FLEETS[profile]

    anomalies: list[TransportAnomaly] = []
    for result in items:
        for anomaly in result.anomalies:
            if anomaly not in anomalies:
                anomalies.append(anomaly)

    explanations: list[str] = [
        "les masses unitaires des voitures sont en kilogrammes, celles des bus "
        "et des trains en tonnes : c'est un piege du classeur, et chaque poste "
        "porte son unite",
        "annualisation en regime sans transition, par un simple 1/duree de vie : "
        "un vehicule n'est pas un parc bati que l'on entretient",
        "les trains n'ont pas de poste caoutchouc, bien que la documentation "
        "du classeur en decrive un : le classeur ne l'a jamais "
        "ecrit et ce module ne l'invente pas",
    ]

    if set(selected) != set(Fleet):
        missing = tuple(french(f) for f in Fleet if f not in selected)
        explanations.append(
            f"profil {french(profile)} : flottes retenues "
            f"{tuple(french(f) for f in selected)}, retirees {missing}. "
            + V1_REMOVAL_REASON
        )
        explanations.append(
            "le caoutchouc reste dans la nomenclature, alimente par les seuls "
            "pneus de voiture : consequence du retrait des bus, les trains "
            "n'en ayant deja pas"
        )

    return TransportResult(
        profile=profile,
        items=items,
        selected_fleets=selected,
        anomalies=tuple(anomalies),
        explanations=tuple(explanations),
    )
