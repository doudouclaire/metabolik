"""Les trois tables des quartiers de reference (plan, section 3).

    districts      un quartier : code, nom, description, exemple d'accueil
    input_sets     une version de ses donnees : numero, date, note ; figee
                   une fois publiee (une correction cree une version nouvelle)
    input_values   une ligne par donnee, cle par identifiant texte du catalogue

Les trois cas qu'on ne confond jamais :

    zero explicite   une ligne, statut `explicit_zero`, nombre 0, justification
    inconnu          une ligne, statut `unknown`, nombre vide (NULL)
    non renseigne    aucune ligne

La base ne garde que des contraintes de forme (statut connu, inconnu sans
nombre, autres statuts avec nombre). Les regles completes restent dans
`values.py` : toute donnee lue repasse par lui (voir repository.py).

Les nombres sont en `double precision` : le meme nombre a virgule que Python,
stocke et relu au bit pres.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Double,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from backend.scientific.values import Status

# Des noms de contraintes stables, pour que les migrations Alembic les
# retrouvent toujours.
NAMING = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

STATUS_CODES = tuple(status.value for status in Status)


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING)


class District(Base):
    __tablename__ = "districts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(80), unique=True)
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    # Quartier reel (Noisy Champ, Republique) ou quartier d'essai fictif.
    real: Mapped[bool] = mapped_column(Boolean)
    home_example: Mapped[bool] = mapped_column(Boolean, default=False)

    versions: Mapped[list["InputSetRow"]] = relationship(
        back_populates="district", order_by="InputSetRow.version"
    )


class InputSetRow(Base):
    """Une version des donnees d'un quartier."""

    __tablename__ = "input_sets"
    __table_args__ = (
        UniqueConstraint("district_id", "version", name="uq_input_sets_district_version"),
        CheckConstraint("version >= 1", name="version_positive"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    district_id: Mapped[int] = mapped_column(ForeignKey("districts.id"))
    version: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    note: Mapped[str] = mapped_column(Text, default="")
    # Vide tant que la version est un brouillon ; une fois remplie, la version
    # est figee (un declencheur de la base refuse toute modification).
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    district: Mapped[District] = relationship(back_populates="versions")
    values: Mapped[list["InputValueRow"]] = relationship(
        back_populates="input_set", order_by="InputValueRow.identifier"
    )


class InputValueRow(Base):
    """Une donnee d'entree, avec tout ce qui permet de la tracer."""

    __tablename__ = "input_values"
    __table_args__ = (
        UniqueConstraint(
            "input_set_id", "identifier", name="uq_input_values_set_identifier"
        ),
        CheckConstraint(
            "status IN (" + ", ".join(f"'{code}'" for code in STATUS_CODES) + ")",
            name="known_status",
        ),
        CheckConstraint(
            "(status = 'unknown') = (number IS NULL)",
            name="number_iff_known",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    input_set_id: Mapped[int] = mapped_column(ForeignKey("input_sets.id"))
    # L'identifiant texte du catalogue (catalogue.IDENTIFIERS).
    identifier: Mapped[str] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(20))
    number: Mapped[float | None] = mapped_column(Double, nullable=True)
    unit: Mapped[str] = mapped_column(Text, default="")
    source: Mapped[str] = mapped_column(Text, default="")
    comment: Mapped[str] = mapped_column(Text, default="")
    period: Mapped[str] = mapped_column(Text, default="")
    estimation_method: Mapped[str] = mapped_column(Text, default="")
    # Trace de la cellule du classeur, jamais utilisee par le calcul.
    workbook_number: Mapped[float | None] = mapped_column(Double, nullable=True)
    code_data_type: Mapped[str] = mapped_column(Text, default="")

    input_set: Mapped[InputSetRow] = relationship(back_populates="values")
