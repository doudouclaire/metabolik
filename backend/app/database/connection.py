"""L'adresse de la base et l'ouverture d'une connexion.

L'adresse se lit dans la variable d'environnement `DATABASE_URL` ; sans elle,
c'est la base locale lancee par `docker compose up -d` (docker-compose.yml).
"""

from __future__ import annotations

import os

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

LOCAL_URL = (
    "postgresql+psycopg://metabolisme:metabolisme-local@127.0.0.1:5432/metabolisme"
)


def database_url() -> str:
    return os.environ.get("DATABASE_URL", LOCAL_URL)


def make_engine(url: str | None = None) -> Engine:
    return create_engine(url or database_url())


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, expire_on_commit=False)
