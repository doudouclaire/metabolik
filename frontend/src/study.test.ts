// Les scénarios : une copie de l'existant aux boîtes modifiées (S79, S85).

import { describe, expect, it } from 'vitest'
import type { ValueModel } from './api/models'
import {
  districtAsScenario, emptyStudy, newScenario, nextScenarioLetter, scenarioStudy, scenarioValues, withScenarioChange,
  withoutScenarioChange, withValue, type Study,
} from './study'

const v = (number: number): ValueModel => ({ status: 'declared', number })
const base = (): Study => ({
  title: 'Quartier', inputs: { district: 'd', profile: 'v1', values: { a: v(1), b: v(2) } }, scenarios: [],
}) as unknown as Study

describe('withValue', () => {
  it('ne modifie pas l\'étude d\'origine et retire une boîte vidée', () => {
    const study = base()
    const changed = withValue(study, 'a', v(9))
    expect(study.inputs.values.a).toEqual(v(1))
    expect(changed.inputs.values.a).toEqual(v(9))
    expect('b' in withValue(study, 'b', null).inputs.values).toBe(false)
  })
})

describe('emptyStudy', () => {
  it('retire les boîtes clés et garde les paramètres de référence', () => {
    const empty = emptyStudy(base(), new Set(['a']), 'Nouveau')
    expect(Object.keys(empty.inputs.values)).toEqual(['b'])
    expect(empty.title).toBe('Nouveau')
    expect(empty.scenarios).toEqual([])
  })
})

describe('scénarios', () => {
  it('ne gardent que leurs modifications ; les valeurs viennent de l\'existant', () => {
    const study = base()
    const scenario = withScenarioChange(newScenario('S'), 'a', v(5), study.inputs.values.a, 'raison')
    expect(scenario.changes).toHaveLength(1)
    expect(scenarioValues(study, scenario)).toEqual({ a: v(5), b: v(2) })
    expect(scenarioStudy(study, scenario).inputs.values.a).toEqual(v(5))
  })
  it('une valeur égale à celle de l\'existant n\'est pas une modification', () => {
    const study = base()
    const changed = withScenarioChange(newScenario('S'), 'a', v(5), study.inputs.values.a, 'r')
    expect(withScenarioChange(changed, 'a', v(1), study.inputs.values.a, 'r').changes).toEqual([])
  })
  it('garde la première justification quand on modifie encore la même boîte', () => {
    const study = base()
    const first = withScenarioChange(newScenario('S'), 'a', v(5), study.inputs.values.a, 'première')
    const second = withScenarioChange(first, 'a', v(6), study.inputs.values.a, 'autre')
    expect(second.changes?.[0].justification).toBe('première')
  })
  it('retrouvent la valeur de l\'existant quand la modification est retirée', () => {
    const study = base()
    const changed = withScenarioChange(newScenario('S'), 'a', v(5), study.inputs.values.a, 'r')
    expect(scenarioValues(study, withoutScenarioChange(changed, 'a')).a).toEqual(v(1))
  })
})

describe('nextScenarioLetter (bug du 20 novembre : deux « Scénario B »)', () => {
  const named = (...names: string[]) => names.map((name) => newScenario(name))
  it('donne A puis B quand on crée deux scénarios', () => {
    expect(nextScenarioLetter([])).toBe('A')
    expect(nextScenarioLetter(named('Scénario A'))).toBe('B')
  })
  it('redonne A quand A a été supprimé et que B reste', () => {
    expect(nextScenarioLetter(named('Scénario B'))).toBe('A')
  })
  it('redonne B quand B a été supprimé et que A reste', () => {
    expect(nextScenarioLetter(named('Scénario A'))).toBe('B')
  })
  it('reconnaît les noms anglais et ignore les noms renommés par la visiteuse', () => {
    expect(nextScenarioLetter(named('Scenario A'))).toBe('B')
    expect(nextScenarioLetter(named('Toits verts'))).toBe('A')
  })
})

describe('districtAsScenario (comparaison directe de deux quartiers)', () => {
  const district = (values: Record<string, ValueModel>): Study =>
    ({ ...base(), inputs: { ...base().inputs, values } }) as Study

  it('donne exactement les valeurs de l\'autre quartier une fois appliqué à l\'existant', () => {
    const noisy = district({ a: v(1), b: v(2), c: v(3) })
    const other = district({ a: v(1), b: v(20), c: v(30) })
    const scenario = districtAsScenario(noisy, other, 'République', 'Valeur du quartier République.')
    expect(scenario.name).toBe('République')
    expect(scenarioValues(noisy, scenario)).toEqual(other.inputs.values)
  })
  it('ne garde que les boîtes qui diffèrent, chacune avec sa justification', () => {
    const noisy = district({ a: v(1), b: v(2) })
    const other = district({ a: v(1), b: v(20) })
    const scenario = districtAsScenario(noisy, other, 'R', 'raison')
    expect(scenario.changes).toEqual([{ identifier: 'b', value: v(20), justification: 'raison' }])
  })
  it('deux quartiers identiques ne donnent aucune modification', () => {
    const noisy = district({ a: v(1) })
    expect(districtAsScenario(noisy, noisy, 'R', 'r').changes).toEqual([])
  })
  it('refuse la comparaison si une boîte remplie de l\'existant manque dans l\'autre (jamais en silence)', () => {
    const noisy = district({ a: v(1), b: v(2) })
    const other = district({ a: v(1) })
    expect(() => districtAsScenario(noisy, other, 'R', 'r')).toThrow()
  })
})

describe('scenarioStudy : le titre du dessin', () => {
  it('« Quartier — Scénario A » pour un scénario', () => {
    expect(scenarioStudy(base(), newScenario('Scénario A')).title).toBe('Quartier — Scénario A')
  })
  it('le nom seul pour un quartier comparé (« République », pas le titre de l\'existant)', () => {
    expect(scenarioStudy(base(), newScenario('République'), 'République').title).toBe('République')
  })
})
