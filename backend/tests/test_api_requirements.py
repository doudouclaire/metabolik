"""L'API tourne avec requirements-api.txt seul (audit du 24 novembre 2026, point 31).

On demarre l'API dans un Python a part ou les paquets de la base, des tests et des scripts sont
rendus introuvables : si un jour l'API en importait un, ce test le dirait.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NOT_FOR_THE_API = ("sqlalchemy", "alembic", "psycopg", "openpyxl", "pytest")

SCRIPT = f"""
import sys
for name in {NOT_FOR_THE_API!r}:
    sys.modules[name] = None  # import impossible
from backend.app.main import app
from backend.app.examples import served_examples
assert served_examples()
print("ok")
"""


def test_api_imports_without_database_test_or_script_packages():
    result = subprocess.run(
        [sys.executable, "-c", SCRIPT], cwd=ROOT, capture_output=True, text=True, timeout=120
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "ok"


def test_api_requirements_list_only_the_api_packages():
    lines = [
        line.split("==")[0].strip()
        for line in (ROOT / "backend" / "requirements-api.txt").read_text().splitlines()
        if line.strip() and not line.startswith("#")
    ]
    assert lines == ["pydantic", "fastapi", "uvicorn"]
