import { describe, expect, it } from 'vitest'
import { niceMax } from './chartAxis'

describe('niceMax', () => {
  it('prend la plus petite valeur ronde au-dessus', () => {
    expect(niceMax(0.9)).toBe(1)
    expect(niceMax(1.1)).toBe(2)
    expect(niceMax(2.3)).toBe(2.5)
    expect(niceMax(3)).toBe(5)
    expect(niceMax(7)).toBe(10)
    expect(niceMax(430)).toBe(500)
  })
  it('rend 1 pour zéro ou une valeur invalide', () => {
    expect(niceMax(0)).toBe(1)
    expect(niceMax(NaN)).toBe(1)
  })
})
