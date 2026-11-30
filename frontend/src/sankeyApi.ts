// Le Sankey : le serveur le dessine (dessin validé), la page l'affiche.
//
// Cette adresse répond par une image SVG, pas par du JSON : on n'utilise donc pas la fonction
// engendrée par Orval (elle lit toute réponse comme du JSON, `apiFetch.ts`).

import { fetchApi } from './apiFetch'
import { groupNamesRouteGroupNamesGet, sankeyColorsSankeyColorsGet } from './api/client'
import { errorTexts, TEXTS, type Lang } from './i18n/texts'
import type { Study } from './study'

/** Le serveur refuse de dessiner : quartier non calculable (une masse inconnue). */
export class SankeyRefused extends Error {}

/** Étiquettes agrandies de 30 % dans la page (essais du 19 novembre : ×1,6 fait se chevaucher des
 * étiquettes, ×1,3 non). Les dessins validés gardent la taille 1. */
export const SANKEY_TEXT_SCALE = 1.3

/** `scenario` : 0 pour A, 1 pour B ; absent pour l'existant. */
export async function fetchSankeySvg(
  study: Study,
  lang: Lang,
  signal?: AbortSignal,
  scenario?: number,
): Promise<string> {
  const query = `?lang=${lang}&text_scale=${SANKEY_TEXT_SCALE}` + (scenario === undefined ? '' : `&scenario=${scenario}`)
  const response = await fetchApi(`/api/sankey.svg${query}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(study),
    signal,
  })
  if (response.ok) return response.text()
  if (response.status === 422) {
    const body: unknown = await response.json().catch(() => null)
    const detail = (body as { detail?: unknown } | null)?.detail
    const message = typeof detail === 'string' ? detail : (detail as { message?: unknown } | null)?.message
    throw new SankeyRefused(typeof message === 'string' ? message : TEXTS[lang].results.sankeyNotComputable)
  }
  throw new Error(errorTexts().failed(errorTexts().what.sankey, response.status))
}

/** Une image SVG utilisable comme `src` d'une balise img : le dessin ne s'insère jamais dans la page. */
export const svgDataUrl = (svg: string) =>
  `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`

// --- Couleurs et noms des barres de la comparaison ---
//
// Deux petites adresses de l'API (`/sankey-colors`, `/group-names`), lues par le client engendré :
// les couleurs viennent du dessin du Sankey, les noms du registre des matières.

export type Family = 'origin' | 'material' | 'destination'

export interface GroupDisplay {
  colors: Record<Family, string>
  names: Record<Family, Record<string, string>>
}

export async function fetchGroupDisplay(lang: Lang, signal?: AbortSignal): Promise<GroupDisplay> {
  const [colors, names] = await Promise.all([
    sankeyColorsSankeyColorsGet({ signal }),
    groupNamesRouteGroupNamesGet({ lang }, { signal }),
  ])
  const failed = [colors, names].find((response) => response.status !== 200)
  if (failed) throw new Error(errorTexts().failed(errorTexts().what.display, failed.status))
  // Le contrat de l'API ne dit pas les trois familles : on les lit comme telles (voir `Family`).
  return { colors: colors.data as GroupDisplay['colors'], names: names.data as GroupDisplay['names'] }
}
