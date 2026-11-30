// L'adresse de l'API : `/api` en développement, une autre adresse en ligne (point 30 de l'audit).

import { describe, expect, it } from 'vitest'
import { withApiBase } from './apiBase'

describe('withApiBase', () => {
  it('garde /api par défaut (relais de Vite ou de l’hébergeur)', () => {
    expect(withApiBase('/api/compute?lang=fr', '/api')).toBe('/api/compute?lang=fr')
  })
  it('remplace /api par l’adresse de l’API donnée à la construction', () => {
    expect(withApiBase('/api/compute?lang=fr', 'https://api.metabolik.net')).toBe('https://api.metabolik.net/compute?lang=fr')
    expect(withApiBase('/api/sankey.svg', 'https://api.metabolik.net/')).toBe('https://api.metabolik.net/sankey.svg')
  })
  it('ne touche pas une adresse qui ne commence pas par /api', () => {
    expect(withApiBase('/apisomething', 'https://x')).toBe('/apisomething')
    expect(withApiBase('/favicon.svg', 'https://x')).toBe('/favicon.svg')
  })
})
