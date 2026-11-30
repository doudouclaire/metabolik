// Les boutons de l'onglet Comparer / Analyses, et les pages de comparaison du rapport.

import { describe, expect, it } from 'vitest'
import { extraIndex, pairLabel } from './comparePairs'
import { TEXTS } from './i18n/texts'
import { newScenario } from './study'

const t = TEXTS.fr
const existing = { title: 'Existant', lower: 'existant' }

describe('extraIndex', () => {
  it('sans scénario, les analyses sont le seul bouton (n° 0) : aucune page de comparaison', () => {
    expect(extraIndex(0)).toBe(0)
    expect(pairLabel(0, 0, [], t, existing)).toBe(t.compare.extra)
  })
  it('un scénario : un écart puis les analyses ; deux : trois écarts, les trois, puis les analyses', () => {
    expect(extraIndex(1)).toBe(1)
    expect(extraIndex(2)).toBe(4)
    const two = [newScenario('Scénario A'), newScenario('Scénario B')]
    expect(pairLabel(2, 4, two, t, existing)).toBe(t.compare.extra)
  })
})
