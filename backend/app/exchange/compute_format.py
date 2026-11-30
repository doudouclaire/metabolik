"""Les formats de reponse de l'API : calcul, exemples, catalogue, sante."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from .comparison_format import ComparisonModel
from .result_format import MetabolismResult
from .sankey_format import SankeyModel


class _Output(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class IndicatorsModel(_Output):
    """Indicateurs de circularite (`scientific/indicators.py`) ; null : non calculable."""

    renewal_rate: float | None
    apparent_lifetime_years: float | None
    recycled_share: float | None
    composted_share: float | None
    stock_per_resident_t: float | None
    flow_per_resident_t: float | None


class ComputedDistrict(_Output):
    """Un calcul complet : le resultat, son Sankey et ses indicateurs de circularite."""

    result: MetabolismResult
    sankey: SankeyModel
    indicators: IndicatorsModel


class ComputeResponse(_Output):
    """L'existant ; jusqu'a deux scenarios, chacun calcule depuis l'existant ; leurs ecarts."""

    district: ComputedDistrict
    scenarios: list[ComputedDistrict] = []
    # Existant -> A, existant -> B, puis A -> B s'il y a deux scenarios (S85).
    comparisons: list[ComparisonModel] = []


class ExampleSummary(_Output):
    code: str
    name: str
    description: str
    real: bool
    home: bool


class Choice(_Output):
    """Une valeur possible d'une boîte à choix (état d'entretien, oui / non)."""

    value: float
    label: str
    label_en: str


class EngineValueModel(_Output):
    """La valeur que le moteur V1 utilise à la place de la boîte (`engine_values.py`)."""

    # None : aucune valeur appliquée (la boîte est sans effet, par décision).
    number: float | None
    source: str
    note: str = ""


class CatalogueEntry(_Output):
    """Une boîte de la page, telle qu'elle s'affiche (`input_display.py`).

    Les libellés n'ont plus leur unité entre parenthèses : l'unité s'affiche à côté de la boîte.
    """

    identifier: str
    label: str
    # Libellé anglais (`labels_en.py`) ; le français s'il manque.
    label_en: str
    section: str
    unit: str = ""
    unit_en: str = ""
    # Part ou taux : stocké en fraction, affiché en % (la page multiplie par 100).
    percent: bool = False
    # Boîte à choix : la page propose ces valeurs, et seulement elles.
    choices: list[Choice] = []
    # Boîte clé : donnée propre au projet, en haut de la page (liste de `key_inputs.py`).
    # Sinon : paramètre de littérature ou de région, en gris, en fin de liste.
    key: bool = False
    # Cachée dans la page (bus et trains, hors périmètre en V1) ; l'API la garde.
    hidden: bool = False
    # État d'entretien d'un usage : les surfaces de cet usage. Quand toutes sont des zéros explicites,
    # l'usage n'a aucun bâtiment et la boîte est « non applicable » (S91, S94). Vide sinon.
    applies_to_areas: list[str] = []
    # Valeur imposée par le moteur V1 (ratios de référence) : la boîte est en lecture seule
    # et montre cette valeur, jamais celle du fichier d'étude, que le moteur n'utilise pas.
    engine_value: EngineValueModel | None = None


class HealthResponse(_Output):
    status: str
    engine_version: str
    format_version: int
