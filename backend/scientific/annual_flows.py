"""Les flux annuels sortants du quartier, par matiere et par origine.

Deuxieme moitie de la couche d'agregation (decoupage du 12 novembre 2026,
sans changement de resultat) : les flux annuels sortants par matiere, comme le
classeur d'origine les detaille, et leur total. Les stocks dont ces flux sont
tires sont dans `stocks.py`.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Mapping

from .modules import buildings, infrastructure
from .modules.industry import IndustrialMaterial
from . import transitions
from .profiles import Profile
from .balance import agricultural_terms


from .state import DistrictState
from .stocks import (
    ORIGIN_FIELD,
    AGRICULTURAL_BUILDING_MATERIAL,
    AggregationAnomaly,
    StockMaterial,
    Origin,
    AggregationResult,
    aggregate_stocks,
)


# --------------------------------------------------------------------------
# Les flux annuels sortants
# --------------------------------------------------------------------------
#
# Le pendant des stocks. Chaque matiere du classeur a un flux annuel sortant,
# que le classeur detaille par origine. Le total vaut, dans le classeur,
# 16 118,498 t/an a Noisy Champ et 8 938,340 t/an a Republique, et il est ce
# que le module dechets oriente vers ses cinq destinations.
#
# Trois chemins y conduisent, et ils ne se ressemblent pas.
#
# Les stocks batis et les infrastructures passent par l'annualisation :
# `transitions.annualize()` applique la formule a trois canaux. C'est la
# table `PAIRS` ci-dessous : vingt et une paires reprises du classeur, plus
# les variantes de la V1.
#
# La consommation des habitants et les transports portent deja leur flux
# annuel : chaque poste l'a calcule, et il suffit de le lire.
#
# Les espaces vegetalises donnent le renouvellement annuel des trois strates,
# et l'alimentation le dechet organique.


class FlowMaterial(str, Enum):
    """Les dix-sept flux du classeur, nomenclature du module dechets."""

    LIMESTONE = "limestone"
    CONCRETE = "concrete"
    GRANITE = "granite"
    TERRACOTTA = "terracotta"
    IRON = "iron"
    STEEL = "steel"
    ZINC = "zinc"
    WOOD = "wood"
    BITUMEN = "asphalt"
    RUBBER = "rubber"
    ALUMINUM = "aluminum"
    PLASTIC = "plastic"
    PAPER = "paper"
    GLASS = "glass"
    TEXTILE = "clothing"
    ORGANIC_FOOD = "organic_food_waste"
    ORGANIC_GREEN_SPACES = "organic_green_waste"
    # Les granulats sous l'enrobe, profil V1 (S88) : absents du classeur.
    AGGREGATE = "aggregate"


# Les dix-sept flux du classeur d'origine, dans son ordre. Les granulats n'en
# font pas partie.
WORKBOOK_FLOW_MATERIALS: tuple[FlowMaterial, ...] = (
    FlowMaterial.LIMESTONE,
    FlowMaterial.CONCRETE,
    FlowMaterial.GRANITE,
    FlowMaterial.TERRACOTTA,
    FlowMaterial.IRON,
    FlowMaterial.STEEL,
    FlowMaterial.ZINC,
    FlowMaterial.WOOD,
    FlowMaterial.BITUMEN,
    FlowMaterial.RUBBER,
    FlowMaterial.ALUMINUM,
    FlowMaterial.PLASTIC,
    FlowMaterial.PAPER,
    FlowMaterial.GLASS,
    FlowMaterial.TEXTILE,
    FlowMaterial.ORGANIC_FOOD,
    FlowMaterial.ORGANIC_GREEN_SPACES,
)


@dataclass(frozen=True, slots=True)
class Pair:
    """Un stock bati annualise : le stock, sa duree de vie, sa matiere de flux.

    Les paires reprises du classeur se designent par la cle de leur stock ;
    les variantes de la V1 portent en plus un nom prefixe `V1:`.
    """

    stock: str
    duration_rows: tuple[int, ...]
    category: transitions.Category
    material: FlowMaterial
    fixed_duration_years: float | None = None
    name: str | None = None

    def __post_init__(self) -> None:
        """Soit des entrees de duree de vie, soit une duree fixe, jamais les deux.

        Les entrees 21 a 26 donnent la duree de vie par anciennete du
        batiment, comme dans le classeur. Les variantes de la V1 n'y figurent
        pas : leur duree est un parametre V1, porte par `fixed_duration_years`,
        et elles ont un nom.
        """
        if bool(self.duration_rows) == (self.fixed_duration_years is not None):
            raise ValueError(
                f"{self.key} : il faut des entrees de duree de vie OU une "
                "duree fixe, et une seule des deux"
            )
        if (self.name is None) != (self.fixed_duration_years is None):
            raise ValueError(
                f"{self.key} : seule une variante de la V1 porte un nom"
            )

    @property
    def key(self) -> str:
        return self.stock if self.name is None else f"{self.name}:{self.stock}"


_R = transitions.Category.RESIDENTIAL
_C = transitions.Category.COMMERCIAL_PUBLIC
_I = transitions.Category.INDUSTRIAL
_F = transitions.Category.INFRASTRUCTURE
_MF = FlowMaterial

# Vingt et une paires. La duree de vie est moyennee sur plusieurs lignes
# quand le classeur le fait : c'est le cas du verre, reparti sur plusieurs
# typologies de batiment.
PAIRS: tuple[Pair, ...] = (
    Pair("residential:limestone", (21,), _R, _MF.LIMESTONE),
    # La pierre meuliere rejoint le flux de dechet du calcaire, decision S33
    # (a) du 9 novembre 2026 : les deux sont des pierres de construction, et
    # la meuliere herite donc des quatre taux de devenir du calcaire. Sans cet
    # arbitrage son stock ne produisait aucun flux annuel, faute de matiere de
    # flux : FlowMaterial n'a pas de meuliere, et la cascade des dechets
    # aucun taux pour la pierre.
    Pair(
        "residential:millstone", (), _R, _MF.LIMESTONE,
        fixed_duration_years=buildings.MILLSTONE_LIFETIME_YEARS,
        name="V1:meuliere_residentiel",
    ),
    Pair("residential:concrete", (22,), _R, _MF.CONCRETE),
    Pair("residential:terracotta", (22,), _R, _MF.TERRACOTTA),
    # La brique rejoint la terre cuite du Sankey, mais garde sa propre duree
    # de vie : 150 ans, contre 100 pour les tuiles du pavillon. C'est la
    # raison pour laquelle elle est un materiau de batiment distinct.
    Pair(
        "residential:brick", (), _R, _MF.TERRACOTTA,
        fixed_duration_years=buildings.BRICK_LIFETIME_YEARS,
        name="V1:brique_residentiel",
    ),
    Pair("residential:iron", (21,), _R, _MF.IRON),
    Pair("residential:steel", (22,), _R, _MF.STEEL),
    Pair("residential:zinc", (21,), _R, _MF.ZINC),
    Pair("residential:wood", (22,), _R, _MF.WOOD),
    Pair("residential:glass", (21, 22, 23), _R, _MF.GLASS),
    Pair("commercial_public:limestone", (24,), _C, _MF.LIMESTONE),
    Pair("commercial_public:concrete", (25,), _C, _MF.CONCRETE),
    Pair("commercial_public:iron", (24,), _C, _MF.IRON),
    Pair("commercial_public:steel", (25,), _C, _MF.STEEL),
    Pair("commercial_public:wood", (25,), _C, _MF.WOOD),
    Pair(
        "commercial_public:brick", (), _C, _MF.TERRACOTTA,
        fixed_duration_years=buildings.BRICK_LIFETIME_YEARS,
        name="V1:brique_commercial",
    ),
    # L'ossature bois, variante V1 (S76) : 100 ans, CODIFAB.
    Pair(
        "residential:timber_frame", (), _R, _MF.WOOD,
        fixed_duration_years=buildings.WOOD_LIFETIME_YEARS,
        name="V1:bois_residentiel",
    ),
    Pair(
        "commercial_public:timber_frame", (), _C, _MF.WOOD,
        fixed_duration_years=buildings.WOOD_LIFETIME_YEARS,
        name="V1:bois_commercial",
    ),
    # Le beton des variantes (S78) suit la duree de vie de son batiment.
    *(
        Pair(
            f"{typo}:{material}", (), category, _MF.CONCRETE,
            fixed_duration_years=duration,
            name=f"V1:beton_{name}_{use}",
        )
        for name, use, typo, material, category, duration in (
            ("brique", "residentiel", "residential", "concrete_brick", _R,
             buildings.BRICK_LIFETIME_YEARS),
            ("bois", "residentiel", "residential", "concrete_timber", _R,
             buildings.WOOD_LIFETIME_YEARS),
            ("brique", "commercial", "commercial_public", "concrete_brick", _C,
             buildings.BRICK_LIFETIME_YEARS),
            ("bois", "commercial", "commercial_public", "concrete_timber", _C,
             buildings.WOOD_LIFETIME_YEARS),
        )
    ),
    # L'acier des variantes (S86) suit lui aussi la duree de vie de son batiment.
    *(
        Pair(
            f"{typo}:{material}", (), category, _MF.STEEL,
            fixed_duration_years=duration,
            name=f"V1:acier_{name}_{use}",
        )
        for name, use, typo, material, category, duration in (
            ("brique", "residentiel", "residential", "steel_brick", _R,
             buildings.BRICK_LIFETIME_YEARS),
            ("bois", "residentiel", "residential", "steel_timber", _R,
             buildings.WOOD_LIFETIME_YEARS),
            ("brique", "commercial", "commercial_public", "steel_brick", _C,
             buildings.BRICK_LIFETIME_YEARS),
            ("bois", "commercial", "commercial_public", "steel_timber", _C,
             buildings.WOOD_LIFETIME_YEARS),
        )
    ),
    Pair("commercial_public:glass", (24, 25), _C, _MF.GLASS),
    Pair("industrial:concrete", (26,), _I, _MF.CONCRETE),
    Pair("industrial:steel", (26,), _I, _MF.STEEL),
    Pair("industrial:wood", (26,), _I, _MF.WOOD),
    Pair("roadway", (35,), _F, _MF.BITUMEN),
    Pair("parking", (36,), _F, _MF.BITUMEN),
    Pair("impervious_space", (37,), _F, _MF.GRANITE),
    # Les rails : annualises comme le reste (decision du 8 novembre 2026)
    Pair("rails", (38,), _F, _MF.STEEL),
    # Les granulats sous l'enrobe (S88) : 30 ans, avec le taux de maintenance
    # et la condition des infrastructures, comme l'enrobe.
    *(
        Pair(
            key, (), _F, _MF.AGGREGATE,
            fixed_duration_years=infrastructure.AGGREGATE_LIFETIME_YEARS,
            name=f"V1:granulats_{name}",
        )
        for name, key in (
            ("chaussees", "roadway_aggregate"),
            ("parkings", "parking_aggregate"),
        )
    ),
)

# Les paires du classeur prennent leur duree de vie dans les entrees ; celles
# de la V1 ont une duree de vie fixe et un nom prefixe `V1:`. Seules les
# premieres se comparent au classeur : la non-regression ne s'exerce que sur
# elles.
WORKBOOK_PAIRS: tuple[Pair, ...] = tuple(
    p for p in PAIRS if p.fixed_duration_years is None
)
NEW_PAIRS_IN_V1: tuple[Pair, ...] = tuple(
    p for p in PAIRS if p.fixed_duration_years is not None
)

# Les flux que les modules portent deja, sans annualisation a refaire.
# `key` est la cle du poste dans son module.
MODULE_FLOWS: tuple[tuple[FlowMaterial, Origin, str], ...] = (
    # --- consommation des habitants ---
    (_MF.STEEL, Origin.CONSUMPTION, "electromenager_acier"),
    (_MF.WOOD, Origin.CONSUMPTION, "mobilier_bois"),
    (_MF.ALUMINUM, Origin.CONSUMPTION, "electromenager_aluminium"),
    (_MF.PLASTIC, Origin.CONSUMPTION, "emballages_plastique"),
    (_MF.PLASTIC, Origin.CONSUMPTION, "electromenager_plastique"),
    (_MF.PLASTIC, Origin.CONSUMPTION, "mobilier_plastique"),
    (_MF.PLASTIC, Origin.CONSUMPTION, "produits_courants_plastique"),
    (_MF.PAPER, Origin.CONSUMPTION, "produits_courants_papier"),
    (_MF.PAPER, Origin.CONSUMPTION, "emballages_papier"),
    (_MF.GLASS, Origin.CONSUMPTION, "produits_courants_verre"),
    (_MF.GLASS, Origin.CONSUMPTION, "emballages_verre"),
    (_MF.TEXTILE, Origin.CONSUMPTION, "habillement_vegetal"),
    (_MF.TEXTILE, Origin.CONSUMPTION, "habillement_animal"),
    (_MF.TEXTILE, Origin.CONSUMPTION, "habillement_plastique"),
    (_MF.TEXTILE, Origin.CONSUMPTION, "habillement_autres"),
    # --- transports ---
    (_MF.STEEL, Origin.TRANSPORT, "cars_steel"),
    (_MF.STEEL, Origin.TRANSPORT, "bus_steel"),
    (_MF.STEEL, Origin.TRANSPORT, "trains_steel"),
    (_MF.RUBBER, Origin.TRANSPORT, "cars_rubber"),
    (_MF.RUBBER, Origin.TRANSPORT, "bus_rubber"),
    (_MF.ALUMINUM, Origin.TRANSPORT, "cars_aluminum"),
    (_MF.ALUMINUM, Origin.TRANSPORT, "bus_aluminum"),
    (_MF.ALUMINUM, Origin.TRANSPORT, "trains_aluminum"),
    (_MF.PLASTIC, Origin.TRANSPORT, "cars_plastic"),
    (_MF.PLASTIC, Origin.TRANSPORT, "bus_plastic"),
    (_MF.PLASTIC, Origin.TRANSPORT, "trains_plastic"),
)

# Les deux nouveaux postes d'emballage metallique du profil V1. Ils rejoignent
# les flux d'acier et d'aluminium, et c'est la consequence signalee au module
# dechets : ils y subissent les taux du bati, non ceux de l'emballage.
NEW_FLOWS_IN_V1: tuple[tuple[FlowMaterial, Origin, str], ...] = (
    (_MF.STEEL, Origin.CONSUMPTION, "emballages_acier"),
    (_MF.ALUMINUM, Origin.CONSUMPTION, "emballages_aluminium"),
)

# La filiere de dechets de chaque matiere produite, profil V1. La production
# « autres » n'a aucun dechet, elle est exportee (S65). La production de
# vegetal et d'animal est supprimee en V1 (S74), ce qui annule la regle S65
# qui les versait aux dechets organiques.
PRODUCTION_WASTE_MATERIAL: Mapping[IndustrialMaterial, FlowMaterial] = {
    IndustrialMaterial.ALUMINUM: FlowMaterial.ALUMINUM,
    IndustrialMaterial.IRON: FlowMaterial.IRON,
    IndustrialMaterial.STEEL: FlowMaterial.STEEL,
    IndustrialMaterial.WOOD: FlowMaterial.WOOD,
    IndustrialMaterial.PAPER: FlowMaterial.PAPER,
    IndustrialMaterial.PLASTIC: FlowMaterial.PLASTIC,
    IndustrialMaterial.GLASS: FlowMaterial.GLASS,
}

DOUBLE_RATE_APPLICATION_REASON = (
    "constat sur le classeur. Le bloc qui y prepare le Sankey multiplie les "
    "flux annuels par le taux de transition de leur categorie, alors que le "
    "calcul des flux les a deja multiplies par ce meme taux : il est donc "
    "applique deux fois. A Noisy Champ le taux de maintenance commercial vaut "
    "0,987, ce qui minore de 1,3 % le flux commercial du Sankey ; les trois "
    "autres categories y valent 1, ce qui rend l'erreur invisible. La V1 ne "
    "la reproduit pas (S58)."
)


@dataclass(frozen=True, slots=True)
class AggregatedFlow:
    material: FlowMaterial
    origin: Origin
    key: str
    annual_flow_t: float | None
    remaining_stock_t: float | None
    selected: bool
    # Pour les paires annualisees seulement : la categorie de transition et
    # le detail de l'annualisation, dont le Sankey tire la repartition entre
    # maintenance, reconversion et demolition (S56, S58).
    category: transitions.Category | None = None
    transition: transitions.TransitionResult | None = None
    # La matiere du stock dont le flux vient, quand elle differe de celle du
    # flux : la pierre meuliere, versee au flux de calcaire (S33).
    stock_material: StockMaterial | None = None


@dataclass(frozen=True, slots=True)
class AnnualFlowsResult:
    profile: Profile
    flows: tuple[AggregatedFlow, ...]
    anomalies: tuple[AggregationAnomaly, ...] = ()
    explanations: tuple[str, ...] = ()

    def flow(self, key: str) -> AggregatedFlow:
        """Un flux par sa cle : celle de son stock, de son poste, ou son nom."""
        for aggregated in self.flows:
            if aggregated.key == key:
                return aggregated
        raise KeyError(f"flux absent : {key}")

    @staticmethod
    def _sum(values) -> float | None:
        total = 0.0
        empty = True
        for value in values:
            if value is None:
                return None
            total += value
            empty = False
        return None if empty else total

    def by_material(self, material: FlowMaterial) -> float | None:
        return self._sum(
            f.annual_flow_t
            for f in self.flows
            if f.material is material and f.selected
        )

    def all_materials(self) -> dict[FlowMaterial, float | None]:
        return {m: self.by_material(m) for m in FlowMaterial}

    def by_origin(self, origin: Origin) -> float | None:
        return self._sum(
            f.annual_flow_t
            for f in self.flows
            if f.origin is origin and f.selected
        )

    @property
    def total_t(self) -> float | None:
        """Le total des flux annuels sortants."""
        return self._sum(f.annual_flow_t for f in self.flows if f.selected)

    @property
    def total_remaining_stock_t(self) -> float | None:
        return self._sum(
            f.remaining_stock_t
            for f in self.flows
            if f.selected and f.remaining_stock_t is not None
        )

    @property
    def not_computable_sources(self) -> tuple[str, ...]:
        """Les flux non calculables, par leur cle (audit du 24 novembre 2026,
        point 11).
        """
        return tuple(
            f.key
            for f in self.flows
            if f.selected and f.annual_flow_t is None
        )


def _average_duration(inputs, rows: tuple[int, ...]) -> float | None:
    values = []
    for row in rows:
        value = inputs.value(row)
        if value is None or value.number is None:
            return None
        values.append(value.number)
    return sum(values) / len(values) if values else None


# Optimisation 2 (11 novembre 2026) : les flux annuels viennent de
# producteurs independants, un par type de poste, qui rendent tous des
# `AggregatedFlow`. Ajouter un poste, c'est ecrire un producteur et l'inscrire
# dans `FLOW_PRODUCERS` ; la fonction d'agregation ne change pas.

# Les batiments agricoles (S73) s'annualisent comme les autres batiments,
# avec leurs propres taux de renouvellement (lignes 340 a 343).
from .modules.buildings.agricultural import LIFETIME_YEARS as _AGRICULTURAL_DURATION

AGRICULTURAL_PAIRS: tuple[Pair, ...] = tuple(
    Pair(
        key, (), transitions.Category.AGRICULTURAL, FlowMaterial(material),
        fixed_duration_years=_AGRICULTURAL_DURATION,
        name=f"V1:agricole_{material}",
    )
    for key, material in AGRICULTURAL_BUILDING_MATERIAL.items()
)

CATEGORY_ORIGIN: Mapping[transitions.Category, Origin] = {
    transitions.Category.RESIDENTIAL: Origin.BUILDINGS,
    transitions.Category.COMMERCIAL_PUBLIC: Origin.BUILDINGS,
    transitions.Category.INDUSTRIAL: Origin.BUILDINGS,
    transitions.Category.INFRASTRUCTURE: Origin.INFRASTRUCTURE,
    transitions.Category.AGRICULTURAL: Origin.BUILDINGS,
}


def _category_rate(category, state: DistrictState, inputs):
    """Les taux de renouvellement d'une categorie, ou None s'ils manquent."""
    if category is transitions.Category.AGRICULTURAL:
        building = None if state.buildings is None else state.buildings.agricultural
        return None if building is None else building.rate
    try:
        return transitions.rate_from_inputs(inputs, category, state.profile)
    except (transitions.MissingCondition, transitions.UnknownCondition):
        # Etat d'entretien absent ou hors des trois valeurs : taux non calculable. Toute autre
        # erreur remonte (audit du 24 novembre 2026, point 7).
        return None


def _annualized_stocks_flow(state, inputs, aggregation) -> list[AggregatedFlow]:
    """Batiments, infrastructures et batiments agricoles : l'annualisation."""
    results: list[AggregatedFlow] = []
    rate_by_category: dict = {}
    for pair in PAIRS + AGRICULTURAL_PAIRS:
        if pair.category not in rate_by_category:
            rate_by_category[pair.category] = _category_rate(
                pair.category, state, inputs
            )
        aggregated_stock = aggregation.stock(pair.stock)
        if pair.category is transitions.Category.AGRICULTURAL:
            if not aggregated_stock.selected:
                continue
            if aggregated_stock.value_t == 0:
                # aucun batiment agricole : flux nul, sans taux a saisir
                results.append(AggregatedFlow(
                    pair.material, Origin.BUILDINGS,
                    pair.stock, 0.0, 0.0, True,
                    category=pair.category,
                ))
                continue
        rate = rate_by_category[pair.category]
        if rate is None and aggregated_stock.selected and aggregated_stock.value_t == 0:
            # S94 (20 novembre 2026) : un usage sans aucun batiment (stock nul)
            # n'a pas d'etat d'entretien a saisir, il est « non applicable » (S91). Son flux est
            # nul, comme celui du bati agricole absent ci-dessus. Seulement quand le taux manque :
            # un quartier dont tous les taux sont saisis ne passe jamais ici (cibles inchangees),
            # et un stock non nul sans taux reste non calculable.
            results.append(AggregatedFlow(
                material=pair.material,
                origin=CATEGORY_ORIGIN[pair.category], key=pair.key,
                annual_flow_t=0.0, remaining_stock_t=0.0, selected=True,
                category=pair.category,
                stock_material=aggregated_stock.source.material,
            ))
            continue
        annualization = transitions.annualize(
            stock_t=aggregated_stock.value_t,
            lifetime_years=(
                pair.fixed_duration_years
                if pair.fixed_duration_years is not None
                else _average_duration(inputs, pair.duration_rows)
            ),
            rate=rate,
            regime=transitions.Regime.FULL,
        )
        agricultural = pair.category is transitions.Category.AGRICULTURAL
        results.append(
            AggregatedFlow(
                material=pair.material,
                origin=CATEGORY_ORIGIN[pair.category],
                key=pair.stock if agricultural else pair.key,
                annual_flow_t=annualization.annual_flow_t,
                remaining_stock_t=annualization.remaining_stock_t,
                selected=aggregated_stock.selected,
                category=pair.category,
                transition=annualization,
                stock_material=None if agricultural else aggregated_stock.source.material,
            )
        )
    return results


def _items_flow(state, inputs, aggregation) -> list[AggregatedFlow]:
    """Consommation et transports : les postes portent deja leur flux."""
    results: list[AggregatedFlow] = []
    for material, origin, key in MODULE_FLOWS:
        source = state.consumption if origin is Origin.CONSUMPTION else state.transports
        item = None if source is None else source.item(key)
        flows = None if item is None or not item.selected else item.annual_flow_t
        remaining = None if item is None else item.remaining_stock_t
        selected = item is None or item.selected
        results.append(
            AggregatedFlow(material, origin, key, flows, remaining, selected)
        )
    return results


def _organic_flow(state, inputs, aggregation) -> list[AggregatedFlow]:
    """Le dechet alimentaire et le renouvellement des strates."""
    return [
        AggregatedFlow(
            FlowMaterial.ORGANIC_FOOD, Origin.CONSUMPTION,
            "dechet_organique_alimentaire",
            None if state.consumption is None else state.consumption.organic_waste_t,
            None, True,
        ),
        AggregatedFlow(
            FlowMaterial.ORGANIC_GREEN_SPACES, Origin.VEGETATION,
            "renouvellement_des_strates",
            None if state.vegetation is None else state.vegetation.annual_renewal_t,
            state.vegetation.remaining_stock_t if state.vegetation else None,
            True,
        ),
    ]


def _production_flow(state, inputs, aggregation) -> list[AggregatedFlow]:
    """Les dechets de la production industrielle, profil V1 (S64)."""
    if state.production is None:
        return []
    results: list[AggregatedFlow] = []
    for produced in state.production.materials:
        flow_material = PRODUCTION_WASTE_MATERIAL.get(produced.material)
        if not produced.selected or flow_material is None:
            continue
        results.append(AggregatedFlow(
            flow_material, Origin.INDUSTRIAL_PRODUCTION,
            f"dechet_de_production_{produced.material.value}",
            produced.collected_waste_t, None, True,
        ))
    return results


def _harvest_losses_flow(state, inputs, aggregation) -> list[AggregatedFlow]:
    """Les pertes a la recolte, dechets organiques alimentaires (S70, S72)."""
    terms = agricultural_terms(state)
    if terms is None:
        return []
    return [AggregatedFlow(
        FlowMaterial.ORGANIC_FOOD, Origin.AGRICULTURAL_PRODUCTION,
        "pertes_de_recolte", terms.losses_t, None, True,
    )]


def _metal_packaging_flow(state, inputs, aggregation) -> list[AggregatedFlow]:
    """L'acier et l'aluminium d'emballage, nouveaux en V1."""
    results: list[AggregatedFlow] = []
    for material, origin, key in NEW_FLOWS_IN_V1:
        item = None if state.consumption is None else state.consumption.item(key)
        selected = item is not None and item.selected
        results.append(AggregatedFlow(
            material, origin, key,
            item.annual_flow_t if selected else None, None, selected,
        ))
    return results


FLOW_PRODUCERS = (
    _annualized_stocks_flow,
    _items_flow,
    _organic_flow,
    _production_flow,
    _harvest_losses_flow,
    _metal_packaging_flow,
)


def aggregate_annual_flows(
    state: DistrictState, inputs, stocks: AggregationResult | None = None
) -> AnnualFlowsResult:
    """Rassemble les flux annuels sortants par matiere.

    `inputs` est necessaire : l'annualisation a besoin des durees de vie et des
    taux de transition, qui sont des entrees et non des resultats de module.
    `stocks` evite de refaire l'agregation des stocks si elle est deja faite.
    """
    aggregation = stocks or aggregate_stocks(state)
    results: list[AggregatedFlow] = []
    for producer in FLOW_PRODUCERS:
        results.extend(producer(state, inputs, aggregation))

    anomalies: list[AggregationAnomaly] = []
    for aggregated in results:
        if aggregated.selected and aggregated.annual_flow_t is None:
            anomaly = (
                AggregationAnomaly.MISSING_MODULE
                if getattr(state, ORIGIN_FIELD[aggregated.origin]) is None
                else AggregationAnomaly.NOT_COMPUTABLE_SOURCE
            )
            if anomaly not in anomalies:
                anomalies.append(anomaly)

    explanations = [
        "les flux annuels viennent de producteurs independants : "
        "l'annualisation des stocks batis, des infrastructures et des "
        "batiments agricoles, les postes de consommation et de transport, "
        "les flux organiques, les dechets de production, les pertes de "
        "recolte et les emballages metalliques",
        DOUBLE_RATE_APPLICATION_REASON,
    ]
    return AnnualFlowsResult(
        profile=state.profile,
        flows=tuple(results),
        anomalies=tuple(anomalies),
        explanations=tuple(explanations),
    )


