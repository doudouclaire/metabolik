// « Non applicable » (S94) : parts, renouvellement et état d'entretien d'un usage sans aucun bâtiment.

import { describe, expect, it } from 'vitest'
import type { CatalogueEntry, ValueModel } from './api/models'
import { isNotApplicable } from './notApplicable'
import { keyInputGroups } from './report'

const condition: CatalogueEntry = {
  identifier: 'renewal.commercial_public.maintenance_condition', label: 'État', label_en: 'State',
  section: 'Renouvellement', applies_to_areas: ['construction.floor_area.commercial_public'],
}
const zero: ValueModel = { status: 'explicit_zero', number: 0, comment: 'pas de commerces' }

describe('isNotApplicable', () => {
  it('vrai quand toutes les surfaces de l\'usage sont des zéros explicites', () => {
    expect(isNotApplicable(condition, { 'construction.floor_area.commercial_public': zero })).toBe(true)
  })
  it('faux quand la surface est positive, inconnue ou non renseignée (jamais deviné)', () => {
    expect(isNotApplicable(condition, { 'construction.floor_area.commercial_public': { status: 'declared', number: 10 } })).toBe(false)
    expect(isNotApplicable(condition, { 'construction.floor_area.commercial_public': { status: 'unknown', number: null } })).toBe(false)
    expect(isNotApplicable(condition, {})).toBe(false)
  })
  it('faux pour une boîte qui ne dépend d\'aucune surface', () => {
    expect(isNotApplicable({ ...condition, applies_to_areas: [] }, {})).toBe(false)
  })
  it('le rapport écrit « non applicable », pas « non renseignée »', () => {
    const groups = keyInputGroups([{ name: 'Renouvellement', entries: [condition] }],
      { 'construction.floor_area.commercial_public': zero }, 'fr')
    expect(groups[0].rows[0].value).toBe('non applicable')
  })
  it('le rapport écrit « non applicable » même si une valeur est restée d\'avant', () => {
    const share: CatalogueEntry = { ...condition, identifier: 'renewal.commercial_public.maintenance_share', percent: true }
    const groups = keyInputGroups([{ name: 'Renouvellement', entries: [share] }], {
      'construction.floor_area.commercial_public': zero,
      'renewal.commercial_public.maintenance_share': { status: 'declared', number: 1, source: 'ancienne' },
    }, 'fr')
    expect(groups[0].rows[0]).toMatchObject({ value: 'non applicable', source: '' })
  })
})
