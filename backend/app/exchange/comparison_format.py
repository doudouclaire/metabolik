"""Le format d'une comparaison : l'existant face a son scenario (S79, S84).

Les ecarts sont `scenario - base`. Un ecart inconnu vaut `null`, jamais 0 ; un
ecart relatif sur une base nulle vaut `null`. La comparaison porte aussi la
liste des modifications du scenario, pour dire d'ou viennent les ecarts.
"""

from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from backend.scientific import catalogue
from backend.scientific.comparison import Comparison, Delta, compare_metabolisms

from .study_file import StudyFile
from .value_format import ValueModel

Number = Annotated[float, Field(allow_inf_nan=False)] | None


class _Output(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class DeltaModel(_Output):
    base: Number
    scenario: Number
    difference: Number
    relative: Number

    @classmethod
    def from_delta(cls, delta: Delta) -> "DeltaModel":
        return cls(
            base=delta.base,
            scenario=delta.scenario,
            difference=delta.difference,
            relative=delta.relative,
        )


class EdgeDeltaModel(_Output):
    source: str
    target: str
    delta: DeltaModel


class ChangeSummary(_Output):
    """Une modification du scenario. `before` vaut null si l'entree n'etait pas renseignee."""

    identifier: str
    label: str
    before: ValueModel | None
    after: ValueModel
    justification: str


EXISTING_NAME = "Existant"

# La phrase sous l'écart A -> B (audit du 24 novembre 2026, point 3 : elle était en français sans
# accents, même dans la page en anglais).
DIRECT_GAP_DESCRIPTION = {
    "fr": "Écart direct entre les deux scénarios ; les modifications de chacun sont dans leurs "
    "comparaisons avec l'existant.",
    "en": "Direct difference between the two scenarios; the changes of each one are in their "
    "comparisons with the existing district.",
}


class ComparisonModel(_Output):
    base_name: str
    scenario_name: str
    scenario_description: str
    changes: list[ChangeSummary]
    stock_total: DeltaModel
    flow_total: DeltaModel
    stocks_by_material: dict[str, DeltaModel]
    stocks_by_origin: dict[str, DeltaModel]
    flows_by_material: dict[str, DeltaModel]
    flows_by_origin: dict[str, DeltaModel]
    waste_by_destination: dict[str, DeltaModel]
    base_balance_closed: bool | None
    scenario_balance_closed: bool | None
    sankey_edges: list[EdgeDeltaModel]

    @classmethod
    def from_comparison(
        cls,
        comparison: Comparison,
        *,
        base_name: str,
        scenario_name: str,
        scenario_description: str,
        changes: list[ChangeSummary],
    ) -> "ComparisonModel":
        def deltas(table) -> dict[str, DeltaModel]:
            return {key.value: DeltaModel.from_delta(d) for key, d in table.items()}

        return cls(
            base_name=base_name,
            scenario_name=scenario_name,
            scenario_description=scenario_description,
            changes=changes,
            stock_total=DeltaModel.from_delta(comparison.stock_total),
            flow_total=DeltaModel.from_delta(comparison.flow_total),
            stocks_by_material=deltas(comparison.stocks_by_material),
            stocks_by_origin=deltas(comparison.stocks_by_origin),
            flows_by_material=deltas(comparison.flows_by_material),
            flows_by_origin=deltas(comparison.flows_by_origin),
            waste_by_destination=deltas(comparison.waste_by_destination),
            base_balance_closed=comparison.base_balance_closed,
            scenario_balance_closed=comparison.scenario_balance_closed,
            sankey_edges=[
                EdgeDeltaModel(
                    source=e.source, target=e.target,
                    delta=DeltaModel.from_delta(e.delta),
                )
                for e in comparison.sankey_edges
            ],
        )


def summarize_changes(study: StudyFile, index: int) -> list[ChangeSummary]:
    """Les modifications du scenario n° `index`, avec la valeur de l'existant."""
    start = study.input_set()
    summaries = []
    for change in study.scenarios[index].changes:
        row = catalogue.row_of(change.identifier)
        before = start.value(row)
        summaries.append(ChangeSummary(
            identifier=change.identifier,
            label=catalogue.label(row) or change.identifier,
            before=None if before is None else ValueModel.from_value(before),
            after=change.value,
            justification=change.justification,
        ))
    return summaries


def comparisons_for(
    study: StudyFile, base, scenarios: list, lang: str = "fr"
) -> list[ComparisonModel]:
    """Existant -> A, existant -> B, puis A -> B s'il y a deux scenarios (S85).

    `lang` : langue de la phrase qui décrit l'écart A -> B (affichée par la page).

    Chaque scenario part de l'existant. Le troisieme ecart, A -> B, est la meme
    soustraction que les deux autres : aucun calcul nouveau.
    """
    comparisons = [
        ComparisonModel.from_comparison(
            compare_metabolisms(base, scenario),
            base_name=EXISTING_NAME,
            scenario_name=study.scenarios[i].name,
            scenario_description=study.scenarios[i].description,
            changes=summarize_changes(study, i),
        )
        for i, scenario in enumerate(scenarios)
    ]
    if len(scenarios) == 2:
        a, b = study.scenarios
        comparisons.append(ComparisonModel.from_comparison(
            compare_metabolisms(scenarios[0], scenarios[1]),
            base_name=a.name,
            scenario_name=b.name,
            scenario_description=DIRECT_GAP_DESCRIPTION["en" if lang == "en" else "fr"],
            changes=[],
        ))
    return comparisons
