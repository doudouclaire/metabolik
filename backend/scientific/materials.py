"""The single registry of material names.

Decision of the user, 11 November 2026 (optimisation 1): one name per
material, in English, for the whole engine. Every material enumeration of the
engine -- stocks, annual flows, waste streams, building materials, raw
materials of the composition layer -- takes its values from this registry, and
a test checks that none strays from it. The Sankey uses these names directly,
without a translation table.

Each material also carries its French label, ready for the French option of
the future user interface.
"""

from __future__ import annotations

from enum import Enum
from types import MappingProxyType
from typing import Mapping


class Material(str, Enum):
    # raw materials (composition layer)
    CLAY = "clay"
    SAND = "sand"
    LIMESTONE = "limestone"
    GRANITE = "granite"
    METAL = "metal"
    OIL = "oil"
    TIMBER = "timber"
    PLANT = "plant"
    ANIMAL = "animal"
    WATER = "water"
    OTHERS = "others"
    MILLSTONE = "millstone"
    NITROGEN = "nitrogen"
    # materials and products
    CEMENT = "cement"
    AGGREGATE = "aggregate"
    CONCRETE = "concrete"
    TERRACOTTA = "terracotta"
    BRICK = "brick"
    TIMBER_FRAME = "timber_frame"
    CONCRETE_BRICK = "concrete_brick"
    CONCRETE_TIMBER = "concrete_timber"
    STEEL_BRICK = "steel_brick"
    STEEL_TIMBER = "steel_timber"
    STEEL = "steel"
    IRON = "iron"
    ALUMINUM = "aluminum"
    ZINC = "zinc"
    WOOD = "wood"
    PAPER = "paper"
    PLASTIC = "plastic"
    GLASS = "glass"
    RUBBER = "rubber"
    ASPHALT = "asphalt"
    FERTILISER = "fertiliser"
    CLOTHING = "clothing"
    # waste streams
    ORGANIC_FOOD_WASTE = "organic_food_waste"
    ORGANIC_GREEN_WASTE = "organic_green_waste"


FRENCH_LABEL: Mapping[Material, str] = MappingProxyType(
    {
        Material.CLAY: "argile",
        Material.SAND: "sable",
        Material.LIMESTONE: "calcaire",
        Material.GRANITE: "granit",
        Material.METAL: "métal",
        Material.OIL: "pétrole",
        Material.TIMBER: "bois sur pied",
        Material.PLANT: "végétal",
        Material.ANIMAL: "animal",
        Material.WATER: "eau",
        Material.OTHERS: "autres",
        Material.MILLSTONE: "pierre meulière",
        Material.NITROGEN: "azote",
        Material.CEMENT: "ciment",
        Material.AGGREGATE: "granulat",
        Material.CONCRETE: "béton",
        Material.TERRACOTTA: "terre cuite",
        Material.BRICK: "brique",
        Material.TIMBER_FRAME: "ossature bois",
        Material.CONCRETE_BRICK: "béton des bâtiments en brique",
        Material.CONCRETE_TIMBER: "béton des bâtiments en bois",
        Material.STEEL_BRICK: "acier des bâtiments en brique",
        Material.STEEL_TIMBER: "acier des bâtiments en bois",
        Material.STEEL: "acier",
        Material.IRON: "fer",
        Material.ALUMINUM: "aluminium",
        Material.ZINC: "zinc",
        Material.WOOD: "bois",
        Material.PAPER: "papier",
        Material.PLASTIC: "plastique",
        Material.GLASS: "verre",
        Material.RUBBER: "caoutchouc",
        Material.ASPHALT: "bitume",
        Material.FERTILISER: "engrais",
        Material.CLOTHING: "textile",
        Material.ORGANIC_FOOD_WASTE: "déchets organiques alimentaires",
        Material.ORGANIC_GREEN_WASTE: "déchets verts",
    }
)

NAMES: frozenset[str] = frozenset(m.value for m in Material)


def french(name: str) -> str:
    """The French label of a material name, for the user interface."""
    return FRENCH_LABEL[Material(name)]
