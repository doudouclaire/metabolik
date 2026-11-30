"""L'API : mêmes chiffres que le moteur, refus des fichiers incohérents, pas de panne sur l'inconnu."""

from __future__ import annotations

import copy

import pytest
from fastapi.testclient import TestClient

from backend.app.examples import HOME_EXAMPLE, seven_districts
from backend.app.exchange.result_format import MetabolismResult
from backend.tests.round_trip import TARGETS
from backend.app.exchange.sankey_format import SankeyModel
from backend.app.main import app
from backend.scientific import ENGINE_VERSION, catalogue
from backend.scientific.aggregation import compute_metabolism
from backend.scientific.profiles import Profile
from backend.scientific.sample_districts import ALL_UNKNOWN, shared_parameters
from backend.scientific.sankey import build_sankey

client = TestClient(app)
NAMES = ["noisy_champ", "republique"]  # les exemples que l'API sert (16 novembre 2026)
AREA = "construction.floor_area.collective_housing"


def example(code: str) -> dict:
    response = client.get(f"/examples/{code}")
    assert response.status_code == 200
    return response.json()


def test_health():
    body = client.get("/health").json()
    assert body == {"status": "ok", "engine_version": ENGINE_VERSION, "format_version": 1}


def test_examples_list_has_the_two_real_districts_and_one_home():
    listed = client.get("/examples").json()
    assert [e["code"] for e in listed] == NAMES
    assert [e["code"] for e in listed if e["home"]] == [HOME_EXAMPLE]
    assert [e["code"] for e in listed if e["real"]] == ["noisy_champ", "republique"]
    # les cinq quartiers d'essai fictifs ne sont plus servis (ils ne renseignent pas toutes les
    # boîtes obligatoires), mais restent dans le moteur et la base
    assert len(seven_districts()) == 7


def test_unknown_example_is_404():
    assert client.get("/examples/inexistant").status_code == 404


@pytest.mark.parametrize("code", list(TARGETS))
def test_targets_through_the_api(code):
    body = client.post("/compute", json=example(code)).json()
    stock, flow = TARGETS[code]
    assert round(body["district"]["result"]["stock_total_t"], 6) == stock
    assert round(body["district"]["result"]["annual_flow_total_t"], 6) == flow
    assert body["scenarios"] == [] and body["comparisons"] == []


@pytest.mark.parametrize("code", NAMES)
def test_api_equals_the_engine(code):
    # Le moteur calcule ici sur les donnees telles que la page les montre (`for_the_page`) :
    # valeurs du moteur non reprises, zeros agricoles par defaut (16 novembre 2026).
    # Les boîtes non applicables (usage sans bâtiment, S94) sont écartées, comme le fait l'API ;
    # seules changent des arêtes nulles du Sankey (0 t), jamais un total.
    from backend.app.completeness import without_not_applicable
    from backend.app.engine_values import split_reference_overrides
    from backend.app.examples import for_the_page

    engine_inputs, overrides = split_reference_overrides(
        without_not_applicable(for_the_page(seven_districts()[code])))
    m = compute_metabolism(engine_inputs, Profile.V1, reference_ratios=True,
                           reference_overrides=overrides)
    from dataclasses import asdict

    from backend.scientific.indicators import RESIDENTS_ROW, circularity_indicators
    residents = engine_inputs.value(RESIDENTS_ROW)
    expected = {
        "result": MetabolismResult.from_metabolism(m, reference_ratios=True).model_dump(mode="json"),
        "sankey": SankeyModel.from_sankey(build_sankey(m)).model_dump(mode="json"),
        "indicators": asdict(circularity_indicators(m, residents.number if residents else None)),
    }
    assert client.post("/compute", json=example(code)).json()["district"] == expected


def test_catalogue_lists_every_identifier():
    entries = client.get("/catalogue").json()
    assert len(entries) == len(catalogue.IDENTIFIERS) == 175
    assert {e["identifier"] for e in entries} == set(catalogue.ROW_OF_IDENTIFIER)


def refused(study: dict, message: str) -> None:
    response = client.post("/compute", json=study)
    assert response.status_code == 422
    assert message in response.text


def test_incoherent_files_get_422():
    study = example("noisy_champ")
    bad = copy.deepcopy(study)
    bad["inputs"]["values"]["population.residents"] = {"status": "unknown", "number": 3.0}
    refused(bad, "inconnue ne peut pas porter de nombre")
    bad = copy.deepcopy(study)
    bad["inputs"]["values"]["population.nonsense"] = {"status": "unknown"}
    refused(bad, "Identifiant inconnu du catalogue")
    refused({**study, "format_version": 2}, "Version de format non prise en charge")
    bad = copy.deepcopy(study)
    bad["inputs"]["values"]["population.residents"] = None
    assert client.post("/compute", json=bad).status_code == 422
    bad = copy.deepcopy(study)
    del bad["profile"]
    refused(bad, "profile")


def scenario(name: str, row_id: str, number: float) -> dict:
    return {
        "name": name,
        "changes": [{
            "identifier": row_id,
            "value": {"status": "declared", "number": number, "source": "projet"},
            "justification": "projet d'essai",
        }],
    }


def test_one_scenario_gives_one_comparison():
    study = example("noisy_champ")
    start = study["inputs"]["values"][AREA]["number"]
    study["scenarios"] = [scenario("densification", AREA, start + 10_000)]
    body = client.post("/compute", json=study).json()
    assert len(body["scenarios"]) == 1 and len(body["comparisons"]) == 1
    assert body["scenarios"][0]["result"]["stock_total_t"] != body["district"]["result"]["stock_total_t"]
    assert round(body["district"]["result"]["stock_total_t"], 6) == TARGETS["noisy_champ"][0]
    comparison = body["comparisons"][0]
    assert comparison["base_name"] == "Existant"
    assert comparison["scenario_name"] == "densification"
    assert comparison["stock_total"]["difference"] == (
        body["scenarios"][0]["result"]["stock_total_t"]
        - body["district"]["result"]["stock_total_t"]
    )
    assert comparison["changes"][0]["identifier"] == AREA
    assert comparison["changes"][0]["before"]["number"] == start
    assert comparison["base_balance_closed"] and comparison["scenario_balance_closed"]


def test_two_scenarios_give_three_comparisons_in_order():
    study = example("noisy_champ")
    start = study["inputs"]["values"][AREA]["number"]
    parking = study["inputs"]["values"]["infrastructure.area.parking_lots"]["number"]
    study["scenarios"] = [
        scenario("A", AREA, start + 10_000),
        scenario("B", "infrastructure.area.parking_lots", parking + 5_000),
    ]
    body = client.post("/compute", json=study).json()
    existing = body["district"]["result"]["stock_total_t"]
    a, b = (s["result"]["stock_total_t"] for s in body["scenarios"])
    ea, eb, ab = body["comparisons"]
    assert (ea["base_name"], ea["scenario_name"]) == ("Existant", "A")
    assert (eb["base_name"], eb["scenario_name"]) == ("Existant", "B")
    assert (ab["base_name"], ab["scenario_name"]) == ("A", "B")
    assert ab["changes"] == []
    assert ea["stock_total"]["difference"] == a - existing
    assert eb["stock_total"]["difference"] == b - existing
    # chaque scenario part de l'existant : B n'a pas la surface ajoutee par A
    assert ab["stock_total"]["difference"] == pytest.approx(
        eb["stock_total"]["difference"] - ea["stock_total"]["difference"]
    )


def test_three_scenarios_refused_with_422():
    study = example("noisy_champ")
    study["scenarios"] = [scenario(n, AREA, 1.0) for n in ("A", "B", "C")]
    refused(study, "Au plus 2 scénarios")


def test_degenerate_district_is_a_422_that_names_the_unknown_boxes():
    # Avant le 16 novembre 2026 : 200 avec des valeurs null. Une boite obligatoire inconnue donne
    # maintenant un refus 422 qui nomme les boites, jamais un zero.
    from backend.app.examples import Example, study_file

    inputs = ALL_UNKNOWN.inputs(shared_parameters())
    file = study_file(Example("x", "x", "", False, False, inputs))
    response = client.post(
        "/compute", content=file.model_dump_json(),
        headers={"content-type": "application/json"},
    )
    assert response.status_code == 422
    detail = response.json()["detail"]
    assert "Quartier non calculable" in detail["message"]
    assert "population.residents" in detail["missing"]


@pytest.mark.parametrize("code", NAMES)
def test_the_page_data_gives_the_same_totals_as_the_raw_district(code):
    # Ni le retrait des valeurs du moteur ni les zeros agricoles ne changent un chiffre.
    raw = compute_metabolism(seven_districts()[code], Profile.V1, reference_ratios=True)
    served = client.post("/compute", json=example(code)).json()["district"]["result"]
    assert served["stock_total_t"] == pytest.approx(raw.stock_total_t, abs=1e-6)
    assert served["annual_flow_total_t"] == pytest.approx(raw.total_annual_flow_t, abs=1e-6)
