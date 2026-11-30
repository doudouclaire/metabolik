// L'affichage des tonnages (décision du 14 novembre 2026) : jamais « 0 » pour un petit flux non nul.

import { describe, expect, it } from 'vitest'
import { formatExactTonnes, formatInputValue, formatTonnes, valueText } from './format'
import { TEXTS } from './i18n/texts'

const norm = (s: string) => s.replace(/[  ]/g, ' ')

describe('formatTonnes', () => {
  it('arrondit à la tonne, séparateur de milliers selon la langue', () => {
    expect(norm(formatTonnes(558677.1682, 'fr'))).toBe('558 677')
    expect(formatTonnes(558677.1682, 'en')).toBe('558,677')
  })
  it('écrit « < 1 » pour un petit flux non nul, jamais « 0 »', () => {
    expect(formatTonnes(0.3, 'fr')).toBe('< 1')
    expect(formatTonnes(0, 'fr')).toBe('0')
  })
  it('efface les miettes de la virgule flottante (-0,000000000001 est un zéro)', () => {
    expect(formatTonnes(-1e-12, 'fr')).toBe('0')
  })
})

describe('formatExactTonnes', () => {
  it('garde six décimales au survol', () => {
    expect(norm(formatExactTonnes(558677.1682, 'fr'))).toBe('558 677,1682')
  })
})

describe('formatInputValue', () => {
  it('montre en % une part gardée en fraction, sans 94,10000000000001', () => {
    expect(formatInputValue(0.941, true, 'fr')).toBe('94,1')
  })
  it('en anglais, pas de séparateur de milliers (une virgule serait refusée à la saisie)', () => {
    expect(formatInputValue(7325, false, 'en')).toBe('7325')
    expect(norm(formatInputValue(7325, false, 'fr'))).toBe('7 325')
  })
})

describe('valueText (audit du 24 novembre 2026, point 5)', () => {
  it('une valeur inconnue reste « inconnue », jamais « null » ni « non renseignée »', () => {
    expect(valueText({ status: 'unknown', number: null }, 'fr')).toBe(TEXTS.fr.inputBox.unknown)
    expect(valueText({ status: 'unknown', number: null }, 'en')).toBe(TEXTS.en.inputBox.unknown)
  })
  it('une boîte absente est « non renseignée » ; un zéro explicite reste 0', () => {
    expect(valueText(undefined, 'fr')).toBe(TEXTS.fr.inputBox.notFilled)
    expect(valueText(null, 'fr')).toBe(TEXTS.fr.inputBox.notFilled)
    expect(valueText({ status: 'explicit_zero', number: 0, source: 'aucun' }, 'fr')).toBe('0')
    expect(norm(valueText({ status: 'declared', number: 7325 }, 'fr'))).toBe('7 325')
  })
})
