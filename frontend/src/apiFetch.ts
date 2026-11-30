// La fonction d'appel utilisée par le client engendré (src/api/client.ts).
//
// Orval l'appelle à la place de sa propre lecture des réponses (réglage
// « mutator » de orval.config.ts). Elle est hors de src/api/ parce que ce
// dossier est effacé à chaque génération.
//
// Pourquoi : quand le serveur plante, il répond par un texte brut
// (« Internal Server Error »), pas par du JSON. Lu comme du JSON, ce texte
// donnait un message anglais incompréhensible. Ici, une réponse illisible
// devient une erreur claire, qui garde le code de la réponse.

import { withApiBase } from './apiBase'
import { errorTexts } from './i18n/texts'

export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

/** `fetch` vers l'API. Sans réponse du tout (connexion coupée, serveur arrêté), le navigateur
 * lèverait « Failed to fetch » ou « Load failed », en anglais : on le remplace par une phrase dans
 * la langue de la page (audit du 24 novembre 2026, point 3). Une demande annulée reste annulée. */
export async function fetchApi(url: string, options: RequestInit): Promise<Response> {
  try {
    return await fetch(withApiBase(url), options)
  } catch (error) {
    if (options.signal?.aborted) throw error
    throw new Error(errorTexts().unreachable)
  }
}

export async function apiFetch<T>(url: string, options: RequestInit): Promise<T> {
  const response = await fetchApi(url, options)
  const body = [204, 205, 304].includes(response.status) ? '' : await response.text()

  let data: unknown = {}
  if (body) {
    try {
      data = JSON.parse(body)
    } catch {
      throw new ApiError(
        response.status,
        errorTexts().unreadable(response.status),
      )
    }
  }
  return { data, status: response.status, headers: response.headers } as T
}
