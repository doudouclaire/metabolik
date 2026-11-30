"""Les quartiers de reference : districts, input_sets, input_values.

Avec un garde-fou dans la base elle-meme : une version publiee est figee.
Toute modification ou suppression d'une version publiee, ou de ses donnees,
est refusee ; une correction passe par une version nouvelle.

Revision ID: 0001
Revises:
Create Date: 2026-11-13
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

STATUSES = "'declared', 'estimated', 'explicit_zero', 'unknown'"

FROZEN_SET = """
CREATE FUNCTION refuse_change_to_published_set() RETURNS trigger AS $$
BEGIN
    IF OLD.published_at IS NOT NULL THEN
        RAISE EXCEPTION
            'la version % du quartier % est publiee, donc figee : '
            'une correction cree une version nouvelle',
            OLD.version, OLD.district_id;
    END IF;
    IF TG_OP = 'DELETE' THEN
        RETURN OLD;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER published_set_is_frozen
    BEFORE UPDATE OR DELETE ON input_sets
    FOR EACH ROW EXECUTE FUNCTION refuse_change_to_published_set();
"""

FROZEN_VALUES = """
CREATE FUNCTION refuse_change_to_published_values() RETURNS trigger AS $$
DECLARE
    concerned integer;
BEGIN
    IF TG_OP = 'INSERT' THEN
        concerned := NEW.input_set_id;
    ELSE
        concerned := OLD.input_set_id;
    END IF;
    IF EXISTS (SELECT 1 FROM input_sets
               WHERE id = concerned AND published_at IS NOT NULL)
       OR (TG_OP = 'UPDATE' AND EXISTS (SELECT 1 FROM input_sets
               WHERE id = NEW.input_set_id AND published_at IS NOT NULL)) THEN
        RAISE EXCEPTION
            'les donnees d''une version publiee sont figees : '
            'une correction cree une version nouvelle';
    END IF;
    IF TG_OP = 'DELETE' THEN
        RETURN OLD;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER published_values_are_frozen
    BEFORE INSERT OR UPDATE OR DELETE ON input_values
    FOR EACH ROW EXECUTE FUNCTION refuse_change_to_published_values();
"""


def upgrade() -> None:
    op.create_table(
        "districts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(80), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("real", sa.Boolean(), nullable=False),
        sa.Column("home_example", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_districts"),
        sa.UniqueConstraint("code", name="uq_districts_code"),
    )
    op.create_table(
        "input_sets",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("district_id", sa.Integer(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("note", sa.Text(), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_input_sets"),
        sa.ForeignKeyConstraint(
            ["district_id"],
            ["districts.id"],
            name="fk_input_sets_district_id_districts",
        ),
        sa.UniqueConstraint(
            "district_id", "version", name="uq_input_sets_district_version"
        ),
        sa.CheckConstraint("version >= 1", name="ck_input_sets_version_positive"),
    )
    op.create_table(
        "input_values",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("input_set_id", sa.Integer(), nullable=False),
        sa.Column("identifier", sa.String(120), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("number", sa.Double(), nullable=True),
        sa.Column("unit", sa.Text(), nullable=False),
        sa.Column("source", sa.Text(), nullable=False),
        sa.Column("comment", sa.Text(), nullable=False),
        sa.Column("period", sa.Text(), nullable=False),
        sa.Column("estimation_method", sa.Text(), nullable=False),
        sa.Column("workbook_number", sa.Double(), nullable=True),
        sa.Column("code_data_type", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_input_values"),
        sa.ForeignKeyConstraint(
            ["input_set_id"],
            ["input_sets.id"],
            name="fk_input_values_input_set_id_input_sets",
        ),
        sa.UniqueConstraint(
            "input_set_id", "identifier", name="uq_input_values_set_identifier"
        ),
        sa.CheckConstraint(
            f"status IN ({STATUSES})", name="ck_input_values_known_status"
        ),
        sa.CheckConstraint(
            "(status = 'unknown') = (number IS NULL)",
            name="ck_input_values_number_iff_known",
        ),
    )
    op.execute(FROZEN_SET)
    op.execute(FROZEN_VALUES)


def downgrade() -> None:
    op.execute("DROP TRIGGER published_values_are_frozen ON input_values")
    op.execute("DROP FUNCTION refuse_change_to_published_values()")
    op.execute("DROP TRIGGER published_set_is_frozen ON input_sets")
    op.execute("DROP FUNCTION refuse_change_to_published_set()")
    op.drop_table("input_values")
    op.drop_table("input_sets")
    op.drop_table("districts")
