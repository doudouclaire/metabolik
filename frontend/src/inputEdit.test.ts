// Les règles de saisie (16 novembre 2026), figées par des tests :
// une boîte vidée n'est jamais 0, une part tapée en % part en fraction, un zéro est explicite.

import { describe, expect, it } from 'vitest'
import type { CatalogueEntry } from './api/models'
import { buildValue, draftFrom, parseNumber, TYPED_ZERO_MARK, type Draft } from './inputEdit'

const plain: CatalogueEntry = { identifier: 'population.residents', label: 'Habitants', label_en: 'Residents', section: 'Population' }
const share: CatalogueEntry = { ...plain, identifier: 'x.share', percent: true }
const yesNo: CatalogueEntry = {
  ...plain, identifier: 'x.choice',
  choices: [{ value: 0, label: 'non', label_en: 'no' }, { value: 1, label: 'oui', label_en: 'yes' }],
}
const draft = (over: Partial<Draft>): Draft =>
  ({ text: '', mode: 'normal', method: '', why: '', source: '', comment: '', ...over })

describe('parseNumber', () => {
  it('lit la virgule et le point en français', () => {
    expect(parseNumber('0,5', 'fr')).toBe(0.5)
    expect(parseNumber('0.5', 'fr')).toBe(0.5)
    expect(parseNumber('1 250', 'fr')).toBe(1250)
  })
  it("refuse la virgule en anglais (« 1,250 » veut dire mille deux cent cinquante)", () => {
    expect(parseNumber('1,250', 'en')).toBeNull()
    expect(parseNumber('1250.5', 'en')).toBe(1250.5)
  })
  it('refuse tout ce qui n\'est pas un nombre', () => {
    for (const bad of ['', 'abc', '1e5', '1.2.3', '--1']) expect(parseNumber(bad, 'fr')).toBeNull()
  })
})

describe('buildValue', () => {
  it('une boîte vidée est « non renseignée », jamais 0', () => {
    expect(buildValue(plain, draft({ text: '' }), 'fr')).toEqual({ kind: 'empty' })
    expect(buildValue(plain, draft({ text: '   ' }), 'fr')).toEqual({ kind: 'empty' })
  })
  it('un nombre tapé est déclaré', () => {
    expect(buildValue(plain, draft({ text: '1250' }), 'fr')).toEqual({
      kind: 'value', value: { status: 'declared', number: 1250 },
    })
  })
  it('une part tapée en % part en fraction, sans miettes de virgule flottante', () => {
    const built = buildValue(share, draft({ text: '32' }), 'fr')
    expect(built).toEqual({ kind: 'value', value: { status: 'declared', number: 0.32 } })
  })
  it('une part au-delà de 100 % ou un nombre négatif est refusé', () => {
    expect(buildValue(share, draft({ text: '101' }), 'fr').kind).toBe('invalid')
    expect(buildValue(plain, draft({ text: '-1' }), 'fr').kind).toBe('invalid')
    expect(buildValue(plain, draft({ text: 'abc' }), 'fr').kind).toBe('invalid')
  })
  it('un 0 tapé est un zéro explicite, avec sa provenance (le moteur l\'exige)', () => {
    expect(buildValue(plain, draft({ text: '0' }), 'fr')).toEqual({
      kind: 'value', value: { status: 'explicit_zero', number: 0, comment: TYPED_ZERO_MARK },
    })
  })
  it('un zéro justifié garde la justification de la visiteuse', () => {
    const built = buildValue(plain, draft({ text: '0', why: 'pas de parking' }), 'fr')
    expect(built).toMatchObject({ kind: 'value', value: { status: 'explicit_zero', comment: 'pas de parking' } })
  })
  it('le zéro tapé s\'écrit pareil dans les deux langues (donnée, pas texte affiché)', () => {
    expect(buildValue(plain, draft({ text: '0' }), 'fr')).toEqual(buildValue(plain, draft({ text: '0' }), 'en'))
  })
  it('« non » à une question est un zéro explicite dont la justification est la réponse', () => {
    expect(buildValue(yesNo, draft({ text: '0' }), 'fr')).toMatchObject({
      kind: 'value', value: { status: 'explicit_zero', number: 0 },
    })
  })
  it('« je ne connais pas » donne le statut inconnue, sans nombre', () => {
    expect(buildValue(plain, draft({ mode: 'unknown' }), 'fr')).toEqual({
      kind: 'value', value: { status: 'unknown', number: null },
    })
  })
  it('une estimation exige sa méthode : sans elle, rien n\'est envoyé', () => {
    expect(buildValue(plain, draft({ text: '10', mode: 'estimated' }), 'fr').kind).toBe('wait')
    expect(buildValue(plain, draft({ text: '10', mode: 'estimated', method: 'comptage' }), 'fr')).toMatchObject({
      kind: 'value', value: { status: 'estimated', number: 10, estimation_method: 'comptage' },
    })
  })
  it('un zéro n\'est pas une estimation', () => {
    expect(buildValue(plain, draft({ text: '0', mode: 'estimated', method: 'x' }), 'fr').kind).toBe('invalid')
  })
})

// Rouvrir une boîte remplie puis la renvoyer sans rien changer doit donner exactement la même
// valeur.
describe('aller-retour : valeur → boîte → valeur', () => {
  const cases: [string, CatalogueEntry, Draft][] = [
    ['déclarée', plain, draft({ text: '1250', source: 'INSEE' })],
    ['part en %', share, draft({ text: '32' })],
    ['estimée', plain, draft({ text: '10', mode: 'estimated', method: 'comptage' })],
    ['zéro tapé', plain, draft({ text: '0' })],
    ['zéro justifié', plain, draft({ text: '0', why: 'pas de parking' })],
    ['inconnue', plain, draft({ mode: 'unknown' })],
    ['réponse « non »', yesNo, draft({ text: '0' })],
  ]
  for (const lang of ['fr', 'en'] as const) {
    for (const [name, entry, typed] of cases) {
      it(`${name} (${lang})`, () => {
        const first = buildValue(entry, typed, lang)
        if (first.kind !== 'value') throw new Error('valeur attendue')
        const second = buildValue(entry, draftFrom(entry, first.value, lang), lang)
        expect(second).toEqual(first)
      })
    }
  }
})
