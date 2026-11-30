"""Aucun texte de source ou de réserve du moteur ne reste orphelin (audit du 24 novembre 2026, point 16).

Une constante `..._SOURCE`, `..._CAVEAT` ou `..._REASON` écrite dans le moteur doit servir quelque
part : dans une valeur, une explication ou `docs/SOURCES.md`. Sinon, sa provenance se perd.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[1] / "scientific"
TEXT = re.compile(r"_(SOURCE|CAVEAT|REASON)$")


def test_every_source_text_is_used():
    code = {path: path.read_text(encoding="utf-8") for path in ENGINE.rglob("*.py")}
    orphans = []
    for path, text in code.items():
        for node in ast.parse(text).body:
            if not (isinstance(node, ast.Assign) and len(node.targets) == 1):
                continue
            target = node.targets[0]
            if isinstance(target, ast.Name) and TEXT.search(target.id):
                word = re.compile(rf"\b{target.id}\b")
                if sum(len(word.findall(other)) for other in code.values()) <= 1:
                    orphans.append(f"{path.relative_to(ENGINE)}: {target.id}")
    assert orphans == []
