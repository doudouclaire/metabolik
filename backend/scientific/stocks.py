"""La couche d'agregation : des modules au metabolisme du quartier.

Chaque module calcule ses propres stocks, dans son propre vocabulaire. Cette
couche les rassemble par **matiere**, comme le classeur d'origine, et en fait
le stock total du quartier.

C'est ici que vit la table de correspondance qui dit, pour chaque source de
stock, quel module la produit et par quel chemin. Elle etait jusqu'ici dans
les tests ; sa place est dans le moteur, puisque c'est elle qui fait tenir
l'ensemble.

Dix-neuf matieres d'agregation, exactement celles du classeur d'origine :

    vegetal      bois                  granit        aluminium    bitume
    animal       biomasse arboree      terre cuite   zinc         autres
    plastique    beton                 acier         eau
    papier       calcaire              fer           caoutchouc
    verre

La **biomasse arboree** a sa propre matiere, distincte du bois d'oeuvre. Le
classeur l'appelle « timber » et n'y met que les arbres ; les strates herbacee
et arbustive, elles, rejoignent le vegetal. C'est un choix du classeur,
reproduit tel quel.

Trois matieres sont propres au profil V1 et absentes du classeur : la
**pierre meuliere**, l'**azote** des engrais et les **granulats** sous
l'enrobe.

**Ce que cette couche ne fait pas.** Elle n'additionne jamais un stock et un
flux. Le classeur, lui, le fait : son secteur industriel additionne le stock
des batiments industriels et la production annuelle du site, et ce secteur
entre dans le stock total. Le total de 527 586,24 t que le classeur donne a
Noisy Champ n'est donc **pas homogene**. Le profil V1 expose les deux
grandeurs separement. C'est le constat n° 2 de l'audit du classeur, et il est
ici rendu visible plutot que corrige.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Callable, Mapping

from .french_labels import french
from .modules import buildings
from .modules import infrastructure
from .modules.industry import IndustrialMaterial
from .profiles import Profile
from .balance import agricultural_terms


from .state import DistrictState



_INDUSTRIAL_MATERIAL: Mapping[str, IndustrialMaterial] = {
    m.value: m for m in IndustrialMaterial
}


# Un extracteur rend un couple : la valeur, et si la source est retenue par
# le profil. Les deux sont distincts. Une source **non retenue** est hors
# perimetre et ne contribue a aucun total ; une source retenue dont la valeur
# est None est **non calculable**, et rend le total non calculable a son tour.
Extract = tuple[float | None, bool]




class StockMaterial(str, Enum):
    """Les dix-neuf matieres du classeur d'origine, plus la meuliere, l'azote
    et les granulats propres a la V1."""

    PLANT = "plant"
    ANIMAL = "animal"
    PLASTIC = "plastic"
    PAPER = "paper"
    GLASS = "glass"
    WOOD = "wood"
    TREE_BIOMASS = "timber"
    CONCRETE = "concrete"
    LIMESTONE = "limestone"
    GRANITE = "granite"
    TERRACOTTA = "terracotta"
    STEEL = "steel"
    IRON = "iron"
    ALUMINUM = "aluminum"
    ZINC = "zinc"
    WATER = "water"
    RUBBER = "rubber"
    BITUMEN = "asphalt"
    OTHERS = "others"
    MILLSTONE = "millstone"
    # L'azote des engrais, intrant agricole (S68, S72).
    NITROGEN = "nitrogen"
    # Les granulats sous l'enrobe des chaussees et des parkings (S88).
    AGGREGATE = "aggregate"


# Les dix-neuf matieres du classeur d'origine, dans son ordre. La meuliere,
# l'azote et les granulats n'en font pas partie.
WORKBOOK_MATERIALS: tuple[StockMaterial, ...] = (
    StockMaterial.PLANT,
    StockMaterial.ANIMAL,
    StockMaterial.PLASTIC,
    StockMaterial.PAPER,
    StockMaterial.GLASS,
    StockMaterial.WOOD,
    StockMaterial.TREE_BIOMASS,
    StockMaterial.CONCRETE,
    StockMaterial.LIMESTONE,
    StockMaterial.GRANITE,
    StockMaterial.TERRACOTTA,
    StockMaterial.STEEL,
    StockMaterial.IRON,
    StockMaterial.ALUMINUM,
    StockMaterial.ZINC,
    StockMaterial.WATER,
    StockMaterial.RUBBER,
    StockMaterial.BITUMEN,
    StockMaterial.OTHERS,
)
NEW_MATERIALS_IN_V1: tuple[StockMaterial, ...] = (
    StockMaterial.MILLSTONE, StockMaterial.NITROGEN, StockMaterial.AGGREGATE,
)

WORKBOOK_MIX_REASON = (
    "le classeur additionne un stock et un flux : son secteur industriel "
    "additionne le stock des batiments industriels et la production "
    "annuelle du site, et ce secteur entre dans le stock total. Les "
    "527 586,24 t ne sont donc pas homogenes. Le profil V1 expose les deux "
    "grandeurs separement."
)


class Origin(str, Enum):
    """Le module qui produit un stock."""

    BUILDINGS = "buildings"
    INFRASTRUCTURE = "infrastructure"
    VEGETATION = "vegetation"
    CONSUMPTION = "consumption"
    TRANSPORT = "transport"
    INDUSTRIAL_PRODUCTION = "industrial_production"
    AGRICULTURAL_PRODUCTION = "agricultural_production"


@dataclass(frozen=True, slots=True)
class StockSource:
    """Une source de stock, et le chemin qui y conduit."""

    material: StockMaterial
    origin: Origin
    key: str
    label: str
    new_in_v1: bool = False

    @property
    def from_workbook(self) -> bool:
        """Vrai pour une source reprise du classeur d'origine.

        Deux cas font une addition de la V1, et il faut les distinguer :
          - sa matiere est nouvelle en V1, comme la pierre meuliere ;
          - sa matiere existe dans le classeur mais la source, non. C'est le
            cas des murs en brique, qui rejoignent la terre cuite des tuiles
            (decision du 9 novembre 2026) : la terre cuite est une matiere du
            classeur, mais cette source-la n'y figure pas (`new_in_v1`).
        """
        return not self.new_in_v1 and self.material not in NEW_MATERIALS_IN_V1


def _building(
    material, typology, building_material, label, new_in_v1=False
) -> StockSource:
    return StockSource(
        material=material,
        origin=Origin.BUILDINGS,
        key=f"{typology.value}:{building_material.value}",
        label=label,
        new_in_v1=new_in_v1,
    )


T = buildings.Typology
M = buildings.BuildingMaterial

# --------------------------------------------------------------------------
# La table de correspondance : 45 sources de stock
# --------------------------------------------------------------------------

SOURCES: tuple[StockSource, ...] = (
    # --- batiments residentiels ---
    _building(StockMaterial.LIMESTONE, T.RESIDENTIAL, M.LIMESTONE, "calcaire haussmannien residentiel"),
    _building(StockMaterial.CONCRETE, T.RESIDENTIAL, M.CONCRETE, "beton residentiel post-1920"),
    _building(StockMaterial.TERRACOTTA, T.RESIDENTIAL, M.TERRACOTTA, "tuiles du logement individuel"),
    _building(StockMaterial.IRON, T.RESIDENTIAL, M.IRON, "fer haussmannien residentiel"),
    _building(StockMaterial.STEEL, T.RESIDENTIAL, M.STEEL, "acier residentiel"),
    _building(StockMaterial.ZINC, T.RESIDENTIAL, M.ZINC, "zinc des toitures haussmanniennes"),
    _building(StockMaterial.GLASS, T.RESIDENTIAL, M.GLASS, "verre residentiel"),
    _building(StockMaterial.WOOD, T.RESIDENTIAL, M.WOOD, "bois residentiel"),
    _building(StockMaterial.MILLSTONE, T.RESIDENTIAL, M.MILLSTONE, "pierre meuliere, variante V1"),
    _building(StockMaterial.TERRACOTTA, T.RESIDENTIAL, M.BRICK, "murs en brique du residentiel, variante V1", True),
    _building(StockMaterial.WOOD, T.RESIDENTIAL, M.TIMBER_FRAME, "ossature bois du residentiel, variante V1 (S76)", True),
    _building(StockMaterial.CONCRETE, T.RESIDENTIAL, M.BRICK_CONCRETE, "beton du residentiel en brique, RASMI (S78)", True),
    _building(StockMaterial.CONCRETE, T.RESIDENTIAL, M.WOOD_CONCRETE, "beton du residentiel en bois, RASMI (S78)", True),
    _building(StockMaterial.STEEL, T.RESIDENTIAL, M.BRICK_STEEL, "acier du residentiel en brique, RASMI (S86)", True),
    _building(StockMaterial.STEEL, T.RESIDENTIAL, M.WOOD_STEEL, "acier du residentiel en bois, RASMI (S86)", True),
    # --- batiments commerciaux et publics ---
    _building(StockMaterial.LIMESTONE, T.COMMERCIAL_PUBLIC, M.LIMESTONE, "calcaire haussmannien commercial"),
    _building(StockMaterial.CONCRETE, T.COMMERCIAL_PUBLIC, M.CONCRETE, "beton commercial post-1920"),
    _building(StockMaterial.IRON, T.COMMERCIAL_PUBLIC, M.IRON, "fer haussmannien commercial"),
    _building(StockMaterial.STEEL, T.COMMERCIAL_PUBLIC, M.STEEL, "acier commercial"),
    _building(StockMaterial.GLASS, T.COMMERCIAL_PUBLIC, M.GLASS, "verre commercial"),
    _building(StockMaterial.WOOD, T.COMMERCIAL_PUBLIC, M.WOOD, "bois commercial"),
    _building(StockMaterial.TERRACOTTA, T.COMMERCIAL_PUBLIC, M.BRICK, "murs en brique du commercial, variante V1", True),
    _building(StockMaterial.WOOD, T.COMMERCIAL_PUBLIC, M.TIMBER_FRAME, "ossature bois du commercial, variante V1 (S76)", True),
    _building(StockMaterial.CONCRETE, T.COMMERCIAL_PUBLIC, M.BRICK_CONCRETE, "beton du commercial en brique, RASMI (S78)", True),
    _building(StockMaterial.CONCRETE, T.COMMERCIAL_PUBLIC, M.WOOD_CONCRETE, "beton du commercial en bois, RASMI (S78)", True),
    _building(StockMaterial.STEEL, T.COMMERCIAL_PUBLIC, M.BRICK_STEEL, "acier du commercial en brique, RASMI (S86)", True),
    _building(StockMaterial.STEEL, T.COMMERCIAL_PUBLIC, M.WOOD_STEEL, "acier du commercial en bois, RASMI (S86)", True),
    # --- batiments industriels ---
    _building(StockMaterial.CONCRETE, T.INDUSTRIAL, M.CONCRETE, "beton industriel"),
    _building(StockMaterial.STEEL, T.INDUSTRIAL, M.STEEL, "acier industriel"),
    _building(StockMaterial.WOOD, T.INDUSTRIAL, M.WOOD, "bois industriel"),
    # --- infrastructures ---
    StockSource(StockMaterial.BITUMEN, Origin.INFRASTRUCTURE, "roadway", "bitume des chaussees"),
    StockSource(StockMaterial.BITUMEN, Origin.INFRASTRUCTURE, "parking", "bitume des parkings"),
    StockSource(StockMaterial.GRANITE, Origin.INFRASTRUCTURE, "impervious_space", "granit des espaces impermeables"),
    StockSource(StockMaterial.STEEL, Origin.INFRASTRUCTURE, "rails", "acier des rails"),
    # les granulats sous l'enrobe, profil V1 (S88)
    StockSource(StockMaterial.AGGREGATE, Origin.INFRASTRUCTURE, "roadway_aggregate", "granulats des chaussees (S88)"),
    StockSource(StockMaterial.AGGREGATE, Origin.INFRASTRUCTURE, "parking_aggregate", "granulats des parkings (S88)"),
    # --- espaces vegetalises ---
    StockSource(StockMaterial.PLANT, Origin.VEGETATION, "herbace", "strate herbacee"),
    StockSource(StockMaterial.PLANT, Origin.VEGETATION, "arbustif", "strate arbustive"),
    StockSource(StockMaterial.TREE_BIOMASS, Origin.VEGETATION, "arbore", "biomasse arboree"),
    # --- consommation des habitants ---
    StockSource(StockMaterial.PLANT, Origin.CONSUMPTION, "alimentation_vegetale", "alimentation vegetale"),
    StockSource(StockMaterial.ANIMAL, Origin.CONSUMPTION, "alimentation_animale", "alimentation animale"),
    StockSource(StockMaterial.WATER, Origin.CONSUMPTION, "eau_de_boisson", "eau de boisson"),
    StockSource(StockMaterial.PLASTIC, Origin.CONSUMPTION, "emballages_plastique", "plastique des emballages"),
    StockSource(StockMaterial.PAPER, Origin.CONSUMPTION, "emballages_papier", "papier des emballages"),
    StockSource(StockMaterial.GLASS, Origin.CONSUMPTION, "emballages_verre", "verre des emballages"),
    StockSource(StockMaterial.PLASTIC, Origin.CONSUMPTION, "mobilier_plastique", "plastique du mobilier"),
    StockSource(StockMaterial.WOOD, Origin.CONSUMPTION, "mobilier_bois", "bois du mobilier"),
    StockSource(StockMaterial.PLASTIC, Origin.CONSUMPTION, "produits_courants_plastique", "plastique des produits courants"),
    StockSource(StockMaterial.PAPER, Origin.CONSUMPTION, "produits_courants_papier", "papier des produits courants"),
    StockSource(StockMaterial.GLASS, Origin.CONSUMPTION, "produits_courants_verre", "verre des produits courants"),
    StockSource(StockMaterial.PLANT, Origin.CONSUMPTION, "habillement_vegetal", "fibres vegetales de l'habillement"),
    StockSource(StockMaterial.ANIMAL, Origin.CONSUMPTION, "habillement_animal", "fibres animales de l'habillement"),
    StockSource(StockMaterial.PLASTIC, Origin.CONSUMPTION, "habillement_plastique", "fibres synthetiques de l'habillement"),
    StockSource(StockMaterial.OTHERS, Origin.CONSUMPTION, "habillement_autres", "autres materiaux de l'habillement"),
    StockSource(StockMaterial.STEEL, Origin.CONSUMPTION, "electromenager_acier", "acier du gros electromenager"),
    StockSource(StockMaterial.PLASTIC, Origin.CONSUMPTION, "electromenager_plastique", "plastique du gros electromenager"),
    StockSource(StockMaterial.ALUMINUM, Origin.CONSUMPTION, "electromenager_aluminium", "aluminium du gros electromenager"),
    # Les emballages metalliques, nouveaux en V1 (8 novembre 2026). Oublies du
    # stock jusqu'a la correction S64 du 10 novembre : ils sortaient en dechets sans etre jamais
    # entres, et le quartier ne bouclait pas (S64). Chaine du Sankey : metal,
    # puis acier ou aluminium, puis emballage, puis dechet (S57).
    StockSource(StockMaterial.STEEL, Origin.CONSUMPTION, "emballages_acier", "acier des emballages", new_in_v1=True),
    StockSource(StockMaterial.ALUMINUM, Origin.CONSUMPTION, "emballages_aluminium", "aluminium des emballages", new_in_v1=True),
    # --- transports ---
    StockSource(StockMaterial.STEEL, Origin.TRANSPORT, "cars_steel", "acier des voitures"),
    StockSource(StockMaterial.PLASTIC, Origin.TRANSPORT, "cars_plastic", "plastique des voitures"),
    StockSource(StockMaterial.ALUMINUM, Origin.TRANSPORT, "cars_aluminum", "aluminium des voitures"),
    StockSource(StockMaterial.RUBBER, Origin.TRANSPORT, "cars_rubber", "pneus des voitures"),
    StockSource(StockMaterial.STEEL, Origin.TRANSPORT, "bus_steel", "acier des bus"),
    StockSource(StockMaterial.PLASTIC, Origin.TRANSPORT, "bus_plastic", "plastique des bus"),
    StockSource(StockMaterial.ALUMINUM, Origin.TRANSPORT, "bus_aluminum", "aluminium des bus"),
    StockSource(StockMaterial.RUBBER, Origin.TRANSPORT, "bus_rubber", "pneus des bus"),
    StockSource(StockMaterial.STEEL, Origin.TRANSPORT, "trains_steel", "acier des trains"),
    StockSource(StockMaterial.PLASTIC, Origin.TRANSPORT, "trains_plastic", "plastique des trains"),
    StockSource(StockMaterial.ALUMINUM, Origin.TRANSPORT, "trains_aluminum", "aluminium des trains"),
    # --- les intrants agricoles, profil V1 (S72) ---
    # Comme la production industrielle, un flux annuel compte dans le
    # stock du quartier : c'est la convention de bouclage du classeur.
    StockSource(StockMaterial.WATER, Origin.AGRICULTURAL_PRODUCTION, "irrigation", "eau d'irrigation des cultures", new_in_v1=True),
    StockSource(StockMaterial.NITROGEN, Origin.AGRICULTURAL_PRODUCTION, "azote", "azote des engrais"),
    StockSource(StockMaterial.PLANT, Origin.AGRICULTURAL_PRODUCTION, "aliment_importe", "aliment importe pour l'elevage", new_in_v1=True),
    StockSource(StockMaterial.WATER, Origin.AGRICULTURAL_PRODUCTION, "abreuvement", "eau d'abreuvement de l'elevage", new_in_v1=True),
    # --- les batiments agricoles, profil V1 (S73) ---
    StockSource(StockMaterial.CONCRETE, Origin.BUILDINGS, "agricultural:concrete", "beton des batiments agricoles", new_in_v1=True),
    StockSource(StockMaterial.STEEL, Origin.BUILDINGS, "agricultural:steel", "acier des batiments agricoles", new_in_v1=True),
    StockSource(StockMaterial.WOOD, Origin.BUILDINGS, "agricultural:wood", "bois des batiments agricoles", new_in_v1=True),
    # --- production industrielle annuelle ---
    StockSource(StockMaterial.PLANT, Origin.INDUSTRIAL_PRODUCTION, "plant", "vegetal produit"),
    StockSource(StockMaterial.ANIMAL, Origin.INDUSTRIAL_PRODUCTION, "animal", "animal produit"),
    StockSource(StockMaterial.ALUMINUM, Origin.INDUSTRIAL_PRODUCTION, "aluminum", "aluminium produit"),
    StockSource(StockMaterial.IRON, Origin.INDUSTRIAL_PRODUCTION, "iron", "fer produit"),
    StockSource(StockMaterial.STEEL, Origin.INDUSTRIAL_PRODUCTION, "steel", "acier produit"),
    StockSource(StockMaterial.WOOD, Origin.INDUSTRIAL_PRODUCTION, "wood", "bois produit"),
    StockSource(StockMaterial.PAPER, Origin.INDUSTRIAL_PRODUCTION, "paper", "papier produit"),
    StockSource(StockMaterial.PLASTIC, Origin.INDUSTRIAL_PRODUCTION, "plastic", "plastique produit"),
    StockSource(StockMaterial.GLASS, Origin.INDUSTRIAL_PRODUCTION, "glass", "verre produit"),
    StockSource(StockMaterial.OTHERS, Origin.INDUSTRIAL_PRODUCTION, "others", "autres matieres produites"),
)




def _building_stock(state: DistrictState, key: str) -> Extract:
    if key in AGRICULTURAL_BUILDING_MATERIAL:
        return _agricultural_building_stock(state, key)
    if state.buildings is None:
        return None, True
    typology_name, material_name = key.split(":")
    typology = buildings.Typology(typology_name)
    material = buildings.BuildingMaterial(material_name)
    stocks = state.buildings.by_typology(typology).stocks_t
    if material not in stocks:
        # materiau absent du resultat : hors perimetre
        return None, False
    return stocks[material], True


def _infrastructure_stock(state: DistrictState, key: str) -> Extract:
    if state.infrastructures is None:
        return None, True
    return state.infrastructures.stocks_t.get(infrastructure.Component(key)), True


def _vegetation_stock(state: DistrictState, key: str) -> Extract:
    if state.vegetation is None:
        return None, True
    return {
        "herbace": state.vegetation.herbaceous_stock_t,
        "arbustif": state.vegetation.shrub_stock_t,
        "arbore": state.vegetation.tree_stock_t,
    }[key], True


def _consumption_stock(state: DistrictState, key: str) -> Extract:
    if state.consumption is None:
        return None, True
    item = state.consumption.item(key)
    return (item.mass_t, True) if item.selected else (None, False)


def _transport_stock(state: DistrictState, key: str) -> Extract:
    if state.transports is None:
        return None, True
    item = state.transports.item(key)
    return (item.stock_t, True) if item.selected else (None, False)


def _production(state: DistrictState, key: str) -> Extract:
    if state.production is None:
        return None, True
    produced = state.production.by_material(_INDUSTRIAL_MATERIAL[key])
    if produced.removed_in_v1:
        return None, False  # S74 : hors perimetre en V1
    return (
        state.production.by_material(_INDUSTRIAL_MATERIAL[key]).production_t,
        True,
    )


# Le champ de `DistrictState` qui porte chaque origine. Explicite, et non
# deduit du nom de l'origine : « industrial_production » s'y appelle
# « production », et une coincidence de nommage fait un mauvais contrat.
ORIGIN_FIELD: Mapping[Origin, str] = {
    Origin.BUILDINGS: "buildings",
    Origin.INFRASTRUCTURE: "infrastructures",
    Origin.VEGETATION: "vegetation",
    Origin.CONSUMPTION: "consumption",
    Origin.TRANSPORT: "transports",
    Origin.INDUSTRIAL_PRODUCTION: "production",
    Origin.AGRICULTURAL_PRODUCTION: "agriculture",
}


# La cle de chaque source de batiment agricole, et le materiau du module.
AGRICULTURAL_BUILDING_MATERIAL: Mapping[str, str] = {
    "agricultural:concrete": "concrete",
    "agricultural:steel": "steel",
    "agricultural:wood": "wood",
}


def _agricultural_building_stock(state: DistrictState, key: str) -> Extract:
    """Hors perimetre sans entree agricole (S73, S80)."""
    if state.buildings is None:
        return None, True
    building = state.buildings.agricultural
    if building is None:
        return None, False  # aucune entree agricole : hors perimetre
    return building.stocks_t[AGRICULTURAL_BUILDING_MATERIAL[key]], True


# Le champ de `AgriculturalTerms` que lit chaque source agricole.
AGRICULTURAL_TERM_FIELD: Mapping[str, str] = {
    "irrigation": "irrigation_t",
    "azote": "nitrogen_t",
    "aliment_importe": "imported_feed_t",
    "abreuvement": "watering_t",
}


def _agricultural_input(state: DistrictState, key: str) -> Extract:
    """Hors perimetre sans module agricole (S72)."""
    terms = agricultural_terms(state)
    if terms is None:
        return None, False
    return getattr(terms, AGRICULTURAL_TERM_FIELD[key]), True


_EXTRACTORS: Mapping[Origin, Callable[[DistrictState, str], Extract]] = {
    Origin.BUILDINGS: _building_stock,
    Origin.INFRASTRUCTURE: _infrastructure_stock,
    Origin.VEGETATION: _vegetation_stock,
    Origin.CONSUMPTION: _consumption_stock,
    Origin.TRANSPORT: _transport_stock,
    Origin.INDUSTRIAL_PRODUCTION: _production,
    Origin.AGRICULTURAL_PRODUCTION: _agricultural_input,
}


# --------------------------------------------------------------------------
# Le resultat
# --------------------------------------------------------------------------


class AggregationAnomaly(str, Enum):
    NOT_COMPUTABLE_SOURCE = "not_computable_source"
    MISSING_MODULE = "missing_module"


@dataclass(frozen=True, slots=True)
class AggregatedStock:
    source: StockSource
    value_t: float | None
    selected: bool


@dataclass(frozen=True, slots=True)
class AggregationResult:
    profile: Profile
    stocks: tuple[AggregatedStock, ...]
    anomalies: tuple[AggregationAnomaly, ...] = ()
    explanations: tuple[str, ...] = ()

    def stock(self, identifier: str) -> AggregatedStock:
        """Une source par sa cle, par exemple `industrial:concrete` ou `rails`.

        Les cles sont uniques sur l'ensemble des sources.
        """
        for aggregated in self.stocks:
            if aggregated.source.key == identifier:
                return aggregated
        raise KeyError(f"source absente de l'agregation : {identifier}")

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

    def by_material(self, material: StockMaterial) -> float | None:
        """Le total d'une matiere, sources retenues seulement."""
        return self._sum(
            a.value_t
            for a in self.stocks
            if a.source.material is material and a.selected
        )

    def all_materials(self) -> dict[StockMaterial, float | None]:
        return {m: self.by_material(m) for m in StockMaterial}

    def by_origin(self, origin: Origin) -> float | None:
        return self._sum(
            a.value_t
            for a in self.stocks
            if a.source.origin is origin and a.selected
        )

    @property
    def total_t(self) -> float | None:
        """Le stock total du quartier, matieres du classeur et nouveautes comprises."""
        return self._sum(a.value_t for a in self.stocks if a.selected)

    @property
    def workbook_materials_total_t(self) -> float | None:
        """Le total restreint aux dix-neuf matieres du classeur."""
        return self._sum(
            a.value_t
            for a in self.stocks
            if a.selected and a.source.material in WORKBOOK_MATERIALS
        )

    @property
    def not_computable_sources(self) -> tuple[str, ...]:
        return tuple(
            a.source.key
            for a in self.stocks
            if a.selected and a.value_t is None
        )

    def composition_by_origin(self, material: StockMaterial) -> dict[Origin, float | None]:
        """D'ou vient chaque tonne d'une matiere.

        C'est ce qui permettrait, le jour ou des taux de traitement par
        origine seraient publies, de les appliquer sans changer de structure.
        """
        composition: dict[Origin, float | None] = {}
        for aggregated in self.stocks:
            if aggregated.source.material is not material or not aggregated.selected:
                continue
            origin = aggregated.source.origin
            if origin not in composition:
                composition[origin] = 0.0
            if composition[origin] is None or aggregated.value_t is None:
                composition[origin] = None
            else:
                composition[origin] += aggregated.value_t
        return composition



def aggregate_stocks(state: DistrictState) -> AggregationResult:
    """Rassemble les stocks des modules par matiere.

    Le profil est celui de l'etat.
    """
    stocks: list[AggregatedStock] = []
    anomalies: list[AggregationAnomaly] = []

    for source in SOURCES:
        value, selected = _EXTRACTORS[source.origin](state, source.key)
        if selected and value is None:
            anomaly = (
                AggregationAnomaly.MISSING_MODULE
                if getattr(state, ORIGIN_FIELD[source.origin]) is None
                else AggregationAnomaly.NOT_COMPUTABLE_SOURCE
            )
            if anomaly not in anomalies:
                anomalies.append(anomaly)
        stocks.append(
            AggregatedStock(source=source, value_t=value, selected=selected)
        )

    explanations = [
        WORKBOOK_MIX_REASON,
        "la biomasse arboree a sa propre matiere, distincte du bois d'oeuvre : "
        "c'est le « timber » du classeur, qui n'y met que les arbres",
        f"profil {french(state.profile)} : "
        "la pierre meuliere est comptee comme vingtieme matiere, et les "
        "bus et trains sont hors perimetre",
        "une source hors perimetre ne contribue a aucun total ; une source "
        "retenue mais non calculable rend le total non calculable a son tour. "
        "Les deux situations sont distinctes et le resultat les separe.",
    ]

    return AggregationResult(
        profile=state.profile,
        stocks=tuple(stocks),
        anomalies=tuple(anomalies),
        explanations=tuple(explanations),
    )


