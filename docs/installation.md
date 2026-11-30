# Installation and hosting

Commands are given for macOS and Linux, from the root folder unless said otherwise.

## Requirements

- Python **3.10 or later** (check with `python3 --version`; the system Python of macOS may be
  older: then replace `python3` below with a newer one, for example `python3.12`);
- Node.js **22.18 or later**;
- Docker, only for the optional database.

## Install

```bash
python3 -m venv .venv
```

```bash
.venv/bin/pip install -r backend/requirements.txt
```

```bash
cd frontend && npm ci
```

## Run on your computer

The API, on port 8000:

```bash
.venv/bin/uvicorn backend.app.main:app --port 8000
```

The interface, in a second terminal, from `frontend/`:

```bash
npm run dev
```

Open <http://localhost:5173>. The development server passes `/api/...` requests on to the API.
If the API uses another port, set `API_TARGET` (for example `API_TARGET=http://127.0.0.1:8001`).

## Tests

```bash
.venv/bin/python -m pytest
```

From `frontend/`:

```bash
npm test
```

```bash
npm run build
```

```bash
npm run lint
```

## Optional: database of reference districts

The application does not need it. The password in `docker-compose.yml` is an example for a local
database reachable from your computer only; never reuse it online (`DATABASE_URL` gives another
address).

```bash
docker compose up -d
```

```bash
.venv/bin/alembic upgrade head
```

```bash
.venv/bin/python -m backend.app.database.import_references
```

## Before putting a site online

1. **Name.** Give your site another name than "metabolik" (`frontend/index.html`,
   `frontend/src/i18n/fr.ts` and `en.ts`, `deploy/cloudflare/wrangler.jsonc` and `pyproject.toml`).
2. **Privacy page.** Complete every passage marked "[To be completed …]" and its French
   equivalent "[À compléter …]" in `frontend/src/content/confidentialite.en.md` and `.fr.md`.
3. **About page** (`frontend/src/content/a-propos.en.md` and `.fr.md`). Add your name **without
   removing the existing credits and the article reference**, and replace the contact link with
   yours.
4. **Licence.** The code is free for noncommercial purposes only (see `LICENSE`); a commercial
   site needs a commercial licence (see `COMMERCIAL-LICENCE.md`). If you pass on the code, include
   the licence and the line in `NOTICE`.
5. **Statistics.** Nothing is measured while `VITE_ANALYTICS_TOKEN` and `VITE_ANALYTICS_HOSTS`
   are empty. To measure with Cloudflare Web Analytics, fill them in `frontend/.env.production`,
   then rebuild the page.
6. **Content security policy** (`frontend/public/_headers`). It allows the addresses of these
   statistics, with no effect if nothing is measured. To remove them, delete
   `https://static.cloudflareinsights.com` from `script-src` and
   `https://cloudflareinsights.com` from `connect-src` (which stays `connect-src 'self'`), as well
   as the matching line of the comment at the top of the file. Another analytics tool needs its
   addresses to be added there.

## Hosting

### On Cloudflare

Page and API at the same address, in a single Worker: see
[deploy/cloudflare/README.md](../deploy/cloudflare/README.md). For your own domain name, see the
comment in `deploy/cloudflare/wrangler.jsonc`.

### On another host

**The page** is a set of static files:

```bash
cd frontend && npm run build
```

Serve `frontend/dist`, returning `index.html` for unknown addresses. The file `_headers` is read by
Cloudflare; on another server, set the same security headers in its configuration.

**The API** needs fewer packages and no database:

```bash
pip install -r backend/requirements-api.txt
```

```bash
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

`--no-access-log` keeps IP addresses out of the logs. Put the API behind a server that provides
HTTPS and limits the number of requests per visitor (the API does not do it itself). `/docs`, the
description of the API, is public.

Connect the two in one of these ways:

- **same address** (simplest): your server passes `/api/...` on to the API and removes the `/api`
  prefix. Nothing else to set;
- **two addresses**: build the page with `VITE_API_BASE=https://api.example.org npm run build`,
  start the API with `ALLOWED_ORIGINS=https://example.org`, and add the API address to
  `connect-src` in the content security policy.
