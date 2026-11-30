# Architecture

```text
frontend/ (React, Vite)  ──/api──▶  backend/app/ (FastAPI)  ──▶  backend/scientific/ (engine)
   input, display, export             checks the request            all the calculations
```

- **The engine** (`backend/scientific/`) uses only the Python standard library. It knows nothing
  of the API or of the database.
- **The API** (`backend/app/main.py`) holds no state: it checks the request, calls the engine and
  returns the result. Nothing a visitor types is stored.
- **The interface** (`frontend/`) computes nothing: it calls the API.

## The path of a calculation

A single entry point, `compute_metabolism(inputs, profile, reference_ratios=...)` in
`aggregation.py`. The profile (`Profile.V1`) is mandatory and has no default.

```text
InputSet (inputs.py, catalogue.py)
   ▼
state.py          the domain modules compute          → DistrictState
   ▼
stocks.py         stocks by material and origin (t)
   ▼
annual_flows.py   outgoing annual flows (t/year)
   ▼
aggregation.py    waste treatment (waste_inputs.py)   → Metabolism
   ├── balance.py    inputs = outputs
   └── sankey.py     balanced graph → sankey_drawing.py (SVG)
```

## The engine (`backend/scientific/`)

| Path | Role |
| --- | --- |
| `values.py` | A value and its status: declared, estimated, explicit zero, unknown. Unknown is never zero. |
| `inputs.py`, `catalogue.py` | The data of a district; every input has a number, a French label and a stable English identifier. |
| `data/` | The two example districts. |
| `materials.py` | The single register of material names. |
| `modules/` | One folder per domain: buildings, infrastructure, vegetation, agriculture, industry, household consumption, transport, waste. Building coefficients: `modules/buildings/coefficients.py`. |
| `transitions.py` | From a stock and a lifetime to an annual flow. |
| `compositions.py` | Which raw materials each material is made of. |
| `comparison.py`, `indicators.py` | Comparison of two results; circularity indicators. |
| `sources.py` | Generates `docs/SOURCES.md` from the engine. |

```bash
.venv/bin/python -m backend.scientific.sources
```

## The API (`backend/app/`)

| Path | Role |
| --- | --- |
| `main.py` | Routes: `/compute`, `/sankey.svg`, `/catalogue`, `/examples`, `/sankey-colors`, `/group-names`, `/health`. Interactive description at `/docs`. |
| `exchange/` | JSON formats, size limits, error messages in French and English. |
| `completeness.py` | Required boxes and shares that must add up to 100 %. |
| `examples.py` | The example districts; the API serves Noisy-Champs and République. |
| `database/` | Optional PostgreSQL database of reference districts (SQLAlchemy, Alembic). No route uses it. |

The interface builds its API client from the API description: `npm run api`, from `frontend/`.

## Tests

`backend/tests/` for the engine and the API, `frontend/src/**/*.test.ts` for the interface.
`test_district_balance.py` and `test_metabolism.py` protect the reference results of version 1
and the balance between inputs and outputs.
