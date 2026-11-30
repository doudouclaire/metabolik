// « Non applicable » (S94, 20 novembre 2026) : les parts de matériaux, le
// renouvellement et l'état d'entretien d'un usage qui n'a aucun bâtiment, c'est-à-dire dont toutes
// les surfaces sont des zéros explicites. L'API dit quelles surfaces comptent (`applies_to_areas`)
// et écarte ces boîtes du calcul ; la page les grise sans effacer leur valeur (elle revient si
// l'usage revient).

import type { CatalogueEntry, ValueModel } from './api/models'

export function isNotApplicable(entry: CatalogueEntry, values: Record<string, ValueModel>): boolean {
  const areas = entry.applies_to_areas ?? []
  return areas.length > 0 && areas.every((area) => values[area]?.status === 'explicit_zero')
}
