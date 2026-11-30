"""Les batiments agricoles : un stock de beton, d'acier et de bois.

Decision S73 de l'utilisatrice, 11 novembre 2026 : une section « batiment
agricole », qui rejoint la categorie agriculture comme le bati industriel
rejoint l'industrie. Le classeur n'en a pas : c'est une addition de la V1.

Decision S80, 12 novembre 2026 : les batiments agricoles font partie du
module des batiments, comme les batiments industriels. Leurs stocks ont
l'origine « batiments » ; la production agricole, elle, reste une origine a
part, comme la production industrielle.

Un seul type de batiment, pour rester simple : on ne demande pas a
l'urbaniste la structure de chaque hangar. **Structure en beton (poteaux
prefabriques) et charpente en bois, couverture et bardage en tole d'acier,
hangar ferme.** C'est la construction decrite par Terre Solaire, panneaux
solaires exclus a la demande de l'utilisatrice, avec une ossature en beton
plutot qu'en metal.

Comme pour la maison en pierre meuliere, la masse par metre carre se deduit
d'un **hangar type**, dont les dimensions ont ete validees par
l'utilisatrice le 11 novembre 2026 :

    20 m x 30 m au sol (600 m2), 6 m sous la toiture, deux pentes a 15 degres,
    un portique tous les 6 m, soit 12 poteaux

Masses par metre carre au sol, `p` etant la part dallee saisie :

    beton  = p x 0,12 m x 2,5 t/m3                     dallage
           + 12 x (1 x 1 x 0,8 m3) x 2,5 / 600         plots de fondation
           + 12 x (0,30 x 0,30 x 6 m3) x 2,5 / 600     poteaux
    acier  = 7,18 kg/m2 / cos 15                        couverture
           + 7,18 kg/m2 x surface de bardage / 600      bardage, hangar ferme
           + 0,0395 x beton                             armatures
    bois   = 0,025 m3/m2 x 0,42 t/m3 / cos 15            charpente

    soit environ 0,30 p + 0,067 t de beton, 0,018 + 0,012 p t d'acier et
    0,011 t de bois par m2 : 0,41 t/m2 pour un hangar entierement dalle,
    trois fois et demie moins que le bati industriel du classeur.

Les saisies, propres au bati agricole (S73) : la surface au sol, la part
dallee, les taux de maintenance, de reconversion et de demolition, et l'etat
d'entretien. La duree de vie est de 40 ans (S73).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum

from ...profiles import Profile
from ...transitions import (
    UnknownCondition,
    TransitionRate,
    condition_from_number,
)
from ...values import Status, Value, explicit_zero

# --- le hangar type (dimensions validees par l'utilisatrice, S73) ---------

TYPICAL_SHED_SOURCE = (
    "hangar type valide par l'utilisatrice le 11 novembre 2026 (S73), "
    "d'apres Terre Solaire, « Hangar agricole : regles de construction et prix "
    "du batiment », 2022, mis a jour en 2025 : ossature, bardage en tole ou "
    "bois, couverture en bacs acier nervures ; exemple de toiture de 600 m2. "
    "https://terresolaire.com/Blog/batiment-solaire/hangar-agricole-regles-de-"
    "construction-et-prix-du-batiment/"
)
ASSUMPTION_CAVEAT = (
    "hypothese de modelisation, sans source publiee : dimensions, pente, "
    "trame des poteaux, section des poteaux et taille des plots"
)

WIDTH_M = 20.0
LENGTH_M = 30.0
HEIGHT_M = 6.0
SLOPE_DEGREES = 15.0
PORTAL_FRAMES_SPACING_M = 6.0
POST_SECTION_M = 0.30
PIER_VOLUME_M3 = 1.0 * 1.0 * 0.8

TYPICAL_AREA_M2 = WIDTH_M * LENGTH_M
NUMBER_OF_PORTAL_FRAMES = int(LENGTH_M / PORTAL_FRAMES_SPACING_M) + 1
NUMBER_OF_POSTS = 2 * NUMBER_OF_PORTAL_FRAMES
COS_SLOPE = math.cos(math.radians(SLOPE_DEGREES))
# Murs gouttereaux et pignons, plus les deux triangles des pignons.
CLADDING_AREA_M2 = (
    2 * (WIDTH_M + LENGTH_M) * HEIGHT_M
    + WIDTH_M ** 2 * math.tan(math.radians(SLOPE_DEGREES)) / 2
)
CLAD_SHARE = 1.0  # hangar ferme, S73

# --- les materiaux ---------------------------------------------------------

PAVING_THICKNESS_M = 0.12
PAVING_SOURCE = (
    "Chambre d'agriculture de Bretagne, enquete sur les sols beton en volailles "
    "de chair : epaisseur moyenne de 12 cm, de 8 a 15 cm. Retenu par "
    "l'utilisatrice le 11 novembre 2026 (S73). https://bretagne.chambres-"
    "agriculture.fr/fileadmin/user_upload/Bretagne/179_Inst-Bretagne/"
    "2-Accompagnements/PDF/enquete_sol_beton_volailles_de_chair.pdf"
)
PAVING_CAVEAT = (
    "l'enquete porte sur des batiments d'elevage avicole ; un hangar a "
    "engins peut demander un dallage plus epais"
)

CONCRETE_DENSITY_T_PER_M3 = 2.5  # la valeur du module batiments
CONCRETE_DENSITY_SOURCE = "densite du beton du module batiments, 2,5 t/m3"

STEEL_SHEET_METAL_KG_PER_M2 = 7.18
SHEET_METAL_SOURCE = (
    "Tata Steel, fiche technique Cobacier 1003 : 7,18 kg/m2 pour une tole de "
    "0,75 mm ; meme valeur pour le Coveo 4.40, dans une fourchette de 6,9 a "
    "8 kg/m2 selon les profils. https://www.tatasteeleurope.com/sites/default/"
    "files/Fiche%20technique%20Cobacier%201003.pdf"
)

REINFORCEMENT_T_PER_T_CONCRETE = 0.0395
REINFORCEMENT_SOURCE = (
    "ratio d'acier du bati industriel du classeur, 0,0395 t par t de beton "
    "(son acier divise par son beton), applique au dallage, aux plots et aux "
    "poteaux"
)

WOOD_FRAMING_M3_PER_M2_COVERED = 0.025
FRAMING_SOURCE = (
    "calculateur de cubage de charpente (DTU 31.1, Eurocode 5) : 0,025 a "
    "0,045 m3 de bois par m2 de toiture selon le type de charpente ; bas de la "
    "fourchette, les poteaux etant en beton. https://travail-industrie.com/"
    "outils/calculateur-cubage-bois-charpente"
)
FRAMING_CAVEAT = (
    "ratio general de charpente, non specifique aux hangars agricoles ; une "
    "note de calcul de charpentier le preciserait"
)

WOOD_DENSITY_T_PER_M3 = 0.42
WOOD_DENSITY_SOURCE = (
    "norme EN 338, bois de structure resineux de classe C24 : masse volumique "
    "moyenne de 420 kg/m3 (valeur de la norme, non verifiee en ligne le "
    "11 novembre 2026)"
)

LIFETIME_YEARS = 40.0
LIFETIME_SOURCE = (
    "decision de l'utilisatrice du 11 novembre 2026 (S73), entre les 20 ans "
    "de la duree fiscale des batiments d'elevage (BOFiP, BOI-BA-BASE-20-30-10"
    "-30) et les 50 ans de duree de vie de conception des Eurocodes"
)

# --- les masses par metre carre au sol -------------------------------------

FIXED_CONCRETE_T_PER_M2 = (
    NUMBER_OF_POSTS * PIER_VOLUME_M3 * CONCRETE_DENSITY_T_PER_M3
    + NUMBER_OF_POSTS * POST_SECTION_M ** 2 * HEIGHT_M
    * CONCRETE_DENSITY_T_PER_M3
) / TYPICAL_AREA_M2
PAVING_CONCRETE_T_PER_M2 = PAVING_THICKNESS_M * CONCRETE_DENSITY_T_PER_M3
SHEET_METAL_T_PER_M2 = (
    STEEL_SHEET_METAL_KG_PER_M2 / 1000 / COS_SLOPE
    + CLAD_SHARE * STEEL_SHEET_METAL_KG_PER_M2 / 1000 * CLADDING_AREA_M2
    / TYPICAL_AREA_M2
)
WOOD_T_PER_M2 = (
    WOOD_FRAMING_M3_PER_M2_COVERED * WOOD_DENSITY_T_PER_M3 / COS_SLOPE
)


def masses_per_m2(paved_share: float) -> dict[str, float]:
    """Les trois masses par m2 au sol, en tonnes."""
    concrete = paved_share * PAVING_CONCRETE_T_PER_M2 + FIXED_CONCRETE_T_PER_M2
    return {
        "concrete": concrete,
        "steel": SHEET_METAL_T_PER_M2 + REINFORCEMENT_T_PER_T_CONCRETE * concrete,
        "wood": WOOD_T_PER_M2,
    }


# Controles : les ordres de grandeur annonces a l'utilisatrice.
assert NUMBER_OF_POSTS == 12
assert abs(FIXED_CONCRETE_T_PER_M2 - 0.067) < 1e-9
assert abs(sum(masses_per_m2(1.0).values()) - 0.408) < 0.001


# --------------------------------------------------------------------------


class AgriculturalBuildingAnomaly(str, Enum):
    MISSING_AREA = "missing_area"
    MISSING_PAVED_SHARE = "missing_paved_share"
    PAVED_SHARE_OUTSIDE_BOUNDS = "paved_share_outside_bounds"
    MISSING_RATE = "missing_rate"
    UNKNOWN_STATE = "unknown_state"


@dataclass(frozen=True, slots=True)
class AgriculturalBuildingInput:
    """Ce que l'urbaniste saisit pour les batiments agricoles (S73)."""

    ground_area_m2: Value | None = None
    paved_share: Value | None = None
    maintenance: Value | None = None
    repurposing: Value | None = None
    demolition: Value | None = None
    condition: Value | None = None

    @classmethod
    def none_declared(cls, justification: str) -> "AgriculturalBuildingInput":
        """« Pas de batiment agricole » : une surface a zero explicite."""

        return cls(ground_area_m2=explicit_zero(justification, unit="m2"))


@dataclass(frozen=True, slots=True)
class AgriculturalBuildingResult:
    ground_area_m2: float | None
    paved_share: float | None
    stocks_t: dict[str, float | None]
    rate: TransitionRate | None
    lifetime_years: float
    anomalies: tuple[AgriculturalBuildingAnomaly, ...] = ()
    explanations: tuple[str, ...] = ()

    @property
    def stock_total_t(self) -> float | None:
        values = list(self.stocks_t.values())
        return None if any(v is None for v in values) else sum(values)


def _number(value: Value | None) -> float | None:
    if value is None or value.status is Status.UNKNOWN:
        return None
    return value.number


def compute_agricultural_buildings(
    input_data: AgriculturalBuildingInput, profile: Profile
) -> AgriculturalBuildingResult:
    """Le stock des batiments agricoles, et leurs taux de renouvellement."""
    if not isinstance(profile, Profile):
        raise ValueError(f"profil inconnu : {profile!r}. Le profil doit etre explicite.")

    anomalies: list[AgriculturalBuildingAnomaly] = []
    explanations: list[str] = []
    area = _number(input_data.ground_area_m2)

    if area is None:
        anomalies.append(AgriculturalBuildingAnomaly.MISSING_AREA)
        explanations.append(
            "surface des batiments agricoles non renseignee : stock non "
            "calculable. Une surface absente n'est pas une surface nulle."
        )

    # Aucun batiment : le stock est nul, et rien d'autre n'est a saisir.
    if area == 0:
        explanations.append(
            "aucun batiment agricole declare : stock nul, sans taux a saisir"
        )
        return AgriculturalBuildingResult(
            0.0, None, {"concrete": 0.0, "steel": 0.0, "wood": 0.0}, None,
            LIFETIME_YEARS, tuple(anomalies), tuple(explanations),
        )

    share = _number(input_data.paved_share)
    if share is None:
        anomalies.append(AgriculturalBuildingAnomaly.MISSING_PAVED_SHARE)
        explanations.append(
            "part dallee non renseignee : le dallage, trois quarts de la masse, "
            "ne se devine pas"
        )
    elif not 0.0 <= share <= 1.0:
        anomalies.append(AgriculturalBuildingAnomaly.PAVED_SHARE_OUTSIDE_BOUNDS)
        explanations.append(f"part dallee de {share} hors de [0 ; 1]")
        share = None

    if area is None or share is None:
        stocks = {"concrete": None, "steel": None, "wood": None}
    else:
        stocks = {m: area * k for m, k in masses_per_m2(share).items()}

    # --- les taux de renouvellement, saisies propres au bati agricole ---
    rate = None
    maintenance = _number(input_data.maintenance)
    repurposing = _number(input_data.repurposing)
    demolition = _number(input_data.demolition)
    number_state = _number(input_data.condition)
    if None in (maintenance, repurposing, demolition):
        anomalies.append(AgriculturalBuildingAnomaly.MISSING_RATE)
        explanations.append(
            "taux de maintenance, de reconversion ou de demolition du bati "
            "agricole non renseigne : flux annuel non calculable"
        )
    try:
        state = None if number_state is None else condition_from_number(number_state)
    except UnknownCondition:
        state = None
    if state is None:
        anomalies.append(AgriculturalBuildingAnomaly.UNKNOWN_STATE)
        explanations.append(
            "etat d'entretien du bati agricole non renseigne ou hors des trois "
            "valeurs admises (1, 0,9, 0,8)"
        )
    elif None not in (maintenance, repurposing, demolition):
        rate = TransitionRate(
            state=state,
            maintenance=maintenance,
            repurposing=repurposing,
            demolition=demolition,
        )

    explanations.append(
        "hangar type : structure beton et charpente bois, couverture et "
        "bardage en tole d'acier, hangar ferme (S73)"
    )
    return AgriculturalBuildingResult(
        area, share, stocks, rate, LIFETIME_YEARS,
        tuple(anomalies), tuple(explanations),
    )
