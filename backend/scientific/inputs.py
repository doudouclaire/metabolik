"""Le jeu d'entrees d'un quartier : un instantane fige des donnees saisies.

Un InputSet est ce que le moteur recoit. Il est immuable : corriger une
donnee ne le modifie pas, cela produit un nouveau jeu. C'est la traduction,
cote moteur, de la regle « une correction cree une nouvelle version ».

Les entrees sont reperees par leur numero d'entree, repris de la
numerotation du classeur d'origine (151 entrees), puis 300 et suivants pour
les entrees propres a la V1. Chaque entree a aussi un identifiant texte stable
(`catalogue.identifier`).
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Mapping

from .values import Status, Value

PROJECT_ROOT = Path(__file__).resolve().parents[2]

REFERENCE_DISTRICTS = ("noisy_champ", "republique")


class MissingInput(KeyError):
    """Aucune donnee n'a ete saisie pour cette entree.

    `row` : le numero de l'entree manquante, pour que l'API nomme la boite sans relire le texte
    du message (audit du 24 novembre 2026, point 8).
    """

    def __init__(self, message: str, row: int | None = None) -> None:
        super().__init__(message)
        self.row = row


@dataclass(frozen=True, slots=True)
class InputSet:
    """Les donnees d'un quartier a une date, figees."""

    district: str
    values: Mapping[int, Value]
    labels: Mapping[int, str]

    def __len__(self) -> int:
        return len(self.values)

    def is_filled(self, row: int) -> bool:
        """Faux si rien n'a ete saisi. A ne pas confondre avec « inconnue »."""
        return row in self.values

    def value(self, row: int) -> Value | None:
        """La valeur saisie, ou None si l'entree n'est pas renseignee du tout."""
        return self.values.get(row)

    def require(self, row: int) -> Value:
        """Comme valeur(), mais leve une erreur explicite si rien n'est saisi."""
        try:
            return self.values[row]
        except KeyError:
            raise MissingInput(
                f"{self.district} : aucune donnee saisie pour l'entree n° {row}",
                row=row,
            ) from None

    def rows_by_status(self, status: Status) -> tuple[int, ...]:
        return tuple(
            sorted(l for l, v in self.values.items() if v.status is status)
        )

    def rows_without_source(self) -> tuple[int, ...]:
        return tuple(
            sorted(l for l, v in self.values.items() if not v.documented)
        )


@cache
def _reference_sets() -> dict[str, InputSet]:
    from .reference_data import DATA_FILE, from_json

    return from_json(DATA_FILE.read_text(encoding="utf-8"))


def load_reference_sets() -> dict[str, InputSet]:
    """Les jeux d'entrees des deux quartiers de reference, au formulaire V1 (S83).

    Lus dans `backend/scientific/data/reference_districts.json`, fichier du
    moteur engendre depuis le classeur (`reference_data.py`) : l'API n'a pas
    besoin du dossier `docs/`. Le fichier n'est lu qu'une fois ; les jeux
    sont immuables, seul le dictionnaire rendu est neuf a chaque appel.
    """
    return dict(_reference_sets())
