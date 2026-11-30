"""Module agricole, sous-module production animale.

Trois filieres : poulets de chair (type standard), porcs charcutiers,
jeunes bovins mixtes.

La regle centrale, posee par l'utilisatrice : **le nombre d'animaux presents
n'est pas le nombre d'animaux produits dans l'annee.** On passe de l'un a
l'autre par le taux de rotation propre a chaque filiere. Un poulailler de
1 000 places produit 7 200 poulets par an ; un atelier de 220 places produit
165 jeunes bovins.

Decisions de perimetre du 7 novembre 2026 :

- L'abattoir est **hors du perimetre par defaut**. Les animaux sortent alors
  du quartier en poids vif, et aucun coproduit d'abattage n'y est produit.
  Un quartier qui possede un abattoir coche l'option.
- L'eau d'abreuvement **n'est pas representee** : aucune source francaise
  publiee n'a ete trouvee pour les trois filieres.
- L'aliment consomme entre dans le quartier comme du **vegetal importe**,
  au meme titre que les entrees du module industriel.
- L'empreinte eau de la viande est un **indicateur separe**, jamais un flux
  du bilan matiere. Voir la classe WaterFootprint et le commentaire qui
  l'accompagne.

**Statut des parametres : sources mais non encore valides** par
l'utilisatrice. Chaque jeu porte sa source, et le resultat le signale.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType
from typing import Mapping

from ...values import Status, Value


class LivestockType(str, Enum):
    BROILER = "broiler"
    FATTENING_PIG = "fattening_pig"
    BEEF_CATTLE = "beef_cattle"


class LivestockAnomaly(str, Enum):
    MISSING_HEADCOUNT = "missing_headcount"
    NEGATIVE_HEADCOUNT = "negative_headcount"
    NOT_COMPUTABLE_CARCASS = "not_computable_carcass"
    NOT_COMPUTABLE_CO_PRODUCTS = "not_computable_co_products"
    HETEROGENEOUS_UNITS_FEED = "heterogeneous_units_feed"
    NOT_VALIDATED_PARAMETERS = "not_validated_parameters"


@dataclass(frozen=True, slots=True)
class LivestockTypeParameters:
    """Les reperes techniques d'une filiere, avec leur tracabilite.

    `feed_per_cycle_kg` detaille les aliments plutot que d'en donner un
    total, parce que leurs unites different : l'ensilage de mais des bovins
    est donne en matiere seche quand la paille et les concentres sont en
    brut. Les additionner sans conversion serait une erreur de bilan, et
    c'est pourquoi `homogeneous_feed_units` existe.
    """

    rotations_per_year: float
    live_weight_kg: float
    feed_per_cycle_kg: Mapping[str, float]
    homogeneous_feed_units: bool
    water_footprint_l_per_kg_meat: float
    day_per_animal_per_water_watering: float
    source: str
    carcass_weight_kg: float | None = None
    cycle_duration_days: float | None = None
    mortality: float | None = None
    validated_by_user: bool = False

    def __post_init__(self) -> None:
        if not self.source:
            raise ValueError("un jeu de parametres doit porter sa source")

    @property
    def total_feed_per_cycle_kg(self) -> float | None:
        """None quand les unites different : un total serait faux."""
        if not self.homogeneous_feed_units:
            return None
        return sum(self.feed_per_cycle_kg.values())


# --- l'eau d'abreuvement, S37 du 9 novembre 2026 -------------------------
#
# Elle entre, elle, dans le bilan matiere : c'est de l'eau reellement
# consommee dans le quartier, au meme titre que l'eau de boisson des
# habitants. A ne pas confondre avec l'empreinte eau ci-dessous, qui est
# mondiale, majoritairement de pluie, et hors bilan.
#
# Source commune aux trois filieres : D. Ward et K. McKague, « Les exigences
# en eau des animaux d'elevage », fiche technique 23-024, fevrier 2023,
# ministere de l'Agriculture, de l'Alimentation et des Affaires rurales de
# l'Ontario. C'est la seule source consultee qui publie des valeurs PAR
# ESPECE et PAR CLASSE DE POIDS.
#
# L'utilisatrice avait retenu 50 L/jour le 9 novembre 2026, la seule valeur
# que je lui avais presentee alors. Elle vaut pour un bovin : la fiche
# ontarienne donne 27 a 55 L/jour en finition, de 364 a 636 kg, moyenne 41.
# Les 50 L sont donc dans la fourchette, un peu au-dessus de la moyenne, et
# c'est cette valeur qui est retenue pour le bovin.
#
# Elle ne peut pas valoir pour les deux autres filieres : un poulet de
# 1,93 kg ne boit pas 50 L par jour. Les valeurs par espece de la meme fiche
# sont donc retenues pour le poulet et le porc, et l'ecart est signale a
# l'utilisatrice.
# --- de la matiere seche a la masse brute, S43 du 9 novembre 2026 --------
#
# Le bilan matiere d'un quartier porte sur la masse REELLE qui y entre : l'eau
# contenue dans l'ensilage est de la matiere, et il faut donc la masse brute.
# Le module refuse toujours d'additionner matiere seche et brut sans le dire ;
# il sait desormais convertir, ce qui n'est pas la meme chose.
#
# Source : ARVALIS, « Oui, le stade 32-33 % MS plante entiere est le meilleur
# compromis pour recolter du mais », 25 aout 2022. La valeur retenue est le
# milieu de la cible publiee, 32,5 %, et la fourchette silo va de 30 a 35 %.
MAIZE_SILAGE_DM_CONTENT = 0.325
DM_CONTENT_SOURCE = (
    "ARVALIS, « Oui, le stade 32-33 % MS plante entiere est le meilleur "
    "compromis pour recolter du mais », 25 aout 2022 ; valeur retenue au "
    "milieu de la cible publiee, fourchette silo de 30 a 35 %"
)

# Les aliments donnes en matiere seche, et leur teneur. Tout ce qui n'y figure
# pas est deja une masse brute.
DM_CONTENT_BY_FEED: Mapping[str, float] = MappingProxyType(
    {"mais_ensilage_matiere_seche": MAIZE_SILAGE_DM_CONTENT}
)


WATERING_SOURCE = (
    "Ward et McKague, « Les exigences en eau des animaux d'elevage », fiche "
    "technique 23-024, fevrier 2023, ministere de l'Agriculture de l'Ontario "
    "(MAAARO)"
)
CHICKEN_WATERING_CAVEAT = (
    "0,28 L/jour est la consommation courante en hiver, automne et printemps ; "
    "la fiche donne 0,45 L/jour en ete. Aucune moyenne annuelle n'est publiee, "
    "et je n'en calcule pas"
)
CATTLE_WATERING_CAVEAT = (
    "50 L/jour est la valeur retenue par l'utilisatrice le 9 novembre 2026. La "
    "fiche ontarienne donne 27 a 55 L/jour en finition de 364 a 636 kg, de "
    "moyenne 41 : les 50 L sont dans la fourchette, un peu au-dessus de la "
    "moyenne"
)
PIG_WATERING_CAVEAT = (
    "9 L/jour est la moyenne de la fourchette 7,3 a 10 publiee pour la classe "
    "70 a 110 kg, qui couvre nos 122,4 kg de poids vif par son extremite haute"
)

# La fiche ontarienne ne dit pas explicitement si ses valeurs sont l'eau de
# boisson seule ou l'eau totale. Pour la volaille elle note que plus de la
# moitie de l'ingestion vient de l'aliment, ce qui laisse un doute. La reserve
# est conservee plutot que tranchee.
SCOPE_WATERING_CAVEAT = (
    "la fiche ne precise pas si ses valeurs sont l'eau de boisson seule ou "
    "l'eau totale ; pour la volaille elle signale que plus de la moitie de "
    "l'ingestion vient de l'aliment"
)


DEFAULT_PARAMETERS: Mapping[LivestockType, LivestockTypeParameters] = MappingProxyType({
    LivestockType.BROILER: LivestockTypeParameters(
        rotations_per_year=7.2,
        live_weight_kg=1.93,
        feed_per_cycle_kg=MappingProxyType({"aliment_complet": 3.11}),
        homogeneous_feed_units=True,
        water_footprint_l_per_kg_meat=4325.0,
        cycle_duration_days=35.7,
        mortality=0.039,
        carcass_weight_kg=1.5,
        day_per_animal_per_water_watering=0.28,
        validated_by_user=True,
        source=(
            "ITAVI, performances techniques et couts de production en volailles "
            "de chair, resultats 2022, type standard. Aliment par cycle calcule "
            "(indice de consommation 1,612 x poids vif). Poids pret a cuire de "
            "1,5 kg : volaille-francaise.fr, retenu par l'utilisatrice le "
            "9 novembre 2026 ; c'est le milieu d'une fourchette de 1,2 a 1,7 kg "
            "donnee pour des poulets de 42 a 110 jours, quand nos 1,93 kg de "
            "poids vif sont ceux du standard a 35,7 jours : les deux "
            "populations ne coincident pas, et le rendement de 77,7 % qui en "
            "resulte est haut pour un pret a cuire. Empreinte eau : OiEau, "
            "2023, moyenne mondiale, principalement verte. Abreuvement : "
            + WATERING_SOURCE
        ),
    ),
    LivestockType.FATTENING_PIG: LivestockTypeParameters(
        rotations_per_year=2.27,
        live_weight_kg=122.4,
        carcass_weight_kg=95.5,
        feed_per_cycle_kg=MappingProxyType({"aliment_complet": 222.0}),
        homogeneous_feed_units=True,
        water_footprint_l_per_kg_meat=5988.0,
        cycle_duration_days=161.0,
        day_per_animal_per_water_watering=9.0,
        validated_by_user=True,
        source=(
            "IFIP GT-Porc 2024 pour le poids vif et la duree de presence ; "
            "Agreste infos rapides n. 74, juin 2024, pour le poids de carcasse. "
            "Rotations et aliment calcules. Empreinte eau : OiEau, 2023. "
            "Abreuvement : " + WATERING_SOURCE
        ),
    ),
    LivestockType.BEEF_CATTLE: LivestockTypeParameters(
        rotations_per_year=0.75,
        live_weight_kg=650.0,
        carcass_weight_kg=350.0,
        feed_per_cycle_kg=MappingProxyType({
            "mais_ensilage_matiere_seche": 2775.0,
            "paille_brut": 130.0,
            "ble_brut": 260.0,
            "tourteau_soja_brut": 450.0,
            "mineraux_vitamines_brut": 38.0,
        }),
        homogeneous_feed_units=False,  # mais en MS, le reste en brut
        water_footprint_l_per_kg_meat=15415.0,
        cycle_duration_days=426.0,  # 14 mois de presence
        day_per_animal_per_water_watering=50.0,
        validated_by_user=True,
        source=(
            "Institut de l'Elevage, reperes techniques et economiques pour "
            "produire des jeunes bovins a partir de veaux sevres. Systeme "
            "jeunes bovins mixtes abattus a 17 mois ; reperes issus d'une "
            "compilation de 2011. Rotations calculees (165 animaux pour "
            "220 places). Empreinte eau : OiEau, 2023. Abreuvement : 50 L/jour "
            "retenus par l'utilisatrice le 9 novembre 2026, dans la fourchette "
            "de 27 a 55 de " + WATERING_SOURCE
        ),
    ),
})


@dataclass(frozen=True, slots=True)
class WaterFootprint:
    """Indicateur de communication, **hors bilan matiere**.

    L'empreinte eau de la viande est a plus de 90 % de l'eau verte, c'est-a-dire
    la pluie tombee sur les champs qui ont produit l'aliment, le plus souvent
    hors du quartier. La faire entrer dans le Sankey reviendrait a compter deux
    fois l'aliment, deja represente comme du vegetal importe, et a attribuer au
    territoire une eau consommee ailleurs. L'ordre de grandeur l'interdit aussi :
    une centaine de jeunes bovins depasserait a elle seule le metabolisme entier
    d'un quartier comme Noisy Champ.

    Elle est donc affichee a cote du bilan, avec sa source et sa reserve, et
    n'est additionnee a aucun flux de matiere.
    """

    metres_cubes: float | None
    source: str = "OiEau, 2023, moyenne mondiale, empreinte principalement verte"
    outside_material_balance: bool = True
    caveat: str = (
        "empreinte mondiale, majoritairement eau de pluie consommee hors du "
        "quartier ; a ne pas additionner aux flux de matiere"
    )


def _number(value: Value | None) -> float | None:
    if value is None or value.status is Status.UNKNOWN:
        return None
    return value.number


@dataclass(frozen=True, slots=True)
class LivestockInput:
    """Effectifs presents dans le perimetre, par filiere."""

    headcounts: Mapping[LivestockType, Value | None]
    slaughterhouse_in_scope: bool = False


@dataclass(frozen=True, slots=True)
class LivestockTypeResult:
    stream: LivestockType
    present_headcount: float | None
    animals_produced_per_year: float | None
    produced_live_weight_t: float | None
    produced_carcass_weight_t: float | None
    imported_feed_detail_t: Mapping[str, float] | None
    total_imported_feed_t: float | None
    slaughter_co_products_t: float | None
    watering_water_t: float | None
    district_output_t: float | None
    output_nature: str
    water_footprint: WaterFootprint
    parameters: LivestockTypeParameters
    anomalies: tuple[LivestockAnomaly, ...] = ()
    explanations: tuple[str, ...] = ()

    @property
    def imported_feed_raw_mass_t(self) -> float | None:
        """Le total de l'aliment en masse reellement entree dans le quartier.

        Les postes donnes en matiere seche sont convertis par leur teneur,
        les autres sont deja bruts. C'est cette masse-la qu'un bilan matiere
        doit compter : l'eau contenue dans l'ensilage est de la matiere.

        `total_imported_feed_t` reste None quand les unites diffirent, et
        c'est voulu : additionner sans convertir serait une erreur. Convertir
        puis additionner est autre chose, et c'est ce que fait cette propriete.
        """
        if self.imported_feed_detail_t is None:
            return None
        total = 0.0
        for name, mass in self.imported_feed_detail_t.items():
            content = DM_CONTENT_BY_FEED.get(name)
            total += mass if content is None else mass / content
        return total


@dataclass(frozen=True, slots=True)
class LivestockResult:
    streams: tuple[LivestockTypeResult, ...]
    slaughterhouse_in_scope: bool
    explanations: tuple[str, ...] = ()

    def by_stream(self, stream: LivestockType) -> LivestockTypeResult:
        for result in self.streams:
            if result.stream is stream:
                return result
        raise KeyError(f"filiere absente du resultat : {stream}")

    @property
    def plant_imported_t(self) -> float | None:
        """L'aliment, en vegetal entrant dans le quartier.

        None des qu'une filiere n'est pas totalisable : les bovins melangent
        matiere seche et brut, donc un quartier qui en eleve n'a pas de total
        d'aliment exploitable tant que la conversion n'est pas tranchee.
        """
        total = 0.0
        for result in self.streams:
            if result.present_headcount is None:
                continue
            if result.total_imported_feed_t is None:
                return None
            total += result.total_imported_feed_t
        return total

    @property
    def filled_streams(self) -> tuple[LivestockType, ...]:
        return tuple(
            r.stream for r in self.streams if r.present_headcount is not None
        )


def _compute_stream(
    stream: LivestockType,
    headcount: Value | None,
    parameters: LivestockTypeParameters,
    slaughterhouse_in_scope: bool,
) -> LivestockTypeResult:
    present = _number(headcount)
    anomalies: list[LivestockAnomaly] = []
    explanations: list[str] = []

    if not parameters.validated_by_user:
        anomalies.append(LivestockAnomaly.NOT_VALIDATED_PARAMETERS)
        explanations.append(
            "parametres sources mais non encore valides par l'utilisatrice"
        )

    if present is None:
        anomalies.append(LivestockAnomaly.MISSING_HEADCOUNT)
        explanations.append(
            "effectif non renseigne ou inconnu : rien n'est calcule. "
            "Un effectif absent n'est pas un effectif nul."
        )
        return LivestockTypeResult(
            stream=stream,
            present_headcount=None,
            animals_produced_per_year=None,
            produced_live_weight_t=None,
            produced_carcass_weight_t=None,
            imported_feed_detail_t=None,
            total_imported_feed_t=None,
            slaughter_co_products_t=None,
            watering_water_t=None,
            district_output_t=None,
            output_nature="non calculable",
            water_footprint=WaterFootprint(metres_cubes=None),
            parameters=parameters,
            anomalies=tuple(anomalies),
            explanations=tuple(explanations),
        )

    if present < 0:
        anomalies.append(LivestockAnomaly.NEGATIVE_HEADCOUNT)
        explanations.append("effectif negatif : valeur conservee et signalee")

    products = present * parameters.rotations_per_year
    explanations.append(
        f"{present:g} animaux presents donnent {products:g} animaux produits "
        f"par an, au taux de rotation de {parameters.rotations_per_year:g}"
    )

    live_weight_t = products * parameters.live_weight_kg / 1000.0

    if parameters.carcass_weight_kg is None:
        carcass_t = None
        anomalies.append(LivestockAnomaly.NOT_COMPUTABLE_CARCASS)
        explanations.append(
            "rendement carcasse inconnu pour cette filiere : le poids de "
            "carcasse et l'empreinte eau ne sont pas calcules"
        )
    else:
        carcass_t = products * parameters.carcass_weight_kg / 1000.0

    detail_feed = {
        name: products * kg / 1000.0
        for name, kg in parameters.feed_per_cycle_kg.items()
    }
    total_per_cycle = parameters.total_feed_per_cycle_kg
    if total_per_cycle is None:
        total_feed = None
        anomalies.append(LivestockAnomaly.HETEROGENEOUS_UNITS_FEED)
        explanations.append(
            "aliments exprimes en unites differentes, matiere seche et brut : "
            "le detail est rendu, pas le total"
        )
    else:
        total_feed = products * total_per_cycle / 1000.0

    # L'eau d'abreuvement suit l'effectif PRESENT, non les animaux produits :
    # ce sont les betes en place qui boivent chaque jour de l'annee.
    water_t = present * parameters.day_per_animal_per_water_watering * 365.0 / 1000.0
    explanations.append(
        f"eau d'abreuvement : {present:g} animaux presents a "
        f"{parameters.day_per_animal_per_water_watering:g} L/jour sur "
        f"365 jours, soit {water_t:.1f} t/an. Elle entre dans le bilan matiere, "
        "au meme titre que l'eau de boisson des habitants"
    )

    if slaughterhouse_in_scope:
        output = carcass_t
        nature = "carcasses, l'abattage ayant lieu dans le quartier"
        anomalies.append(LivestockAnomaly.NOT_COMPUTABLE_CO_PRODUCTS)
        explanations.append(
            "coproduits d'abattage non calcules : aucun ratio par animal n'est "
            "publie dans les sources consultees"
        )
    else:
        output = live_weight_t
        nature = "animaux vivants, l'abattoir etant hors du quartier"
        explanations.append(
            "abattoir hors perimetre : aucun coproduit d'abattage n'est produit "
            "dans le quartier"
        )

    footprint = WaterFootprint(
        metres_cubes=(
            None
            if carcass_t is None
            else carcass_t * parameters.water_footprint_l_per_kg_meat
        )
    )

    return LivestockTypeResult(
        stream=stream,
        present_headcount=present,
        animals_produced_per_year=products,
        produced_live_weight_t=live_weight_t,
        produced_carcass_weight_t=carcass_t,
        imported_feed_detail_t=MappingProxyType(detail_feed),
        total_imported_feed_t=total_feed,
        slaughter_co_products_t=None,
        watering_water_t=water_t,
        district_output_t=output,
        output_nature=nature,
        water_footprint=footprint,
        parameters=parameters,
        anomalies=tuple(anomalies),
        explanations=tuple(explanations),
    )


def compute_livestock_production(
    input_data: LivestockInput,
    parameters: Mapping[LivestockType, LivestockTypeParameters] | None = None,
) -> LivestockResult:
    """Calcule les flux annuels des trois filieres sur une annee de reference."""
    inputs = dict(DEFAULT_PARAMETERS)
    if parameters:
        inputs.update(parameters)

    results = tuple(
        _compute_stream(
            stream,
            input_data.headcounts.get(stream),
            inputs[stream],
            input_data.slaughterhouse_in_scope,
        )
        for stream in LivestockType
    )

    explanations = [
        "eau d'abreuvement comptee dans le bilan matiere depuis le "
        "9 novembre 2026, par espece et par classe de poids : " + WATERING_SOURCE,
        SCOPE_WATERING_CAVEAT,
        "aliment compte comme du vegetal importe dans le quartier",
        "empreinte eau rendue comme indicateur separe, hors bilan matiere",
        "bilan matiere de ce module encore non ferme : les effluents "
        "d'elevage, la respiration et l'evaporation ne sont pas "
        "comptabilises. L'aliment et l'eau entrent, les animaux vivants "
        "sortent, et la difference n'a pas de poste. Ce point est signale a "
        "l'utilisatrice le 9 novembre 2026",
    ]

    return LivestockResult(
        streams=results,
        slaughterhouse_in_scope=input_data.slaughterhouse_in_scope,
        explanations=tuple(explanations),
    )
