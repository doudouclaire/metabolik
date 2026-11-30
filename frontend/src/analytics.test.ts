import { describe, expect, it } from 'vitest'
import { analyticsSettings, BEACON_URL, startAnalytics } from './analytics'

// Un document réduit à ce que `startAnalytics` utilise.
function fakeDocument() {
  const added: { src?: string; type?: string; attributes: Record<string, string> }[] = []
  const doc = {
    createElement: () => {
      const element = {
        attributes: {} as Record<string, string>,
        setAttribute(name: string, value: string) { element.attributes[name] = value },
      }
      return element
    },
    body: { appendChild: (element: (typeof added)[number]) => added.push(element) },
  }
  return { added, doc: doc as unknown as Document }
}

// Des réglages d'exemple : ceux d'un site se donnent à la construction de la page.
const SETTINGS = analyticsSettings('jeton-exemple', 'exemple.org, www.exemple.org')

describe('mesure d\'audience', () => {
  it('se charge sur les domaines déclarés, avec le jeton', () => {
    for (const host of ['exemple.org', 'www.exemple.org']) {
      const { added, doc } = fakeDocument()
      startAnalytics(host, doc, SETTINGS)
      expect(added).toHaveLength(1)
      expect(added[0].src).toBe(BEACON_URL)
      expect(added[0].type).toBe('module')
      expect(JSON.parse(added[0].attributes['data-cf-beacon'])).toEqual({ token: 'jeton-exemple' })
    }
  })
  it('ne se charge nulle part ailleurs', () => {
    for (const host of ['localhost', '127.0.0.1', 'essai.exemple.workers.dev', 'exemple.org.autre.com']) {
      const { added, doc } = fakeDocument()
      startAnalytics(host, doc, SETTINGS)
      expect(added).toHaveLength(0)
    }
  })
  it('ne mesure rien sans réglages complets', () => {
    for (const settings of [
      analyticsSettings(undefined, undefined),
      analyticsSettings('', ''),
      analyticsSettings('jeton-exemple', undefined),
      analyticsSettings(undefined, 'exemple.org'),
    ]) {
      const { added, doc } = fakeDocument()
      startAnalytics('exemple.org', doc, settings)
      expect(added).toHaveLength(0)
    }
  })
})
