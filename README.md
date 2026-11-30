# metabolik

A web calculator for the **material metabolism of a district**: the **stocks** of materials it
contains (in tonnes) and the **annual flows** that pass through it (in tonnes per year).

Online: **<https://metabolik.net>**

## What it does

- Takes the description of a district: population, floor areas and materials of buildings,
  infrastructure, green spaces, industry, agriculture, consumption, transport and waste treatment.
- Computes stocks by material and by origin, annual flows down to waste treatment, and a few
  circularity indicators.
- Draws the Sankey diagram.
- Compares the existing district with one or two scenarios, and two example districts with each
  other.
- Exports the Sankey (SVG) and a report (PDF), except for the two example districts.
- Interface in French and English. No account; the server calculates and forgets.

It never replaces missing data silently: an unknown value makes the result "not computable",
never zero.

The model relies mainly on data for the Île-de-France region. This first version leaves out
everything underground, railway stations and bus and train depots, and public transport vehicles.

## Installation

You need Python 3.10 or later and Node.js 22.18 or later. Check with `python3 --version`: if it
is older (often the case with the system Python of macOS), replace `python3` below with a newer
one, for example `python3.12`.

```bash
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
cd frontend && npm ci
```

Then start the API (from the root folder):

```bash
.venv/bin/uvicorn backend.app.main:app --port 8000
```

and, in a second terminal, the interface (from `frontend/`):

```bash
npm run dev
```

The application is at <http://localhost:5173>. Details, optional database and hosting:
[docs/installation.md](docs/installation.md). How the code is organised:
[docs/architecture.md](docs/architecture.md).

## Tests

```bash
.venv/bin/python -m pytest
```

```bash
cd frontend && npm test
```

The tests of the reference-district database are skipped when PostgreSQL is not running.

Version 1 of the scientific model is frozen. The two example districts must give exactly:

| District | Stock (t) | Annual flows (t/year) |
| --- | --- | --- |
| Noisy-Champs | 558,677.168200 | 17,446.829723 |
| République | 646,723.470640 | 8,581.311927 |

## Language

The code is in English. Comments, docstrings, messages and the list of data sources
([docs/SOURCES.md](docs/SOURCES.md)) are in French. The same sources and calculation methods are
available as Excel workbooks in French and English, in `frontend/public/`.

## How to cite

Doussard, C. (2026). *metabolik: a district material metabolism calculator* (Version 1.0.1)
[Computer software]. Zenodo. <https://doi.org/10.5281/zenodo.24684817>

Source code: <https://github.com/doudouclaire/metabolik>. The DOI above covers all versions of
the software and leads to the latest one.

For work that builds on the method, please also cite the article:

Doussard, C., Kar, P., Detavernier, P., & Rowe, P. G. (2026). Urban metabolisms in context: A
socio-material comparison of American and French urban and suburban communities. *Environment and
Planning B: Urban Analytics and City Science*, *53*(5), 967–985.
<https://doi.org/10.1177/23998083251351373>

The file [CITATION.cff](CITATION.cff) holds the same information.

## How this software was made

metabolik was developed by Claire Doussard with the assistance of Claude, an AI model by
Anthropic, used as a programming assistant (Claude Code). I am a researcher, not a professional
software developer: this is my first real software project, undertaken to learn and for the
pleasure of it. The code has not been reviewed by a professional developer. I have, however,
checked the results as thoroughly as I could against the scientific work on which they rest, my
own and that of my co-authors: the published method, the original calculation workbook, and the
two example districts, whose reference figures the application reproduces exactly. Automated tests
check these figures and the mass balance (inputs equal outputs) of every computable district.
Remarks and corrections are welcome (see [CONTRIBUTING.md](CONTRIBUTING.md)).

## Credits

- Application: Claire Doussard.
- Management of the Noisy-Champs and République district data: Pauline Detavernier.

## Licences

Copyright (C) 2026 Claire Doussard.

- **Code**: [PolyForm Noncommercial License 1.0.0](LICENSE) (`PolyForm-Noncommercial-1.0.0`). Free
  for noncommercial purposes, such as academic research, teaching, personal study, charities and
  government institutions. The source code is public, but this is not an "open source" licence:
  commercial use is not included. The software comes without any warranty. Copyright line to keep:
  [NOTICE](NOTICE).
- **Data and workbooks**: Creative Commons Attribution 4.0 International (CC BY 4.0), for the files
  listed in [LICENSE-DATA](LICENSE-DATA), with reservations on third-party data.
- The scientific article is not covered by these licences.

**Commercial use requires a paid licence**: see [COMMERCIAL-LICENCE.md](COMMERCIAL-LICENCE.md).

## Reusing the name

The licences cover the code and the data, not the name. If you publish a modified version or run
your own site, please **give it another name than "metabolik"**, keep the credits above, and say
that your version has been modified.

## Contributing

Remarks and bug reports are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md).
