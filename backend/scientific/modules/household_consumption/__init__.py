"""Module consommation des habitants : ce que les menages font entrer et sortir.

Dix-huit postes repartis en six groupes. Chaque poste est le produit d'un ratio
par capita (ou par menage) et de la population du quartier.

    masse (t) = ratio (kg par personne) / 1000 x nombre d'habitants

Les six groupes, et leurs postes :

    alimentation et boisson   vegetal, animal, eau de boisson
    emballages                plastique, papier, verre
    mobilier                  plastique, bois
    produits courants         plastique, papier, verre
    habillement               vegetal, animal, plastique, autres
    electromenager            acier, plastique, aluminium

Chaque groupe est la somme de ses postes. Par exemple, l'alimentation vegetale
est le ratio de l'entree n° 63, en kilogrammes par habitant, divise par 1000
et multiplie par le nombre d'habitants (entree n° 3).

**Deux points demandent votre attention.**

Premier point : l'electromenager est compte **par menage**, pas par habitant.
Ses trois postes multiplient par le nombre de menages (entree n° 4), tandis
que les quinze autres postes multiplient par le nombre d'habitants (entree
n° 3). Ce n'est pas une erreur du classeur : un lave-linge equipe un
logement, pas une personne. Mais cela rend le module dependant de deux
donnees de population, et un quartier ou seul le nombre d'habitants serait
renseigne ne pourrait pas calculer son electromenager.

Second point : le total « secteur residentiel » du classeur **n'est pas le
total de ce module**. Il additionne les six groupes et le stock de materiaux
des batiments residentiels : c'est un total de secteur, batiments compris, et
non un total de consommation. Le classeur en est conscient : il calcule
precisement la part de la consommation dans ce total, soit 3,48 % a Noisy
Champ. Ce module expose `total_mass_t`, qui est la somme des six groupes
**sans** les batiments ; reconstituer le total du secteur est le travail de la
couche d'agregation.

Deux regimes de renouvellement, et c'est le classeur qui les distingue.

Les postes **annuels** sont consommes dans l'annee : alimentation, boisson et
emballages. Ils ne portent aucune duree de vie et ne laissent aucun stock
residuel. Le classeur reporte tels quels en flux les emballages et l'eau,
sans contrepartie en stock restant.

Les postes **amortis** sont des stocks renouveles selon une duree de vie :
mobilier 20 ans, plastique des produits courants 6 ans, papier et verre
2 ans, habillement 5 ans, electromenager 12 ans. Le classeur en tire deux
grandeurs, comme pour la vegetation :

    flux annuel   = masse / duree de vie
    stock restant = masse x (1 - 1 / duree de vie)

L'alimentation a un traitement propre. Le taux de gaspillage (entree n° 66),
de 30 %, partage l'alimentation vegetale et animale en deux :

    dechet organique    = taux de gaspillage x (vegetal + animal)
    part non gaspillee  = (1 - taux de gaspillage) x (vegetal + animal)

Le classeur range la part non gaspillee dans sa colonne de stock restant, ce qui est
discutable sur le plan physique : la nourriture mangee n'est pas un stock qui
demeure dans le quartier. Le calcul est reproduit a l'identique, et la
reserve est consignee ici.

Le profil ne modifie pas le calcul : les vingt-cinq valeurs de la section
ACTIVITIES AND GOODS sont des **entrees utilisateur**, pas des coefficients
internes au moteur. Il choisit en revanche le jeu de ratios de reference
propose quand le quartier n'a pas de donnee locale, et les deux jeux
divergent sur les trois lignes d'alimentation.

Les vingt-cinq valeurs du classeur **sont sourcees**, a une exception pres :
la source et le mode de calcul de chacune figurent dans le classeur
d'origine, et sont reportes dans le fichier de reference
des statuts. Seul le taux de gaspillage alimentaire (entree n° 66) n'a ni source ni
commentaire. Les trois lignes revues en V1 le sont pour une question de
perimetre et de qualite de source, non d'absence.

La nomenclature alimentaire ne connait que trois origines, **vegetal, animal
et boisson** (decision du 8 novembre 2026). Les 35 litres de vin publies par
le ministere rejoignent donc l'eau dans la boisson, a raison d'un kilogramme
par litre : le profil V1 porte la boisson a 582,5 kg par habitant et par an,
contre 547,5 dans le classeur.

Trois choix methodologiques ont ete confirmes le 8 novembre 2026.

Le **nombre de menages est une donnee obligatoire** de l'interface. Il n'est
pas deductible du nombre d'habitants, et sans lui l'electromenager n'est pas
calculable.

Seule la consommation des **residents** est comptee. Celle des personnes qui
viennent travailler, se restaurer ou faire des courses dans le quartier sans
y habiter ne l'est pas : les ratios sont des moyennes annuelles par personne,
prises dans leur ensemble, et les compter aussi aux lieux de passage
reviendrait a compter plusieurs fois la meme consommation.

La **part non gaspillee de l'alimentation est rangee parmi les stocks
restants**, afin que le Sankey presente autant de matiere sortante
qu'entrante. La nourriture mangee ne demeure pas physiquement dans le
quartier ; c'est une convention de bouclage du diagramme, et non une
affirmation sur le devenir de la matiere.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from ...french_labels import french
from ...profiles import Profile
from ...values import Status, Value, estimated

from .items import *  # noqa: F401,F403
from .ratios import *  # noqa: F401,F403
from .ratios import _workbook_ratios, _ratios_v1  # noqa: F401


def _number(value: Value | None) -> float | None:
    if value is None or value.status is Status.UNKNOWN:
        return None
    return value.number


@dataclass(frozen=True, slots=True)
class ConsumptionInput:
    """Les vingt-cinq entrees de la section ACTIVITIES AND GOODS, plus la
    population. Les cles sont les numeros d'entree.
    """

    number_of_residents: Value | None = None
    number_of_households: Value | None = None
    ratios: Mapping[int, Value | None] | None = None
    # Les postes nouveaux en V1 n'ont pas d'entree dans le classeur : leurs ratios
    # sont reperes par la cle du poste.
    ratios_v1: Mapping[str, Value | None] | None = None

    def ratio(self, row: int) -> Value | None:
        if self.ratios is None:
            return None
        return self.ratios.get(row)

    def ratio_v1(self, key: str) -> Value | None:
        if self.ratios_v1 is None:
            return None
        return self.ratios_v1.get(key)


def input_from_reference_ratios(
    number_of_residents: Value,
    number_of_households: Value,
    profile: Profile,
    overrides: Mapping[int, Value] | None = None,
) -> ConsumptionInput:
    """Une saisie construite sur les ratios de reference, faute de donnee locale.

    Les valeurs produites sont **estimees**, jamais declarees : elles ne
    viennent pas d'un releve sur le quartier. Chacune porte sa source, son
    annee et ses reserves. Cette fonction doit etre appelee explicitement ;
    le moteur ne substitue jamais ces ratios de lui-meme.

    `overrides` : les lignes dont l'appelant remplace EXPLICITEMENT le ratio de reference par sa
    propre valeur (S91 : le visiteur de l'interface peut modifier toute valeur). Sans elles, le
    comportement est inchange.
    """
    inputs = REFERENCE_RATIOS[profile]
    new = (
        {
            key: estimated(
                ratio.value,
                estimation_method=(
                    f"ratio de reference du profil {french(profile)}, {ratio.year}"
                    + "".join(f" ; {r}" for r in ratio.caveats)
                ),
                source=ratio.source,
                unit=ratio.unit,
            )
            for key, ratio in NEW_V1_RATIOS.items()
        }
    )
    return ConsumptionInput(
        number_of_residents=number_of_residents,
        number_of_households=number_of_households,
        ratios_v1=new,
        ratios={
            row: (overrides[row] if overrides and row in overrides else estimated(
                ratio.value,
                estimation_method=(
                    f"ratio de reference du profil {french(profile)}, {ratio.year}"
                    + ("".join(f" ; {r}" for r in ratio.caveats))
                ),
                source=ratio.source,
                unit=ratio.unit,
            ))
            for row, ratio in inputs.items()
        },
    )


@dataclass(frozen=True, slots=True)
class ItemResult:
    definition: ItemDefinition
    ratio_kg: float | None
    headcount: float | None
    mass_t: float | None
    lifetime_years: float | None
    annual_flow_t: float | None
    remaining_stock_t: float | None
    selected: bool = True
    anomalies: tuple[ConsumptionAnomaly, ...] = ()
    explanations: tuple[str, ...] = ()

    @property
    def key(self) -> str:
        return self.definition.key


@dataclass(frozen=True, slots=True)
class ConsumptionResult:
    profile: Profile
    number_of_residents: float | None
    number_of_households: float | None
    items: tuple[ItemResult, ...]
    food_wastage_rate: float | None
    organic_waste_t: float | None
    not_wasted_feed_t: float | None
    anomalies: tuple[ConsumptionAnomaly, ...] = ()
    explanations: tuple[str, ...] = ()

    def item(self, key: str) -> ItemResult:
        for result in self.items:
            if result.key == key:
                return result
        raise KeyError(f"poste absent du resultat : {key}")

    def by_group(self, group: Group) -> tuple[ItemResult, ...]:
        return tuple(r for r in self.items if r.definition.group is group)

    @staticmethod
    def _sum(values) -> float | None:
        """Un total partiel n'est pas un total : une inconnue le rend inconnu."""
        total = 0.0
        for value in values:
            if value is None:
                return None
            total += value
        return total

    def by_selected_group(self, group: Group) -> tuple[ItemResult, ...]:
        return tuple(r for r in self.by_group(group) if r.selected)

    def group_mass_t(self, group: Group) -> float | None:
        """Ne somme que les postes retenus par le profil.

        Un poste hors profil n'est pas nul : il n'existe pas dans ce profil.
        """
        return self._sum(r.mass_t for r in self.by_selected_group(group))

    @property
    def total_mass_t(self) -> float | None:
        """La somme des six groupes, SANS le stock des batiments.

        Ce n'est volontairement pas le total « secteur residentiel » du
        classeur, qui y ajoute le stock des batiments residentiels.
        """
        return self._sum(r.mass_t for r in self.items if r.selected)

    def residential_sector_t(self, buildings_stock_t: float | None) -> float | None:
        """Reconstitue le total « secteur residentiel » du classeur, batiments compris.

        A n'appeler que par la couche d'agregation, qui connait les batiments.
        """
        return self._sum((self.total_mass_t, buildings_stock_t))

    def consumption_share(self, buildings_stock_t: float | None) -> float | None:
        """La part de la consommation dans le total « secteur residentiel »."""
        total = self.residential_sector_t(buildings_stock_t)
        if total is None or self.total_mass_t is None or total == 0:
            return None
        return self.total_mass_t / total

    @property
    def total_annual_flow_t(self) -> float | None:
        return self._sum(r.annual_flow_t for r in self.items if r.selected)

    @property
    def total_remaining_stock_t(self) -> float | None:
        """Les postes annuels ne laissent rien : leur contribution est nulle."""
        return self._sum(
            0.0 if r.definition.regime is ConsumptionRegime.ANNUAL else r.remaining_stock_t
            for r in self.items
            if r.selected
        )

    def mass_by_material_t(self) -> dict[ConsumptionMaterial, float | None]:
        totals: dict[ConsumptionMaterial, float | None] = {}
        for result in self.items:
            if not result.selected:
                continue
            material = result.definition.material
            if material not in totals:
                totals[material] = 0.0
            if totals[material] is None or result.mass_t is None:
                totals[material] = None
            else:
                totals[material] += result.mass_t
        return totals

    @property
    def coherent_amortized_items_balance(self) -> bool | None:
        """Pour chaque poste amorti : flux + restant doit redonner la masse."""
        for result in self.items:
            if not result.selected:
                continue
            if result.definition.regime is not ConsumptionRegime.AMORTIZED:
                continue
            if (
                result.mass_t is None
                or result.annual_flow_t is None
                or result.remaining_stock_t is None
            ):
                return None
            gap = result.mass_t - (
                result.annual_flow_t + result.remaining_stock_t
            )
            if abs(gap) > 1e-6:
                return False
        return True

    @property
    def coherent_food_balance(self) -> bool | None:
        """Dechet + part non gaspillee doit redonner l'alimentation solide."""
        if self.organic_waste_t is None or self.not_wasted_feed_t is None:
            return None
        solid = self._sum(
            (
                self.item("alimentation_vegetale").mass_t,
                self.item("alimentation_animale").mass_t,
            )
        )
        if solid is None:
            return None
        gap = solid - (self.organic_waste_t + self.not_wasted_feed_t)
        return abs(gap) < 1e-6


def _compute_item(
    definition: ItemDefinition,
    input_data: ConsumptionInput,
    residents: float | None,
    households: float | None,
) -> ItemResult:
    anomalies: list[ConsumptionAnomaly] = []
    explanations: list[str] = []

    headcount = residents if definition.base is Base.RESIDENT else households
    if headcount is None:
        anomalies.append(ConsumptionAnomaly.MISSING_POPULATION)
        explanations.append(
            f"nombre de {french(definition.base)}s non renseigne : masse non "
            "calculable. Une population absente n'est pas une population nulle."
        )

    marker = (
        f"de l'entree n° {definition.ratio_row}"
        if definition.ratio_row is not None
        else f"poste V1 « {definition.key} »"
    )
    ratio = _number(
        input_data.ratio(definition.ratio_row)
        if definition.ratio_row is not None
        else input_data.ratio_v1(definition.key)
    )
    if ratio is None:
        anomalies.append(ConsumptionAnomaly.MISSING_RATIO)
        explanations.append(
            f"ratio {marker} non renseigne ou inconnu : masse non calculable"
        )
    elif ratio < 0:
        anomalies.append(ConsumptionAnomaly.NEGATIVE_RATIO)
        explanations.append(f"ratio {marker} negatif : valeur conservee et signalee")

    mass = None if (ratio is None or headcount is None) else ratio / 1000 * headcount

    # --- renouvellement ---
    if definition.regime is ConsumptionRegime.ANNUAL:
        explanations.append(
            "poste consomme dans l'annee : le flux annuel egale la masse, et "
            "aucun stock ne subsiste"
        )
        return ItemResult(
            definition=definition,
            ratio_kg=ratio,
            headcount=headcount,
            mass_t=mass,
            lifetime_years=None,
            annual_flow_t=mass,
            remaining_stock_t=None,
            anomalies=tuple(anomalies),
            explanations=tuple(explanations),
        )

    assert definition.lifetime_row is not None  # garanti par __post_init__
    duration = _number(input_data.ratio(definition.lifetime_row))
    flows = None
    remaining = None

    if duration is None:
        anomalies.append(ConsumptionAnomaly.MISSING_LIFETIME)
        explanations.append(
            f"duree de vie (entree n° {definition.lifetime_row}) non renseignee : "
            "renouvellement non calculable"
        )
    elif duration == 0:
        anomalies.append(ConsumptionAnomaly.ZERO_LIFETIME)
        explanations.append(
            "duree de vie nulle : le renouvellement serait une division par "
            "zero. Resultat non calculable, et surtout pas zero."
        )
    elif duration < 0:
        anomalies.append(ConsumptionAnomaly.NEGATIVE_LIFETIME)
        explanations.append(
            "duree de vie negative : renouvellement non calculable, valeur "
            "conservee et signalee"
        )
    elif mass is not None:
        flows = mass / duration
        remaining = mass * (1 - 1 / duration)
        if duration < 1:
            explanations.append(
                f"duree de vie inferieure a un an ({duration}) : le stock restant "
                "devient negatif, ce qui n'a pas de sens physique. Le calcul du "
                "classeur est reproduit, l'incoherence est signalee ici."
            )

    return ItemResult(
        definition=definition,
        ratio_kg=ratio,
        headcount=headcount,
        mass_t=mass,
        lifetime_years=duration,
        annual_flow_t=flows,
        remaining_stock_t=remaining,
        anomalies=tuple(anomalies),
        explanations=tuple(explanations),
    )


def compute_consumption(
    input_data: ConsumptionInput,
    profile: Profile,
) -> ConsumptionResult:
    """Calcule les dix-huit postes de consommation des habitants.

    `profile` est obligatoire et sans valeur par defaut, comme dans tous les
    modules. Les vingt-cinq valeurs sont des entrees ; les ratios de
    reference ne s'appliquent que s'ils sont demandes.
    """
    if not isinstance(profile, Profile):
        raise ValueError(
            f"profil inconnu : {profile!r}. Le profil doit etre explicite."
        )

    anomalies: list[ConsumptionAnomaly] = []
    explanations: list[str] = []

    residents = _number(input_data.number_of_residents)
    households = _number(input_data.number_of_households)

    if residents is None:
        anomalies.append(ConsumptionAnomaly.MISSING_POPULATION)
        explanations.append("nombre d'habitants non renseigne")
    if households is None:
        anomalies.append(ConsumptionAnomaly.MISSING_POPULATION)
        explanations.append(
            "nombre de menages non renseigne : l'electromenager n'est pas "
            "calculable. Il est compte par menage, pas par habitant, et le "
            "nombre de menages est une donnee obligatoire de l'interface "
            "(decision du 8 novembre 2026)."
        )

    items = tuple(
        _compute_item(definition, input_data, residents, households)
        for definition in ITEMS
    )

    # --- le partage de l'alimentation solide par le taux de gaspillage ---
    rate = _number(input_data.ratio(WASTAGE_RATE_ROW))
    waste = None
    not_wasted = None

    if rate is None:
        anomalies.append(ConsumptionAnomaly.MISSING_WASTAGE_RATE)
        explanations.append(
            f"taux de gaspillage (entree n° {WASTAGE_RATE_ROW}) non "
            "renseigne : le dechet organique n'est pas calculable, et surtout "
            "pas nul"
        )
    else:
        if not (0.0 - TOLERANCE <= rate <= 1.0 + TOLERANCE):
            anomalies.append(
                ConsumptionAnomaly.WASTAGE_RATE_OUTSIDE_INTERVAL
            )
            explanations.append(
                f"taux de gaspillage de {rate} hors de l'intervalle [0 ; 1] : "
                "valeur conservee et signalee"
            )
        crops = next(p for p in items if p.key == "alimentation_vegetale")
        animal = next(p for p in items if p.key == "alimentation_animale")
        if crops.mass_t is not None and animal.mass_t is not None:
            solid = crops.mass_t + animal.mass_t
            waste = rate * solid
            not_wasted = (1 - rate) * solid

    explanations.append(
        "l'electromenager est compte par menage (entree n° 4), les quinze "
        "autres postes par habitant (entree n° 3)"
    )
    explanations.append(
        "seule la consommation des residents est comptee, jamais celle des "
        "personnes de passage : les ratios sont des moyennes annuelles par "
        "personne, et les compter aussi aux lieux de passage reviendrait a "
        "compter plusieurs fois la meme consommation (choix methodologique "
        "confirme le 8 novembre 2026)"
    )
    explanations.append(
        "le total de ce module exclut le stock des batiments residentiels : "
        "le total « secteur residentiel » du classeur l'inclut, ce qui en "
        "fait un total de secteur et non de "
        "consommation"
    )
    explanations.append(
        "la part non gaspillee de l'alimentation est rangee parmi les stocks "
        "restants pour que le Sankey presente autant de matiere sortante "
        "qu'entrante : convention de bouclage confirmee le 8 novembre 2026, "
        "et non une affirmation sur le devenir de la nourriture mangee"
    )
    explanations.append(
        f"profil {french(profile)} : le profil ne modifie pas le calcul, les "
        "vingt-cinq valeurs etant des entrees utilisateur. Il choisit le jeu "
        "de ratios de reference, et les deux jeux divergent sur "
        "l'alimentation vegetale et animale"
    )

    return ConsumptionResult(
        profile=profile,
        number_of_residents=residents,
        number_of_households=households,
        items=items,
        food_wastage_rate=rate,
        organic_waste_t=waste,
        not_wasted_feed_t=not_wasted,
        anomalies=tuple(anomalies),
        explanations=tuple(explanations),
    )
