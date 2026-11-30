"""Garde-fous des parts et des taux (16 novembre 2026).

Le moteur stocke toute part, tout taux et tout pourcentage en fraction (0,32 pour 32 %). Il accepte
sans rien dire une valeur de 1,3 (130 %) : le flux de Noisy Champ passait alors de 17 448 à
24 803 t/an. L'API refuse ces fichiers (réponse 422) au lieu de les calculer ; le moteur, lui,
n'est pas touché. Les « états d'entretien » (1 ; 0,9 ; 0,8) ne sont pas des parts.
"""

from __future__ import annotations

from backend.scientific import catalogue

from .exchange.refusals import refusal

# Les 85 entrées dont l'identifiant dit « part » ou « taux » (`..._share`, `..._rate`).
SHARE_INPUTS: frozenset[str] = frozenset(
    identifier for identifier in catalogue.ROW_OF_IDENTIFIER
    if "_share" in identifier or "_rate" in identifier
)

_TOLERANCE = 1e-9  # les conversions en virgule flottante laissent des miettes


def check_share(identifier: str, number: float | None) -> None:
    """Refuse une part hors de 0 à 100 %. Un nombre absent (inconnu) passe."""
    if identifier not in SHARE_INPUTS or number is None:
        return
    if not -_TOLERANCE <= number <= 1 + _TOLERANCE:
        raise refusal("share_out_of_range", identifier=identifier, percent=f"{number * 100:g}")
