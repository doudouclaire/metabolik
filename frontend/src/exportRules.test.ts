import { describe, expect, it } from 'vitest'
import { exportAllowed } from './exportRules'

describe('exportAllowed (décision du 20 novembre 2026)', () => {
  it('une étude commencée par un exemple ne s\'exporte pas', () => {
    expect(exportAllowed('example')).toBe(false)
  })
  it('un quartier parti de « vide » s\'exporte', () => {
    expect(exportAllowed('empty')).toBe(true)
  })
})
