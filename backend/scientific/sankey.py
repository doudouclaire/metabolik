"""Le graphe du Sankey : le metabolisme d'un quartier en aretes.

Le graphe est assemble a partir d'un `Metabolism` deja calcule. Il ne
calcule aucune masse nouvelle : il range celles du moteur en colonnes, comme
les diagrammes tires du classeur d'origine.

    0  matieres premieres   clay, sand, limestone, metal, oil, timber...
    1  materiaux            cement, aggregate, glass, steel, wood, plastic...
    2  materiaux composes   concrete, paper
    3  composants           batiments, routes, emballages, voitures...
    4  categories           residential, commercial-public,
                            infrastructure-transport...
    5  devenir              maintenance, repurpose, demolition
    6  destinations         stock, collected waste, consumed
    7  detail et sorties    concrete_s, steel_w, food_c... ; exported goods,
                            exported food, bio-processes (S71)
    8  traitement           recycled, landfill, incinerated, composted,
                            exported waste

**Chaque noeud intermediaire est equilibre** : ce qui y entre en sort. Les
matieres premieres sont les seules sources, et leur total egale le stock du
quartier ; les noeuds de detail, les destinations de traitement et les biens
exportes sont les seuls puits. C'est la condition du diagramme, verifiee par
`Sankey.imbalances()` et par les tests, en plus du bilan du quartier
(`balance.district_balance`).

Decisions appliquees :

- S55 : les noeuds que le classeur distinguait par une espace finale restent
  distincts, sous des noms clairs : « animal (production) », « iron
  (production) ». Le vegetal, lui, n'a qu'un noeud « plant » (S68). Chaque noeud garde son nom
  du classeur (`workbook_name`), qui sert a la comparaison avec les 207
  aretes.
- S66 : une seule categorie « industrial », alimentee par
  « industrial-building » et « industrial-production », comme dans les
  diagrammes du classeur. Elle part vers le devenir du bati, les biens
  exportes et les dechets de production.
- S58 : le flux d'une categorie est partage selon la part exacte de chaque
  devenir, calculee par l'annualisation (le classeur, S15, le partageait au
  prorata des taux).
- S56 : le stock restant est partage entre maintenance et
  reconversion au prorata de leurs taux, comme dans le classeur, la
  demolition n'en recevant rien.
- S57 : les emballages metalliques suivent metal, acier ou aluminium,
  emballages, puis dechets.
- S59 : stocks et flux annuels cohabitent dans le meme diagramme.
- S82 : une seule categorie « infrastructure-transport », qui reunit les
  infrastructures (routes, parkings, espaces publics, rails) et les
  vehicules, a la place de « infrastructure » et « transportation ».

**L'agriculture est une categorie comme l'industrie** (S72). Ses intrants
sont dans le stock du quartier et partent des matieres premieres communes
(S68) : l'eau d'irrigation et d'abreuvement de « water », l'aliment importe de
« plant », l'azote de « nitrogen » par « fertiliser ». Ils traversent les
composants « crops » et « livestock », puis la categorie « agriculture », qui
part vers « exported food » (A6), vers les dechets collectes (les pertes a la
recolte, traitees par le module dechets aux taux des dechets alimentaires,
S70) et vers un seul noeud « bio-processes » (S69), le solde des deux postes
residuels du moteur. L'aliment cede par les cultures a l'elevage reste interne
a la categorie. Un solde qui apporte de la matiere part d'un noeud
« bio-processes » place a gauche, comme une source. Les batiments agricoles
(S73) y entrent par « agricultural-building » et en sortent par la
maintenance, la reconversion et la demolition, comme le bati industriel.

**La pierre meuliere a son detail** (S69) : `millstone_s` et `millstone_w`.
Le moteur la verse dans la filiere de dechet du calcaire, dont elle herite
les taux (S33) ; le graphe isole sa part, et repartit le traitement du
calcaire au prorata. C'est exact, la cascade des dechets etant lineaire a
taux egaux.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Iterable, Mapping

from . import compositions, transitions
from .aggregation import (
    StockMaterial,
    FlowMaterial,
    Metabolism,
    Origin,
)
from . import balance as balances
from .balance import district_balance
from .compositions import CompositeMaterial, RawMaterial
from .modules import household_consumption as hc
from .modules import waste
from .profiles import Profile

TOLERANCE_T = 1e-6


# --------------------------------------------------------------------------
# Les noeuds
# --------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Node:
    name: str
    column: int
    workbook_name: str


# Les noms du classeur pour les noeuds renommes en V1 (S55). Tous les autres
# portent le meme nom dans les deux.
WORKBOOK_NAME: Mapping[str, str] = {
    "animal (production)": "animal",
    "iron (production)": "iron",
}

RAW_MATERIALS = (
    "clay", "sand", "limestone", "granite", "metal", "oil", "timber",
    "plant", "animal", "animal (production)", "water", "others",
    "millstone", "nitrogen",
)
COMPOSITES = ("concrete", "paper")
COMPONENTS = (
    "residential-building", "com-pub-building", "industrial-building",
    "food-drinks", "packages", "furniture", "consumer-products", "clothing",
    "appliances", "industrial-production", "roads", "parking lot",
    "impermeable public space", "railway", "cars", "bus", "train",
    "crops", "livestock", "agricultural-building",
)
CATEGORIES = (
    "residential", "commercial-public", "industrial", "agriculture",
    "infrastructure-transport", "greenspace",
)
FATES = ("maintenance", "repurpose", "demolition")

# --- l'agriculture (S72) ---
AGRICULTURAL_OUTPUTS = ("exported food", "slaughter co-products")
# S69 : les deux postes residuels du moteur sont reunis en un seul noeud.
# Un solde qui apporte de la matiere part d'un second noeud, a gauche, qui
# porte la meme etiquette sur le dessin.
BIO_PROCESSES = "bio-processes"
BIO_PROCESSES_SUPPLY = "bio-processes (in)"
RESIDUES = (BIO_PROCESSES, BIO_PROCESSES_SUPPLY)
DISPLAY_LABEL: Mapping[str, str] = {BIO_PROCESSES_SUPPLY: BIO_PROCESSES}

# S71 : ce qui quitte le quartier sans passer par le stock ni les dechets se
# lit au niveau du detail par matiere (millstone_s, food_c...), colonne 7.
DISTRICT_OUTPUTS = (
    "exported goods", "exported food", "slaughter co-products", BIO_PROCESSES,
)
DESTINATIONS = ("stock", "collected waste", "consumed")
TREATMENTS = (
    "recycled", "composted", "incinerated", "landfill", "exported waste",
)


def node_column(name: str) -> int:
    if name in RAW_MATERIALS or name == BIO_PROCESSES_SUPPLY:
        return 0
    if name in DISTRICT_OUTPUTS:
        return 7
    if name in COMPOSITES:
        return 2
    if name in COMPONENTS:
        return 3
    if name in CATEGORIES:
        return 4
    if name in FATES:
        return 5
    if name in DESTINATIONS:
        return 6
    if name in TREATMENTS:
        return 8
    if name.endswith(("_s", "_w", "_c")):
        return 7
    return 1


# --- les materiaux, depuis la nomenclature des stocks ---

# Le nom de noeud d'un materiau est son nom du registre (materials.py), sauf
# pour deux produits : les paves de granit et l'engrais azote.
MATERIAL_PRODUCT: Mapping[StockMaterial, str] = {
    StockMaterial.GRANITE: "pavings",
    StockMaterial.NITROGEN: "fertiliser",
}


def material_name(material: StockMaterial) -> str:
    return MATERIAL_PRODUCT.get(material, material.value)

# Les materiaux renommes selon leur origine (S55).
MATERIAL_NAME_BY_ORIGIN: Mapping[tuple[Origin, StockMaterial], str] = {
    (Origin.INDUSTRIAL_PRODUCTION, StockMaterial.ANIMAL): "animal (production)",
    (Origin.INDUSTRIAL_PRODUCTION, StockMaterial.IRON): "iron (production)",
}

# --- la couche amont : de quoi chaque materiau est fait ---

RAW_MATERIAL_NAME: Mapping[RawMaterial, str] = {
    RawMaterial.CLAY: "clay",
    RawMaterial.SAND: "sand",
    RawMaterial.LIMESTONE: "limestone",
    RawMaterial.WATER: "water",
    RawMaterial.OTHERS: "others",
    RawMaterial.PLANT: "plant",
    RawMaterial.OIL: "oil",
    # Le papier est fait de bois : le classeur fait passer l'arete par le
    # materiau « wood », lui-meme issu de « timber ».
    RawMaterial.WOOD: "wood",
    RawMaterial.NITROGEN: "nitrogen",
}

COMPOSITE_NAME: Mapping[CompositeMaterial, str] = {
    CompositeMaterial.CONCRETE: "concrete",
    CompositeMaterial.CEMENT: "cement",
    CompositeMaterial.AGGREGATE: "aggregate",
    CompositeMaterial.GLASS: "glass",
    CompositeMaterial.TERRACOTTA: "terracotta",
    CompositeMaterial.PAPER: "paper",
    CompositeMaterial.RUBBER: "rubber",
    CompositeMaterial.FERTILISER: "fertiliser",
}

# L'ordre compte : un compose doit etre traite avant ses composants, pour
# que leur total comprenne ce qu'il leur demande.
COMPOSITES_ORDER = (
    CompositeMaterial.CONCRETE,
    CompositeMaterial.CEMENT,
    CompositeMaterial.AGGREGATE,
    CompositeMaterial.GLASS,
    CompositeMaterial.TERRACOTTA,
    CompositeMaterial.PAPER,
    CompositeMaterial.RUBBER,
    CompositeMaterial.FERTILISER,
)

# Les materiaux qui remontent 1 pour 1 vers une matiere premiere.
ONE_TO_ONE: tuple[tuple[str, str], ...] = (
    ("wood", "timber"),
    ("plastic", "oil"),
    ("asphalt", "oil"),
    ("steel", "metal"),
    ("aluminum", "metal"),
    ("iron", "metal"),
    ("iron (production)", "metal"),
    ("zinc", "metal"),
    ("pavings", "granite"),
)

# --- les composants et leurs categories ---

BUILDING_COMPONENT = {
    "residential": "residential-building",
    "commercial_public": "com-pub-building",
    "industrial": "industrial-building",
    "agricultural": "agricultural-building",
}
INFRASTRUCTURE_COMPONENT = {
    "roadway": "roads",
    "parking": "parking lot",
    "impervious_space": "impermeable public space",
    "rails": "railway",
    # les granulats sous l'enrobe (S88) vont aux memes composants que l'enrobe
    "roadway_aggregate": "roads",
    "parking_aggregate": "parking lot",
}
GROUP_COMPONENT: Mapping[hc.Group, str] = {
    hc.Group.FOOD: "food-drinks",
    hc.Group.PACKAGING: "packages",
    hc.Group.FURNITURE: "furniture",
    hc.Group.CURRENT_PRODUCTS: "consumer-products",
    hc.Group.CLOTHING: "clothing",
    hc.Group.APPLIANCES: "appliances",
}
ITEM_GROUP: Mapping[str, hc.Group] = {
    p.key: p.group for p in hc.ITEMS
}
VEHICLE_COMPONENT = {"cars": "cars", "bus": "bus", "trains": "train"}
AGRICULTURAL_INPUT_COMPONENT = {
    "irrigation": "crops",
    "azote": "crops",
    "aliment_importe": "livestock",
    "abreuvement": "livestock",
}

COMPONENT_CATEGORY: Mapping[str, str] = {
    "residential-building": "residential",
    "com-pub-building": "commercial-public",
    "industrial-building": "industrial",
    "industrial-production": "industrial",
    **{c: "residential" for c in GROUP_COMPONENT.values()},
    **{c: "infrastructure-transport" for c in INFRASTRUCTURE_COMPONENT.values()},
    **{c: "infrastructure-transport" for c in VEHICLE_COMPONENT.values()},
    "crops": "agriculture",
    "livestock": "agriculture",
    "agricultural-building": "agriculture",
}

TRANSITION_CATEGORY: Mapping[transitions.Category, str] = {
    transitions.Category.RESIDENTIAL: "residential",
    transitions.Category.COMMERCIAL_PUBLIC: "commercial-public",
    transitions.Category.INDUSTRIAL: "industrial",
    transitions.Category.INFRASTRUCTURE: "infrastructure-transport",
    transitions.Category.AGRICULTURAL: "agriculture",
}

ORIGIN_CATEGORY: Mapping[Origin, str] = {
    Origin.CONSUMPTION: "residential",
    Origin.TRANSPORT: "infrastructure-transport",
    Origin.VEGETATION: "greenspace",
    Origin.INDUSTRIAL_PRODUCTION: "industrial",
    Origin.AGRICULTURAL_PRODUCTION: "agriculture",
}

# --- la droite du diagramme : le detail par matiere ---

# Le detail par matiere reprend le nom du registre, sauf les deux flux
# organiques, reunis dans un seul noeud comme dans le classeur.
DETAIL_NAME: Mapping[FlowMaterial, str] = {
    FlowMaterial.ORGANIC_FOOD: "organic waste",
    FlowMaterial.ORGANIC_GREEN_SPACES: "organic waste",
}


def detail_name(material) -> str:
    return DETAIL_NAME.get(FlowMaterial(material.value), material.value)

# Le stock restant des espaces verts porte un autre nom dans le classeur.
REMAINING_STOCK_NAME: Mapping[FlowMaterial, str] = {
    FlowMaterial.ORGANIC_GREEN_SPACES: "organic product",
}

TREATMENT_NAME: Mapping[waste.Destination, str] = {
    waste.Destination.RECYCLING: "recycled",
    waste.Destination.COMPOSTING: "composted",
    waste.Destination.INCINERATION: "incinerated",
    waste.Destination.LANDFILL: "landfill",
    waste.Destination.EXPORT: "exported waste",
}


# --------------------------------------------------------------------------
# Le graphe
# --------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Edge:
    source: str
    target: str
    mass_t: float | None


@dataclass(frozen=True, slots=True)
class Sankey:
    profile: Profile
    edges: tuple[Edge, ...]
    # Les noeuds dont la colonne depend du sens de leur arete : un poste
    # residuel qui apporte de la matiere se place a gauche (S67).
    imposed_columns: Mapping[str, int] = field(default_factory=dict)

    def column(self, name: str) -> int:
        return self.imposed_columns.get(name, node_column(name))

    @property
    def nodes(self) -> tuple[Node, ...]:
        names: dict[str, None] = {}
        for a in self.edges:
            names.setdefault(a.source)
            names.setdefault(a.target)
        return tuple(
            Node(n, self.column(n), WORKBOOK_NAME.get(n, n)) for n in names
        )

    @property
    def is_computable(self) -> bool:
        return all(a.mass_t is not None for a in self.edges)

    @staticmethod
    def _sum(values: Iterable[float | None]) -> float | None:
        total = 0.0
        for v in values:
            if v is None:
                return None
            total += v
        return total

    def entry(self, name: str) -> float | None:
        return self._sum(a.mass_t for a in self.edges if a.target == name)

    def output(self, name: str) -> float | None:
        return self._sum(a.mass_t for a in self.edges if a.source == name)

    @property
    def sources(self) -> tuple[str, ...]:
        targets = {a.target for a in self.edges}
        return tuple(n.name for n in self.nodes if n.name not in targets)

    @property
    def sinks(self) -> tuple[str, ...]:
        origins = {a.source for a in self.edges}
        return tuple(n.name for n in self.nodes if n.name not in origins)

    @property
    def sources_total_t(self) -> float | None:
        return self._sum(self.output(n) for n in self.sources)

    @property
    def sinks_total_t(self) -> float | None:
        return self._sum(self.entry(n) for n in self.sinks)

    def imbalances(self) -> dict[str, float | None]:
        """Les noeuds intermediaires dont l'entree differe de la sortie.

        Vide quand le diagramme est juste. Un noeud non calculable y figure
        avec None : on ne sait pas, ce n'est pas un equilibre.
        """
        result: dict[str, float | None] = {}
        sources, sinks = set(self.sources), set(self.sinks)
        for n in self.nodes:
            if n.name in sources or n.name in sinks:
                continue
            entry, output = self.entry(n.name), self.output(n.name)
            if entry is None or output is None:
                result[n.name] = None
            elif abs(entry - output) > TOLERANCE_T:
                result[n.name] = entry - output
        return result

    def by_workbook_name(self) -> dict[tuple[str, str], float | None]:
        """Les aretes regroupees sous les noms du classeur (S55)."""
        total: dict[tuple[str, str], float | None] = defaultdict(float)
        for a in self.edges:
            key = (WORKBOOK_NAME.get(a.source, a.source),
                   WORKBOOK_NAME.get(a.target, a.target))
            if total[key] is None or a.mass_t is None:
                total[key] = None
            else:
                total[key] += a.mass_t
        return dict(total)


class _Assembler:
    """Accumule les aretes, en additionnant celles qui partagent leurs noeuds."""

    def __init__(self) -> None:
        self._masses: dict[tuple[str, str], float | None] = {}

    def add(self, source: str, target: str, mass: float | None) -> None:
        key = (source, target)
        if key not in self._masses:
            self._masses[key] = mass
        elif self._masses[key] is None or mass is None:
            self._masses[key] = None
        else:
            self._masses[key] += mass

    def exists(self, node: str) -> bool:
        return any(node in key for key in self._masses)

    def output(self, node: str) -> float | None:
        total = 0.0
        for (source, _), mass in self._masses.items():
            if source == node:
                if mass is None:
                    return None
                total += mass
        return total

    def edges(self) -> tuple[Edge, ...]:
        return tuple(Edge(s, c, m) for (s, c), m in self._masses.items())


def _times(a: float | None, b: float | None) -> float | None:
    return None if a is None or b is None else a * b


def _sum_or_none(values) -> float | None:
    total = 0.0
    for v in values:
        if v is None:
            return None
        total += v
    return total





def _component(origin: Origin, key: str) -> str | None:
    if origin is Origin.BUILDINGS:
        return BUILDING_COMPONENT[key.split(":")[0]]
    if origin is Origin.INFRASTRUCTURE:
        return INFRASTRUCTURE_COMPONENT[key]
    if origin is Origin.CONSUMPTION:
        return GROUP_COMPONENT[ITEM_GROUP[key]]
    if origin is Origin.TRANSPORT:
        return VEHICLE_COMPONENT[key.split("_")[0]]
    if origin is Origin.INDUSTRIAL_PRODUCTION:
        return "industrial-production"
    if origin is Origin.AGRICULTURAL_PRODUCTION:
        return AGRICULTURAL_INPUT_COMPONENT[key]
    return None  # la vegetation va directement a sa categorie


def build_sankey(m: Metabolism) -> Sankey:
    """Le graphe complet d'un quartier, dans le profil du metabolisme."""
    profile = m.profile
    g = _Assembler()

    # --- 1. materiaux -> composants -> categories (colonnes 1 a 4) ---
    for aggregated in m.stocks.stocks:
        if not aggregated.selected:
            continue
        source = aggregated.source
        material = MATERIAL_NAME_BY_ORIGIN.get(
            (source.origin, source.material), material_name(source.material)
        )
        component = _component(source.origin, source.key)
        if component is None:
            g.add(material, "greenspace", aggregated.value_t)
        else:
            g.add(material, component, aggregated.value_t)
            g.add(component, COMPONENT_CATEGORY[component], aggregated.value_t)

    # --- 2. la couche amont : matieres premieres -> materiaux ---
    for composite in COMPOSITES_ORDER:
        name = COMPOSITE_NAME[composite]
        if not g.exists(name):
            continue
        # un materiau a 0 t garde son arete amont, a 0, comme le classeur
        total = g.output(name)
        recipe = compositions.composition(profile, composite)
        for component, share in recipe.shares.items():
            if share.share == 0:
                continue
            component_name = (
                COMPOSITE_NAME[component]
                if isinstance(component, CompositeMaterial)
                else RAW_MATERIAL_NAME[component]
            )
            # S78 : en V1, le papier vient directement du bois sur pied, et se
            # range avec les materiaux au lieu de se perdre au milieu du
            # diagramme.
            if (composite is CompositeMaterial.PAPER
                    and component is RawMaterial.WOOD):
                component_name = "timber"
            g.add(component_name, name, _times(total, share.share))
    for material, raw_material in ONE_TO_ONE:
        if g.exists(material):
            g.add(raw_material, material, g.output(material))

    # --- 3. categories -> devenir -> stock et dechets (colonnes 4 a 6) ---
    fate_flow: dict[tuple[str, str], float | None] = defaultdict(float)
    fate_stock: dict[tuple[str, str], float | None] = defaultdict(float)

    def accumulate(table, key, value):
        if table[key] is None or value is None:
            table[key] = None
        else:
            table[key] += value

    for f in m.flows.flows:
        if not f.selected:
            continue
        if f.transition is None:
            # un batiment sans transition (aucun batiment agricole : flux nul)
            # garde la categorie de sa paire
            category = (
                TRANSITION_CATEGORY[f.category]
                if f.origin is Origin.BUILDINGS
                else ORIGIN_CATEGORY[f.origin]
            )
            g.add(category, "collected waste", f.annual_flow_t)
            if f.remaining_stock_t is not None:
                g.add(category, "stock", f.remaining_stock_t)
            continue

        category = TRANSITION_CATEGORY[f.category]
        t = f.transition
        rate = t.rate
        maintenance = None if rate is None else rate.maintenance
        repurposing = 0.0 if rate is None or rate.repurposing is None else rate.repurposing

        # S58 : la part exacte de chaque devenir
        flow_shares = {
            "maintenance": t.maintenance_share_t,
            "repurpose": t.repurposing_share_t or 0.0,
            "demolition": t.demolition_share_t,
        }

        # S56 : le stock restant au prorata de maintenance et reconversion
        if maintenance is None or f.remaining_stock_t is None:
            stock_shares = {"maintenance": None, "repurpose": None}
        elif maintenance + repurposing > 0:
            stock_shares = {
                "maintenance": f.remaining_stock_t * maintenance / (maintenance + repurposing),
                "repurpose": f.remaining_stock_t * repurposing / (maintenance + repurposing),
            }
        else:
            stock_shares = {"maintenance": 0.0, "repurpose": 0.0}

        for fate, value in flow_shares.items():
            accumulate(fate_flow, (category, fate), value)
        for fate, value in stock_shares.items():
            accumulate(fate_stock, (category, fate), value)

    for category in CATEGORIES:
        for fate in FATES:
            key = (category, fate)
            if key not in fate_flow and key not in fate_stock:
                continue
            flows = fate_flow.get(key, 0.0)
            stock = fate_stock.get(key, 0.0)
            g.add(
                category, fate,
                None if flows is None or stock is None else flows + stock,
            )
            g.add(fate, "collected waste", flows)
            if fate != "demolition":
                g.add(fate, "stock", stock)

    balance = district_balance(m.state, m.stocks, m.flows)
    g.add("residential", "consumed", balance.consumed_t)
    g.add("industrial", "exported goods", balance.exported_t)

    # l'agriculture : exportations et solde des processus biologiques (S72)
    terms = balances.agricultural_terms(m.state)
    if terms is not None:
        g.add("agriculture", "exported food", terms.export_t)
        if terms.co_products_t:
            g.add("agriculture", "slaughter co-products", terms.co_products_t)
        difference = terms.bio_process_t
        if difference is None or difference >= 0:
            g.add("agriculture", BIO_PROCESSES, difference)
        else:
            g.add(BIO_PROCESSES_SUPPLY, "agriculture", -difference)

    # --- 4. le detail par matiere (colonne 7) ---
    # Les flux de meuliere, verses au calcaire par le moteur (S33), ont leur
    # propre detail (S69).
    millstone = [
        f for f in m.flows.flows
        if f.selected and f.stock_material is StockMaterial.MILLSTONE
    ]
    for material in FlowMaterial:
        name = detail_name(material)
        selected = [
            f for f in m.flows.flows
            if f.selected and f.material is material and f not in millstone
        ]
        if not selected:
            continue
        g.add(
            "collected waste", f"{name}_w",
            _sum_or_none(f.annual_flow_t for f in selected),
        )
        remaining = [f.remaining_stock_t for f in selected if f.remaining_stock_t is not None]
        if remaining:
            stock_name = REMAINING_STOCK_NAME.get(material, name)
            g.add("stock", f"{stock_name}_s", sum(remaining))
    if millstone:
        g.add(
            "collected waste", "millstone_w",
            _sum_or_none(f.annual_flow_t for f in millstone),
        )
        g.add(
            "stock", "millstone_s",
            _sum_or_none(f.remaining_stock_t for f in millstone),
        )

    consumption = m.state.consumption
    if consumption is not None:
        g.add("consumed", "food_c", consumption.not_wasted_feed_t)
        drink = consumption.item("eau_de_boisson")
        if drink.selected:
            g.add("consumed", "drink_c", drink.mass_t)

    # --- 5. le traitement des dechets (colonne 8) ---
    millstone_share = 0.0
    if millstone:
        millstone_flow = _sum_or_none(f.annual_flow_t for f in millstone)
        limestone_flow = m.flows.by_material(FlowMaterial.LIMESTONE)
        millstone_share = (
            None if millstone_flow is None or limestone_flow is None
            else (millstone_flow / limestone_flow if limestone_flow else 0.0)
        )
    for stream in m.fate.streams:
        material = FlowMaterial(stream.material.value)
        name = detail_name(material)
        for destination, mass in stream.by_destination_t.items():
            treatment = TREATMENT_NAME[destination]
            if material is FlowMaterial.LIMESTONE and millstone:
                g.add("millstone_w", treatment, _times(mass, millstone_share))
                remainder = (
                    None if millstone_share is None else 1.0 - millstone_share
                )
                g.add(f"{name}_w", treatment, _times(mass, remainder))
            else:
                g.add(f"{name}_w", treatment, mass)

    columns = {"paper": 1}
    return Sankey(profile=profile, edges=g.edges(), imposed_columns=columns)


