"""Le format d'une donnee : statut, nombre, unite, source...

Les trois cas qu'on ne confond jamais, vus depuis le JSON :

    zero explicite   -> {"status": "explicit_zero", "number": 0, "source": "..."}
    inconnu          -> {"status": "unknown", "number": null}
    non renseigne    -> la donnee n'apparait pas (voir input_set_format.py)

A la lecture, le modele construit un vrai `Value` : toutes les regles de
`values.py` s'appliquent (inconnu sans nombre, zero explicite justifie,
estimee avec sa methode...), sans etre recopiees.
"""

from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.scientific.values import InvalidData, Status, Value

from .limits import LONG_TEXT, SHORT_TEXT

# Un nombre fini : ni infini ni NaN, qui n'ont aucun sens pour une donnee.
FiniteNumber = Annotated[float, Field(allow_inf_nan=False)]


class ValueModel(BaseModel):
    """Une donnee d'entree, avec tout ce qui permet de la tracer."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    status: Status
    number: FiniteNumber | None = None
    unit: str = Field("", max_length=SHORT_TEXT)
    source: str = Field("", max_length=LONG_TEXT)
    comment: str = Field("", max_length=LONG_TEXT)
    period: str = Field("", max_length=SHORT_TEXT)
    estimation_method: str = Field("", max_length=LONG_TEXT)
    # Ce que la cellule du classeur contenait : une trace, jamais utilisee
    # par le calcul.
    workbook_number: FiniteNumber | None = None
    code_data_type: str = Field("", max_length=SHORT_TEXT)

    @model_validator(mode="after")
    def _coherent(self) -> "ValueModel":
        # On passe par values.Value : c'est lui, la reference.
        try:
            self.to_value()
        except InvalidData as error:
            raise ValueError(str(error)) from None
        return self

    def to_value(self) -> Value:
        return Value(
            status=self.status,
            number=self.number,
            unit=self.unit,
            number_in_workbook=self.workbook_number,
            source=self.source,
            comment=self.comment,
            period=self.period,
            estimation_method=self.estimation_method,
            code_data_type=self.code_data_type,
        )

    @classmethod
    def from_value(cls, value: Value) -> "ValueModel":
        return cls(
            status=value.status,
            number=value.number,
            unit=value.unit,
            source=value.source,
            comment=value.comment,
            period=value.period,
            estimation_method=value.estimation_method,
            workbook_number=value.number_in_workbook,
            code_data_type=value.code_data_type,
        )
