"""Point d'entrée de l'API sous Cloudflare (Python Workers, essai du 27 novembre 2026).

La page appelle /api/compute, /api/sankey.svg, etc. (`frontend/src/apiBase.ts`). L'API,
elle, connaît /compute, /sankey.svg… : on la monte sous /api, comme le fait le relais de
Vite en développement. Rien d'autre ne change : c'est la même application que
`uvicorn backend.app.main:app`.

Le dossier `backend/` à côté de ce fichier est une copie faite par `preparer.sh`, jamais
modifiée à la main et non suivie par Git.
"""

from fastapi import FastAPI
from workers import asgi

from backend.app.main import app

site = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
site.mount("/api", app)

Default = asgi.entrypoint(site)
