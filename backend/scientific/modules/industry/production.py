"""Les dechets de la production industrielle : une intention restee en plan.

Le classeur porte neuf taux de dechets industriels collectes (entrees n° 166
a 174) et dix quantites produites (entrees n° 50 a 59). **Aucune formule de
son calcul ne lit les neuf taux.** Ils sont restes orphelins.

Sa documentation decrit pourtant les formules qu'ils devaient alimenter,
matiere par matiere, par exemple pour l'acier :

    Steel from industrial production
        = industrial waste rate x steel in industrial production
    Steel from industries
        = (1 - industrial waste rate) x steel in industrial production

et de meme pour le bois, le caoutchouc, l'aluminium, le plastique, le papier
et le verre. Les activer n'invente
donc rien : c'est ecrire une formule que l'autrice du classeur avait redigee
et jamais portee dans ses calculs. Decision de l'utilisatrice du 8 novembre
2026.

    dechet collecte = taux x production
    reste           = (1 - taux) x production

**Le reste n'est pas un stock physique.** Le classeur le range dans sa colonne
de stock restant, comme il le fait pour la part non gaspillee de
l'alimentation. C'est la meme convention de bouclage du Sankey, confirmee le
8 novembre : autant de matiere sortante que d'entrante. La production part
pourtant du quartier sous forme de produits finis, elle n'y demeure pas.

**Les zeros non documentes de Noisy Champ.** Cinq des dix productions y sont
enregistrees comme **inconnues** avec un zero : le vegetal (entree n° 50),
l'animal (51), l'aluminium (52), le fer (53) et le bois (55). Les cases de
commentaire et de source sont vides. A Republique, les dix portent un zero
explicite justifie. En profil V1, le total des dechets de production de Noisy
Champ reste donc **non calculable** tant que ces cinq zeros ne sont pas
confirmes, exactement comme ce fut le cas pour les taux de transition. Les
quatre matieres effectivement produites, elles, se calculent.

**Deux decisions du 10 novembre 2026.** S64 : ces dechets entrent enfin dans
les flux annuels du quartier, et de la vers le module dechets ; seul le reste
est exporte. S65 : la production « autres » ne produit aucun dechet et part
en entier dans les biens exportes ; le vegetal et l'animal rejoignent la
filiere des dechets organiques alimentaires.


**Le dixieme poste : un libelle qui a derive, et non un decalage.**

Le taux de l'entree n° 174 est libelle « industrial waste from ruber », et la
dixieme production s'appelle « Produced other ». J'ai d'abord cru a
un decalage, et laisse les deux inactifs. C'etait une erreur : deux preuves
convergentes montrent qu'il s'agit du meme poste.

La documentation du classeur nomme cette dixieme production « Produced
ruber ». Et le commentaire de la donnee de Noisy Champ precise ce que sont
ses 1 579 t : « 47% production other (oil based products mostly), hypothesis
of 0,8t/m3 for this category ». Des produits petrochimiques, donc, dans le
poste que la documentation appelait caoutchouc.

Le libelle a derive de « rubber » vers « other » ; le taux de 5 % est bien
celui de ce poste, et il lui est applique. Les dix matieres produites ont donc
toutes leur taux, et aucun taux n'est orphelin.

Les deux taux dont la documentation ne decrivait pas la formule, le fer
(entree n° 168) et l'organique (166), ne demandent en revanche aucun
arbitrage : tous deux ont une production — le fer en 53, l'organique en 50 et
51 — et la formule est la meme pour toutes les matieres. Le libelle errone
d'un passage de la documentation, « Iron from industry production », qui
decrit en realite le batiment industriel, n'y change rien.

L'organique est le seul taux a couvrir **deux** matieres : son libelle dit
« organic material (plant + animal) », et il s'applique donc au vegetal comme
a l'animal.

Ces flux n'existent pas dans le classeur : ils sont **propres au profil V1**.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from ...french_labels import french
from ...profiles import Profile
from ...values import Status, Value
from . import IndustrialMaterial, NOMENCLATURE

TOLERANCE = 1e-9

# Les dix quantites produites, section PRODUCTION.
PRODUCTION_ROW: Mapping[IndustrialMaterial, int] = {
    IndustrialMaterial.PLANT: 50,
    IndustrialMaterial.ANIMAL: 51,
    IndustrialMaterial.ALUMINUM: 52,
    IndustrialMaterial.IRON: 53,
    IndustrialMaterial.STEEL: 54,
    IndustrialMaterial.WOOD: 55,
    IndustrialMaterial.PAPER: 56,
    IndustrialMaterial.PLASTIC: 57,
    IndustrialMaterial.GLASS: 58,
    IndustrialMaterial.OTHERS: 59,
}

# Les taux de dechets industriels collectes. L'organique en couvre
# deux, et la matiere « autres » n'en a aucun.
WASTE_RATE_ROW: Mapping[IndustrialMaterial, int] = {
    IndustrialMaterial.PLANT: 166,
    IndustrialMaterial.ANIMAL: 166,
    IndustrialMaterial.ALUMINUM: 167,
    IndustrialMaterial.IRON: 168,
    IndustrialMaterial.STEEL: 169,
    IndustrialMaterial.WOOD: 170,
    IndustrialMaterial.PAPER: 171,
    IndustrialMaterial.PLASTIC: 172,
    IndustrialMaterial.GLASS: 173,
    # Le taux de l'entree n° 174 est libelle « industrial waste from ruber »,
    # et la dixieme production s'appelle « Produced other ». Deux preuves
    # convergentes montrent qu'il s'agit du meme poste : la documentation du
    # classeur nomme cette dixieme production « Produced ruber », et le
    # commentaire de la donnee de Noisy Champ precise que ses
    # 1 579 t sont « 47% production other (oil based products mostly),
    # hypothesis of 0,8t/m3 for this category ». Le libelle a donc derive de
    # « rubber » vers « other » ; le taux, lui, est bien celui de ce poste.
    IndustrialMaterial.OTHERS: 174,
}

# Toutes les matieres produites ont desormais leur taux.
MATERIALS_WITHOUT_RATE: tuple[IndustrialMaterial, ...] = tuple(
    m for m in NOMENCLATURE if m not in WASTE_RATE_ROW
)

TENTH_ITEM_LABEL_REASON = (
    "le dixieme poste de production est libelle « Produced other » dans le "
    "formulaire et « Produced ruber » dans la documentation du classeur, et "
    "son taux de dechet (entree n° 174) porte le libelle « industrial waste "
    "from ruber ». Le commentaire de la donnee tranche : ses 1 579 t a "
    "Noisy Champ sont « 47% production other (oil based products mostly), "
    "hypothesis of 0,8t/m3 ». C'est donc bien un seul et meme poste, dont le "
    "libelle a derive, et le taux de 5 % lui est applique."
)

# Decision S65 de l'utilisatrice, 10 novembre 2026 : « la production autre ne
# produit pas de dechets mais est exportee directement en dehors du quartier
# dans exported goods ». Le taux de l'entree n° 174 reste documente dans
# WASTE_RATE_ROW, pour la tracabilite du classeur, mais n'est pas
# applique : le dechet vaut zero par decision, et le reste toute la
# production.
EXPORTED_MATERIALS_WITHOUT_WASTE: tuple[IndustrialMaterial, ...] = (IndustrialMaterial.OTHERS,)

EXPORTED_WITHOUT_WASTE_REASON = (
    "decision S65 du 10 novembre 2026 : la production « autres » ne produit "
    "aucun dechet, elle est exportee en entier hors du quartier (exported "
    "goods). Le taux de l'entree n° 174 n'est pas applique."
)

# Decision S74 de l'utilisatrice, 11 novembre 2026 : la production
# industrielle de vegetal et d'animal (entrees n° 50 et 51) est supprimee en V1,
# pour ne pas la confondre avec les cultures et l'elevage du module agricole.
REMOVED_MATERIALS_IN_V1: tuple[IndustrialMaterial, ...] = (IndustrialMaterial.PLANT, IndustrialMaterial.ANIMAL)
V1_DELETION_REASON = (
    "decision S74 du 11 novembre 2026 : production industrielle de vegetal et "
    "d'animal supprimee en V1, pour ne pas la confondre avec les cultures et "
    "l'elevage"
)

NOT_PHYSICAL_REMAINDER_REASON = (
    "le reste n'est pas un stock physique : la production quitte le quartier "
    "sous forme de produits finis. Le classeur le range parmi les stocks "
    "restants pour que le Sankey presente autant de matiere sortante "
    "qu'entrante, comme il le fait pour la part non gaspillee de "
    "l'alimentation. Convention de bouclage confirmee le 8 novembre 2026."
)

WORKBOOK_DOCUMENTATION_SOURCE = (
    "documentation du classeur d'origine, pour les dechets comme pour le "
    "reste. Formules documentees par l'autrice du classeur et jamais portees "
    "dans ses calculs."
)


class ProductionAnomaly(str, Enum := __import__("enum").Enum):  # type: ignore[misc]
    pass


del ProductionAnomaly


from enum import Enum  # noqa: E402  (apres les constantes, pour la lisibilite)


class IndustrialProductionAnomaly(str, Enum):
    MISSING_PRODUCTION = "missing_production"
    PRODUCTION_NEGATIVE = "production_negative"
    MISSING_RATE = "missing_rate"
    RATE_OUTSIDE_INTERVAL = "rate_outside_interval"
    NO_RATE_FOR_MATERIAL = "no_rate_for_material"


def _number(value: Value | None) -> float | None:
    if value is None or value.status is Status.UNKNOWN:
        return None
    return value.number


def _read(input_data, row: int) -> float | None:
    """Lit une entree. Une donnee inconnue rend le calcul non calculable."""
    value = input_data.value(row)
    if value is None:
        return None
    return _number(value)


@dataclass(frozen=True, slots=True)
class ProductionInput:
    """Les productions et les taux, reperes par leur numero d'entree."""

    entries: Mapping[int, Value | None] | None = None

    def value(self, row: int) -> Value | None:
        if self.entries is None:
            return None
        return self.entries.get(row)


@dataclass(frozen=True, slots=True)
class ProducedMaterialResult:
    material: IndustrialMaterial
    production_t: float | None
    rate: float | None
    rate_row: int | None
    collected_waste_t: float | None
    remainder_t: float | None
    selected: bool
    anomalies: tuple[IndustrialProductionAnomaly, ...] = ()
    explanations: tuple[str, ...] = ()
    # S74 : production industrielle de vegetal et d'animal, supprimee en V1.
    removed_in_v1: bool = False

    @property
    def closed_balance(self) -> bool | None:
        """Dechet + reste doit redonner la production."""
        if (
            self.production_t is None
            or self.collected_waste_t is None
            or self.remainder_t is None
        ):
            return None
        gap = self.production_t - (self.collected_waste_t + self.remainder_t)
        return abs(gap) < 1e-9


@dataclass(frozen=True, slots=True)
class IndustrialProductionResult:
    profile: Profile
    materials: tuple[ProducedMaterialResult, ...]
    anomalies: tuple[IndustrialProductionAnomaly, ...] = ()
    explanations: tuple[str, ...] = ()

    def by_material(self, material: IndustrialMaterial) -> ProducedMaterialResult:
        for result in self.materials:
            if result.material is material:
                return result
        raise KeyError(f"matiere absente du resultat : {material}")

    @staticmethod
    def _sum(values) -> float | None:
        """None si une valeur manque, et None aussi s'il n'y en a aucune.

        Une somme vide vaut zero en arithmetique, mais pas ici : s'il n'y a
        rien a sommer, le total n'est pas nul, il n'existe pas.
        """
        total = 0.0
        empty = True
        for value in values:
            if value is None:
                return None
            total += value
            empty = False
        return None if empty else total

    @property
    def total_production_t(self) -> float | None:
        """Les productions du profil, y compris celles sans taux."""
        return self._sum(
            r.production_t for r in self.materials if not r.removed_in_v1
        )

    @property
    def total_collected_waste_t(self) -> float | None:
        return self._sum(
            r.collected_waste_t for r in self.materials if r.selected
        )

    @property
    def total_remainder_t(self) -> float | None:
        return self._sum(r.remainder_t for r in self.materials if r.selected)

    def waste_by_material_t(self) -> dict[IndustrialMaterial, float | None]:
        """Ce que la couche d'agregation ajoute aux flux annuels sortants.

        Branche le 10 novembre 2026 seulement (S64) : jusque-la, aucune ligne
        de l'agregation ne reprenait ces dechets.
        """
        return {
            r.material: r.collected_waste_t for r in self.materials if r.selected
        }

    @property
    def closed_balance(self) -> bool | None:
        """None s'il n'y a rien a verifier, et non True."""
        verified = 0
        for result in self.materials:
            if not result.selected:
                continue
            if result.closed_balance is None:
                return None
            if result.closed_balance is False:
                return False
            verified += 1
        return True if verified else None


def _compute_material(
    material: IndustrialMaterial, input_data: ProductionInput, profile: Profile
) -> ProducedMaterialResult:
    anomalies: list[IndustrialProductionAnomaly] = []
    explanations: list[str] = []

    production_row = PRODUCTION_ROW[material]
    if material in REMOVED_MATERIALS_IN_V1:
        return ProducedMaterialResult(
            material=material, production_t=None, rate=None,
            rate_row=WASTE_RATE_ROW.get(material), collected_waste_t=None,
            remainder_t=None, selected=False, explanations=(V1_DELETION_REASON,),
            removed_in_v1=True,
        )
    production = _read(input_data, production_row)
    rate_row = WASTE_RATE_ROW.get(material)

    if production is None:
        anomalies.append(IndustrialProductionAnomaly.MISSING_PRODUCTION)
        explanations.append(
            f"production (entree n° {production_row}) non renseignee ou "
            "inconnue : dechet non calculable. Une production absente n'est "
            "pas une production nulle."
        )
    elif production < 0:
        anomalies.append(IndustrialProductionAnomaly.PRODUCTION_NEGATIVE)
        explanations.append("production negative : conservee et signalee")

    # --- la matiere « autres » est exportee sans dechet (S65) ---
    if material in EXPORTED_MATERIALS_WITHOUT_WASTE:
        explanations.append(EXPORTED_WITHOUT_WASTE_REASON)
        return ProducedMaterialResult(
            material=material,
            production_t=production,
            rate=None,
            rate_row=rate_row,
            collected_waste_t=None if production is None else 0.0,
            remainder_t=production,
            selected=True,
            anomalies=tuple(anomalies),
            explanations=tuple(explanations),
        )

    # --- une matiere sans taux ---
    if rate_row is None:
        anomalies.append(
            IndustrialProductionAnomaly.NO_RATE_FOR_MATERIAL
        )
        explanations.append(
            f"aucun taux de dechet pour {material.value} : cette matiere "
            "produite n'a pas de taux dans le formulaire"
        )
        return ProducedMaterialResult(
            material=material,
            production_t=production,
            rate=None,
            rate_row=None,
            collected_waste_t=None,
            remainder_t=None,
            selected=False,
            anomalies=tuple(anomalies),
            explanations=tuple(explanations),
        )

    rate = _number(input_data.value(rate_row))
    if rate is None:
        anomalies.append(IndustrialProductionAnomaly.MISSING_RATE)
        explanations.append(
            f"taux (entree n° {rate_row}) non renseigne ou inconnu : dechet "
            "non calculable. Un taux absent n'est pas un taux nul."
        )
    elif not (0.0 - TOLERANCE <= rate <= 1.0 + TOLERANCE):
        anomalies.append(IndustrialProductionAnomaly.RATE_OUTSIDE_INTERVAL)
        explanations.append(
            f"taux (entree n° {rate_row}) de {rate} hors de l'intervalle "
            "[0 ; 1] : valeur conservee et signalee, jamais plafonnee"
        )

    computable = production is not None and rate is not None
    waste = rate * production if computable else None
    remainder = (1 - rate) * production if computable else None

    if material in (IndustrialMaterial.PLANT, IndustrialMaterial.ANIMAL):
        explanations.append(
            "l'organique est le seul taux a couvrir deux matieres : son "
            "libelle dit « organic material (plant + animal) »"
        )
    explanations.append(NOT_PHYSICAL_REMAINDER_REASON)

    return ProducedMaterialResult(
        material=material,
        production_t=production,
        rate=rate,
        rate_row=rate_row,
        collected_waste_t=waste,
        remainder_t=remainder,
        selected=True,
        anomalies=tuple(anomalies),
        explanations=tuple(explanations),
    )


def compute_production_waste(
    input_data: ProductionInput, profile: Profile
) -> IndustrialProductionResult:
    """Active les neuf taux de dechets industriels du classeur.

    `profile` est obligatoire et sans valeur par defaut. Ces flux n'existent
    que dans le profil V1 : le classeur ne les calcule pas.
    """
    if not isinstance(profile, Profile):
        raise ValueError(
            f"profil inconnu : {profile!r}. Le profil doit etre explicite."
        )

    materials = tuple(
        _compute_material(material, input_data, profile) for material in NOMENCLATURE
    )

    anomalies: list[IndustrialProductionAnomaly] = []
    for result in materials:
        for anomaly in result.anomalies:
            if anomaly not in anomalies:
                anomalies.append(anomaly)

    explanations = [
        "formules documentees par le classeur et jamais portees dans ses "
        "calculs : " + WORKBOOK_DOCUMENTATION_SOURCE,
        TENTH_ITEM_LABEL_REASON,
        NOT_PHYSICAL_REMAINDER_REASON,
    ]
    explanations.append(
        f"profil {french(profile)} : les neuf taux sont actifs sur les neuf "
        "matieres qui ont une production, « autres » restant sans taux"
    )

    return IndustrialProductionResult(
        profile=profile,
        materials=materials,
        anomalies=tuple(anomalies),
        explanations=tuple(explanations),
    )
