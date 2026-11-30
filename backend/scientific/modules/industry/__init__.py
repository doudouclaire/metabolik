"""Module industriel : bilan matiere simplifie sur une annee de reference.

Specification de l'utilisatrice, 7 novembre 2026.

Pour chaque matiere, le bilan s'ecrit :

    E = PF + D + AS

ou E designe les matieres entrantes, PF les produits finis, D les dechets et
AS les autres sorties.

Les autres sorties peuvent etre saisies. Quand elles ne le sont pas, le moteur
les calcule par solde : AS = E - PF - D. Trois cas sont alors distingues, et
un solde negatif est signale sans jamais etre corrige.

Trois choses que ce module ne fait pas, par decision de perimetre : il ne suit
pas les variations de stocks de matieres, il ne modelise pas les
transformations internes des entreprises, et il ne deduit jamais un flux d'une
donnee absente.

Le calcul est conduit **matiere par matiere**. C'est essentiel : un excedent de
bois ne doit pas compenser un deficit d'acier. Un test le verifie.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from ...values import Status, Value

# Un milligramme, exprime en tonnes. En deca, l'ecart releve de l'arrondi
# en virgule flottante et non d'une incoherence des donnees.
TOLERANCE_T = 1e-9


class IndustrialMaterial(str, Enum):
    """La nomenclature du classeur, conservee telle quelle."""

    PLANT = "plant"
    ANIMAL = "animal"
    ALUMINUM = "aluminum"
    IRON = "iron"
    STEEL = "steel"
    WOOD = "wood"
    PAPER = "paper"
    PLASTIC = "plastic"
    GLASS = "glass"
    OTHERS = "others"


NOMENCLATURE: tuple[IndustrialMaterial, ...] = tuple(IndustrialMaterial)


class OtherOutputsOrigin(str, Enum):
    """D'ou vient la valeur des autres sorties."""

    INPUT = "input"
    COMPUTED_BY_DIFFERENCE = "computed_by_difference"
    NOT_COMPUTABLE = "not_computable"


class IndustryAnomaly(str, Enum):
    """Ce que le moteur signale sans jamais le corriger."""

    NEGATIVE_DIFFERENCE = "negative_difference"
    UNCLOSED_BALANCE = "unclosed_balance"
    MISSING_DATA = "missing_data"
    NEGATIVE_OTHER_OUTPUTS = "negative_other_outputs"


def _number(value: Value | None) -> float | None:
    """Le nombre exploitable, ou None si la donnee manque ou est inconnue.

    Non renseignee et inconnue conduisent au meme refus de calculer, mais
    pour des raisons differentes que le resultat conserve separement.
    """
    if value is None or value.status is Status.UNKNOWN:
        return None
    return value.number


@dataclass(frozen=True, slots=True)
class MaterialInput:
    """Ce que l'utilisateur renseigne pour une matiere, sur une annee.

    Chaque champ laisse a None signifie « non renseigne ». Une Valeur de
    statut INCONNUE signifie « declare inconnu ». Les deux empechent le
    calcul, et le resultat dit laquelle des deux situations s'est produite.
    """

    material: IndustrialMaterial
    entries: Value | None = None
    finished_products: Value | None = None
    waste: Value | None = None
    other_outputs: Value | None = None


@dataclass(frozen=True, slots=True)
class MaterialResult:
    """Le bilan d'une matiere, avec ce qui n'a pas pu etre etabli."""

    material: IndustrialMaterial
    entries: float | None
    finished_products: float | None
    waste: float | None
    other_outputs: float | None
    other_outputs_origin: OtherOutputsOrigin
    gap: float | None
    anomalies: tuple[IndustryAnomaly, ...]
    explanations: tuple[str, ...]

    @property
    def is_coherent(self) -> bool:
        return not self.anomalies

    @property
    def is_computable(self) -> bool:
        return self.other_outputs_origin is not OtherOutputsOrigin.NOT_COMPUTABLE


def compute_material_balance(input_data: MaterialInput) -> MaterialResult:
    """Applique E = PF + D + AS a une seule matiere."""
    entries = _number(input_data.entries)
    finished_products = _number(input_data.finished_products)
    waste = _number(input_data.waste)
    other_outputs = _number(input_data.other_outputs)

    anomalies: list[IndustryAnomaly] = []
    explanations: list[str] = []

    missing = [
        name
        for name, field_name in (
            ("entrees", input_data.entries),
            ("produits finis", input_data.finished_products),
            ("dechets", input_data.waste),
        )
        if _number(field_name) is None
    ]

    # --- cas 1 : les autres sorties sont saisies ---------------------------
    if other_outputs is not None:
        if other_outputs < 0:
            anomalies.append(IndustryAnomaly.NEGATIVE_OTHER_OUTPUTS)
            explanations.append(
                "les autres sorties saisies sont negatives ; valeur conservee telle quelle"
            )

        if missing:
            anomalies.append(IndustryAnomaly.MISSING_DATA)
            explanations.append(
                "bilan non verifiable : "
                + ", ".join(missing)
                + " indisponible(s)"
            )
            gap: float | None = None
        else:
            gap = entries - finished_products - waste - other_outputs  # type: ignore[operator]
            if abs(gap) > TOLERANCE_T:
                anomalies.append(IndustryAnomaly.UNCLOSED_BALANCE)
                explanations.append(
                    f"residu de {gap:+.6g} t entre les entrees et les sorties ; "
                    "conserve et signale, jamais reparti"
                )

        return MaterialResult(
            material=input_data.material,
            entries=entries,
            finished_products=finished_products,
            waste=waste,
            other_outputs=other_outputs,
            other_outputs_origin=OtherOutputsOrigin.INPUT,
            gap=gap,
            anomalies=tuple(anomalies),
            explanations=tuple(explanations),
        )

    # --- cas 2 : les autres sorties se deduisent par solde -----------------
    if missing:
        anomalies.append(IndustryAnomaly.MISSING_DATA)
        explanations.append(
            "autres sorties non calculables : "
            + ", ".join(missing)
            + " indisponible(s). Une donnee absente n'est pas un zero."
        )
        return MaterialResult(
            material=input_data.material,
            entries=entries,
            finished_products=finished_products,
            waste=waste,
            other_outputs=None,
            other_outputs_origin=OtherOutputsOrigin.NOT_COMPUTABLE,
            gap=None,
            anomalies=tuple(anomalies),
            explanations=tuple(explanations),
        )

    difference = entries - finished_products - waste  # type: ignore[operator]

    if abs(difference) <= TOLERANCE_T:
        difference = 0.0
        explanations.append("solde nul : aucune autre sortie pour cette matiere")
    elif difference < 0:
        anomalies.append(IndustryAnomaly.NEGATIVE_DIFFERENCE)
        explanations.append(
            f"incoherence : les sorties depassent les entrees de {-difference:.6g} t. "
            "Le solde negatif est conserve tel quel, sans correction."
        )
    else:
        explanations.append(
            f"autres sorties calculees par solde : {difference:.6g} t"
        )

    return MaterialResult(
        material=input_data.material,
        entries=entries,
        finished_products=finished_products,
        waste=waste,
        other_outputs=difference,
        other_outputs_origin=OtherOutputsOrigin.COMPUTED_BY_DIFFERENCE,
        # Le bilan se ferme par construction : ce zero ne dit rien de la
        # qualite des donnees, il dit seulement comment AS a ete obtenu.
        gap=0.0,
        anomalies=tuple(anomalies),
        explanations=tuple(explanations),
    )


@dataclass(frozen=True, slots=True)
class IndustrialBalance:
    """Le bilan du site, matiere par matiere.

    Aucune methode ne rend un « solde global » : il n'y en a pas. Additionner
    les soldes des dix matieres masquerait les incoherences en les compensant
    entre elles, ce qui est exactement ce qu'il faut eviter.
    """

    results: tuple[MaterialResult, ...]

    def by_material(self, material: IndustrialMaterial) -> MaterialResult:
        for result in self.results:
            if result.material is material:
                return result
        raise KeyError(f"matiere absente du bilan : {material}")

    @property
    def materials_in_anomaly(self) -> tuple[IndustrialMaterial, ...]:
        return tuple(r.material for r in self.results if r.anomalies)

    @property
    def not_computable_materials(self) -> tuple[IndustrialMaterial, ...]:
        return tuple(r.material for r in self.results if not r.is_computable)

    @property
    def is_coherent(self) -> bool:
        return not self.materials_in_anomaly

    def total(self, field_name: str) -> float | None:
        """Somme d'un poste sur les dix matieres.

        Rend None des qu'une matiere manque : un total partiel presente comme
        complet serait trompeur.
        """
        subtotal = 0.0
        for result in self.results:
            value = getattr(result, field_name)
            if value is None:
                return None
            subtotal += value
        return subtotal


def compute_industrial_balance(
    input_items: list[MaterialInput] | tuple[MaterialInput, ...],
) -> IndustrialBalance:
    """Calcule le bilan des dix matieres de la nomenclature.

    Les matieres absentes de la saisie sont traitees comme non renseignees :
    elles figurent dans le resultat, marquees non calculables. Elles ne
    disparaissent pas du bilan, car une matiere oubliee et une matiere nulle
    ne sont pas la meme chose.
    """
    provided = {input_data.material: input_data for input_data in input_items}

    duplicates = len(input_items) - len(provided)
    if duplicates:
        raise ValueError("une matiere ne peut etre saisie qu'une fois par bilan")

    return IndustrialBalance(
        results=tuple(
            compute_material_balance(provided.get(material, MaterialInput(material)))
            for material in NOMENCLATURE
        )
    )
