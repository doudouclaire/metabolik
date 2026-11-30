"""Les quartiers d'essai : huit profils pour eprouver le moteur.

Decisions S39 a S42 de l'utilisatrice, 9 novembre 2026.

Cinq profils plausibles et trois cas volontairement degeneres. Le but n'est
pas de decrire des lieux reels mais de verifier que **le modele tient quel que
soit le quartier analyse**, et que le Sankey boucle : ce qui entre sort.

Trois regles, qui tiennent au statut des donnees.

  - Les valeurs caracteristiques de ces quartiers sont INVENTEES. Elles sont
    donc `estimated`, jamais `declared` : personne ne les a relevees, et le
    moteur ne doit pas croire le contraire. Leur methode d'estimation le dit.
  - Un zero dans une specification est un ZERO EXPLICITE : nous ecrivons ces
    quartiers, donc nous savons qu'il n'y a rien.
  - Les parametres PARTAGES -- durees de vie, ratios de consommation, taux de
    recyclage -- ne sont pas des caracteristiques de quartier mais des
    coefficients nationaux. Ils gardent donc les valeurs et les statuts
    sources des jeux de reference, et ne sont pas reinventes huit fois.

Ces quartiers vivaient dans les tests ; ils sont dans le moteur depuis le
12 novembre 2026, parce que ce sont des donnees : le dessin des Sankey, le
classeur des hypotheses et bientot la base de donnees s'en servent. Ils
restent hors des donnees tirees du classeur, et leurs noms
disent qu'ils sont fictifs.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping

from . import catalogue as cat
from .inputs import InputSet, load_reference_sets
from .modules.buildings import MATERIALS_BY_USE
from .modules.buildings import (
    EnvelopeMaterial as ME,
)
from .values import (
    Value,
    estimated,
    unknown,
    explicit_zero,
)

FICTIONAL_SOURCE = "quartier d'essai fictif, aucune valeur relevee"


class _UnknownMarker:
    """Le marqueur d'une entree volontairement inconnue."""

    def __repr__(self) -> str:  # pragma: no cover
        return "INCONNU"


UNKNOWN_MARKER = _UnknownMarker()


# Les lignes qui font le caractere d'un quartier : ce que l'urbaniste releve
# sur son terrain. Tout le reste est un coefficient national. Depuis S74, les
# batiments et l'agriculture sont des lignes du catalogue (300 et au-dela).
CHARACTERISTICS_ROWS: tuple[int, ...] = (
    3, 4,                                    # habitants, menages
    *cat.V1_CONSTRUCTION_ROWS,          # surfaces par usage, materiaux
    29, 30, 31, 32,                          # infrastructures
    41, 42, 43,                              # espaces verts
    52, 53, 54, 55, 56, 57, 58, 59,          # production industrielle
    101, 109, 117,                           # vehicules
    142, 143, 144, 145,                      # etat d'entretien
    *(l for l in cat.AGRICULTURAL_ROWS
      if l not in cat.V1_CONSTRUCTION_ROWS),  # production agricole
)

# Les lignes du classeur que les quartiers d'essai n'ont pas : leurs surfaces
# passent par le catalogue, et la production industrielle de vegetal et
# d'animal est supprimee en V1 (S74).
WORKBOOK_SPECIFIC_ROWS: tuple[int, ...] = (
    cat.WORKBOOK_AREA_ROWS + cat.REMOVED_ROWS_IN_V1
)


def _characteristic_value(row: int, raw) -> Value:
    """Traduit une specification en valeur qualifiee.

    Un nombre non nul devient une ESTIMEE : elle est inventee pour l'essai.
    Un zero devient un ZERO EXPLICITE : nous ecrivons le quartier, donc nous
    savons qu'il n'y a rien. Le marqueur INCONNU devient une INCONNUE.
    """
    if raw is UNKNOWN_MARKER:
        return unknown(
            unit="",
            source=FICTIONAL_SOURCE,
            comment=(
                f"ligne {row} volontairement inconnue, pour verifier que le "
                "moteur refuse de calculer au lieu de rendre zero"
            ),
        )
    if raw == 0:
        return explicit_zero(
            f"{FICTIONAL_SOURCE} : absence constatee sur la ligne {row}",
            unit="",
        )
    return estimated(
        float(raw),
        estimation_method=(
            f"valeur inventee pour un quartier d'essai, ligne {row} ; aucun "
            "releve de terrain ne la soutient"
        ),
        unit="",
        source=FICTIONAL_SOURCE,
    )


@dataclass(frozen=True, slots=True)
class SampleDistrict:
    """Un profil d'essai : son caractere, et ce qu'il faut en verifier."""

    name: str
    description: str
    characteristics: Mapping[int, object]
    expected: Mapping[str, object] = field(default_factory=dict)

    def inputs(self, shared_parameters: Mapping[int, Value]) -> InputSet:
        """Le jeu d'entrees complet : le caractere, puis les coefficients."""
        values: dict[int, Value] = {}
        labels: dict[int, str] = {}
        for row, raw in self.characteristics.items():
            values[row] = _characteristic_value(row, raw)
            labels[row] = f"essai, ligne {row}"
        for row, value in shared_parameters.items():
            if row not in values:
                values[row] = value
                labels[row] = f"coefficient national, ligne {row}"
        return InputSet(
            district=self.name, values=values, labels=labels
        )


def shared_parameters() -> dict[int, Value]:
    """Les coefficients nationaux, pris aux jeux de reference.

    Ce ne sont pas des caracteristiques de quartier : durees de vie, ratios de
    consommation, taux de transition, taux de recyclage. Les reinventer huit
    fois n'apporterait rien et leur ferait perdre leurs sources.
    """
    reference = load_reference_sets()["noisy_champ"]
    return {
        row: value
        for row, value in reference.values.items()
        if row not in CHARACTERISTICS_ROWS
        and row not in WORKBOOK_SPECIFIC_ROWS
    }


# ==========================================================================
# Les outils de saisie
# ==========================================================================


def _areas(**shares_by_use) -> dict[int, object]:
    """Une surface par usage, puis une part par materiau (lignes 300-318).

    Un usage absent est un zero explicite : nous ecrivons le quartier.
    """
    rows: dict[int, object] = {}
    for use, row in cat.AREA_ROW.items():
        spec = shares_by_use.get(use.name.lower())
        total, distribution = spec if spec is not None else (0, {})
        rows[row] = total
        if len(MATERIALS_BY_USE[use]) > 1:
            for material in MATERIALS_BY_USE[use]:
                rows[cat.SHARE_ROW[(use, material)]] = (
                    distribution.get(material, 0)
                )
    return rows


def _agricultural_building(area, paved_share, state) -> dict[int, object]:
    """Des batiments agricoles inventes, integralement maintenus (S73)."""
    return {
        cat.AGRICULTURAL_AREA_ROW: area,
        cat.PAVED_SHARE_ROW: paved_share,
        cat.AGRICULTURAL_MAINTENANCE_ROW: 1,
        cat.AGRICULTURAL_REPURPOSING_ROW: 0,
        cat.AGRICULTURAL_DEMOLITION_ROW: 0,
        cat.AGRICULTURAL_CONDITION_ROW: state,
    }


def _agriculture(
    cereals=0,
    market_gardening=0,
    irrigated=0,
    chickens=0,
    pigs=0,
    cattle=0,
    local_feed_share=None,
    on_site_slaughterhouse=False,
    buildings=None,
) -> dict[int, object]:
    """Une parcelle agricole : chaque culture et chaque filiere declaree."""
    rows: dict[int, object] = {
        330: cereals, 331: market_gardening, 332: irrigated,
        333: chickens, 334: pigs, 335: cattle,
        cat.SLAUGHTERHOUSE_ROW: 1 if on_site_slaughterhouse else 0,
        **(buildings or {cat.AGRICULTURAL_AREA_ROW: 0}),
    }
    if local_feed_share is not None:
        rows[cat.LOCAL_FEED_SHARE_ROW] = local_feed_share
    return rows


def _without_agriculture() -> dict[int, object]:
    """« Pas d'agriculture » : cultures, cheptel et batiments a zero."""
    return _agriculture()


# Les lignes de production industrielle, toutes a zero sauf indication. La
# production de vegetal et d'animal n'existe plus en V1 (S74).
def _production(**materials) -> dict[int, object]:
    rows = {
        "aluminum": 52, "iron": 53, "steel": 54, "wood": 55, "paper": 56,
        "plastic": 57, "glass": 58, "others": 59,
    }
    return {row: materials.get(name, 0) for name, row in rows.items()}


# ==========================================================================
# Les cinq profils plausibles
# ==========================================================================

OLD_BRICK_SUBURB = SampleDistrict(
    name="faubourg_ancien_brique",
    description=(
        "Un faubourg du nord de la France : immeubles de rapport et maisons "
        "de ville en brique, quelques pavillons d'apres-guerre en beton, "
        "commerces de pied d'immeuble, aucune industrie."
    ),
    characteristics={
        3: 4_200, 4: 1_850,
        29: 62_000, 30: 7_400, 31: 3_100, 32: 0,
        41: 48_000, 42: 3_200, 43: 1_150,
        **_production(),
        101: 1_180, 109: 0, 117: 0,
        142: 0.9, 143: 0.9, 144: 1, 145: 0.9,
        **_areas(
        collective_housing=(120_000, {ME.BRICK: 0.8, ME.CONCRETE: 0.2}),
        individual_housing=(40_000, {ME.BRICK: 0.7, ME.MILLSTONE: 0.3}),
        commercial_public=(25_000, {ME.BRICK: 0.6, ME.CONCRETE: 0.4}),
    ),
        **_without_agriculture(),
    },
    expected={"premiere_matiere": "terracotta"},
)

HAUSSMANNIAN_CENTRE = SampleDistrict(
    name="centre_haussmannien",
    description=(
        "Un centre parisien : immeubles haussmanniens en pierre de taille, "
        "rez-de-chaussee commerciaux, metro, pas un metre carre d'industrie. "
        "Le profil de Republique, sans en reprendre les chiffres."
    ),
    characteristics={
        3: 11_400, 4: 6_900,
        29: 118_000, 30: 9_200, 31: 14_500, 32: 2_600,
        41: 21_000, 42: 4_100, 43: 980,
        **_production(),
        101: 1_900, 109: 0, 117: 0,
        142: 1, 143: 1, 144: 1, 145: 0.9,
        **_areas(
        collective_housing=(443_970, {ME.LIMESTONE: 0.885, ME.CONCRETE: 0.115}),
        commercial_public=(146_123, {ME.LIMESTONE: 0.565, ME.CONCRETE: 0.435}),
    ),
        **_without_agriculture(),
    },
    expected={"premiere_matiere": "limestone"},
)

HOUSING_ESTATE = SampleDistrict(
    name="lotissement_pavillonnaire",
    description=(
        "Un lotissement de deuxieme couronne : pavillons des annees 1970 en "
        "beton, quelques meulieres plus anciennes, des maisons recentes en "
        "bois, un petit centre commercial dont deux batiments en bois, "
        "beaucoup de jardins et de voitures."
    ),
    characteristics={
        3: 2_600, 4: 950,
        29: 41_000, 30: 12_800, 31: 1_200, 32: 0,
        41: 112_000, 42: 9_400, 43: 2_300,
        **_production(),
        101: 1_420, 109: 0, 117: 0,
        142: 1, 143: 1, 144: 1, 145: 1,
        **_areas(
        # construction bois ajoutee le 11 novembre 2026 (S76) : un dixieme
        # des maisons, et deux batiments commerciaux et publics
        individual_housing=(
            90_000,
            {ME.CONCRETE: 0.5, ME.MILLSTONE: 0.25, ME.BRICK: 0.15, ME.WOOD: 0.10},
        ),
        commercial_public=(5_000, {ME.CONCRETE: 0.6, ME.WOOD: 0.4}),
    ),
        **_without_agriculture(),
    },
    expected={"premiere_matiere": "concrete"},
)

BUSINESS_PARK = SampleDistrict(
    name="zone_d_activite",
    description=(
        "Une zone d'activite : halles industrielles en beton, entrepots, "
        "bureaux, de vastes parkings, presque pas d'habitants, et une "
        "production industrielle reelle."
    ),
    characteristics={
        3: 180, 4: 75,
        29: 94_000, 30: 58_000, 31: 9_800, 32: 1_100,
        41: 14_000, 42: 900, 43: 210,
        **_production(steel=1_240, plastic=860, paper=310, others=2_100),
        101: 240, 109: 0, 117: 0,
        142: 1, 143: 0.9, 144: 0.9, 145: 0.9,
        **_areas(
        commercial_public=(30_000, {ME.CONCRETE: 1.0}),
        industrial=(120_000, {ME.CONCRETE: 1.0}),
    ),
        **_without_agriculture(),
    },
    expected={"premiere_matiere": "concrete"},
)

RURAL_TOWN = SampleDistrict(
    name="bourg_rural",
    description=(
        "Un bourg rural, le profil demande par l'utilisatrice : maisons en "
        "pierre meuliere, quelques logements collectifs en brique, cultures "
        "cerealieres, maraichage irrigue et un atelier de 220 bovins dont "
        "l'aliment vient en partie des cultures du bourg."
    ),
    characteristics={
        3: 1_200, 4: 480,
        29: 18_000, 30: 2_200, 31: 800, 32: 0,
        # espaces verts etendus le 12 novembre 2026 (S78) : 36 000 m2, 2 800 m2
        # et 740 arbres auparavant
        41: 150_000, 42: 20_000, 43: 3_000,
        **_production(),
        101: 680, 109: 0, 117: 0,
        142: 0.9, 143: 0.9, 144: 1, 145: 0.8,
        **_areas(
        collective_housing=(6_000, {ME.BRICK: 1.0}),
        individual_housing=(35_000, {ME.MILLSTONE: 0.7, ME.BRICK: 0.3}),
        commercial_public=(9_000, {ME.BRICK: 0.5, ME.LIMESTONE: 0.5}),
    ),
        **_agriculture(
        cereals=180,
        market_gardening=12,
        irrigated=8,
        cattle=220,
        local_feed_share=0.5,
        on_site_slaughterhouse=False,
        buildings=_agricultural_building(
            area=2_800, paved_share=0.8, state=0.9,
        ),
    ),
    },
    expected={"premiere_matiere": "millstone"},
)


# ==========================================================================
# Les trois cas degeneres : « challenger le modele au maximum »
# ==========================================================================

ALL_UNKNOWN = SampleDistrict(
    name="degenere_tout_inconnu",
    description=(
        "Rien n'est renseigne. Le moteur doit REFUSER de calculer, et non "
        "rendre zero. C'est la regle la plus importante du projet : ne jamais "
        "confondre inconnu et absence."
    ),
    characteristics={row: UNKNOWN_MARKER for row in CHARACTERISTICS_ROWS},
    expected={"stock_calculable": False, "flux_calculable": False},
)

ALL_EXPLICIT_ZERO = SampleDistrict(
    name="degenere_tout_zero",
    description=(
        "Une parcelle nue, et constatee comme telle : pas un batiment, pas un "
        "habitant, pas un arbre. Le moteur doit calculer et rendre ZERO, et "
        "non refuser de calculer. C'est l'inverse exact du cas precedent."
    ),
    characteristics={
        **{row: 0 for row in CHARACTERISTICS_ROWS},
        # l'etat d'entretien n'a pas de zero : il n'y a rien a entretenir,
        # mais le moteur n'accepte que 1 ; 0,9 ; 0,8
        142: 1, 143: 1, 144: 1, 145: 1,
        **_areas(),
        **_without_agriculture(),
    },
    expected={"stock_calculable": True, "stock_total": 0.0},
)

SINGLE_BUILDING = SampleDistrict(
    name="degenere_un_seul_batiment",
    description=(
        "Un pavillon en meuliere, seul au monde : aucun habitant, aucune "
        "voirie, aucun arbre, aucune voiture. Cherche les divisions par une "
        "surface nulle ailleurs dans la chaine."
    ),
    characteristics={
        **{row: 0 for row in CHARACTERISTICS_ROWS},
        11: 120,
        142: 1, 143: 1, 144: 1, 145: 1,
        **_areas(
        individual_housing=(120, {ME.MILLSTONE: 1.0}),
    ),
        **_without_agriculture(),
    },
    expected={"stock_calculable": True},
)


PLAUSIBLE: tuple[SampleDistrict, ...] = (
    OLD_BRICK_SUBURB,
    HAUSSMANNIAN_CENTRE,
    HOUSING_ESTATE,
    BUSINESS_PARK,
    RURAL_TOWN,
)

DEGENERATE: tuple[SampleDistrict, ...] = (
    ALL_UNKNOWN,
    ALL_EXPLICIT_ZERO,
    SINGLE_BUILDING,
)

ALL: tuple[SampleDistrict, ...] = PLAUSIBLE + DEGENERATE
