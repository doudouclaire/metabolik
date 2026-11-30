"""Les fichiers de mise en ligne sur Cloudflare restent accordés à l'API (27 novembre 2026).

`deploy/cloudflare/` : un seul Worker sert la page et l'API sous /api. Ces tests ne lancent
pas Cloudflare ; ils vérifient ce qu'un oubli casserait en silence une fois en ligne.
"""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEPLOY = ROOT / "deploy" / "cloudflare"


def _pins(lines: list[str]) -> dict[str, str]:
    pins = {}
    for line in lines:
        line = line.split("#")[0].strip()
        if "==" in line:
            name, version = line.split("==")
            pins[name.strip().lower()] = version.strip()
    return pins


def _wrangler() -> dict:
    # JSON avec commentaires : on retire les lignes qui commencent par //.
    text = (DEPLOY / "wrangler.jsonc").read_text(encoding="utf-8")
    lines = [line for line in text.splitlines() if not line.strip().startswith("//")]
    return json.loads(re.sub(r",(\s*[}\]])", r"\1", "\n".join(lines)))


def test_same_package_versions_as_the_api():
    """FastAPI et Pydantic : mêmes versions sous Cloudflare que dans requirements-api.txt."""
    api = _pins((ROOT / "backend" / "requirements-api.txt").read_text().splitlines())
    api.pop("uvicorn")  # Cloudflare fait lui-même le serveur
    project = tomllib.loads((DEPLOY / "pyproject.toml").read_text(encoding="utf-8"))
    assert _pins(project["project"]["dependencies"]) == api


def test_reference_districts_file_is_bundled():
    """Sans la règle des .json, l'API en ligne ne trouve pas reference_districts.json."""
    rules = _wrangler()["rules"]
    assert any(r["type"] == "Data" and "**/*.json" in r["globs"] for r in rules)


def test_page_and_api_share_one_address():
    """La page appelle /api/... (frontend/src/apiBase.ts) : le Worker répond à /api/*."""
    config = _wrangler()
    assert config["compatibility_flags"] == ["python_workers"]
    assert config["assets"]["directory"] == "../../frontend/dist"
    assert config["assets"]["run_worker_first"] == ["/api/*"]
    assert config["assets"]["not_found_handling"] == "single-page-application"
    entry = (DEPLOY / "src" / "entry.py").read_text(encoding="utf-8")
    assert 'site.mount("/api", app)' in entry


def test_cpu_time_is_capped():
    """Une demande est arrêtée après 2 s de calcul (un calcul en ligne en prend moins de 0,6 s)."""
    assert _wrangler()["limits"] == {"cpu_ms": 2000}


def test_one_public_address():
    """Un domaine propre OU l'adresse workers.dev, jamais les deux : la seconde contournerait
    une limite de demandes posée sur le domaine."""
    config = _wrangler()
    assert config["workers_dev"] is ("routes" not in config)
    assert config["preview_urls"] is False


def test_no_request_log_at_cloudflare():
    """Aucune adresse IP notée, comme `uvicorn --no-access-log`."""
    assert _wrangler()["observability"] == {"enabled": False}
