// Les lignes du rapport PDF : ce que le visiteur a saisi, dit comme les boîtes le disent.

import { describe, expect, it } from 'vitest'
import type { CatalogueEntry, ValueModel } from './api/models'
import type { Section } from './catalogue'
import { keyInputGroups, modifiedReferenceRows } from './report'

const entry = (identifier: string, over: Partial<CatalogueEntry> = {}): CatalogueEntry => ({
  identifier, label: `L:${identifier}`, label_en: `E:${identifier}`, section: 'Population', unit: 'hab', unit_en: 'inh', ...over,
})
const section = (...entries: CatalogueEntry[]): Section[] => [{ name: 'Population', entries }]
const v = (number: number, over: Partial<ValueModel> = {}): ValueModel => ({ status: 'declared', number, ...over })

describe('keyInputGroups', () => {
  it('écrit valeur, unité et source de chaque boîte', () => {
    const groups = keyInputGroups(section(entry('a')), { a: v(7325, { source: 'APUR' }) }, 'fr')
    expect(groups).toHaveLength(1)
    expect(groups[0].rows[0]).toMatchObject({ label: 'L:a', source: 'APUR' })
    expect(groups[0].rows[0].value.replace(/[\u00a0\u202f]/g, '')).toContain('7325 hab')
      })
  it('une boîte sans donnée est « non renseignée », jamais 0', () => {
    const rows = keyInputGroups(section(entry('a')), {}, 'fr')[0].rows
    expect(rows[0].value).toBe('non renseignée')
  })
  it('signale une estimation et une valeur inconnue', () => {
    const rows = keyInputGroups(
      section(entry('a'), entry('b')),
      { a: v(10, { status: 'estimated', estimation_method: 'x' }), b: { status: 'unknown', number: null } },
      'fr',
    )[0].rows
    expect(rows[0].value).toContain('estimée')
    expect(rows[1].value).toBe('inconnue')
  })
  it('parle la langue demandée', () => {
    expect(keyInputGroups(section(entry('a')), {}, 'en')[0].rows[0]).toMatchObject({ label: 'E:a', value: 'not filled in' })
  })
  it('ne cite pas une boîte préremplie par le moteur et jamais touchée', () => {
    const engineBox = entry('e', { engine_value: { number: 30 } as CatalogueEntry['engine_value'] })
    expect(keyInputGroups(section(engineBox), {}, 'fr')).toEqual([])
  })
})

describe('modifiedReferenceRows', () => {
  const sections = section(entry('a'), entry('b'))
  const origin = { a: v(1), b: v(2) }
  it('rien au départ', () => {
    expect(modifiedReferenceRows(sections, origin, origin, 'fr')).toEqual([])
  })
  it('cite avant → après pour une boîte modifiée, et seulement celle-là', () => {
    const rows = modifiedReferenceRows(sections, { a: v(5), b: v(2) }, origin, 'fr')
    expect(rows).toHaveLength(1)
    expect(rows[0].label).toBe('L:a')
    expect(rows[0].before).toContain('1')
    expect(rows[0].after).toContain('5')
  })
  it('une boîte vidée apparaît avec « non renseignée »', () => {
    const rows = modifiedReferenceRows(sections, { b: v(2) }, origin, 'fr')
    expect(rows[0].after).toBe('non renseignée')
  })
})
