"""Ecrire et relire les quartiers de reference.

Le trajet d'une donnee, dans les deux sens, passe par les formats d'echange :

    InputSet du moteur  <->  InputSetModel / ValueModel  <->  lignes de la base

`ValueModel` construit un vrai `values.Value` : toute donnee relue de la base
repasse par les regles de `values.py`, sans qu'on les recopie ici.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.exchange.input_set_format import InputSetModel
from backend.app.exchange.value_format import ValueModel
from backend.scientific.inputs import InputSet
from backend.scientific.values import Status

from .models import District, InputSetRow, InputValueRow

# Les champs d'une donnee, communs au format d'echange et a la table.
VALUE_FIELDS = (
    "status",
    "number",
    "unit",
    "source",
    "comment",
    "period",
    "estimation_method",
    "workbook_number",
    "code_data_type",
)


class UnknownDistrict(LookupError):
    """Aucun quartier de reference ne porte ce code, ou pas cette version."""


@dataclass(frozen=True)
class DistrictInfo:
    code: str
    name: str
    description: str
    real: bool
    home_example: bool


# --- lecture -----------------------------------------------------------------


def _row_to_model(row: InputValueRow) -> ValueModel:
    fields = {name: getattr(row, name) for name in VALUE_FIELDS}
    fields["status"] = Status(row.status)
    return ValueModel(**fields)


def _published_version(
    session: Session, code: str, version: int | None
) -> InputSetRow:
    query = (
        select(InputSetRow)
        .join(District)
        .where(District.code == code, InputSetRow.published_at.is_not(None))
    )
    if version is None:
        query = query.order_by(InputSetRow.version.desc()).limit(1)
    else:
        query = query.where(InputSetRow.version == version)
    found = session.scalars(query).first()
    if found is None:
        which = "aucune version publiee" if version is None else f"pas de version {version} publiee"
        raise UnknownDistrict(f"quartier de reference {code!r} : {which}")
    return found


def load_model(
    session: Session, code: str, version: int | None = None
) -> InputSetModel:
    """Le jeu d'entrees d'un quartier, au format d'echange.

    Sans numero de version : la derniere version publiee. Un brouillon n'est
    jamais rendu.
    """
    input_set = _published_version(session, code, version)
    return InputSetModel(
        district=code,
        values={row.identifier: _row_to_model(row) for row in input_set.values},
    )


def load_input_set(
    session: Session, code: str, version: int | None = None
) -> InputSet:
    """Le jeu d'entrees du moteur, pret pour `compute_metabolism`."""
    return load_model(session, code, version).to_input_set()


def published_versions(session: Session, code: str) -> list[int]:
    return list(
        session.scalars(
            select(InputSetRow.version)
            .join(District)
            .where(District.code == code, InputSetRow.published_at.is_not(None))
            .order_by(InputSetRow.version)
        )
    )


def district_codes(session: Session) -> list[str]:
    return list(session.scalars(select(District.code).order_by(District.id)))


# --- ecriture ----------------------------------------------------------------


def _upsert_district(session: Session, info: DistrictInfo) -> District:
    district = session.scalars(
        select(District).where(District.code == info.code)
    ).first()
    if district is None:
        district = District(code=info.code)
        session.add(district)
    district.name = info.name
    district.description = info.description
    district.real = info.real
    district.home_example = info.home_example
    return district


def publish_version(
    session: Session, info: DistrictInfo, inputs: InputSet, note: str
) -> int | None:
    """Publie les donnees d'un quartier, si elles ont change.

    Rend le numero de la version creee, ou None si la derniere version
    publiee contient deja exactement ces donnees (rien n'est cree : relancer
    l'import ne multiplie pas les versions). Une version publiee n'est jamais
    modifiee : une correction cree la version suivante.
    """
    if inputs.district != info.code:
        raise ValueError(
            f"le jeu d'entrees est celui de {inputs.district!r}, pas de {info.code!r}"
        )
    model = InputSetModel.from_input_set(inputs)
    district = _upsert_district(session, info)
    session.flush()

    if published_versions(session, info.code):
        if load_model(session, info.code) == model:
            return None

    last = session.scalar(
        select(func.max(InputSetRow.version)).where(
            InputSetRow.district_id == district.id
        )
    )
    input_set = InputSetRow(district=district, version=(last or 0) + 1, note=note)
    session.add(input_set)
    session.flush()
    for identifier, value in model.values.items():
        fields = {name: getattr(value, name) for name in VALUE_FIELDS}
        fields["status"] = value.status.value
        session.add(InputValueRow(input_set=input_set, identifier=identifier, **fields))
    session.flush()
    # La publication fige la version : apres cette ligne, la base refuse
    # toute modification de la version et de ses donnees.
    input_set.published_at = datetime.now(timezone.utc)
    session.flush()
    return input_set.version
