"""Le fichier d'etude : le format de ce que la page envoie a l'API.

Le visiteur ne le telecharge pas et ne le recharge pas (decision du 20
novembre 2026). Il contient le jeu d'entrees du quartier et, s'il y a lieu, jusqu'a deux
scenarios (S79, S85) : des entrees modifiees, chacune avec sa justification.
Chaque scenario part de l'existant, jamais de l'autre. Il porte un numero de
version du format, pour pouvoir le faire evoluer.

Un scenario ne peut pas « effacer » une donnee : une modification remplace ou
ajoute une valeur, avec l'un des quatre statuts. Pour dire qu'il n'y a plus
rien, on ecrit un zero explicite justifie.
"""

from __future__ import annotations

from types import MappingProxyType
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from backend.scientific import catalogue
from backend.scientific.inputs import InputSet
from backend.scientific.profiles import Profile

from ..input_kinds import check_share
from .input_set_format import InputSetModel, check_identifier
from .limits import LONG_TEXT, SHORT_TEXT
from .refusals import refusal
from .value_format import ValueModel

FORMAT_NAME = "metabolisme-urbain.study"
FORMAT_VERSION = 1
MAX_SCENARIOS = 2


class InputChange(BaseModel):
    """Une entree modifiee par le scenario, et pourquoi."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    identifier: str
    value: ValueModel
    justification: str = Field(max_length=LONG_TEXT)

    @field_validator("identifier")
    @classmethod
    def _known(cls, text_identifier: str) -> str:
        return check_identifier(text_identifier)

    @model_validator(mode="after")
    def _share_in_range(self) -> "InputChange":
        check_share(self.identifier, self.value.number)
        return self

    @field_validator("justification")
    @classmethod
    def _justified(cls, justification: str) -> str:
        if not justification.strip():
            raise refusal("scenario_unjustified")
        return justification


class ScenarioModel(BaseModel):
    """Une copie du quartier aux entrees modifiees (deux regimes de croisiere)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str = Field(min_length=1, max_length=SHORT_TEXT)
    description: str = Field("", max_length=LONG_TEXT)
    changes: list[InputChange] = []

    @model_validator(mode="after")
    def _no_duplicate(self) -> "ScenarioModel":
        seen: set[str] = set()
        for change in self.changes:
            if change.identifier in seen:
                raise refusal("changed_twice", identifier=change.identifier)
            seen.add(change.identifier)
        return self


class StudyFile(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    # Obligatoires dans un fichier lu : un fichier sans eux n'est pas le notre.
    format: Literal["metabolisme-urbain.study"]
    format_version: int
    # Obligatoires, sans valeur par defaut : le moteur ne substitue rien en silence.
    profile: Profile
    reference_ratios: bool
    title: str = Field("", max_length=SHORT_TEXT)
    description: str = Field("", max_length=LONG_TEXT)
    inputs: InputSetModel
    scenarios: list[ScenarioModel] = []

    @field_validator("scenarios")
    @classmethod
    def _at_most_two_distinct(cls, scenarios: list[ScenarioModel]) -> list[ScenarioModel]:
        if len(scenarios) > MAX_SCENARIOS:
            raise refusal("too_many_scenarios", limit=MAX_SCENARIOS, count=len(scenarios))
        names = [scenario.name for scenario in scenarios]
        if len(set(names)) != len(names):
            raise refusal("same_scenario_names")
        return scenarios

    @field_validator("reference_ratios")
    @classmethod
    def _v1_only(cls, reference_ratios: bool) -> bool:
        # La V1 se calcule avec les ratios de reference : sans eux, ce n'est plus le modele de
        # l'application (audit du 24 novembre 2026, point 9). Le moteur, lui, garde le choix.
        if not reference_ratios:
            raise refusal("reference_ratios_required")
        return reference_ratios

    @field_validator("format_version")
    @classmethod
    def _supported_version(cls, version: int) -> int:
        if version != FORMAT_VERSION:
            raise refusal("unsupported_version", version=version, expected=FORMAT_VERSION)
        return version

    @classmethod
    def from_input_set(
        cls,
        inputs: InputSet,
        *,
        profile: Profile,
        reference_ratios: bool,
        title: str = "",
        description: str = "",
        scenarios: list[ScenarioModel] | None = None,
    ) -> "StudyFile":
        return cls(
            format=FORMAT_NAME,
            format_version=FORMAT_VERSION,
            profile=profile,
            reference_ratios=reference_ratios,
            title=title,
            description=description,
            inputs=InputSetModel.from_input_set(inputs),
            scenarios=scenarios or [],
        )

    def input_set(self) -> InputSet:
        """Le quartier de depart."""
        return self.inputs.to_input_set()

    def scenario_input_set(self, index: int) -> InputSet:
        """La copie de l'existant modifiee par le scenario n° `index` (0 pour A).

        Chaque scenario part de l'existant : les modifications de A ne
        s'appliquent jamais a B. Le jeu de depart reste intact.
        """
        if not 0 <= index < len(self.scenarios):
            raise ValueError(
                f"pas de scenario n° {index} : ce fichier d'etude en contient "
                f"{len(self.scenarios)}"
            )
        base = self.input_set()
        values = dict(base.values)
        for change in self.scenarios[index].changes:
            values[catalogue.row_of(change.identifier)] = change.value.to_value()
        ordered = dict(sorted(values.items()))
        return InputSet(
            district=base.district,
            values=MappingProxyType(ordered),
            labels=MappingProxyType(
                {
                    row: catalogue.label(row) or catalogue.identifier(row)
                    for row in ordered
                }
            ),
        )
