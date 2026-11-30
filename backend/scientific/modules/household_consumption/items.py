"""Les postes de consommation des habitants : leur definition, leur matiere.

Optimisation 6 (11 novembre 2026) : separe du calcul, avec les ratios de
reference dans `ratios.py`. Le paquet les reexporte tous.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Mapping


# Les deux entrees de population.
RESIDENTS_ROW = 3
HOUSEHOLDS_ROW = 4

# Le taux de gaspillage alimentaire.
WASTAGE_RATE_ROW = 66

TOLERANCE = 1e-9


class Base(str, Enum):
    """Sur quoi le ratio est multiplie."""

    RESIDENT = "resident"
    HOUSEHOLD = "household"


class Group(str, Enum):
    FOOD = "food"
    PACKAGING = "packaging"
    FURNITURE = "furniture"
    CURRENT_PRODUCTS = "current_products"
    CLOTHING = "clothing"
    APPLIANCES = "appliances"


class ConsumptionRegime(str, Enum):
    """Comment le poste se renouvelle."""

    ANNUAL = "annual"
    AMORTIZED = "amortized"


class ConsumptionMaterial(str, Enum):
    """Nomenclature du classeur : les noms des matieres de stock."""

    PLANT = "plant"
    ANIMAL = "animal"
    PLASTIC = "plastic"
    PAPER = "paper"
    GLASS = "glass"
    WOOD = "wood"
    STEEL = "steel"
    ALUMINUM = "aluminum"
    WATER = "water"
    OTHERS = "others"


class ConsumptionAnomaly(str, Enum):
    MISSING_POPULATION = "missing_population"
    MISSING_RATIO = "missing_ratio"
    NEGATIVE_RATIO = "negative_ratio"
    MISSING_LIFETIME = "missing_lifetime"
    ZERO_LIFETIME = "zero_lifetime"
    NEGATIVE_LIFETIME = "negative_lifetime"
    MISSING_WASTAGE_RATE = "missing_wastage_rate"
    WASTAGE_RATE_OUTSIDE_INTERVAL = "wastage_rate_outside_interval"


@dataclass(frozen=True, slots=True)
class ItemDefinition:
    """Un poste de consommation, et les entrees qu'il lit."""

    key: str
    label: str
    group: Group
    material: ConsumptionMaterial
    base: Base
    regime: ConsumptionRegime
    ratio_row: int | None
    lifetime_row: int | None
    new_in_v1: bool = False

    @property
    def material_aggregate(self) -> str:
        """La matiere de stock sous laquelle le classeur additionne le poste."""
        return self.material.value

    def __post_init__(self) -> None:
        if self.new_in_v1:
            if self.ratio_row is not None:
                raise ValueError(
                    f"{self.key} : un poste nouveau en V1 n'a pas d'entree "
                    "de ratio dans le classeur"
                )
        elif self.ratio_row is None:
            raise ValueError(
                f"{self.key} : un poste du classeur doit porter son entree de ratio"
            )
        if self.regime is ConsumptionRegime.AMORTIZED and self.lifetime_row is None:
            raise ValueError(
                f"{self.key} : un poste amorti doit porter une duree de vie"
            )
        if self.regime is ConsumptionRegime.ANNUAL and self.lifetime_row is not None:
            raise ValueError(
                f"{self.key} : un poste annuel ne porte pas de duree de vie"
            )


# Les dix-huit postes du classeur, dans son ordre, plus les deux emballages
# metalliques de la V1. `material_aggregate` donne la matiere de stock ou le
# poste est additionne : c'est ce qui permet a l'etape d'agregation de verifier
# qu'aucun poste n'est oublie.
ITEMS: tuple[ItemDefinition, ...] = (
    # --- alimentation et boisson : consomme dans l'annee ---
    ItemDefinition(
        key="alimentation_vegetale",
        label="alimentation d'origine vegetale",
        group=Group.FOOD,
        material=ConsumptionMaterial.PLANT,
        base=Base.RESIDENT,
        regime=ConsumptionRegime.ANNUAL,
        ratio_row=63,
        lifetime_row=None,
    ),
    ItemDefinition(
        key="alimentation_animale",
        label="alimentation d'origine animale",
        group=Group.FOOD,
        material=ConsumptionMaterial.ANIMAL,
        base=Base.RESIDENT,
        regime=ConsumptionRegime.ANNUAL,
        ratio_row=64,
        lifetime_row=None,
    ),
    ItemDefinition(
        key="eau_de_boisson",
        label="eau de boisson",
        group=Group.FOOD,
        material=ConsumptionMaterial.WATER,
        base=Base.RESIDENT,
        regime=ConsumptionRegime.ANNUAL,
        ratio_row=65,
        lifetime_row=None,
    ),
    # --- emballages : consommes dans l'annee ---
    ItemDefinition(
        key="emballages_plastique",
        label="plastique des emballages",
        group=Group.PACKAGING,
        material=ConsumptionMaterial.PLASTIC,
        base=Base.RESIDENT,
        regime=ConsumptionRegime.ANNUAL,
        ratio_row=69,
        lifetime_row=None,
    ),
    ItemDefinition(
        key="emballages_papier",
        label="papier et carton des emballages",
        group=Group.PACKAGING,
        material=ConsumptionMaterial.PAPER,
        base=Base.RESIDENT,
        regime=ConsumptionRegime.ANNUAL,
        ratio_row=70,
        lifetime_row=None,
    ),
    ItemDefinition(
        key="emballages_verre",
        label="verre des emballages",
        group=Group.PACKAGING,
        material=ConsumptionMaterial.GLASS,
        base=Base.RESIDENT,
        regime=ConsumptionRegime.ANNUAL,
        ratio_row=71,
        lifetime_row=None,
    ),
    # --- nouveaux en V1 : les emballages metalliques ---
    # Le classeur ne connait que le plastique, le papier et le verre dans ses
    # emballages. Les 6,5 % de metal publies par France Strategie n'avaient
    # donc aucun poste pour les porter : ils sont ajoutes ici, sur decision du
    # 8 novembre 2026, et n'existent qu'en profil V1.
    ItemDefinition(
        key="emballages_acier",
        label="acier des emballages",
        group=Group.PACKAGING,
        material=ConsumptionMaterial.STEEL,
        base=Base.RESIDENT,
        regime=ConsumptionRegime.ANNUAL,
        ratio_row=None,
        lifetime_row=None,
        new_in_v1=True,
    ),
    ItemDefinition(
        key="emballages_aluminium",
        label="aluminium des emballages",
        group=Group.PACKAGING,
        material=ConsumptionMaterial.ALUMINUM,
        base=Base.RESIDENT,
        regime=ConsumptionRegime.ANNUAL,
        ratio_row=None,
        lifetime_row=None,
        new_in_v1=True,
    ),
    # --- mobilier : amorti sur 20 ans ---
    ItemDefinition(
        key="mobilier_plastique",
        label="plastique du mobilier",
        group=Group.FURNITURE,
        material=ConsumptionMaterial.PLASTIC,
        base=Base.RESIDENT,
        regime=ConsumptionRegime.AMORTIZED,
        ratio_row=74,
        lifetime_row=76,
    ),
    ItemDefinition(
        key="mobilier_bois",
        label="bois du mobilier",
        group=Group.FURNITURE,
        material=ConsumptionMaterial.WOOD,
        base=Base.RESIDENT,
        regime=ConsumptionRegime.AMORTIZED,
        ratio_row=75,
        lifetime_row=76,
    ),
    # --- produits courants : trois durees de vie distinctes ---
    ItemDefinition(
        key="produits_courants_plastique",
        label="plastique des produits courants",
        group=Group.CURRENT_PRODUCTS,
        material=ConsumptionMaterial.PLASTIC,
        base=Base.RESIDENT,
        regime=ConsumptionRegime.AMORTIZED,
        ratio_row=79,
        lifetime_row=82,
    ),
    ItemDefinition(
        key="produits_courants_papier",
        label="papier des produits courants",
        group=Group.CURRENT_PRODUCTS,
        material=ConsumptionMaterial.PAPER,
        base=Base.RESIDENT,
        regime=ConsumptionRegime.AMORTIZED,
        ratio_row=80,
        lifetime_row=83,
    ),
    ItemDefinition(
        key="produits_courants_verre",
        label="verre des produits courants",
        group=Group.CURRENT_PRODUCTS,
        material=ConsumptionMaterial.GLASS,
        base=Base.RESIDENT,
        regime=ConsumptionRegime.AMORTIZED,
        ratio_row=81,
        lifetime_row=84,
    ),
    # --- habillement : amorti sur 5 ans ---
    ItemDefinition(
        key="habillement_vegetal",
        label="fibres vegetales de l'habillement (coton)",
        group=Group.CLOTHING,
        material=ConsumptionMaterial.PLANT,
        base=Base.RESIDENT,
        regime=ConsumptionRegime.AMORTIZED,
        ratio_row=87,
        lifetime_row=91,
    ),
    ItemDefinition(
        key="habillement_animal",
        label="fibres animales de l'habillement (laine)",
        group=Group.CLOTHING,
        material=ConsumptionMaterial.ANIMAL,
        base=Base.RESIDENT,
        regime=ConsumptionRegime.AMORTIZED,
        ratio_row=88,
        lifetime_row=91,
    ),
    ItemDefinition(
        key="habillement_plastique",
        label="fibres synthetiques de l'habillement",
        group=Group.CLOTHING,
        material=ConsumptionMaterial.PLASTIC,
        base=Base.RESIDENT,
        regime=ConsumptionRegime.AMORTIZED,
        ratio_row=89,
        lifetime_row=91,
    ),
    ItemDefinition(
        key="habillement_autres",
        label="autres materiaux de l'habillement",
        group=Group.CLOTHING,
        material=ConsumptionMaterial.OTHERS,
        base=Base.RESIDENT,
        regime=ConsumptionRegime.AMORTIZED,
        ratio_row=90,
        lifetime_row=91,
    ),
    # --- electromenager : par MENAGE, amorti sur 12 ans ---
    ItemDefinition(
        key="electromenager_acier",
        label="acier du gros electromenager",
        group=Group.APPLIANCES,
        material=ConsumptionMaterial.STEEL,
        base=Base.HOUSEHOLD,
        regime=ConsumptionRegime.AMORTIZED,
        ratio_row=94,
        lifetime_row=97,
    ),
    ItemDefinition(
        key="electromenager_plastique",
        label="plastique du gros electromenager",
        group=Group.APPLIANCES,
        material=ConsumptionMaterial.PLASTIC,
        base=Base.HOUSEHOLD,
        regime=ConsumptionRegime.AMORTIZED,
        ratio_row=95,
        lifetime_row=97,
    ),
    ItemDefinition(
        key="electromenager_aluminium",
        label="aluminium du gros electromenager",
        group=Group.APPLIANCES,
        material=ConsumptionMaterial.ALUMINUM,
        base=Base.HOUSEHOLD,
        regime=ConsumptionRegime.AMORTIZED,
        ratio_row=96,
        lifetime_row=97,
    ),
)

BY_KEY: Mapping[str, ItemDefinition] = {p.key: p for p in ITEMS}
