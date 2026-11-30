// La composition d'une comparaison, pour les colonnes empilées (figure de l'article de Sustainability
// 2024, 18 novembre 2026) : stocks et flux annuels par matière et par usage,
// flux de déchets par destination. Rien n'est recalculé ici : les répartitions viennent du moteur.

import type { ComparisonModel, DeltaModel } from './api/models'
import type { Measure } from './palette'
import type { Family } from './sankeyApi'

export interface Composition {
  name: string
  // Totaux (t et t/an) ; null : non calculable.
  totals: Record<Measure, number | null>
  stock: Partial<Record<Family, Record<string, number | null>>>
  flow: Partial<Record<Family, Record<string, number | null>>>
}

const side = (group: Record<string, DeltaModel>, which: 'base' | 'scenario') =>
  Object.fromEntries(Object.entries(group).map(([key, delta]) => [key, delta[which]]))

/** Les deux côtés d'une comparaison : l'existant (ou A) et le scénario. */
export function compositionsOfComparison(comparison: ComparisonModel): [Composition, Composition] {
  const make = (which: 'base' | 'scenario'): Composition => ({
    name: which === 'base' ? comparison.base_name : comparison.scenario_name,
    totals: { stock: comparison.stock_total[which], flow: comparison.flow_total[which] },
    stock: {
      material: side(comparison.stocks_by_material, which),
      origin: side(comparison.stocks_by_origin, which),
    },
    flow: {
      material: side(comparison.flows_by_material, which),
      origin: side(comparison.flows_by_origin, which),
      destination: side(comparison.waste_by_destination, which),
    },
  })
  return [make('base'), make('scenario')]
}
