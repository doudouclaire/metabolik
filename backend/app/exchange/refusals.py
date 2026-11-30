"""Les refus des formats d'échange, en français et en anglais (audit du 24 novembre 2026, point 3).

Un fichier d'étude incohérent est refusé par Pydantic (réponse 422), avant tout calcul. Ces refus
étaient écrits en français sans accents, même quand la page est en anglais. Chacun porte
maintenant un code stable ; le texte français est celui de Pydantic, et l'API le remplace par le
texte anglais quand la demande porte `?lang=en` (`translated`, appelé par `main.py`).

Les messages propres de Pydantic (champ manquant, texte trop long…) restent en anglais : la page
ne peut pas les provoquer, elle applique les mêmes règles avant d'envoyer.
"""

from __future__ import annotations

from typing import Any

from pydantic_core import PydanticCustomError

# code -> (français, anglais) ; les {noms} sont remplis par le contexte du refus.
MESSAGES: dict[str, tuple[str, str]] = {
    "scenario_unjustified": (
        "Une modification de scénario doit être justifiée.",
        "A scenario change must be justified.",
    ),
    "changed_twice": (
        "Entrée modifiée deux fois : « {identifier} ».",
        "Input changed twice: “{identifier}”.",
    ),
    "too_many_scenarios": (
        "Au plus {limit} scénarios par fichier d'étude, pas {count}.",
        "At most {limit} scenarios per study file, not {count}.",
    ),
    "same_scenario_names": (
        "Les scénarios d'un même fichier doivent avoir des noms différents.",
        "The scenarios of one study file must have different names.",
    ),
    "reference_ratios_required": (
        "L'application calcule avec les ratios de référence : « reference_ratios » doit valoir true.",
        "The application computes with the reference ratios: “reference_ratios” must be true.",
    ),
    "unsupported_version": (
        "Version de format non prise en charge : {version} (ce moteur lit la version {expected}).",
        "Unsupported format version: {version} (this engine reads version {expected}).",
    ),
    "unknown_identifier": (
        "Identifiant inconnu du catalogue : « {identifier} ».",
        "Identifier not in the catalogue: “{identifier}”.",
    ),
    "share_out_of_range": (
        "« {identifier} » est une part : elle doit être comprise entre 0 et 100 % "
        "(0 et 1 dans le fichier), reçu {percent} %.",
        "“{identifier}” is a share: it must be between 0 and 100% "
        "(0 and 1 in the file), received {percent}%.",
    ),
}


def refusal(code: str, **context: Any) -> PydanticCustomError:
    """Le refus `code`, en français ; à lever dans un validateur Pydantic."""
    return PydanticCustomError(code, MESSAGES[code][0], context)


def translated(errors: list[dict], lang: str) -> list[dict]:
    """Les erreurs de Pydantic, nos refus mis en anglais si `lang` vaut « en »."""
    if lang != "en":
        return errors
    return [
        {**error, "msg": MESSAGES[error["type"]][1].format(**error.get("ctx", {}))}
        if error.get("type") in MESSAGES
        else error
        for error in errors
    ]
