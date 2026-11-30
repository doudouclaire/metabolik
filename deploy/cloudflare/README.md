# Hosting on Cloudflare

The page and the API are served at the same address by a single Worker:

- `/api/...`: the Python API (`backend/app/main.py`), mounted under `/api` by `src/entry.py`;
- everything else: the page built by Vite (`frontend/dist`); an unknown address returns
  `index.html`. The headers of `frontend/public/_headers` apply to the page, not to the API
  responses.

Read "Before putting a site online" in [docs/installation.md](../../docs/installation.md) first.

## Requirements

- a Cloudflare account on the **paid Workers plan**: a calculation takes about 50 to 150 ms of
  processor time, well above the 10 ms of the free plan;
- Node.js 22.18 or later, with the page dependencies installed (`npm ci` in `frontend/`);
- [uv](https://docs.astral.sh/uv/), which downloads the deployment tool (`pywrangler`).

## Steps

From the root folder, build the page and copy the API code next to the entry point:

```bash
deploy/cloudflare/preparer.sh
```

Then, from `deploy/cloudflare/`, try it on your computer at <http://localhost:8787>:

```bash
uvx --from workers-py==1.17.9 pywrangler dev
```

and put it online:

```bash
uvx --from workers-py==1.17.9 pywrangler deploy
```

Run `preparer.sh` again before each trial or deployment: the copy in `src/backend/` does not
update itself.

## Settings

- `wrangler.jsonc`: the `"Data"` rule for `.json` files ships the example districts;
  `"observability": false` keeps no request log; `"limits": {"cpu_ms": 2000}` stops a request after
  2 s of calculation. The Worker answers on your `workers.dev` address until you add your own
  domain (see the comment in the file).
- `pyproject.toml`: same package versions as `backend/requirements-api.txt`, checked by
  `backend/tests/test_cloudflare_deploy.py`.

## With your own domain name

In the Cloudflare dashboard:

1. turn on "Always Use HTTPS" (SSL/TLS → Edge Certificates);
2. add a rate limiting rule (Security → WAF): per IP address, on paths starting with `/api/`,
   for example 400 requests in 10 seconds, then block. Opening the page takes about 7 requests;
3. if you use Web Analytics, choose the installation by JavaScript snippet, not the automatic
   injection.

## Known limits

- A very large request sent without a declared size is read before being refused.
- `/api/docs` (description of the API) is public and loads its files from `cdn.jsdelivr.net`,
  outside the content security policy of the page.
