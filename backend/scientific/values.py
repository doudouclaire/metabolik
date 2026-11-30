"""Les valeurs d'entree du moteur, et leur statut.

La regle la plus importante du projet est ici : on ne confond jamais
un zero explicite, une donnee inconnue et une donnee non renseignee.

Les trois se representent differemment :

    zero explicite   -> Valeur(statut=EXPLICIT_ZERO, nombre=0.0) + sa justification
    inconnue         -> Valeur(statut=INCONNUE, nombre=None)
    non renseignee   -> aucune Valeur du tout (voir InputSet)

Le type refuse de construire une valeur incoherente. Autrement dit, la
confusion interdite n'est pas seulement deconseillee : elle est impossible
a ecrire.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from .french_labels import french


class Status(str, Enum):
    """Les quatre statuts qu'une valeur enregistree peut porter.

    L'absence de donnee n'est pas un statut : c'est l'absence d'enregistrement.
    """

    DECLARED = "declared"
    ESTIMATED = "estimated"
    EXPLICIT_ZERO = "explicit_zero"
    UNKNOWN = "unknown"


class InvalidData(ValueError):
    """Une valeur dont le statut et le contenu se contredisent."""


@dataclass(frozen=True, slots=True)
class Value:
    """Une donnee d'entree, avec tout ce qui permet de la tracer.

    `number` est la valeur qualifiee : elle vaut None quand la donnee est
    inconnue. `number_in_workbook` conserve ce que la cellule Excel
    contenait reellement, y compris lorsque nous jugeons la donnee inconnue :
    une trace du classeur, que le calcul n'utilise jamais.
    """

    status: Status
    number: float | None
    unit: str = ""
    number_in_workbook: float | None = None
    source: str = ""
    comment: str = ""
    period: str = ""
    estimation_method: str = ""
    code_data_type: str = ""

    def __post_init__(self) -> None:
        if self.status is Status.UNKNOWN:
            if self.number is not None:
                raise InvalidData(
                    "une valeur inconnue ne peut pas porter de nombre ; "
                    "utilisez number_in_workbook pour conserver "
                    "ce que la cellule contenait"
                )
        elif self.number is None:
            raise InvalidData(
                f"un statut {french(self.status)} exige un nombre"
            )

        if self.status is Status.EXPLICIT_ZERO and self.number != 0:
            raise InvalidData(
                f"un zero explicite doit valoir 0, pas {self.number}"
            )

        if self.status is Status.ESTIMATED and not self.estimation_method:
            raise InvalidData(
                "une valeur estimee doit conserver sa methode d'estimation"
            )

        if (
            self.status is Status.EXPLICIT_ZERO
            and not self.source
            and not self.comment
        ):
            raise InvalidData(
                "un zero explicite doit porter sa justification : "
                "sans elle, rien ne le distingue d'une donnee manquante"
            )

        if (
            self.status is Status.DECLARED
            and self.number == 0
            and not self.source
            and not self.comment
        ):
            raise InvalidData(
                "un zero sans provenance ne peut pas etre declare ; "
                "il est inconnu, ou alors c'est un zero explicite justifie"
            )

    @property
    def known(self) -> bool:
        """Vrai si la valeur peut entrer dans un calcul du profil V1."""
        return self.status is not Status.UNKNOWN

    @property
    def documented(self) -> bool:
        """Vrai si la valeur porte une source ou un commentaire."""
        return bool(self.source or self.comment)


def declared(number: float, **field_names: object) -> Value:
    """Une valeur relevee ou communiquee, avec sa provenance."""
    return Value(status=Status.DECLARED, number=float(number), **field_names)  # type: ignore[arg-type]


def estimated(number: float, estimation_method: str, **field_names: object) -> Value:
    """Une valeur reconstituee, qui conserve sa methode."""
    return Value(
        status=Status.ESTIMATED,
        number=float(number),
        estimation_method=estimation_method,
        **field_names,  # type: ignore[arg-type]
    )


def explicit_zero(justification: str, **field_names: object) -> Value:
    """Une absence constatee, par exemple « Not on site »."""
    field_names.setdefault("source", justification)
    return Value(status=Status.EXPLICIT_ZERO, number=0.0, **field_names)  # type: ignore[arg-type]


def unknown(
    number_in_workbook: float | None = None, **field_names: object
) -> Value:
    """Une donnee dont on ignore la valeur reelle.

    Le classeur peut tres bien contenir 0 a cet endroit : ce zero est
    conserve comme trace (`number_in_workbook`), mais il ne vaut pas constat
    d'absence.
    """
    return Value(
        status=Status.UNKNOWN,
        number=None,
        number_in_workbook=number_in_workbook,
        **field_names,  # type: ignore[arg-type]
    )
