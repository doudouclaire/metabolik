import { describe, expect, it } from 'vitest'
import { anchorOf, pageOf } from './pages'

describe('pages', () => {
  it('chaque page se retrouve par son ancre', () => {
    for (const page of ['manual', 'about', 'privacy'] as const) expect(pageOf(anchorOf(page))).toBe(page)
  })
  it('une ancre inconnue ou vide ouvre l\'établi', () => {
    expect(pageOf('')).toBe('workbench')
    expect(pageOf('#nimporte-quoi')).toBe('workbench')
  })
})
