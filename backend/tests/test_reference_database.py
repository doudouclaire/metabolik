"""La base des quartiers de reference (etape 5) : calculer depuis la base
redonne exactement les memes chiffres que depuis les fichiers.

Ces tests utilisent une base a part, `metabolisme_test`, creee puis videe a
chaque passage, sur le serveur PostgreSQL de `docker compose up -d`. Si ce
serveur ne tourne pas, ils sont sautes, avec la raison affichee.
"""

from __future__ import annotations

import pytest

sqlalchemy = pytest.importorskip("sqlalchemy")
pytest.importorskip("psycopg")
pytest.importorskip("alembic")

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from sqlalchemy import create_engine, inspect, select, text, update  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402
from sqlalchemy.exc import DBAPIError, IntegrityError, OperationalError  # noqa: E402

from backend.app.database.connection import database_url, make_session_factory  # noqa: E402
from backend.app.database.import_references import import_references  # noqa: E402
from backend.app.database.models import InputSetRow, InputValueRow  # noqa: E402
from backend.app.database.repository import (  # noqa: E402
    DistrictInfo,
    UnknownDistrict,
    district_codes,
    load_input_set,
    publish_version,
    published_versions,
)
from backend.app.examples import HOME_EXAMPLE, seven_districts  # noqa: E402
from backend.app.exchange.result_format import MetabolismResult  # noqa: E402
from backend.tests.round_trip import TARGETS  # noqa: E402
from backend.scientific.aggregation import compute_metabolism  # noqa: E402
from backend.scientific.inputs import InputSet  # noqa: E402
from backend.scientific.profiles import Profile  # noqa: E402
from backend.scientific.sankey import build_sankey  # noqa: E402
from backend.scientific.values import Status, Value  # noqa: E402

V1 = Profile.V1
TEST_DATABASE = "metabolisme_test"
ROOT = __import__("pathlib").Path(__file__).resolve().parents[2]


def _test_url():
    return make_url(database_url()).set(database=TEST_DATABASE)


def _alembic(url) -> Config:
    config = Config(str(ROOT / "alembic.ini"))
    config.set_main_option(
        "sqlalchemy.url", url.render_as_string(hide_password=False).replace("%", "%%")
    )
    return config


@pytest.fixture(scope="module")
def engine():
    admin = create_engine(database_url(), isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as connection:
            connection.execute(text(f"DROP DATABASE IF EXISTS {TEST_DATABASE} WITH (FORCE)"))
            connection.execute(text(f"CREATE DATABASE {TEST_DATABASE}"))
    except OperationalError:
        pytest.skip("PostgreSQL ne repond pas : lancer `docker compose up -d`")
    finally:
        admin.dispose()

    url = _test_url()
    command.upgrade(_alembic(url), "head")
    engine = create_engine(url)
    with make_session_factory(engine).begin() as session:
        import_references(session)
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine):
    """Une session dont tout est annule a la fin : la base reste propre."""
    with engine.connect() as connection:
        transaction = connection.begin()
        factory = make_session_factory(connection)
        with factory(join_transaction_mode="create_savepoint") as session:
            yield session
        transaction.rollback()


FILES = seven_districts()


# --- le resultat : identique au bit pres -------------------------------------


def test_seven_districts_are_in_the_database(session):
    assert district_codes(session) == list(FILES)
    for code in FILES:
        assert published_versions(session, code) == [1]


@pytest.mark.parametrize("code", list(FILES))
def test_same_data_as_the_files(session, code):
    from_database = load_input_set(session, code)
    assert dict(from_database.values) == dict(FILES[code].values)
    # Les libelles ne sont pas stockes : ils viennent du catalogue, comme
    # pour le fichier d'etude, pour ne jamais diverger.
    assert set(from_database.labels) == set(FILES[code].labels)


@pytest.mark.parametrize("code", list(FILES))
def test_computing_from_the_database_gives_the_same_result(session, code):
    before = compute_metabolism(FILES[code], V1, reference_ratios=True)
    after = compute_metabolism(load_input_set(session, code), V1, reference_ratios=True)
    assert after.stock_total_t == before.stock_total_t
    assert after.total_annual_flow_t == before.total_annual_flow_t
    assert (
        MetabolismResult.from_metabolism(after, reference_ratios=True).model_dump_json()
        == MetabolismResult.from_metabolism(before, reference_ratios=True).model_dump_json()
    )
    assert build_sankey(after).edges == build_sankey(before).edges


@pytest.mark.parametrize("code", list(TARGETS))
def test_claude_md_targets_from_the_database(session, code):
    stock, flow = TARGETS[code]
    metabolism = compute_metabolism(
        load_input_set(session, code), V1, reference_ratios=True
    )
    assert round(metabolism.stock_total_t, 6) == stock
    assert round(metabolism.total_annual_flow_t, 6) == flow


def test_home_example_is_noisy_champ(session):
    from backend.app.database.models import District

    homes = session.scalars(select(District.code).where(District.home_example)).all()
    assert homes == [HOME_EXAMPLE]


# --- les trois cas qu'on ne confond jamais -----------------------------------


def test_explicit_zero_unknown_and_absent_stay_distinct(session):
    for code, inputs in FILES.items():
        loaded = load_input_set(session, code)
        for status in (Status.EXPLICIT_ZERO, Status.UNKNOWN):
            assert loaded.rows_by_status(status) == inputs.rows_by_status(status)
        assert set(loaded.values) == set(inputs.values)  # rien d'ajoute : l'absent reste absent
    # Les quartiers d'essai portent bien les deux premiers cas.
    assert any(FILES[c].rows_by_status(Status.EXPLICIT_ZERO) for c in FILES)
    assert any(FILES[c].rows_by_status(Status.UNKNOWN) for c in FILES)


def test_unknown_is_stored_without_number(session):
    rows = session.scalars(
        select(InputValueRow).where(InputValueRow.status == "unknown")
    ).all()
    assert rows and all(row.number is None for row in rows)


def test_the_database_refuses_a_known_status_without_number(session):
    input_set = session.scalars(select(InputSetRow)).first()
    draft = InputSetRow(district_id=input_set.district_id, version=99, note="brouillon")
    session.add(draft)
    session.flush()
    session.add(
        InputValueRow(
            input_set=draft, identifier="x", status="declared", number=None,
            unit="", source="", comment="", period="", estimation_method="",
            code_data_type="",
        )
    )
    with pytest.raises(IntegrityError):
        session.flush()


# --- les versions : une version publiee est figee ----------------------------


def test_reimport_creates_no_new_version(session):
    assert set(import_references(session).values()) == {None}


def test_a_correction_creates_a_new_version(session):
    code = "noisy_champ"
    original = FILES[code]
    row = min(original.values)
    old = original.values[row]
    corrected_value = Value(
        status=Status.DECLARED, number=(old.number or 0) + 1, unit=old.unit,
        source="correction d'essai",
    )
    corrected = InputSet(
        district=code,
        values={**original.values, row: corrected_value},
        labels=original.labels,
    )
    info = DistrictInfo(code, "Noisy Champ", "", True, True)

    assert publish_version(session, info, corrected, note="correction") == 2
    assert published_versions(session, code) == [1, 2]
    assert load_input_set(session, code).values[row] == corrected_value
    # La version 1 reste intacte.
    assert dict(load_input_set(session, code, version=1).values) == dict(original.values)


def test_a_published_value_cannot_be_modified(session):
    with pytest.raises(DBAPIError, match="figees"):
        session.execute(update(InputValueRow).values(number=0.0))
        session.flush()


def test_a_published_version_cannot_be_deleted(session):
    with pytest.raises(DBAPIError, match="figee"):
        session.execute(text("DELETE FROM input_sets"))


def test_unknown_district_or_version(session):
    with pytest.raises(UnknownDistrict):
        load_input_set(session, "atlantide")
    with pytest.raises(UnknownDistrict):
        load_input_set(session, "noisy_champ", version=42)


# --- la migration -------------------------------------------------------------


def test_migration_goes_down_and_up(engine):
    config = _alembic(_test_url())
    tables = {"districts", "input_sets", "input_values"}
    command.downgrade(config, "base")
    assert not tables & set(inspect(engine).get_table_names())
    command.upgrade(config, "head")
    assert tables <= set(inspect(engine).get_table_names())
    with make_session_factory(engine).begin() as session:
        import_references(session)
