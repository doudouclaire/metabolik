// L'adresse de l'API (audit du 24 novembre 2026, point 30).
//
// Toutes les adresses de la page commencent par `/api` (client engendré par Orval, Sankey).
// En développement, le relais de Vite (`vite.config.ts`) les transmet à l'API locale.
// En ligne, deux montages possibles :
//   - même adresse que la page, avec un relais `/api` chez l'hébergeur : rien à régler ;
//   - API à une autre adresse (par exemple https://api.metabolik.net) : la donner au moment de
//     construire la page, `VITE_API_BASE=https://api.metabolik.net npm run build`, et autoriser
//     l'adresse de la page côté API (`ALLOWED_ORIGINS`, voir `backend/app/main.py`).

const PREFIX = '/api'

/** Remplace le préfixe `/api` d'une adresse par l'adresse de l'API choisie (sans barre finale). */
export function withApiBase(url: string, base: string = import.meta.env.VITE_API_BASE ?? PREFIX): string {
  if (url !== PREFIX && !url.startsWith(`${PREFIX}/`) && !url.startsWith(`${PREFIX}?`)) return url
  return base.replace(/\/+$/, '') + url.slice(PREFIX.length)
}
