"""Comment la page affiche chaque boîte : libellé sans unité, unité, pourcentage, choix, boîte cachée.

Décisions du 16 novembre 2026, unités relues le même jour. Rien ici ne sert au calcul : le moteur ne lit jamais ce
fichier, et les valeurs envoyées restent celles du moteur (parts en fraction, état d'entretien
1 ; 0,9 ; 0,8). La page multiplie une part par 100 pour l'afficher et divise pour l'envoyer.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from backend.scientific import catalogue

from .input_kinds import SHARE_INPUTS
from .labels_en import english_label

# Les unités écrites entre parenthèses à la fin des libellés, et leur traduction.
_UNIT_EN = {"ans": "years", "m²": "m²", "m": "m", "t/an": "t/yr", "kg/an": "kg/yr",
            "kg": "kg", "t": "t"}
_EN_UNITS = set(_UNIT_EN.values())

# État d'entretien : les trois valeurs validées et leurs noms.
MAINTENANCE_CHOICES = ((1.0, "fort", "high"), (0.9, "moyen", "medium"), (0.8, "bas", "low"))
YES_NO_CHOICES = ((1.0, "oui", "yes"), (0.0, "non", "no"))

# Unités des boîtes dont le libellé ne dit pas l'unité.
_UNIT_BY_IDENTIFIER = {
    "population.residents": ("habitants", "residents"),
    "population.households": ("ménages", "households"),
    "green_spaces.count.trees": ("arbres", "trees"),
    "transport.cars.count": ("voitures", "cars"),
    "transport.buses.count": ("bus", "buses"),
    "transport.trains.count": ("trains", "trains"),
}

_HIDDEN_PREFIXES = ("transport.buses.", "transport.trains.")  # hors périmètre en V1
# Masses par voiture : cachées (16 novembre 2026) ; l'API les fournit
# (`hidden_inputs.py`).
_HIDDEN_IDENTIFIERS = frozenset(
    i for i in catalogue.ROW_OF_IDENTIFIER
    if i.startswith("transport.cars.") and i.endswith("_per_vehicle")
)


@dataclass(frozen=True)
class Display:
    label: str
    label_en: str
    unit: str
    unit_en: str
    percent: bool
    choices: tuple[tuple[float, str, str], ...]
    hidden: bool


# Sections de la page (16 novembre 2026) : « Transports », qui n'avait qu'une
# boîte dans « Votre projet », est fusionnée avec « Infrastructures ». Affichage seulement : le
# catalogue du moteur garde ses sections (`catalogue.V1_SECTIONS`).
_PAGE_SECTION = {
    "Infrastructures": "Infrastructures et transports",
    "Transports": "Infrastructures et transports",
}


def page_section(row: int) -> str:
    """La section où la page range une entrée."""
    section = catalogue.section_v1(row)
    return _PAGE_SECTION.get(section, section)


def _without_unit(label: str) -> tuple[str, str | None]:
    """Retire une unité, ou une liste de valeurs, écrite entre parenthèses en fin de libellé."""
    found = re.search(r"\s*\(([^()]*)\)\s*$", label)
    if not found:
        return label, None
    inside = found.group(1)
    if inside in _UNIT_EN or inside in _EN_UNITS:
        return label[: found.start()], inside
    if "0,9" in inside or "0.9" in inside or "oui" in inside or "yes" in inside:
        return label[: found.start()], None
    return label, None  # « (haussmannien) », « (ossature) » : ce ne sont pas des unités


def display(identifier: str) -> Display:
    row = catalogue.row_of(identifier)
    french = catalogue.label(row) or identifier
    label, unit = _without_unit(french)
    # « % de reconversion, résidentiel » → « Reconversion, résidentiel » : l'unité « % » est déjà
    # affichée à côté de la boîte (16 novembre 2026).
    if label.startswith("% de "):
        rest = label.removeprefix("% de ")
        label = rest[:1].upper() + rest[1:]
    label_en, _ = _without_unit(english_label(identifier) or french)

    choices: tuple[tuple[float, str, str], ...] = ()
    unit_fr = unit_en = ""
    if identifier.endswith(".maintenance_condition"):
        choices = MAINTENANCE_CHOICES
    elif identifier == "agricultural_production.slaughterhouse_on_site":
        choices = YES_NO_CHOICES
    elif identifier in SHARE_INPUTS:
        unit_fr = unit_en = "%"
    elif unit is not None:
        unit_fr, unit_en = unit, _UNIT_EN[unit]
    elif identifier in _UNIT_BY_IDENTIFIER:
        unit_fr, unit_en = _UNIT_BY_IDENTIFIER[identifier]
    elif identifier.startswith("agricultural_production.area."):
        unit_fr, unit_en = "ha", "ha"
    elif identifier.startswith("agricultural_production.herd."):
        unit_fr, unit_en = "têtes", "heads"
    elif ".floor_area." in identifier or ".ground_area." in identifier:
        unit_fr, unit_en = "m²", "m²"

    return Display(
        label=label, label_en=label_en, unit=unit_fr, unit_en=unit_en,
        percent=identifier in SHARE_INPUTS, choices=choices,
        # Bus et trains (hors périmètre en V1), masses par voiture, et les deux anciennes lignes
        # sans libellé.
        hidden=identifier.startswith(_HIDDEN_PREFIXES) or identifier in _HIDDEN_IDENTIFIERS
        or catalogue.label(row) is None,
    )
