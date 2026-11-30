"""Les refus de l'API dans la langue de la page (audit du 24 novembre 2026, point 3)."""

from __future__ import annotations

import copy

import pytest
from fastapi.testclient import TestClient

from backend.app.exchange.refusals import MESSAGES, translated
from backend.app.main import app

client = TestClient(app)
SHARE = "waste.incineration_share.paper"


@pytest.fixture(scope="module")
def study():
    return client.get("/examples/noisy_champ").json()


def first_message(study: dict, lang: str) -> str:
    response = client.post(f"/compute?lang={lang}", json=study)
    assert response.status_code == 422
    return response.json()["detail"][0]["msg"]


def test_every_refusal_has_french_and_english():
    for french, english in MESSAGES.values():
        assert french and english and french != english


def test_share_out_of_range_in_both_languages(study):
    bad = copy.deepcopy(study)
    bad["inputs"]["values"][SHARE]["number"] = 1.3
    assert first_message(bad, "fr") == (
        f"« {SHARE} » est une part : elle doit être comprise entre 0 et 100 % "
        "(0 et 1 dans le fichier), reçu 130 %."
    )
    assert first_message(bad, "en") == (
        f"“{SHARE}” is a share: it must be between 0 and 100% (0 and 1 in the file), received 130%."
    )


def test_version_and_scenarios_in_english(study):
    assert first_message({**study, "format_version": 2}, "en") == (
        "Unsupported format version: 2 (this engine reads version 1)."
    )
    same = [{"name": "A", "changes": []}, {"name": "A", "changes": []}]
    assert first_message({**study, "scenarios": same}, "en") == (
        "The scenarios of one study file must have different names."
    )


def test_unjustified_change_in_english(study):
    change = {"identifier": SHARE, "value": study["inputs"]["values"][SHARE], "justification": " "}
    scenario = [{"name": "A", "changes": [change]}]
    assert first_message({**study, "scenarios": scenario}, "fr") == (
        "Une modification de scénario doit être justifiée."
    )
    assert first_message({**study, "scenarios": scenario}, "en") == (
        "A scenario change must be justified."
    )


def test_calculation_without_reference_ratios_is_refused(study):
    """Point 9 de l'audit : l'API ne sert que le calcul de la V1."""
    bare = {**study, "reference_ratios": False}
    assert first_message(bare, "fr").startswith("L'application calcule avec les ratios de référence")
    assert first_message(bare, "en").startswith("The application computes with the reference ratios")
    assert client.post("/sankey.svg", json=bare).status_code == 422


def test_pydantic_own_messages_are_left_alone():
    error = {"type": "missing", "msg": "Field required", "loc": ("body",)}
    assert translated([error], "en") == [error]


def test_direct_gap_between_scenarios_is_translated(study):
    two = copy.deepcopy(study)
    residents = "population.residents"
    value = {**two["inputs"]["values"][residents], "number": 5000}
    change = {"identifier": residents, "value": value, "justification": "essai"}
    two["scenarios"] = [{"name": "A", "changes": [change]}, {"name": "B", "changes": []}]
    english = client.post("/compute?lang=en", json=two).json()["comparisons"][2]
    assert english["scenario_description"].startswith("Direct difference between the two scenarios")
    french = client.post("/compute", json=two).json()["comparisons"][2]
    assert french["scenario_description"].startswith("Écart direct entre les deux scénarios")


def test_waste_material_named_in_english(study):
    """En anglais, la matière d'une somme fausse a son nom (« textiles »), plus son code (« clothing »)."""
    bad = copy.deepcopy(study)
    bad["inputs"]["values"]["waste.incineration_share.clothing"]["number"] = 0
    english = client.post("/compute?lang=en", json=bad).json()["detail"]["message"]
    assert "the waste destinations of textiles add up to" in english
    assert "clothing" not in english
    french = client.post("/compute", json=bad).json()["detail"]["message"]
    assert "des déchets de textile font" in french


def test_unknown_scenario_drawing_in_english(study):
    response = client.post("/sankey.svg?scenario=5&lang=en", json=study)
    assert response.status_code == 404
    assert response.json()["detail"] == "Unknown scenario: 5"
