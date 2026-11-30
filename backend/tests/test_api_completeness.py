"""Boîtes manquantes nommées et sommes à 100 % (16 novembre 2026)."""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from backend.app.completeness import ALWAYS_REQUIRED, NOT_APPLICABLE_AREAS, find_problem
from backend.app.examples import HOME_EXAMPLE
from backend.app.key_inputs import KEY_INPUTS
from backend.app.main import app
from backend.scientific import catalogue

client = TestClient(app)


def _study(**removed_or_changed) -> dict:
    return client.get(f"/examples/{HOME_EXAMPLE}").json()


def _post(study: dict):
    return client.post("/compute", json=study)


def _detail(response) -> dict:
    assert response.status_code == 422
    return response.json()["detail"]


def test_removing_a_required_box_names_it():
    study = _study()
    del study["inputs"]["values"]["infrastructure.area.parking_lots"]
    detail = _detail(_post(study))
    assert "Surface de parkings" in detail["message"]
    assert detail["missing"] == ["infrastructure.area.parking_lots"]


def test_every_missing_box_is_named_not_only_the_first():
    study = _study()
    for identifier in ("population.residents", "transport.cars.count", "green_spaces.count.trees"):
        del study["inputs"]["values"][identifier]
    detail = _detail(_post(study))
    for label in ("Nombre d'habitants", "Nombre de voitures", "Nombre d'arbres"):
        assert label in detail["message"]
    assert len(detail["missing"]) == 3


def test_an_unknown_required_box_is_named_too():
    study = _study()
    study["inputs"]["values"]["transport.cars.count"] = {"status": "unknown", "number": None}
    detail = _detail(_post(study))
    assert "Nombre de voitures" in detail["message"]


def test_a_long_list_is_cut_and_counted():
    study = _study()
    for identifier in list(ALWAYS_REQUIRED)[:12]:
        study["inputs"]["values"].pop(identifier, None)
    message = _detail(_post(study))["message"]
    assert "autre(s)" in message


# --- toutes les boîtes de « Votre projet » sont obligatoires ---

def _emptied() -> dict:
    """Comme « Partir d'un quartier vide » : les boîtes clés retirées, les références gardées."""
    study = _study()
    for identifier in KEY_INPUTS:
        study["inputs"]["values"].pop(identifier, None)
    return study


def test_an_empty_district_lists_every_project_box_agriculture_and_renewal_included():
    detail = _detail(_post(_emptied()))
    assert set(detail["missing"]) == set(KEY_INPUTS)  # les 64, sans exception
    assert "agricultural_production.area.cereals" in detail["missing"]
    assert "renewal.agricultural.maintenance_condition" in detail["missing"]
    assert "renewal.residential.maintenance_condition" in detail["missing"]


@pytest.mark.parametrize("identifier", [
    "agricultural_production.slaughterhouse_on_site", "agricultural_production.local_feed_share",
    "renewal.residential.maintenance_condition", "renewal.repurpose_waste_share",
    "renewal.commercial_public.demolition_share",
    "construction.material_share.collective_housing.wood",
])
def test_removing_any_project_box_names_it(identifier):
    study = _study()
    study["inputs"]["values"].pop(identifier, None)
    study["inputs"]["values"].setdefault("renewal.agricultural.maintenance_condition", {
        "status": "declared", "number": 1.0})
    detail = _detail(_post(study))
    assert identifier in detail["missing"] or identifier == "renewal.agricultural.maintenance_condition"


def test_the_condition_is_the_only_box_that_may_stay_empty_and_only_without_buildings():
    study = _study()  # surface agricole à zéro explicite, état d'entretien agricole absent
    assert "renewal.agricultural.maintenance_condition" not in study["inputs"]["values"]
    assert _post(study).status_code == 200
    # dès que la surface n'est plus un zéro explicite, l'état d'entretien redevient obligatoire
    study["inputs"]["values"]["construction.ground_area.agricultural"] = {
        "status": "declared", "number": 150}
    detail = _detail(_post(study))
    assert "renewal.agricultural.maintenance_condition" in detail["missing"]


def test_what_the_engine_needs_is_always_required_here():
    # Essai boîte par boîte contre le moteur : toute boîte dont l'absence rend le calcul
    # impossible est exigée par la page. Si le moteur change, ce test le dit.
    from backend.app.engine_values import split_reference_overrides
    from backend.app.examples import for_the_page, served_examples
    from backend.scientific.aggregation import compute_metabolism
    from backend.scientific.inputs import InputSet
    from backend.scientific.inputs import MissingInput
    from backend.scientific.profiles import Profile

    base = for_the_page(served_examples()[HOME_EXAMPLE].inputs)
    for row in list(base.values):
        reduced = InputSet(base.district, {r: v for r, v in base.values.items() if r != row},
                           base.labels)
        engine_inputs, overrides = split_reference_overrides(reduced)
        try:
            computable = compute_metabolism(
                engine_inputs, Profile.V1, reference_ratios=True,
                reference_overrides=overrides,
            ).stock_total_t is not None
        except MissingInput:
            computable = False
        if not computable:
            problem = find_problem(reduced)
            assert problem is not None and catalogue.identifier(row) in problem.missing, (
                catalogue.identifier(row))


def test_what_the_checker_lets_through_the_engine_computes():
    # Réciproque : si la page ne se plaint de rien, le moteur calcule.
    for example in client.get("/examples").json():
        study = client.get(f"/examples/{example['code']}").json()
        response = _post(study)
        assert response.status_code == 200
        assert response.json()["district"]["result"]["stock_total_t"] is not None


# --- renouvellement : maintenance + reconversion + démolition = 100 % ---

RECONVERSION = "renewal.commercial_public.repurpose_share"


def test_removing_the_1_3_percent_reconversion_is_no_longer_computed():
    study = _study()
    del study["inputs"]["values"][RECONVERSION]
    detail = _detail(_post(study))
    assert "Reconversion, commercial et public" in detail["message"]
    assert RECONVERSION in detail["missing"]


def test_renewal_shares_not_making_100_percent_are_refused():
    study = _study()
    study["inputs"]["values"][RECONVERSION] = {"status": "declared", "number": 0.05}
    message = _detail(_post(study))["message"]
    assert "renouvellement (commercial et public)" in message
    assert "103,7 %" in message and "100 %" in message


def test_renewal_shares_making_100_percent_are_computed():
    study = _study()
    study["inputs"]["values"]["renewal.commercial_public.maintenance_share"] = {
        "status": "declared", "number": 0.95}
    study["inputs"]["values"][RECONVERSION] = {"status": "declared", "number": 0.05}
    assert _post(study).status_code == 200


def test_infrastructure_renewal_has_only_two_shares():
    study = _study()
    study["inputs"]["values"]["renewal.infrastructure.maintenance_share"] = {
        "status": "declared", "number": 0.9}
    message = _detail(_post(study))["message"]
    assert "renouvellement (infrastructures)" in message and "90 %" in message


def test_agricultural_renewal_shares_must_make_100_percent_when_the_shed_exists():
    study = _study()
    study["inputs"]["values"]["construction.ground_area.agricultural"] = {
        "status": "declared", "number": 150}
    study["inputs"]["values"]["renewal.agricultural.maintenance_condition"] = {
        "status": "declared", "number": 1.0}
    # trois parts à zéro explicite alors que le hangar existe : elles font 0 %, pas 100 %
    assert "bâtiments agricoles" in _detail(_post(study))["message"]


# --- destinations des déchets : incinérée + enfouie + exportée = 100 % ---

def test_waste_destinations_not_making_100_percent_are_refused():
    study = _study()
    study["inputs"]["values"]["waste.landfill_share.steel"] = {"status": "declared", "number": 0.5}
    message = _detail(_post(study))["message"]
    assert "les destinations des déchets de acier font 88 %" in message


def test_waste_destinations_making_100_percent_are_computed():
    study = _study()
    values = study["inputs"]["values"]
    values["waste.landfill_share.steel"] = {"status": "declared", "number": 0.5}
    values["waste.export_share.steel"] = {"status": "declared", "number": 0.5}
    assert _post(study).status_code == 200


# --- la liste des boîtes clés ---

def test_the_required_parameters_the_engine_adds_are_only_reference_boxes():
    reference_but_required = {i for i in ALWAYS_REQUIRED if i not in KEY_INPUTS}
    assert reference_but_required
    assert all(i.startswith("transport.cars.") for i in reference_but_required)
    assert all(i in catalogue.ROW_OF_IDENTIFIER for i in ALWAYS_REQUIRED)


# S92 : pas de production sans bâtiment (16 novembre 2026).
_ZERO = {"status": "explicit_zero", "number": 0, "comment": "Zéro saisi par le visiteur."}
_TEN = {"status": "declared", "number": 10, "source": "essai"}


def test_industrial_production_without_industrial_floor_area_is_refused():
    study = _study()
    values = study["inputs"]["values"]
    values["construction.floor_area.industrial"] = _ZERO
    values["industrial_production.output.steel"] = _TEN
    detail = _detail(_post(study))
    assert "sans bâtiment industriel" in detail["message"]
    assert "construction.floor_area.industrial" in detail["missing"]
    assert _post_sankey(study).status_code == 422


def test_industrial_floor_area_zero_without_production_is_computable():
    study = _study()
    values = study["inputs"]["values"]
    values["construction.floor_area.industrial"] = _ZERO
    for identifier in [i for i in values if i.startswith("industrial_production.output.")]:
        values[identifier] = _ZERO
    response = _post(study)
    assert response.status_code == 200, response.json()


def test_herd_without_agricultural_building_is_refused():
    study = _study()
    values = study["inputs"]["values"]
    assert values["construction.ground_area.agricultural"]["number"] == 0
    values["agricultural_production.herd.broiler_chickens"] = _TEN
    detail = _detail(_post(study))
    assert "sans bâtiment agricole" in detail["message"]
    assert "construction.ground_area.agricultural" in detail["missing"]
    assert _post_sankey(study).status_code == 422


@pytest.mark.parametrize("herd", ["broiler_chickens", "fattening_pigs", "beef_cattle"])
def test_each_herd_needs_a_building(herd):
    study = _study()
    study["inputs"]["values"][f"agricultural_production.herd.{herd}"] = _TEN
    assert "sans bâtiment agricole" in _detail(_post(study))["message"]


def test_both_problems_are_said_together():
    study = _study()
    values = study["inputs"]["values"]
    values["construction.floor_area.industrial"] = _ZERO
    values["industrial_production.output.steel"] = _TEN
    values["agricultural_production.herd.fattening_pigs"] = _TEN
    message = _detail(_post(study))["message"]
    assert "sans bâtiment industriel" in message and "sans bâtiment agricole" in message


def _post_sankey(study: dict):
    return client.post("/sankey.svg", json=study)


# Masses par voiture cachées dans la page, fournies par l'API (16 novembre 2026).
def test_vehicle_masses_are_hidden_and_supplied_by_the_api():
    from backend.app.hidden_inputs import VEHICLE_MASSES

    entries = {e["identifier"]: e for e in client.get("/catalogue").json()}
    assert len(VEHICLE_MASSES) == 4
    assert all(entries[i]["hidden"] for i in VEHICLE_MASSES)
    assert not entries["transport.cars.lifetime"]["hidden"]

    study = _study()
    full = _post(study).json()["district"]["result"]
    for identifier in VEHICLE_MASSES:
        del study["inputs"]["values"][identifier]
    without = _post(study)
    assert without.status_code == 200, without.json()
    assert without.json()["district"]["result"]["stock_total_t"] == full["stock_total_t"]


def test_vehicle_masses_given_by_the_study_are_kept():
    study = _study()
    full = _post(study).json()["district"]["result"]["stock_total_t"]
    study["inputs"]["values"]["transport.cars.steel_per_vehicle"] = {
        "status": "declared", "number": 1800, "source": "essai"}
    assert _post(study).json()["district"]["result"]["stock_total_t"] > full


# --- S94 (20 novembre 2026) : un usage sans bâtiment a un état d'entretien « non applicable » ---

_ABSENT = {"status": "explicit_zero", "number": 0, "comment": "usage absent du quartier"}


def _without_use(study: dict, floor_area: str, renewal: str, extra_prefixes: tuple[str, ...] = ()) -> dict:
    """L'exemple sans un usage : surface, parts et renouvellement à zéro explicite, état d'entretien vide."""
    values = study["inputs"]["values"]
    material_prefix = floor_area.replace("floor_area", "material_share") + "."
    for identifier in list(values):
        if (identifier == floor_area or identifier.startswith(material_prefix)
                or (identifier.startswith(f"renewal.{renewal}.") and identifier.endswith("_share"))
                or identifier.startswith(extra_prefixes)):
            values[identifier] = dict(_ABSENT)
    values.pop(f"renewal.{renewal}.maintenance_condition", None)
    return study


@pytest.mark.parametrize("floor_area, renewal, extra", [
    ("construction.floor_area.commercial_public", "commercial_public", ()),
    ("construction.floor_area.industrial", "industrial", ("industrial_production.",)),
])
def test_a_use_without_buildings_needs_no_condition_and_the_sankey_is_drawn(floor_area, renewal, extra):
    study = _without_use(_study(), floor_area, renewal, extra)
    response = _post(study)
    assert response.status_code == 200
    result = response.json()["district"]["result"]
    assert result["annual_flow_total_t"] is not None  # le moteur calcule : flux de l'usage absent nul
    assert result["is_complete"] is True
    assert client.post("/sankey.svg", json=study).status_code == 200


def test_a_use_with_buildings_still_needs_its_condition():
    study = _study()
    study["inputs"]["values"].pop("renewal.commercial_public.maintenance_condition")
    detail = _detail(_post(study))
    assert "renewal.commercial_public.maintenance_condition" in detail["missing"]


def test_the_catalogue_says_which_areas_make_a_condition_not_applicable():
    entries = {e["identifier"]: e for e in client.get("/catalogue").json()}
    assert entries["renewal.commercial_public.maintenance_condition"]["applies_to_areas"] == [
        "construction.floor_area.commercial_public"]
    assert entries["renewal.agricultural.maintenance_condition"]["applies_to_areas"] == [
        "construction.ground_area.agricultural"]
    assert entries["construction.material_share.commercial_public.concrete"]["applies_to_areas"] == [
        "construction.floor_area.commercial_public"]
    assert entries["renewal.industrial.repurpose_share"]["applies_to_areas"] == [
        "construction.floor_area.industrial"]
    assert entries["population.residents"]["applies_to_areas"] == []


# « Non applicable » étendu (S94, 20 novembre 2026) : un usage sans bâtiment n'a
# ni parts de matériaux, ni renouvellement, ni état d'entretien. Vides, à zéro ou remplies de valeurs
# quelconques, ces boîtes ne changent rien au résultat : un stock nul donne un flux nul.
def _not_applicable_boxes(area: str) -> list[str]:
    return [i for i, areas in NOT_APPLICABLE_AREAS.items() if areas == [area]]


def _absent_use(area: str, extra: tuple[str, ...], fill) -> dict:
    study = _study()
    values = study["inputs"]["values"]
    values[area] = dict(_ABSENT)
    for identifier in list(values):
        if identifier.startswith(extra) and extra:
            values[identifier] = dict(_ABSENT)
    for identifier in _not_applicable_boxes(area):
        values.pop(identifier, None)
        if fill is not None:
            values[identifier] = fill(identifier)
    return study


def _totals(study: dict) -> tuple[float, float]:
    response = _post(study)
    assert response.status_code == 200, response.json()
    result = response.json()["district"]["result"]
    return result["stock_total_t"], result["annual_flow_total_t"]


@pytest.mark.parametrize("area, extra", [
    ("construction.floor_area.commercial_public", ()),
    ("construction.floor_area.industrial", ("industrial_production.",)),
    ("construction.floor_area.collective_housing", ()),
    ("construction.ground_area.agricultural", ()),
])
def test_the_boxes_of_an_absent_use_are_not_applicable_and_change_nothing(area, extra):
    assert _not_applicable_boxes(area)  # chaque usage a ses boîtes non applicables
    empty = _absent_use(area, extra, None)
    zeros = _absent_use(area, extra, lambda i: dict(_ABSENT))
    odd = _absent_use(area, extra, lambda i: (
        {"status": "declared", "number": 2} if i.endswith("condition")
        else {"status": "declared", "number": 0.3}))  # 30 % partout : la somme ne fait pas 100 %
    assert _totals(empty) == pytest.approx(_totals(zeros), abs=1e-6)
    assert _totals(odd) == pytest.approx(_totals(zeros), abs=1e-6)
    assert client.post("/sankey.svg", json=empty).status_code == 200


def test_the_boxes_of_a_present_use_stay_required():
    study = _study()
    values = study["inputs"]["values"]
    for identifier in _not_applicable_boxes("construction.floor_area.commercial_public"):
        values.pop(identifier, None)
    detail = _detail(_post(study))
    assert "construction.material_share.commercial_public.concrete" in detail["missing"]
    assert "renewal.commercial_public.maintenance_share" in detail["missing"]


def test_residential_renewal_is_not_applicable_only_without_any_housing():
    assert NOT_APPLICABLE_AREAS["renewal.residential.maintenance_share"] == [
        "construction.floor_area.collective_housing", "construction.floor_area.individual_housing"]
    assert NOT_APPLICABLE_AREAS["construction.paved_share.agricultural"] == [
        "construction.ground_area.agricultural"]


def test_missing_input_carries_its_row_and_the_api_names_the_box():
    """Audit du 24 novembre 2026, point 8 : l'API nomme la boîte manquante par le numéro que
    porte l'erreur, sans relire le texte du message (qui peut changer)."""
    from backend.app.main import _missing_message
    from backend.scientific.inputs import InputSet, MissingInput

    empty = InputSet("essai", {}, {})
    try:
        empty.require(3)
    except MissingInput as error:
        assert error.row == 3
    label_fr = _missing_message(MissingInput("texte sans repère de cellule", row=3), "fr")
    assert "la boîte « " in label_fr and "n'est pas renseignée" in label_fr
    label_en = _missing_message(MissingInput("any text", row=3), "en")
    assert "the box “" in label_en
    assert _missing_message(MissingInput("sans numéro"), "fr") == (
        "Quartier non calculable : une donnée obligatoire n'est pas renseignée."
    )
