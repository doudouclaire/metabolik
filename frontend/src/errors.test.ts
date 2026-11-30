// Les erreurs levées hors des composants suivent la langue de la page (audit du 20 novembre 2026).

import { afterEach, describe, expect, it } from 'vitest'
import { ApiError, apiFetch } from './apiFetch'
import { errorTexts, setCurrentLang } from './i18n/texts'

afterEach(() => setCurrentLang('fr'))

describe('errorTexts', () => {
  it('parle la langue courante', () => {
    setCurrentLang('fr')
    expect(errorTexts().failed(errorTexts().what.catalogue, 500)).toBe('catalogue : erreur 500')
    setCurrentLang('en')
    expect(errorTexts().failed(errorTexts().what.catalogue, 500)).toBe('catalogue: error 500')
  })
  it('une panne du serveur (texte brut, pas du JSON) donne une erreur claire dans la langue de la page', async () => {
    globalThis.fetch = (async () => new Response('Internal Server Error', { status: 500 })) as typeof fetch
    setCurrentLang('en')
    const error = await apiFetch('/x', {}).catch((e: unknown) => e)
    expect(error).toBeInstanceOf(ApiError)
    expect((error as ApiError).message).toContain('unreadable response')
    expect((error as ApiError).status).toBe(500)
  })
})

describe('serveur injoignable (audit du 24 novembre 2026, point 3)', () => {
  const offline = (async () => { throw new TypeError('Failed to fetch') }) as typeof fetch

  it('la coupure du réseau se dit dans la langue de la page, pas en anglais brut', async () => {
    globalThis.fetch = offline
    setCurrentLang('fr')
    const french = await apiFetch('/x', {}).catch((e: unknown) => e)
    expect((french as Error).message).toBe('le serveur ne répond pas : connexion coupée ou serveur arrêté')
    setCurrentLang('en')
    const english = await apiFetch('/x', {}).catch((e: unknown) => e)
    expect((english as Error).message).toBe('the server is not responding: connection lost or server down')
  })
  it('une demande annulée reste une annulation', async () => {
    const controller = new AbortController()
    controller.abort()
    globalThis.fetch = (async () => { throw new DOMException('aborted', 'AbortError') }) as typeof fetch
    const error = await apiFetch('/x', { signal: controller.signal }).catch((e: unknown) => e)
    expect((error as DOMException).name).toBe('AbortError')
  })
  it('vaut aussi pour le dessin du Sankey', async () => {
    const { fetchSankeySvg } = await import('./sankeyApi')
    globalThis.fetch = offline
    setCurrentLang('fr')
    const error = await fetchSankeySvg({} as never, 'fr').catch((e: unknown) => e)
    expect((error as Error).message).toBe('le serveur ne répond pas : connexion coupée ou serveur arrêté')
  })
})

describe('drawingFailure (audit du 24 novembre 2026, point 2)', () => {
  it('dit que seul le dessin manque, dans la langue de la page', async () => {
    const { drawingFailure } = await import('./useComputation')
    expect(drawingFailure(new Error('sankey : erreur 500'), 'fr')).toBe(
      "Le dessin du Sankey n'a pas pu être obtenu (sankey : erreur 500) ; les totaux restent justes.",
    )
    expect(drawingFailure(new Error('sankey: error 500'), 'en')).toBe(
      'The Sankey drawing could not be obtained (sankey: error 500); the totals remain correct.',
    )
  })
})
