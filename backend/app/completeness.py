"""Un quartier est-il complet et cohérent ? Les boîtes manquantes, nommées, et les sommes à 100 %.

Règles (16 novembre 2026) : quand une boîte manque, la page dit lesquelles ; une série de
parts qui découpent un tout doit faire 100 %. Le moteur calcule seul le reste : ce module ne fait
que répondre avant, en clair, à ce que le moteur refuserait sans le dire (ou accepterait à tort).

Toutes les boîtes de « Votre projet » (`key_inputs.py`) sont obligatoires, agriculture et
renouvellement compris (16 novembre 2026), avec les paramètres que le moteur
exige (masses par voiture). Seule exception, « non applicable » (S94, 20 novembre 2026) : les parts
de matériaux, le renouvellement et l'état d'entretien d'un usage dont la surface est un zéro
explicite, car ils n'ont pas d'objet sans bâtiment. Un test refait l'essai boîte par boîte contre
le moteur : tout ce qu'il exige est exigé ici.

Les sommes à 100 % : matériaux d'un usage, renouvellement d'un usage (maintenance + reconversion +
démolition), destinations des déchets d'une matière (incinérée + enfouie + exportée). Somme exacte,
à 1e-9 près, comme dans le moteur.

Production sans bâtiment (16 novembre 2026, décision S92) : une production
industrielle sans surface de plancher industrielle, ou des animaux élevés sans bâtiment agricole,
rendent le quartier non calculable. Le moteur, lui, les calculerait sans rien dire.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

from backend.scientific import catalogue
from backend.scientific.inputs import InputSet
from backend.scientific.modules.buildings import MATERIALS_BY_USE, BuildingUse
from backend.scientific.values import Status

from .input_display import display
from .key_inputs import KEY_INPUTS

_TOLERANCE = 1e-9
_MAX_NAMED = 8

# Les phrases sont écrites dans les deux langues de la page (6.9, C3 : le serveur traduit lui-même,
# car il connaît la cause exacte). Le français reste la langue par défaut.
Lang = Literal["fr", "en"]

_TEXT = {
    "fr": {
        "prefix": "Quartier non calculable : ",
        "missing": "il manque ou est inconnu : {listing}.",
        "others": " et {more} autre(s)",
        "sum": "{sentence} font {total} ; elles doivent faire 100 %.",
        "materials": "les parts de matériaux du {use}",
        "renewal": "les parts de renouvellement ({name})",
        "renewal_agricultural": "les parts de renouvellement (bâtiments agricoles)",
        "waste": "les destinations des déchets de {material}",
        "open": "« ", "close": " »",
    },
    "en": {
        "prefix": "District not computable: ",
        "missing": "missing or unknown: {listing}.",
        "others": " and {more} other(s)",
        "sum": "{sentence} add up to {total}; they must add up to 100 %.",
        "materials": "the material shares of {use}",
        "renewal": "the renewal shares ({name})",
        "renewal_agricultural": "the renewal shares (agricultural buildings)",
        "waste": "the waste destinations of {material}",
        "open": "“", "close": "”",
    },
}


@dataclass(frozen=True)
class Problem:
    message: str
    missing: tuple[str, ...]  # identifiants des boîtes manquantes ou inconnues


def _row(identifier: str) -> int:
    return catalogue.row_of(identifier)


def _ids(prefix: str) -> list[str]:
    return [i for i in catalogue.ROW_OF_IDENTIFIER if i.startswith(prefix)]


ALWAYS_REQUIRED: tuple[str, ...] = (
    "population.residents", "population.households",
    *_ids("infrastructure.area."), "infrastructure.length.rails",
    "green_spaces.area.herbaceous", "green_spaces.area.shrub", "green_spaces.count.trees",
    *_ids("industrial_production.output."),
    "transport.cars.count", *(i for i in _ids("transport.cars.") if i.endswith("_per_vehicle")),
    *_ids("construction.floor_area."),
)
_AGRICULTURE_QUANTITIES = tuple(catalogue.identifier(r) for r in catalogue.AGRICULTURE_TRIGGER_ROWS)

_USE_FLOOR = {use: catalogue.identifier(row) for use, row in catalogue.AREA_ROW.items()}
_USE_SHARES = {
    use: [catalogue.identifier(catalogue.SHARE_ROW[(use, m)]) for m in MATERIALS_BY_USE[use]]
    for use in catalogue.AREA_ROW if len(MATERIALS_BY_USE[use]) > 1
}
_USE_NAME = {
    "fr": {
        use: (catalogue.label(row) or "").removeprefix("Surface de plancher, ")
        for use, row in catalogue.AREA_ROW.items()
    },
    "en": {
        use: display(catalogue.identifier(row)).label_en.removeprefix("Floor area, ")
        for use, row in catalogue.AREA_ROW.items()
    },
}

# Renouvellement : (nom, identifiants des parts, surfaces dont la nullité exclut le groupe)
_C, _I, _R = (BuildingUse.COLLECTIVE_HOUSING, BuildingUse.INDIVIDUAL_HOUSING,
              BuildingUse.COMMERCIAL_PUBLIC)
_RENEWAL = (
    (("résidentiel", "residential"), ["residential"], [_USE_FLOOR[_C], _USE_FLOOR[BuildingUse.INDIVIDUAL_HOUSING]]),
    (("commercial et public", "commercial and public"), ["commercial_public"], [_USE_FLOOR[_R]]),
    (("industriel", "industrial"), ["industrial"], [_USE_FLOOR[BuildingUse.INDUSTRIAL]]),
    (("infrastructures", "infrastructure"), ["infrastructure"], []),
)
_RENEWAL_KINDS = ("maintenance_share", "repurpose_share", "demolition_share")


def _renewal_ids(use: str) -> list[str]:
    ids = [f"renewal.{use}.{kind}" for kind in _RENEWAL_KINDS]
    return [i for i in ids if i in catalogue.ROW_OF_IDENTIFIER]


def _state(inputs: InputSet, identifier: str):
    """Absent -> None ; inconnu -> 'unknown' ; sinon la valeur."""
    value = inputs.value(_row(identifier))
    if value is None:
        return None
    return "unknown" if value.status is Status.UNKNOWN else value


def _is_explicit_zero(inputs: InputSet, identifier: str) -> bool:
    """Le visiteur dit « il n'y en a pas » (statut zéro explicite) : la règle de S94.

    À ne pas confondre avec `_is_zero_number` : S94 ne rend des boîtes non applicables que sur un
    zéro explicite ; un 0 déclaré avec sa source n'y suffit pas.
    """
    value = inputs.value(_row(identifier))
    return value is not None and value.status is Status.EXPLICIT_ZERO


def _percent(total: float, lang: Lang = "fr") -> str:
    text = f"{total * 100:.4g}"
    return (text.replace(".", ",") if lang == "fr" else text) + " %"


def _sum_problems(
    inputs: InputSet, groups: list[tuple[str, list[str], bool]], lang: Lang = "fr"
) -> list[str]:
    problems = []
    for sentence, ids, not_applicable in groups:
        if not_applicable:
            continue  # usage sans bâtiment : ses parts n'ont pas d'objet (S94), quelles qu'elles soient
        values = [_state(inputs, i) for i in ids]
        if any(v is None or v == "unknown" for v in values):
            continue  # une boîte manque : c'est dit à part, la somme ne se vérifie pas
        total = sum(v.number for v in values)
        if abs(total - 1.0) > _TOLERANCE:
            problems.append(_TEXT[lang]["sum"].format(sentence=sentence, total=_percent(total, lang)))
    return problems


# « Non applicable » (S94, 20 novembre 2026) : un usage qui n'a aucun bâtiment
# (surface(s) à zéro explicite) n'a ni parts de matériaux, ni renouvellement, ni état d'entretien.
# Ces boîtes peuvent alors rester vides ; le moteur calcule un stock et un flux nuls pour l'usage.
# Une boîte remplie quand même est vérifiée comme d'habitude (zéros admis, sinon 100 %).
_AGRICULTURAL_AREA = "construction.ground_area.agricultural"
_RESIDENTIAL_AREAS = [_USE_FLOOR[BuildingUse.COLLECTIVE_HOUSING], _USE_FLOOR[BuildingUse.INDIVIDUAL_HOUSING]]
_RENEWAL_AREAS = {
    "residential": _RESIDENTIAL_AREAS,
    "commercial_public": [_USE_FLOOR[BuildingUse.COMMERCIAL_PUBLIC]],
    "industrial": [_USE_FLOOR[BuildingUse.INDUSTRIAL]],
    "agricultural": [_AGRICULTURAL_AREA],
}
NOT_APPLICABLE_AREAS: dict[str, list[str]] = {
    **{share: [_USE_FLOOR[use]] for use, shares in _USE_SHARES.items() for share in shares},
    "construction.paved_share.agricultural": [_AGRICULTURAL_AREA],
    **{identifier: areas for use, areas in _RENEWAL_AREAS.items()
       for identifier in [*_renewal_ids(use), f"renewal.{use}.maintenance_condition"]},
}


def is_not_applicable(inputs: InputSet, identifier: str) -> bool:
    areas = NOT_APPLICABLE_AREAS.get(identifier)
    return bool(areas) and all(_is_explicit_zero(inputs, a) for a in areas)


def without_not_applicable(inputs: InputSet) -> InputSet:
    """Le jeu sans les boîtes non applicables : leur valeur, quelle qu'elle soit, est écartée.

    La page les grise et les laisse telles quelles (elles reviennent si l'usage revient) ; le
    résultat n'en dépend pas, puisque le stock de l'usage est nul. Les écarter évite que des parts
    restées d'avant (30 % + 30 % + 30 %) rendent le quartier non calculable sans que le visiteur
    puisse les corriger.
    """
    dropped = {_row(i) for i in NOT_APPLICABLE_AREAS if is_not_applicable(inputs, i)}
    if not dropped:
        return inputs
    values = {row: value for row, value in inputs.values.items() if row not in dropped}
    return InputSet(inputs.district, values, inputs.labels)


# Production sans bâtiment (S92) : (phrase, identifiants des quantités, surface qui doit exister)
_INDUSTRIAL_OUTPUT = tuple(_ids("industrial_production.output."))
_HERDS = tuple(_ids("agricultural_production.herd."))
_PRODUCTION_NEEDS_BUILDINGS = (
    (("une production industrielle est renseignée, mais la surface de plancher industrielle est "
      "nulle : il n'y a pas de production industrielle sans bâtiment industriel.",
      "industrial production is entered, but the industrial floor area is zero: there is no "
      "industrial production without an industrial building."),
     _INDUSTRIAL_OUTPUT, _USE_FLOOR[BuildingUse.INDUSTRIAL]),
    (("des animaux sont élevés, mais la surface au sol des bâtiments agricoles est nulle : il n'y a "
      "pas d'élevage sans bâtiment agricole.",
      "animals are raised, but the ground area of agricultural buildings is zero: there is no "
      "livestock without an agricultural building."),
     _HERDS, "construction.ground_area.agricultural"),
)


def _positive(inputs: InputSet, identifier: str) -> bool:
    value = inputs.value(_row(identifier))
    return value is not None and value.number is not None and value.number > 0


def _is_zero_number(inputs: InputSet, identifier: str) -> bool:
    """Le nombre vaut 0, quel que soit son statut : la règle de S92 (pas de production sans
    bâtiment). Voir `_is_explicit_zero` pour la règle, plus stricte, de S94.
    """
    value = inputs.value(_row(identifier))
    return value is not None and value.number == 0


def _production_problems(inputs: InputSet, lang: Lang = "fr") -> tuple[list[str], list[str]]:
    """Les phrases, et la surface nulle à signaler en rouge dans la page."""
    sentences, areas = [], []
    for sentence, quantities, area in _PRODUCTION_NEEDS_BUILDINGS:
        if _is_zero_number(inputs, area) and any(_positive(inputs, q) for q in quantities):
            sentences.append(sentence[0 if lang == "fr" else 1])
            areas.append(area)
    return sentences, areas


def find_problem(inputs: InputSet, lang: Lang = "fr") -> Problem | None:
    text = _TEXT[lang]
    index = 0 if lang == "fr" else 1
    # Toutes les boîtes de « Votre projet » sont obligatoires (16 novembre 2026),
    # agriculture et renouvellement compris, plus les paramètres que le moteur exige.
    required = [
        i for i in dict.fromkeys([*ALWAYS_REQUIRED, *sorted(KEY_INPUTS)])
        if not is_not_applicable(inputs, i)
    ]

    # Sommes à 100 %, sauf pour un usage sans bâtiment (non applicable).
    sum_groups: list[tuple[str, list[str], bool]] = []
    for use, shares in _USE_SHARES.items():
        sum_groups.append((text["materials"].format(use=_USE_NAME[lang][use]), shares,
                           _is_explicit_zero(inputs, _USE_FLOOR[use])))
    for name, uses, areas in _RENEWAL:
        ids = [i for use in uses for i in _renewal_ids(use)]
        sum_groups.append((text["renewal"].format(name=name[index]), ids,
                           bool(areas) and all(_is_explicit_zero(inputs, a) for a in areas)))
    sum_groups.append((
        text["renewal_agricultural"], _renewal_ids("agricultural"),
        _is_explicit_zero(inputs, "construction.ground_area.agricultural"),
    ))

    # Destinations des déchets d'une matière : vérifiées quand toutes sont présentes.
    families: dict[str, list[str]] = {}
    for identifier in catalogue.ROW_OF_IDENTIFIER:
        found = re.match(r"waste\.(incineration|landfill|export)_share\.(\w+)$", identifier)
        if found:
            families.setdefault(found.group(2), []).append(identifier)
    for token, ids in families.items():
        # Le nom de la matière suit le tiret du libellé, en français comme en anglais (audit du
        # 24 novembre 2026, point 3 : en anglais, c'était le code, « organic_food »).
        shown = display(ids[0])
        material = (shown.label if lang == "fr" else shown.label_en).split(" — ")[-1] or token
        sum_groups.append((text["waste"].format(material=material), ids, False))

    missing = [i for i in required if _state(inputs, i) in (None, "unknown")]
    sums = _sum_problems(inputs, sum_groups, lang)
    no_building, zero_areas = _production_problems(inputs, lang)
    sums += no_building
    if not missing and not sums:
        return None

    parts = []
    if missing:
        names = [(display(i).label if lang == "fr" else display(i).label_en) for i in missing[:_MAX_NAMED]]
        more = len(missing) - len(names)
        listing = ", ".join(f"{text['open']}{n}{text['close']}" for n in names) + (
            text["others"].format(more=more) if more else "")
        parts.append(text["missing"].format(listing=listing))
    parts += [s[:1].upper() + s[1:] for s in sums]
    if not missing:
        parts[0] = parts[0][:1].lower() + parts[0][1:]  # « Quartier non calculable : les parts… »
    return Problem(message=text["prefix"] + " ".join(parts), missing=tuple(missing + zero_areas))
