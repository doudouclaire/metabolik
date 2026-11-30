"""Les formats d'echange : aller-retour exact et refus des fichiers incoherents."""

from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from backend.app.exchange.input_set_format import InputSetModel
from backend.app.exchange.result_format import MetabolismResult
from backend.tests.round_trip import (
    TARGETS,
    compare,
    seven_districts,
    through_json_text,
)
from backend.app.exchange.study_file import (
    FORMAT_VERSION,
    InputChange,
    ScenarioModel,
    StudyFile,
)
from backend.app.exchange.value_format import ValueModel
from backend.scientific import ENGINE_VERSION, catalogue
from backend.scientific.aggregation import compute_metabolism
from backend.scientific.profiles import Profile
from backend.scientific.values import Status, declared, explicit_zero, unknown

V1 = Profile.V1
DISTRICTS = seven_districts()
AREA = "construction.floor_area.collective_housing"


def study(**overrides) -> dict:
    """Un fichier d'etude minimal valide, sous forme de dictionnaire JSON."""
    base = {
        "format": "metabolisme-urbain.study",
        "format_version": FORMAT_VERSION,
        "profile": "v1",
        "reference_ratios": True,
        "inputs": {"district": "essai", "values": {
            "population.residents": {
                "status": "declared", "number": 100.0, "source": "recensement"}}},
    }
    base.update(overrides)
    return base


# --- l'aller-retour des sept quartiers -----------------------------------


@pytest.mark.parametrize("name", list(DISTRICTS))
def test_the_seven_districts_come_back_identical(name):
    c = compare(name, DISTRICTS[name])
    assert c.stock_before == c.stock_after
    assert c.flow_before == c.flow_after
    assert c.same_values and c.same_sankey and c.same_result


@pytest.mark.parametrize("name", list(TARGETS))
def test_v1_targets_unchanged(name):
    m = compute_metabolism(DISTRICTS[name], V1, reference_ratios=True)
    reloaded = through_json_text(DISTRICTS[name])
    after = compute_metabolism(reloaded, V1, reference_ratios=True)
    stock, flow = TARGETS[name]
    assert round(after.stock_total_t, 6) == stock == round(m.stock_total_t, 6)
    assert round(after.total_annual_flow_t, 6) == flow


def test_result_carries_engine_version_and_null_for_not_computable():
    m = compute_metabolism(DISTRICTS["republique"], V1, reference_ratios=True)
    result = MetabolismResult.from_metabolism(m, reference_ratios=True)
    assert result.engine_version == ENGINE_VERSION
    assert result.balance.closed is True
    # sans les ratios de reference, des postes deviennent non calculables : null, jamais 0
    bare = compute_metabolism(DISTRICTS["republique"], V1, reference_ratios=False)
    out = MetabolismResult.from_metabolism(bare, reference_ratios=False)
    assert not out.is_complete
    assert out.not_computable_sources
    json.loads(out.model_dump_json())


# --- les trois cas restent distincts --------------------------------------


def test_zero_unknown_and_absent_stay_distinct():
    rows = {3: explicit_zero("absence constatee"), 4: unknown(), 29: declared(2.0, source="s")}
    inputs = DISTRICTS["noisy_champ"].__class__(
        district="x", values=rows, labels={r: "" for r in rows}
    )
    text = InputSetModel.from_input_set(inputs).model_dump_json()
    back = InputSetModel.model_validate_json(text).to_input_set()
    assert back.value(3).status is Status.EXPLICIT_ZERO and back.value(3).number == 0
    assert back.value(4).status is Status.UNKNOWN and back.value(4).number is None
    assert back.value(30) is None and not back.is_filled(30)
    assert "null" in text  # l'inconnu s'ecrit null ; l'absent n'est pas ecrit
    assert catalogue.identifier(30) not in json.loads(text)["values"]


# --- les refus --------------------------------------------------------------


def refused(data: dict, message: str) -> None:
    with pytest.raises(ValidationError) as error:
        StudyFile.model_validate(data)
    assert message in str(error.value)


def test_key_with_null_is_refused():
    data = study()
    data["inputs"]["values"]["population.residents"] = None
    with pytest.raises(ValidationError):
        StudyFile.model_validate(data)


def test_unknown_identifier_refused():
    data = study()
    data["inputs"]["values"]["population.nonsense"] = {"status": "unknown"}
    refused(data, "Identifiant inconnu du catalogue")


@pytest.mark.parametrize(
    "value, message",
    [
        ({"status": "unknown", "number": 3.0}, "inconnue ne peut pas porter de nombre"),
        ({"status": "explicit_zero", "number": 0}, "doit porter sa justification"),
        ({"status": "estimated", "number": 3.0}, "methode d'estimation"),
        ({"status": "declared"}, "exige un nombre"),
        ({"status": "declared", "number": 0}, "sans provenance"),
        ({"status": "declared", "number": 1, "colour": "red"}, "colour"),
        ({"status": "pending", "number": 1}, "status"),
    ],
)
def test_incoherent_value_refused(value, message):
    data = study()
    data["inputs"]["values"]["population.residents"] = value
    refused(data, message)


def test_infinite_or_nan_refused():
    for bad in ("1e999", "NaN"):
        text = json.dumps(study()).replace("100.0", bad)
        with pytest.raises(ValidationError):
            StudyFile.model_validate_json(text)


def test_unknown_format_version_refused():
    refused(study(format_version=2), "Version de format non prise en charge")


def test_wrong_format_name_and_missing_profile_refused():
    refused(study(format="autre"), "format")
    data = study()
    del data["profile"]
    refused(data, "profile")
    data = study()
    del data["reference_ratios"]
    refused(data, "reference_ratios")


# --- le scenario -------------------------------------------------------------


def scenario_study(*changes: InputChange) -> StudyFile:
    return StudyFile.from_input_set(
        DISTRICTS["noisy_champ"], profile=V1, reference_ratios=True,
        scenarios=[ScenarioModel(name="densification", changes=list(changes))],
    )


def test_scenario_changes_the_calculation_and_leaves_the_start_intact():
    row = catalogue.row_of(AREA)
    start = DISTRICTS["noisy_champ"].value(row)
    new = ValueModel(status=Status.DECLARED, number=(start.number or 0) + 10_000, source="projet")
    file = scenario_study(InputChange(identifier=AREA, value=new, justification="projet de 10 000 m2"))
    reloaded = StudyFile.model_validate_json(file.model_dump_json())
    scenario = reloaded.scenario_input_set(0)
    assert scenario.value(row).number == start.number + 10_000
    assert reloaded.input_set().value(row) == start
    base = compute_metabolism(reloaded.input_set(), V1, reference_ratios=True)
    changed = compute_metabolism(scenario, V1, reference_ratios=True)
    assert changed.stock_total_t != base.stock_total_t


def test_scenario_refusals():
    value = ValueModel(status=Status.DECLARED, number=1.0, source="s")
    with pytest.raises(ValidationError):
        InputChange(identifier=AREA, value=value, justification="  ")
    with pytest.raises(ValidationError):
        InputChange(identifier="nimporte.quoi", value=value, justification="x")
    change = InputChange(identifier=AREA, value=value, justification="x")
    with pytest.raises(ValidationError, match="deux fois"):
        ScenarioModel(name="n", changes=[change, change])
    no_scenario = StudyFile.from_input_set(
        DISTRICTS["noisy_champ"], profile=V1, reference_ratios=True
    )
    for index in (0, -1):
        with pytest.raises(ValueError, match="pas de scenario"):
            no_scenario.scenario_input_set(index)


def two_scenarios(names=("A", "B")) -> list[ScenarioModel]:
    value = ValueModel(status=Status.DECLARED, number=1.0, source="s")
    return [
        ScenarioModel(name=n, changes=[InputChange(
            identifier=ident, value=value, justification="x")])
        for n, ident in zip(names, (AREA, "infrastructure.area.parking_lots"))
    ]


def test_two_scenarios_each_start_from_the_existing_one():
    """B ne contient pas les modifications de A (S85)."""
    file = StudyFile.from_input_set(
        DISTRICTS["noisy_champ"], profile=V1, reference_ratios=True,
        scenarios=two_scenarios(),
    )
    reloaded = StudyFile.model_validate_json(file.model_dump_json())
    area_row, parking_row = catalogue.row_of(AREA), 30
    start = reloaded.input_set()
    a, b = reloaded.scenario_input_set(0), reloaded.scenario_input_set(1)
    assert a.value(area_row).number == 1.0 and a.value(parking_row) == start.value(parking_row)
    assert b.value(parking_row).number == 1.0 and b.value(area_row) == start.value(area_row)
    with pytest.raises(ValueError, match="pas de scenario"):
        reloaded.scenario_input_set(2)


def test_three_scenarios_or_duplicate_names_refused():
    three = two_scenarios() + [ScenarioModel(name="C")]
    with pytest.raises(ValidationError, match="Au plus 2 scénarios"):
        StudyFile.from_input_set(
            DISTRICTS["noisy_champ"], profile=V1, reference_ratios=True, scenarios=three)
    with pytest.raises(ValidationError, match="noms différents"):
        StudyFile.from_input_set(
            DISTRICTS["noisy_champ"], profile=V1, reference_ratios=True,
            scenarios=two_scenarios(("A", "A")))


def test_scenario_cannot_erase_an_entry():
    with pytest.raises(ValidationError):
        InputChange.model_validate({"identifier": AREA, "value": None, "justification": "x"})
