import { describe, expect, it } from 'vitest'
import { fitZoom, PAGE_LAYOUT_WIDTH } from './reportFit'

describe('fitZoom : chaque page tient sur une feuille A4', () => {
  const sheetWidth = 210 * 96 / 25.4
  const sheetHeight = 297 * 96 / 25.4
  it('une page courte est réduite à la largeur de la feuille', () => {
    expect(fitZoom(500)).toBeCloseTo(sheetWidth / PAGE_LAYOUT_WIDTH)
  })
  it('une page longue est réduite davantage, jusqu\'à tenir en hauteur', () => {
    const height = 4000
    expect(fitZoom(height) * height).toBeLessThanOrEqual(sheetHeight)
    expect(fitZoom(height) * PAGE_LAYOUT_WIDTH).toBeLessThanOrEqual(sheetWidth + 1e-9)
  })
})
