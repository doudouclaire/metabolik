"""Importer les sept quartiers de reference dans la base.

    docker compose up -d
    .venv/bin/alembic upgrade head
    .venv/bin/python -m backend.app.database.import_references

Noisy Champ et Republique viennent des fichiers de reference du depot ; les
cinq quartiers d'essai, de `sample_districts.py`. On peut relancer l'import
sans risque : un quartier dont les donnees n'ont pas change ne recoit pas de
version nouvelle ; un quartier dont les donnees ont change en recoit une, et
les versions precedentes restent intactes.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from backend.app.examples import examples
from backend.scientific import ENGINE_VERSION

from .connection import make_engine, make_session_factory
from .repository import DistrictInfo, publish_version


def import_references(session: Session) -> dict[str, int | None]:
    """Rend, par quartier, la version creee (None : deja a jour)."""
    created = {}
    for example in examples().values():
        info = DistrictInfo(
            code=example.code,
            name=example.name,
            description=example.description,
            real=example.real,
            home_example=example.home,
        )
        created[example.code] = publish_version(
            session,
            info,
            example.inputs,
            note=f"import depuis les fichiers du depot (moteur {ENGINE_VERSION})",
        )
    return created


def main() -> int:
    engine = make_engine()
    with make_session_factory(engine).begin() as session:
        created = import_references(session)
    engine.dispose()
    for code, version in created.items():
        state = "deja a jour" if version is None else f"version {version} publiee"
        print(f"{code:28} {state}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
