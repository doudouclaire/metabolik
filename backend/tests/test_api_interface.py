"""Ajouts de l'API pour l'interface (sous-étape 6.6, 16 novembre 2026) :
libellés anglais, boîtes clés, Sankey en SVG."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.app.examples import HOME_EXAMPLE, Example, study_file
from backend.app.key_inputs import KEY_INPUTS
from backend.app.labels_en import english_label
from backend.app.main import app
from backend.scientific import catalogue
from backend.scientific.aggregation import compute_metabolism
from backend.scientific.profiles import Profile
from backend.scientific.sample_districts import ALL_UNKNOWN, shared_parameters
from backend.scientific.sankey import build_sankey
from backend.scientific.sankey_drawing import draw

client = TestClient(app)


def _message(response) -> str:
    detail = response.json()["detail"]
    return detail["message"] if isinstance(detail, dict) else detail


def test_every_entry_has_an_english_label_or_falls_back_to_french():
    entries = client.get("/catalogue").json()
    for e in entries:
        assert e["label_en"]
        if english_label(e["identifier"]) is None:
            assert e["label_en"] == e["label"]


def test_english_drafts_cover_every_labelled_entry():
    # Seules les deux anciennes lignes sans libellé français restent sans traduction.
    missing = {
        i for r, i in catalogue.IDENTIFIERS.items()
        if catalogue.label(r) and english_label(i) is None
    }
    assert missing == set()


def test_english_label_examples():
    assert english_label("waste.recycling_rate.clothing") == "Recycling rate — textiles"
    assert english_label("transport.buses.steel_per_vehicle") == "Steel per bus (t)"
    assert english_label("renewal.infrastructure.demolition_share") == (
        "Demolition share, infrastructure"
    )


def test_key_inputs_are_catalogue_identifiers_and_flagged():
    assert KEY_INPUTS <= set(catalogue.ROW_OF_IDENTIFIER)
    flagged = {e["identifier"] for e in client.get("/catalogue").json() if e["key"]}
    assert flagged == set(KEY_INPUTS)


def _post_svg(file_json: str, query: str = ""):
    return client.post(
        f"/sankey.svg{query}", content=file_json,
        headers={"content-type": "application/json"},
    )


def test_sankey_svg_is_the_engine_drawing():
    study = client.get(f"/examples/{HOME_EXAMPLE}").json()
    import json
    response = _post_svg(json.dumps(study))
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("image/svg+xml")

    from backend.app.engine_values import split_reference_overrides
    from backend.app.exchange.study_file import StudyFile
    file = StudyFile.model_validate(study)
    engine_inputs, overrides = split_reference_overrides(file.input_set())
    m = compute_metabolism(engine_inputs, Profile.V1, reference_ratios=True,
                           reference_overrides=overrides)
    from backend.scientific.sankey_french import SHORT_FOOTNOTE, french_node_short
    assert response.text == draw(build_sankey(m), file.title, label=french_node_short,
                                 footnote=SHORT_FOOTNOTE)
    # La version anglaise est exactement le dessin validé (noms du graphe).
    assert _post_svg(json.dumps(study), "?lang=en").text == draw(build_sankey(m), file.title)


def test_every_sankey_node_has_a_french_name():
    """Aucun nœud d'un quartier de référence ou d'essai ne reste en anglais dans la version FR."""
    from backend.scientific.inputs import load_reference_sets
    from backend.scientific.sankey_french import FRENCH_NODE_NAMES, french_node
    from backend.scientific.sample_districts import ALL
    sets = list(load_reference_sets().values())
    for district in ALL:
        try:
            sets.append(district.inputs(shared_parameters()))
        except Exception:  # un quartier d'essai volontairement incomplet
            continue
    for inputs in sets:
        try:
            sankey = build_sankey(compute_metabolism(inputs, Profile.V1, reference_ratios=True))
        except Exception:
            continue
        for node in sankey.nodes:
            name = french_node(node.name)
            assert name != node.name or node.name in FRENCH_NODE_NAMES, node.name


def test_sankey_svg_unknown_scenario_is_404():
    study = client.get(f"/examples/{HOME_EXAMPLE}").text
    assert _post_svg(study, "?scenario=0").status_code == 404


def test_sankey_svg_not_computable_is_422_never_a_drawing():
    inputs = ALL_UNKNOWN.inputs(shared_parameters())
    file = study_file(Example("x", "x", "", False, False, inputs))
    response = _post_svg(file.model_dump_json())
    assert response.status_code == 422
    assert "non calculable" in _message(response)


# --- Boîtes clés et garde-fou des parts (16 novembre 2026) ---

import json

import pytest

from backend.app.input_kinds import SHARE_INPUTS

SHARE = "renewal.commercial_public.repurpose_share"


def _computed(study: dict):
    return client.post("/compute", json=study)


def _with(study: dict, identifier: str, number: float) -> dict:
    changed = json.loads(json.dumps(study))
    changed["inputs"]["values"][identifier]["number"] = number
    return changed


def test_key_inputs_are_the_64_project_boxes():
    assert len(KEY_INPUTS) == 64
    assert not any(i.startswith(("transport.buses", "transport.trains")) for i in KEY_INPUTS)
    assert not any(i.startswith("waste.") for i in KEY_INPUTS)
    assert "population.residents" in KEY_INPUTS
    assert "consumption.food_waste_rate" not in KEY_INPUTS


def test_share_inputs_are_the_85_rates_and_never_the_maintenance_condition():
    assert len(SHARE_INPUTS) == 85
    assert not any("maintenance_condition" in i for i in SHARE_INPUTS)
    assert SHARE in SHARE_INPUTS


def test_reference_districts_respect_the_guard_rail():
    for code in ("noisy_champ", "republique"):
        assert _computed(client.get(f"/examples/{code}").json()).status_code == 200


@pytest.mark.parametrize("bad", [1.3, -0.1, 9])
def test_a_share_above_100_percent_is_refused_with_422(bad):
    study = client.get(f"/examples/{HOME_EXAMPLE}").json()
    response = _computed(_with(study, SHARE, bad))
    assert response.status_code == 422
    assert "comprise entre 0 et 100 %" in json.dumps(response.json(), ensure_ascii=False)


def test_the_right_share_still_gives_the_target():
    study = client.get(f"/examples/{HOME_EXAMPLE}").json()
    data = _computed(_with(study, SHARE, 0.013)).json()["district"]["result"]
    assert round(data["annual_flow_total_t"], 6) == 17446.829723


def test_a_scenario_change_above_100_percent_is_refused():
    study = client.get(f"/examples/{HOME_EXAMPLE}").json()
    study["scenarios"] = [{
        "name": "A", "description": "",
        "changes": [{
            "identifier": SHARE, "justification": "essai",
            "value": {"status": "declared", "number": 1.3},
        }],
    }]
    assert _computed(study).status_code == 422


def test_a_maintenance_condition_is_not_a_share():
    study = client.get(f"/examples/{HOME_EXAMPLE}").json()
    ident = "renewal.residential.maintenance_condition"
    assert _computed(_with(study, ident, 0.8)).status_code == 200


# --- Unités, pourcentages et choix (relecture du 16 novembre 2026) ---



def _catalogue() -> dict[str, dict]:
    return {e["identifier"]: e for e in client.get("/catalogue").json()}


def test_every_visible_box_has_a_unit_or_choices():
    for e in _catalogue().values():
        if e["label"] == e["identifier"]:  # les deux anciennes lignes sans libellé
            continue
        assert e["unit"] or e["choices"], e["identifier"]
        assert e["unit_en"] or e["choices"], e["identifier"]


def test_units_are_out_of_the_labels():
    entries = _catalogue()
    road = entries["infrastructure.lifetime.roads"]
    assert (road["label"], road["unit"], road["unit_en"]) == (
        "Durée de vie des chaussées", "ans", "years")
    assert road["label_en"] == "Lifetime of roads"
    # une parenthèse qui n'est pas une unité reste dans le libellé
    assert "(haussmannien)" in entries[
        "construction.lifetime.collective_housing_limestone"]["label"]


def test_shares_are_shown_in_percent():
    entries = _catalogue()
    assert sum(e["percent"] for e in entries.values()) == 85
    share = entries["renewal.residential.repurpose_share"]
    assert share["percent"] and share["unit"] == "%"
    assert share["label_en"] == "Conversion share, residential"


def test_herds_are_counted_in_heads():
    for animal, english in (("broiler_chickens", "Chickens on site"),
                            ("fattening_pigs", "Pigs on site"),
                            ("beef_cattle", "Beef cattle on site")):
        e = _catalogue()[f"agricultural_production.herd.{animal}"]
        assert (e["unit"], e["unit_en"], e["label_en"]) == ("têtes", "heads", english)


def test_maintenance_condition_offers_the_three_validated_values():
    e = _catalogue()["renewal.residential.maintenance_condition"]
    assert e["label"] == "État d'entretien, résidentiel"
    assert [(c["value"], c["label"], c["label_en"]) for c in e["choices"]] == [
        (1.0, "fort", "high"), (0.9, "moyen", "medium"), (0.8, "bas", "low")]
    assert e["unit"] == "" and not e["percent"]


def test_slaughterhouse_is_a_yes_no_choice():
    e = _catalogue()["agricultural_production.slaughterhouse_on_site"]
    assert [c["label"] for c in e["choices"]] == ["oui", "non"]
    assert e["label"] == "Abattoir dans le périmètre"


def test_buses_trains_and_unlabelled_rows_are_hidden_and_nothing_else():
    hidden = {i for i, e in _catalogue().items() if e["hidden"]}
    legacy = {i for i in hidden if i.startswith("industrial_production.legacy_output.")}
    assert len(legacy) == 2
    cars = {i for i in hidden if i.startswith("transport.cars.") and i.endswith("_per_vehicle")}
    assert len(cars) == 4  # masses par voiture, cachées (16 novembre)
    assert len(hidden - legacy - cars) == 11
    assert all(i.startswith(("transport.buses.", "transport.trains."))
               for i in hidden - legacy - cars)
    assert not hidden & KEY_INPUTS



# --- Quartier vide : non calculable, jamais une panne 500 (16 novembre 2026) ---


def _without_residents() -> dict:
    study = client.get(f"/examples/{HOME_EXAMPLE}").json()
    del study["inputs"]["values"]["population.residents"]
    return study


def test_a_missing_required_box_is_a_422_naming_the_box_on_compute():
    response = _computed(_without_residents())
    assert response.status_code == 422
    assert "Nombre d'habitants" in _message(response)
    assert "non calculable" in _message(response)


def test_a_missing_required_box_is_a_422_on_the_sankey_too():
    response = _post_svg(json.dumps(_without_residents()))
    assert response.status_code == 422
    assert "Nombre d'habitants" in _message(response)


def test_no_french_label_repeats_the_percent_unit():
    entries = _catalogue()
    assert not [e["label"] for e in entries.values() if e["label"].startswith("%")]
    assert entries["renewal.residential.repurpose_share"]["label"] == "Reconversion, résidentiel"
    assert entries["renewal.agricultural.demolition_share"]["label"] == (
        "Démolition, bâtiments agricoles")


# --- Option A : valeur réellement utilisée par le moteur, en lecture seule (16 novembre 2026) ---

from backend.app.engine_values import ENGINE_VALUES


def test_twenty_eight_boxes_show_the_engine_value():
    entries = _catalogue()
    read_only = {i for i, e in entries.items() if e["engine_value"]}
    assert read_only == set(ENGINE_VALUES)
    assert len(read_only) == 28
    assert sum(i.startswith("consumption.") for i in read_only) == 25
    assert not read_only & KEY_INPUTS
    assert not any(entries[i]["hidden"] for i in read_only)


def test_engine_values_are_the_engine_ones():
    entries = _catalogue()
    assert entries["consumption.appliances.lifetime"]["engine_value"]["number"] == 10  # S53
    assert entries["green_spaces.lifetime.trees"]["engine_value"]["number"] == 40  # S54
    assert entries["waste.composting_rate.food"]["engine_value"]["number"] == 0.03  # S78
    others = entries["waste.industrial_scrap_rate.others"]["engine_value"]
    assert others["number"] is None and "S65" in others["source"]
    assert all(e["engine_value"]["source"] for i, e in entries.items() if e["engine_value"])


NO_EFFECT = "waste.industrial_scrap_rate.others"  # S65 : production « autres » exportée sans déchet


@pytest.mark.parametrize("identifier", sorted(ENGINE_VALUES))
def test_every_engine_box_is_modifiable_except_the_s65_one(identifier):
    # S91 (16 novembre 2026) : une valeur saisie dans une de ces boîtes
    # remplace explicitement celle du moteur ; seule la part « autres » mise au rebut reste sans
    # effet, par la décision S65.
    study = client.get(f"/examples/{HOME_EXAMPLE}").json()
    before = _computed(study).json()["district"]
    changed = json.loads(json.dumps(study))
    default = ENGINE_VALUES[identifier].number
    if identifier in SHARE_INPUTS:
        new = 0.4 if default is not None and abs(default - 0.5) < 1e-9 else 0.5
    else:
        new = (default or 0.1) * 2 + 1
    changed["inputs"]["values"][identifier] = {
        "status": "declared", "number": new, "source": "essai"}
    after = _computed(changed).json()["district"]
    assert (after == before) is (identifier == NO_EFFECT)


def test_served_examples_carry_no_engine_value_and_show_zero_agriculture():
    for example in client.get("/examples").json():
        values = client.get(f"/examples/{example['code']}").json()["inputs"]["values"]
        assert not set(values) & {i for i in ENGINE_VALUES if i != NO_EFFECT}, example["code"]
    noisy = client.get("/examples/noisy_champ").json()["inputs"]["values"]
    assert noisy["agricultural_production.area.cereals"]["status"] == "explicit_zero"
    assert "renewal.agricultural.maintenance_condition" not in noisy  # pas de zéro possible


def test_zero_agriculture_changes_neither_totals_nor_the_drawing():
    # Le quartier brut n'a aucune agriculture ; l'exemple servi a des zéros agricoles : même
    # dessin, mêmes totaux.
    from backend.app.examples import seven_districts

    study = client.get(f"/examples/{HOME_EXAMPLE}").json()
    raw = compute_metabolism(seven_districts()[HOME_EXAMPLE], Profile.V1, reference_ratios=True)
    served = _computed(study).json()["district"]["result"]
    assert served["stock_total_t"] == pytest.approx(raw.stock_total_t, abs=1e-6)
    assert served["annual_flow_total_t"] == pytest.approx(raw.total_annual_flow_t, abs=1e-6)
    assert _post_svg(json.dumps(study), "?lang=en").text == draw(build_sankey(raw), study["title"])


# --- Valeurs fabriquées par la page (saisie, 6.8, 16 novembre 2026) ---

PAGE_VALUES = {
    "declared": {"status": "declared", "number": 31531.0, "source": "relevé du visiteur"},
    "estimated": {"status": "estimated", "number": 30000.0,
                  "estimation_method": "moyenne des quartiers voisins"},
    "unknown": {"status": "unknown", "number": None},
    "explicit_zero": {"status": "explicit_zero", "number": 0,
                      "comment": "aucun parking dans le périmètre"},
}


@pytest.mark.parametrize("kind", sorted(PAGE_VALUES))
def test_the_values_the_page_builds_are_accepted(kind):
    study = client.get(f"/examples/{HOME_EXAMPLE}").json()
    study["inputs"]["values"]["infrastructure.area.parking_lots"] = PAGE_VALUES[kind]
    response = _computed(study)
    if kind == "unknown":
        # une boîte obligatoire inconnue : non calculable, et la phrase la nomme
        assert response.status_code == 422
        assert "Surface de parkings" in _message(response)
    else:
        assert response.status_code == 200


def test_the_page_never_sends_what_the_engine_refuses():
    # Ce que la page retient (zéro sans justification, estimation sans méthode) est refusé par
    # l'API : la page l'attend au lieu de l'envoyer, mais le serveur reste le dernier garde-fou.
    study = client.get(f"/examples/{HOME_EXAMPLE}").json()
    for bad in ({"status": "explicit_zero", "number": 0},
                {"status": "estimated", "number": 5.0},
                {"status": "declared", "number": 0}):
        changed = json.loads(json.dumps(study))
        changed["inputs"]["values"]["infrastructure.area.parking_lots"] = bad
        assert _computed(changed).status_code == 422


# --- Parts de matériaux d'un usage : 100 % (16 novembre 2026) ---

INDIVIDUAL = "construction.material_share.individual_housing"


def _individual(brick: float, concrete: float) -> dict:
    study = client.get(f"/examples/{HOME_EXAMPLE}").json()
    values = study["inputs"]["values"]
    for material, number in (("millstone", 0), ("wood", 0), ("brick", brick), ("concrete", concrete)):
        values[f"{INDIVIDUAL}.{material}"] = (
            {"status": "explicit_zero", "number": 0, "comment": "essai"} if number == 0
            else {"status": "declared", "number": number}
        )
    return study


def test_shares_making_100_percent_are_computed():
    assert _computed(_individual(0.6, 0.4)).status_code == 200


@pytest.mark.parametrize("brick, concrete, shown", [(0.6, 0.5, "110 %"), (0.6, 0.3, "90 %")])
def test_shares_not_making_100_percent_name_the_use(brick, concrete, shown):
    response = _computed(_individual(brick, concrete))
    assert response.status_code == 422
    detail = _message(response)
    assert "résidentiel individuel" in detail and shown in detail and "100 %" in detail


def test_the_seven_reference_districts_pass_the_share_check():
    for example in client.get("/examples").json():
        study = client.get(f"/examples/{example['code']}").json()
        assert _computed(study).status_code == 200, example["code"]


def test_infrastructure_and_transport_share_one_section_on_the_page():
    # 16 novembre 2026 : une seule section « Infrastructures et transports ».
    entries = {e["identifier"]: e for e in client.get("/catalogue").json()}
    assert entries["transport.cars.count"]["section"] == "Infrastructures et transports"
    assert entries["infrastructure.area.roads"]["section"] == "Infrastructures et transports"
    assert not {e["section"] for e in entries.values()} & {"Transports", "Infrastructures"}


def test_sankey_colors_come_from_the_drawing():
    from backend.scientific.sankey_drawing import COLUMN_COLOR

    colors = client.get("/sankey-colors").json()
    assert colors == {
        "origin": COLUMN_COLOR[4],
        "material": COLUMN_COLOR[1],
        "destination": COLUMN_COLOR[8],
    }


def test_group_names_cover_every_key_of_a_comparison():
    names = client.get("/group-names").json()
    study = client.get("/examples/" + HOME_EXAMPLE).json()
    study["scenarios"] = [{"name": "A", "description": "", "changes": []}]
    comparison = client.post("/compute", json=study).json()["comparisons"][0]
    assert set(comparison["stocks_by_origin"]) <= set(names["origin"])
    assert set(comparison["stocks_by_material"]) <= set(names["material"])
    assert set(comparison["flows_by_material"]) <= set(names["material"])
    assert set(comparison["waste_by_destination"]) <= set(names["destination"])


# --- Indicateurs de circularité (19 novembre 2026) ---

def test_circularity_indicators_divide_engine_results():
    """Chaque indicateur est un rapport de résultats du moteur, rien d'autre."""
    study = client.get(f"/examples/{HOME_EXAMPLE}").json()
    district = client.post("/compute", json=study).json()["district"]
    result, indicators = district["result"], district["indicators"]
    waste = result["waste_by_destination_t"]
    total = sum(waste.values())
    residents = study["inputs"]["values"]["population.residents"]["number"]
    assert indicators["renewal_rate"] == pytest.approx(
        result["annual_flow_total_t"] / result["stock_total_t"])
    assert indicators["apparent_lifetime_years"] == pytest.approx(
        result["stock_total_t"] / result["annual_flow_total_t"])
    assert indicators["recycled_share"] == pytest.approx(waste["recycling"] / total)
    assert indicators["composted_share"] == pytest.approx(waste["composting"] / total)
    assert indicators["stock_per_resident_t"] == pytest.approx(result["stock_total_t"] / residents)
    assert indicators["flow_per_resident_t"] == pytest.approx(result["annual_flow_total_t"] / residents)


def test_circularity_indicator_is_none_when_unknown_never_zero():
    from backend.scientific.indicators import _ratio
    assert _ratio(None, 3.0) is None
    assert _ratio(3.0, None) is None
    assert _ratio(3.0, 0.0) is None
    assert _ratio(0.0, 3.0) == 0.0


# --- Deux langues (6.9, 19 novembre 2026) ---

def test_group_names_in_english_cover_the_same_keys_as_french():
    french = client.get("/group-names").json()
    english = client.get("/group-names?lang=en").json()
    for family in ("origin", "material", "destination"):
        assert set(english[family]) == set(french[family])
    assert english["origin"]["buildings"] == "Buildings"
    assert english["destination"]["landfill"] == "Landfill"
    # Aucun nom anglais n'est resté un nom français du registre.
    assert english["material"]["organic_food_waste"] == "organic food waste"


def test_group_names_reject_an_unknown_language():
    assert client.get("/group-names?lang=de").status_code == 422


def _study_without_residents():
    study = client.get(f"/examples/{HOME_EXAMPLE}").json()
    study["inputs"]["values"].pop("population.residents")
    return study


def test_missing_box_is_explained_in_the_asked_language():
    study = _study_without_residents()
    french = client.post("/compute?lang=fr", json=study).json()["detail"]["message"]
    default = client.post("/compute", json=study).json()["detail"]["message"]
    english = client.post("/compute?lang=en", json=study).json()["detail"]["message"]
    assert french == default
    assert french.startswith("Quartier non calculable") and "« Nombre d'habitants »" in french
    assert english.startswith("District not computable") and "“Number of residents”" in english


def test_sum_problem_is_explained_in_english():
    study = client.get(f"/examples/{HOME_EXAMPLE}").json()
    study["inputs"]["values"]["renewal.residential.maintenance_share"]["number"] = 0.95
    english = client.post("/compute?lang=en", json=study).json()["detail"]["message"]
    assert "add up to 95 %" in english and "must add up to 100 %" in english


def test_sankey_refusal_has_the_asked_language():
    study = _study_without_residents()
    assert "District not computable" in str(client.post("/sankey.svg?lang=en", json=study).json()["detail"])
    assert "Quartier non calculable" in str(client.post("/sankey.svg", json=study).json()["detail"])
