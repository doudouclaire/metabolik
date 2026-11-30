"""Le fichier des quartiers de reference du moteur (audit du 24 novembre, points 1 et 25).

`load_reference_sets` lit `backend/scientific/data/reference_districts.json`, engendre
depuis le classeur d'origine par un outil non publie. Ces tests verrouillent que le fichier vit dans le
moteur, qu'un format inconnu est refuse et que l'API calcule sans le dossier
`docs/`, comme une fois en ligne. L'identite du JSON avec le classeur d'origine
est verifiee par des tests a part, non publies.
"""

from __future__ import annotations

import json

import pytest

from backend.scientific import inputs
from backend.scientific.inputs import load_reference_sets
from backend.scientific.reference_data import DATA_FILE, from_json


def test_data_file_lives_in_the_engine():
    assert DATA_FILE.is_file()
    assert "docs" not in DATA_FILE.relative_to(inputs.PROJECT_ROOT).parts


def test_wrong_format_is_refused():
    with pytest.raises(ValueError, match="illisible"):
        from_json(json.dumps({"format": "autre", "format_version": 1, "districts": {}}))


def test_each_call_returns_a_new_dictionary():
    first = load_reference_sets()
    first.pop("noisy_champ")
    assert "noisy_champ" in load_reference_sets()


def test_api_computes_without_docs_folder(monkeypatch):
    """Une API mise en ligne sans `docs/` : exemples et calcul fonctionnent."""
    from fastapi.testclient import TestClient

    from backend.app import hidden_inputs
    from backend.app.main import app

    missing = inputs.PROJECT_ROOT / "docs-absent"
    monkeypatch.setattr(inputs, "PROJECT_ROOT", missing)
    inputs._reference_sets.cache_clear()
    hidden_inputs._defaults.cache_clear()
    try:
        client = TestClient(app)
        study = client.get("/examples/noisy_champ").json()
        response = client.post("/compute", json=study)
        assert response.status_code == 200
        assert response.json()["district"]["result"]["stock_total_t"] == pytest.approx(
            558_677.168200, abs=1e-6
        )
        assert client.post("/sankey.svg", json=study).status_code == 200
    finally:
        inputs._reference_sets.cache_clear()
        hidden_inputs._defaults.cache_clear()
