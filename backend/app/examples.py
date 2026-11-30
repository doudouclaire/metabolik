"""Les quartiers d'exemple que l'API propose : les sept quartiers V1.

Noisy Champ est l'exemple d'accueil (modele SankeyMATIC : la page s'ouvre sur
un quartier deja rempli). Les deux quartiers reels viennent des fichiers de
reference ; les cinq autres sont fictifs, marques « essai ». Les trois
quartiers degeneres restent reserves aux tests.
"""

from __future__ import annotations

from dataclasses import dataclass

from backend.scientific import catalogue
from backend.scientific.inputs import InputSet, load_reference_sets
from backend.scientific.profiles import Profile
from backend.scientific.sample_districts import PLAUSIBLE, shared_parameters

from backend.scientific.modules.buildings import MATERIALS_BY_USE
from backend.scientific.values import Status, explicit_zero

from .engine_values import OVERRIDE_ROWS
from .exchange.study_file import StudyFile

HOME_EXAMPLE = "noisy_champ"

NAMES = {
    "noisy_champ": "Noisy-Champs",
    "republique": "République",
    "faubourg_ancien_brique": "Faubourg ancien en brique (essai)",
    "centre_haussmannien": "Centre haussmannien (essai)",
    "lotissement_pavillonnaire": "Lotissement pavillonnaire (essai)",
    "zone_d_activite": "Zone d'activité (essai)",
    "bourg_rural": "Bourg rural (essai)",
}
REAL = ("noisy_champ", "republique")


@dataclass(frozen=True)
class Example:
    code: str
    name: str
    description: str
    real: bool
    home: bool
    inputs: InputSet


def seven_districts() -> dict[str, InputSet]:
    """Noisy Champ, Republique et les cinq quartiers d'essai, comme test_v1_consistency."""
    reference = load_reference_sets()
    shared = shared_parameters()
    districts = {name: reference[name] for name in REAL}
    districts.update({q.name: q.inputs(shared) for q in PLAUSIBLE})
    return districts


def _descriptions() -> dict[str, str]:
    described = {q.name: q.description for q in PLAUSIBLE}
    described["noisy_champ"] = "Quartier réel de référence (exemple d'accueil)."
    described["republique"] = "Quartier réel de référence."
    return described


def examples() -> dict[str, Example]:
    """Les sept quartiers de référence (tests, base de données)."""
    described = _descriptions()
    return {
        code: Example(
            code=code,
            name=NAMES[code],
            description=described[code],
            real=code in REAL,
            home=code == HOME_EXAMPLE,
            inputs=inputs,
        )
        for code, inputs in seven_districts().items()
    }


def served_examples() -> dict[str, Example]:
    """Les exemples que l'API sert : les deux quartiers réels, complets (16 novembre 2026).

    Les cinq quartiers d'essai fictifs restent dans `examples()` pour les tests et la base, mais
    ne sont plus servis : toutes les boîtes de « Votre projet » sont obligatoires, et ils n'en
    renseignent pas assez (réglages agricoles, renouvellement agricole...). La page n'affiche que
    l'exemple d'accueil.
    """
    return {code: e for code, e in examples().items() if e.real}


AGRICULTURE_DEFAULT_ROWS = tuple(
    row for row in catalogue.AGRICULTURAL_ROWS if row != catalogue.AGRICULTURAL_CONDITION_ROW
)
AGRICULTURE_ZERO_REASON = "Aucune activité agricole dans cet exemple : zéro par défaut."
NO_BUILDINGS_REASON = "Aucun bâtiment de cet usage dans cet exemple : zéro par défaut."


def for_the_page(inputs: InputSet) -> InputSet:
    """Le jeu d'entrées tel que la page le montre (16 novembre 2026).

    1. Les 27 valeurs que le moteur V1 remplace par ses ratios de référence ne sont pas reprises :
       la page montre la valeur du moteur, et le visiteur peut la modifier (S91). Les valeurs du
       classeur sont de toute façon ignorées par le moteur en V1.
    2. Un quartier sans aucune activité agricole reçoit des zéros explicites sur ses boîtes
       agricoles (sauf l'état d'entretien, qui n'a pas de zéro) : le visiteur ne voit pas une
       quinzaine de boîtes « non renseignée » sans objet. Ces zéros sont visibles et modifiables ;
       le calcul et le Sankey ne changent pas (vérifié par les tests).
    """
    values = {r: v for r, v in inputs.values.items() if r not in OVERRIDE_ROWS}
    if not any(r in values for r in catalogue.AGRICULTURE_TRIGGER_ROWS):
        for row in AGRICULTURE_DEFAULT_ROWS:
            values.setdefault(row, explicit_zero(AGRICULTURE_ZERO_REASON))
    # 3. Un usage dont la surface est un zéro explicite n'a ni matériaux : ses parts absentes
    #    deviennent des zéros explicites (toutes les boîtes de « Votre projet » sont obligatoires).
    for use, area_row in catalogue.AREA_ROW.items():
        area = values.get(area_row)
        if area is None or area.status is not Status.EXPLICIT_ZERO:
            continue
        for material in MATERIALS_BY_USE[use]:
            if len(MATERIALS_BY_USE[use]) > 1:
                values.setdefault(
                    catalogue.SHARE_ROW[(use, material)], explicit_zero(NO_BUILDINGS_REASON)
                )
    return InputSet(inputs.district, values, inputs.labels)


def study_file(example: Example) -> StudyFile:
    """Le fichier d'etude de l'exemple : profil V1 et ratios de reference demandes."""
    return StudyFile.from_input_set(
        for_the_page(example.inputs),
        profile=Profile.V1,
        reference_ratios=True,
        title=example.name,
        description=example.description,
    )
