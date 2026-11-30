"""Le format d'un jeu d'entrees : les donnees d'un quartier, cle par identifiant texte.

    {"district": "noisy_champ",
     "values": {"population.residents": {"status": "declared", "number": 1234, ...}}}

Les trois cas : une entree presente avec le statut `explicit_zero`, une entree
presente avec le statut `unknown`, ou une entree **absente** (non renseignee).
Une cle presente avec `null` est refusee : `null` ne doit jamais pouvoir vouloir
dire a la fois « inconnu » et « non renseigne ».
"""

from __future__ import annotations

from types import MappingProxyType

from pydantic import BaseModel, ConfigDict, Field, field_validator

from backend.scientific import catalogue
from backend.scientific.inputs import InputSet

from ..input_kinds import check_share

from .limits import SHORT_TEXT
from .refusals import refusal
from .value_format import ValueModel


def check_identifier(text_identifier: str) -> str:
    """Refuse un identifiant qui n'est pas dans le catalogue."""
    if text_identifier not in catalogue.ROW_OF_IDENTIFIER:
        raise refusal("unknown_identifier", identifier=text_identifier)
    return text_identifier


class InputSetModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    district: str = Field(max_length=SHORT_TEXT)
    values: dict[str, ValueModel]

    @field_validator("values")
    @classmethod
    def _known_identifiers(cls, values: dict[str, ValueModel]) -> dict[str, ValueModel]:
        for text_identifier, value in values.items():
            check_identifier(text_identifier)
            check_share(text_identifier, value.number)
        return values

    @classmethod
    def from_input_set(cls, inputs: InputSet) -> "InputSetModel":
        return cls(
            district=inputs.district,
            values={
                catalogue.identifier(row): ValueModel.from_value(value)
                for row, value in sorted(inputs.values.items())
            },
        )

    def to_input_set(self) -> InputSet:
        """Le jeu du moteur, dans l'ordre des lignes.

        Le libelle vient du catalogue : le fichier ne le porte pas, pour que
        les libelles ne divergent jamais.
        """
        values = {
            catalogue.row_of(text_identifier): model.to_value()
            for text_identifier, model in self.values.items()
        }
        ordered = dict(sorted(values.items()))
        return InputSet(
            district=self.district,
            values=MappingProxyType(ordered),
            labels=MappingProxyType(
                {
                    row: catalogue.label(row) or catalogue.identifier(row)
                    for row in ordered
                }
            ),
        )
