"""L'API : un guichet web autour du moteur. Elle calcule et oublie.

Aucune logique scientifique ici : l'API verifie la forme des demandes (les
formats d'echange), appelle `compute_metabolism` et renvoie le resultat.
Rien n'est ecrit sur le disque ; aucune donnee de visiteur n'est conservee.

    .venv/bin/uvicorn backend.app.main:app --port 8000
    puis http://127.0.0.1:8000/docs
"""

from __future__ import annotations

import os
from dataclasses import asdict
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from backend.scientific import ENGINE_VERSION, catalogue
from backend.scientific.aggregation import compute_metabolism
from backend.scientific.inputs import InputSet, MissingInput
from backend.scientific.indicators import RESIDENTS_ROW, circularity_indicators
from backend.scientific.sankey import build_sankey
from backend.scientific.sankey_drawing import COLUMN_COLOR, draw
from backend.scientific.sankey_french import SHORT_FOOTNOTE, french_node_short

from .engine_values import ENGINE_VALUES, split_reference_overrides
from .examples import served_examples, study_file
from .comparison_display import group_names
from .completeness import NOT_APPLICABLE_AREAS, find_problem, without_not_applicable
from .hidden_inputs import with_hidden_defaults
from .key_inputs import KEY_INPUTS
from .input_display import display, page_section
from .exchange.comparison_format import comparisons_for
from .body_limit import BodySizeLimit
from .exchange.refusals import translated
from .exchange.compute_format import (
    CatalogueEntry,
    Choice,
    EngineValueModel,
    ComputedDistrict,
    IndicatorsModel,
    ComputeResponse,
    ExampleSummary,
    HealthResponse,
)
from .exchange.result_format import MetabolismResult
from .exchange.sankey_format import SankeyModel
from .exchange.study_file import FORMAT_VERSION, StudyFile

app = FastAPI(
    title="Métabolisme urbain",
    description="Calcule le métabolisme matière d'un quartier (stocks en t, flux en t/an). "
    "Le serveur calcule et oublie : aucune étude n'est conservée.",
    version=ENGINE_VERSION,
)


def allowed_origins(setting: str | None = None) -> list[str]:
    """Les adresses de page autorisees a appeler l'API depuis un autre domaine (CORS).

    Audit du 24 novembre 2026, point 30. Par defaut, aucune : la page et l'API partagent la meme
    adresse (relais `/api` de Vite en developpement, ou de l'hebergeur en ligne). Si l'API vit a
    une autre adresse que la page, la variable d'environnement `ALLOWED_ORIGINS` donne les
    adresses de la page, separees par des virgules, par exemple
    `ALLOWED_ORIGINS=https://metabolik.net,https://www.metabolik.net`.
    """
    raw = os.environ.get("ALLOWED_ORIGINS", "") if setting is None else setting
    return [origin.strip().rstrip("/") for origin in raw.split(",") if origin.strip()]


@app.exception_handler(RequestValidationError)
async def refused_file(request: Request, error: RequestValidationError) -> JSONResponse:
    """Un fichier d'étude incohérent : la réponse 422 habituelle de FastAPI, dans la langue demandée.

    Audit du 24 novembre 2026, point 3 : nos refus (`exchange/refusals.py`) sont écrits en
    français ; avec `?lang=en`, ils sont rendus en anglais.
    """
    lang = "en" if request.query_params.get("lang") == "en" else "fr"
    return JSONResponse(
        status_code=422, content={"detail": jsonable_encoder(translated(error.errors(), lang))}
    )


# Ajoute avant CORS : le refus (413) porte ainsi lui aussi les en-tetes CORS.
app.add_middleware(BodySizeLimit)


if allowed_origins():
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins(),
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )


Lang = Literal["fr", "en"]


def _metabolism(inputs: InputSet, study: StudyFile, lang: Lang = "fr"):
    # Le profil et le choix des ratios de reference viennent du fichier :
    # le moteur ne substitue jamais rien en silence.
    # Les masses par voiture, cachées dans la page, sont fournies par l'API si elles manquent.
    inputs = with_hidden_defaults(inputs)
    # S94 : les boîtes d'un usage sans bâtiment sont non applicables ; leur valeur est écartée.
    inputs = without_not_applicable(inputs)
    problem = find_problem(inputs, lang)
    if problem is not None:
        raise HTTPException(
            status_code=422,
            detail={"message": problem.message, "missing": list(problem.missing)},
        )
    # S91 : les valeurs saisies dans les boites que le moteur remplit lui-meme sont des
    # surcharges explicites, jamais ignorees en silence.
    engine_inputs, overrides = split_reference_overrides(inputs)
    try:
        return compute_metabolism(
            engine_inputs, study.profile, reference_ratios=study.reference_ratios,
            reference_overrides=overrides,
        )
    except MissingInput as error:
        # Une donnee obligatoire n'est pas renseignee (« Partir d'un quartier vide ») : ce n'est
        # pas une panne du serveur, le quartier n'est pas calculable. Le moteur ne donne que le
        # numero de ligne ; on le traduit en libelle de la boite.
        raise HTTPException(status_code=422, detail=_missing_message(error, lang)) from None


def _missing_message(error: MissingInput, lang: Lang = "fr") -> str:
    # Le moteur dit quelle entree manque (`MissingInput.row`) ; on la traduit en libelle de boite.
    row = error.row
    label = catalogue.label(row) if row is not None else None
    if label is None:
        if lang == "en":
            return "District not computable: a required value is not filled in."
        return "Quartier non calculable : une donnée obligatoire n'est pas renseignée."
    entry = display(catalogue.identifier(row))
    if lang == "en":
        return (
            f"District not computable: the box “{entry.label_en}” is not filled in "
            "(other boxes may be missing too)."
        )
    return (
        f"Quartier non calculable : la boîte « {entry.label} » n'est pas renseignée "
        "(d'autres boîtes peuvent manquer aussi)."
    )


def _computed(metabolism, study: StudyFile, inputs: InputSet) -> ComputedDistrict:
    residents = inputs.value(RESIDENTS_ROW)
    indicators = circularity_indicators(
        metabolism, residents.number if residents is not None else None
    )
    return ComputedDistrict(
        result=MetabolismResult.from_metabolism(
            metabolism, reference_ratios=study.reference_ratios
        ),
        sankey=SankeyModel.from_sankey(build_sankey(metabolism)),
        indicators=IndicatorsModel(**asdict(indicators)),
    )


@app.get("/health", summary="Le serveur répond-il ?")
def health() -> HealthResponse:
    return HealthResponse(
        status="ok", engine_version=ENGINE_VERSION, format_version=FORMAT_VERSION
    )


@app.get("/examples", summary="Les quartiers d'exemple")
def list_examples() -> list[ExampleSummary]:
    return [
        ExampleSummary(
            code=e.code, name=e.name, description=e.description, real=e.real, home=e.home
        )
        for e in served_examples().values()
    ]


@app.get("/examples/{code}", summary="Un exemple, prêt à calculer")
def get_example(code: str) -> StudyFile:
    example = served_examples().get(code)
    if example is None:
        raise HTTPException(status_code=404, detail=f"Exemple inconnu / Unknown example: {code!r}")
    return study_file(example)


@app.get("/sankey-colors", summary="Les couleurs du Sankey pour les barres des écarts")
def sankey_colors() -> dict[str, str]:
    """Une couleur par famille de barres, reprise du dessin du Sankey (une seule source).

    Origines : colonne des catégories ; matières : colonne des matières ; destinations des
    déchets : dernière colonne.
    """
    return {
        "origin": COLUMN_COLOR[4],
        "material": COLUMN_COLOR[1],
        "destination": COLUMN_COLOR[8],
    }


@app.get("/group-names", summary="Les noms des barres de la comparaison")
def group_names_route(lang: Lang = "fr") -> dict[str, dict[str, str]]:
    """Origines, matières, destinations des déchets : code anglais → nom affiché (`lang`, français par défaut)."""
    return group_names(lang)


@app.post("/compute", summary="Calculer un fichier d'étude")
def compute(study: StudyFile, lang: Lang = "fr") -> ComputeResponse:
    """Un quartier non calculable n'est pas une panne ; il n'est jamais rendu par un zéro.

    - Une boîte obligatoire manque ou des parts ne font pas 100 % : réponse 422, avec la phrase
      d'explication et les boîtes manquantes.
    - Une autre donnée manque (une durée de vie, par exemple) : réponse 200, valeurs `null`.

    `lang` : langue des phrases d'explication d'un refus (français par défaut).

    Chaque scénario part de l'existant ; jusqu'à deux scénarios.
    """
    base_inputs = study.input_set()
    base = _metabolism(base_inputs, study, lang)
    scenario_inputs = [study.scenario_input_set(i) for i in range(len(study.scenarios))]
    changed = [_metabolism(inputs, study, lang) for inputs in scenario_inputs]
    return ComputeResponse(
        district=_computed(base, study, base_inputs),
        scenarios=[_computed(m, study, i) for m, i in zip(changed, scenario_inputs)],
        comparisons=comparisons_for(study, base, changed, lang),
    )


@app.get("/catalogue", summary="Les entrées possibles d'un quartier")
def get_catalogue() -> list[CatalogueEntry]:
    entries = []
    for row, identifier in sorted(catalogue.IDENTIFIERS.items()):
        shown = display(identifier)
        entries.append(
            CatalogueEntry(
                identifier=identifier,
                label=shown.label,
                label_en=shown.label_en,
                section=page_section(row),
                unit=shown.unit,
                unit_en=shown.unit_en,
                percent=shown.percent,
                choices=[
                    Choice(value=value, label=fr, label_en=en)
                    for value, fr, en in shown.choices
                ],
                key=identifier in KEY_INPUTS,
                hidden=shown.hidden,
                applies_to_areas=NOT_APPLICABLE_AREAS.get(identifier, []),
                engine_value=_engine_value(identifier),
            )
        )
    return entries


def _engine_value(identifier: str) -> EngineValueModel | None:
    value = ENGINE_VALUES.get(identifier)
    if value is None:
        return None
    return EngineValueModel(number=value.number, source=value.source, note=value.note)


@app.post(
    "/sankey.svg",
    summary="Le Sankey d'un fichier d'étude, en SVG",
    response_class=Response,
    responses={200: {"content": {"image/svg+xml": {}}}},
)
def sankey_svg(
    study: StudyFile,
    scenario: int | None = None,
    lang: Literal["fr", "en"] = "fr",
    text_scale: Annotated[float, Query(ge=1.0, le=2.0)] = 1.0,
) -> Response:
    """Le dessin validé du moteur (`sankey_drawing.draw`), pour l'existant ou un scénario.

    `lang` : noms des nœuds en français (par défaut, `sankey_french.py`) ou en anglais, ceux
    des dessins validés. `text_scale` : étiquettes agrandies (1 : le dessin validé).

    `scenario` : 0 pour A, 1 pour B ; absent pour l'existant. Un quartier non calculable
    reçoit une réponse 422 : un dessin ferait passer une masse inconnue pour nulle.
    """
    if scenario is None:
        inputs = study.input_set()
    elif 0 <= scenario < len(study.scenarios):
        inputs = study.scenario_input_set(scenario)
    else:
        raise HTTPException(
            status_code=404,
            detail=f"Unknown scenario: {scenario}" if lang == "en" else f"Scénario inconnu : {scenario}",
        )
    sankey = build_sankey(_metabolism(inputs, study, lang))
    if not sankey.is_computable:
        raise HTTPException(
            status_code=422,
            detail=(
                "Sankey not computable: a value needed for the calculation is unknown or missing."
                if lang == "en"
                else "Sankey non calculable : une donnée nécessaire au calcul est inconnue ou manquante."
            ),
        )
    # En français, les noms abrégés et leur clé en bas du dessin ; en anglais, le dessin validé.
    french = lang == "fr"
    return Response(
        content=draw(
            sankey,
            study.title,
            label=french_node_short if french else None,
            text_scale=text_scale,
            footnote=SHORT_FOOTNOTE if french else "",
        ),
        media_type="image/svg+xml",
    )
