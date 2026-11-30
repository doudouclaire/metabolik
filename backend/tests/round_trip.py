"""Outil des tests (pas un test) : les cibles de la V1 et l'aller-retour d'un quartier.

Pour un quartier : calcul direct (avant) ; puis jeu d'entrees -> fichier d'etude
-> texte JSON -> relecture -> jeu d'entrees -> calcul (apres). La comparaison est
une egalite exacte, pas « a peu pres ». Ce fichier etait dans
`backend/app/exchange/` jusqu'au 27 novembre 2026 ; l'application ne s'en sert
pas (audit du 24 novembre, point 18).
"""

from __future__ import annotations

from dataclasses import dataclass

from backend.scientific.aggregation import compute_metabolism
from backend.scientific.inputs import InputSet
from backend.scientific.profiles import Profile
from backend.scientific.sankey import build_sankey

from backend.app.examples import seven_districts  # noqa: F401 (reexporte aux tests)
from backend.app.exchange.result_format import MetabolismResult
from backend.app.exchange.sankey_format import SankeyModel
from backend.app.exchange.study_file import StudyFile

V1 = Profile.V1

# Les cibles validees du moteur V1 : (stock t, flux t/an).
TARGETS = {
    "noisy_champ": (558_677.168200, 17_446.829723),
    "republique": (646_723.470640, 8_581.311927),
}


def through_json_text(inputs: InputSet) -> InputSet:
    """Le jeu passe par un fichier d'etude ecrit en texte, puis relu."""
    study = StudyFile.from_input_set(
        inputs, profile=V1, reference_ratios=True, title=inputs.district
    )
    text = study.model_dump_json(indent=2)
    return StudyFile.model_validate_json(text).input_set()


@dataclass(frozen=True)
class Comparison:
    name: str
    stock_before: float | None
    stock_after: float | None
    flow_before: float | None
    flow_after: float | None
    same_values: bool
    same_sankey: bool
    same_result: bool


def compare(name: str, inputs: InputSet) -> Comparison:
    before = compute_metabolism(inputs, V1, reference_ratios=True)
    reloaded = through_json_text(inputs)
    after = compute_metabolism(reloaded, V1, reference_ratios=True)

    sankey_before, sankey_after = build_sankey(before), build_sankey(after)
    result_before = MetabolismResult.from_metabolism(before, reference_ratios=True)
    result_after = MetabolismResult.from_metabolism(after, reference_ratios=True)
    return Comparison(
        name=name,
        stock_before=before.stock_total_t,
        stock_after=after.stock_total_t,
        flow_before=before.total_annual_flow_t,
        flow_after=after.total_annual_flow_t,
        # Les donnees sont comparees une a une ; l'ordre de rangement ne compte
        # pas (le moteur lit par numero de ligne, le fichier range par ligne).
        same_values=dict(inputs.values) == dict(reloaded.values),
        same_sankey=(
            sankey_before.edges == sankey_after.edges
            and SankeyModel.from_sankey(sankey_before).model_dump_json()
            == SankeyModel.from_sankey(sankey_after).model_dump_json()
        ),
        same_result=result_before.model_dump_json() == result_after.model_dump_json(),
    )
