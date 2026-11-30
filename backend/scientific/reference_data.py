"""Les jeux d'entrees des deux quartiers de reference, dans un fichier du moteur.

Pourquoi ce fichier (audit du 24 novembre 2026, points 1 et 25) : l'API lisait
jusqu'ici un CSV tire du classeur d'origine a chaque demarrage, si
bien qu'une API mise en ligne sans le dossier `docs/` ne calculait plus rien. Le
moteur lit desormais `backend/scientific/data/reference_districts.json`, qui
contient Noisy Champ et Republique deja convertis au formulaire V1 (S83).

Le JSON n'est pas ecrit a la main : il est engendre depuis la trace fidele du
classeur, par un outil du depot prive ; un test prive verifie que les deux
donnent exactement les memes jeux, valeur par valeur.

Un second fichier, `reference_districts_workbook_rows.json`, garde les lignes 9
a 18 du classeur (surfaces des batiments par anciennete, avec leurs notes de
calcul). Le moteur ne les lit pas (S83) ; seul le registre des sources
(`SOURCES.md`) les montre, telles que le classeur les ecrit.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from types import MappingProxyType

from .inputs import InputSet
from .values import Status, Value

DATA_FILE = Path(__file__).resolve().parent / "data" / "reference_districts.json"
FORMAT = "metabolik-reference-districts"
FORMAT_VERSION = 1
WORKBOOK_ROWS_FILE = DATA_FILE.with_name("reference_districts_workbook_rows.json")
WORKBOOK_ROWS_FORMAT = "metabolik-reference-districts-workbook-rows"


def to_json(input_sets: dict[str, InputSet], document_format: str = FORMAT) -> str:
    """Les jeux en JSON : une entree par ligne, tous les champs de la valeur."""
    districts = {}
    for district, input_set in input_sets.items():
        entries = []
        for row, value in sorted(input_set.values.items()):
            fields = asdict(value)
            fields["status"] = value.status.value
            entries.append({"row": row, "label": input_set.labels.get(row, ""), **fields})
        districts[district] = entries
    document = {"format": document_format, "format_version": FORMAT_VERSION, "districts": districts}
    return json.dumps(document, ensure_ascii=False, indent=1) + "\n"


def from_json(text: str, document_format: str = FORMAT) -> dict[str, InputSet]:
    """Relit le JSON en jeux d'entrees ; chaque valeur repasse par les controles de `Value`."""
    document = json.loads(text)
    if document.get("format") != document_format or document.get("format_version") != FORMAT_VERSION:
        raise ValueError(
            "fichier des quartiers de reference illisible : format ou version inattendus"
        )
    result: dict[str, InputSet] = {}
    for district, entries in document["districts"].items():
        values: dict[int, Value] = {}
        labels: dict[int, str] = {}
        for entry in entries:
            fields = dict(entry)
            row = fields.pop("row")
            labels[row] = fields.pop("label")
            fields["status"] = Status(fields["status"])
            values[row] = Value(**fields)
        result[district] = InputSet(
            district=district,
            values=MappingProxyType(values),
            labels=MappingProxyType(labels),
        )
    return result


def load_workbook_rows() -> dict[str, InputSet]:
    """Les lignes 9 a 18 du classeur, pour le registre des sources (le moteur ne les lit pas)."""
    return from_json(
        WORKBOOK_ROWS_FILE.read_text(encoding="utf-8"), WORKBOOK_ROWS_FORMAT
    )
