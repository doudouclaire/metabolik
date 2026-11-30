// Les boutons de l'onglet Comparer (et les parties « Comparaisons » du rapport PDF) : leur nombre,
// leur ordre et leur libellé.

import type { Texts } from './i18n/fr'
import type { Scenario } from './study'

// Le choix « les trois côte à côte », après les trois écarts deux à deux.
// Les boutons après les écarts deux à deux (19 novembre 2026) :
// - avec deux scénarios, « Existant, A et B » : matrices des écarts, totaux et trois Sankey ;
// - toujours, « Analyses complémentaires » : indicateurs de circularité et indices de renouvellement.
// Sans scénario, l'onglet s'appelle « Analyses » et ne montre que celles de l'existant (20 novembre
// 2026) : c'est alors le seul bouton, le n° 0.
export const THREE_INDEX = 3
export const extraIndex = (count: number) => (count === 2 ? 4 : count)

export function pairLabel(
  count: number, index: number, scenarios: Scenario[], t: Texts, existing: { title: string; lower: string },
): string {
  if (index === extraIndex(count)) return t.compare.extra
  if (count === 2 && index === THREE_INDEX) return t.compare.pairThree(existing.title, scenarios[0].name, scenarios[1].name)
  if (count === 2 && index === 2) return t.compare.minus(scenarios[1].name, scenarios[0].name)
  return t.compare.minusExisting(scenarios[index].name, existing.lower)
}
