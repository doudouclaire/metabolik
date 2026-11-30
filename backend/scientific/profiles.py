"""Le profil de calcul.

Le profil de compatibilite Excel, qui reproduisait le classeur au chiffre pres,
a ete supprime le 12 novembre 2026 ; son dernier etat
est conserve dans l'historique Git sous l'etiquette `classeur-excel-reproduit`.

Le profil reste un parametre **obligatoire, sans valeur par defaut** : un
calcul lance sans profil ne doit pas compiler.
"""

from __future__ import annotations

from enum import Enum


class Profile(str, Enum):
    """V1 est le modele de l'application : coefficients revus, stocks et flux
    separes, modules etendus."""

    V1 = "v1"
