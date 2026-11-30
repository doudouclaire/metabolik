"""Le lanceur des migrations Alembic.

L'adresse de la base : celle passee par le programme appelant (les tests
utilisent une base a part), sinon DATABASE_URL, sinon la base locale.
"""

from __future__ import annotations

from alembic import context
from sqlalchemy import create_engine

from backend.app.database.connection import database_url
from backend.app.database.models import Base

config = context.config
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=config.get_main_option("sqlalchemy.url") or database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = create_engine(config.get_main_option("sqlalchemy.url") or database_url())
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
