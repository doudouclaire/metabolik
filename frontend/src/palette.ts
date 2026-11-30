// Les couleurs des diagrammes de la comparaison (19 novembre 2026), en phase
// avec le Sankey : bleu pour les matières, orange pour les usages, vert pour les déchets ; foncé
// pour les stocks, clair pour les flux.

import type { Family } from './sankeyApi'

export type Measure = 'stock' | 'flow'

export const FAMILY_COLOR: Record<Measure, Record<Family, string>> = {
  stock: { material: '#1f5a96', origin: '#b85a1b', destination: '#2e7d4f' },
  flow: { material: '#6fa8dc', origin: '#f2a65a', destination: '#7cc495' },
}
