// Le catalogue des boîtes, rangé comme la page les montre (maquette A, 16 novembre 2026).
//
// Deux blocs : « Votre projet » (les boîtes clés, données propres au projet d'urbanisme) et
// « Paramètres de référence » (les autres : littérature ou région, préremplis, en gris). Les bus
// et les trains sont cachés. Le classement vient de l'API (`key`, `hidden`), pas d'ici.

import { getCatalogueCatalogueGet } from './api/client'
import type { CatalogueEntry } from './api/models'
import type { Choice } from './api/models/choice'
import { errorTexts, type Lang } from './i18n/texts'

// L'ordre des sections de la page : celui de la V1 (`catalogue.V1_SECTIONS`), Infrastructures et
// Transports fusionnées (16 novembre 2026, `input_display.page_section`).
const SECTION_ORDER = [
  'Population', 'Construction', 'Infrastructures et transports', 'Espaces verts',
  'Production industrielle', 'Production agricole', 'Consommation',
  'Renouvellement', 'Déchets',
]

export interface Section {
  name: string
  entries: CatalogueEntry[]
}

export interface Blocks {
  project: Section[]
  reference: Section[]
  keyIdentifiers: ReadonlySet<string>
}

export async function loadCatalogue(signal?: AbortSignal): Promise<CatalogueEntry[]> {
  const response = await getCatalogueCatalogueGet({ signal })
  if (response.status !== 200) throw new Error(errorTexts().failed(errorTexts().what.catalogue, response.status))
  return response.data
}

// Les états d'entretien sont rangés à la fin de leur section.
const isMaintenanceCondition = (entry: CatalogueEntry) =>
  entry.identifier.endsWith('.maintenance_condition')

function sections(entries: CatalogueEntry[]): Section[] {
  return SECTION_ORDER.map((name) => {
    const inSection = entries.filter((entry) => entry.section === name)
    // Tri stable : l'ordre de l'API est conservé, sauf les états d'entretien, en dernier.
    const ordered = [
      ...inSection.filter((entry) => !isMaintenanceCondition(entry)),
      ...inSection.filter(isMaintenanceCondition),
    ]
    return { name, entries: ordered }
  }).filter((section) => section.entries.length > 0)
}

export function buildBlocks(catalogue: CatalogueEntry[]): Blocks {
  const visible = catalogue.filter((entry) => !entry.hidden)
  return {
    project: sections(visible.filter((entry) => entry.key)),
    reference: sections(visible.filter((entry) => !entry.key)),
    keyIdentifiers: new Set(catalogue.filter((entry) => entry.key).map((e) => e.identifier)),
  }
}

// Libellé, unité et choix d'une boîte dans la langue de la page (`label_en`, `unit_en` viennent de l'API).
export const entryLabel = (entry: CatalogueEntry, lang: Lang) =>
  lang === 'en' ? entry.label_en : entry.label
export const entryUnit = (entry: CatalogueEntry, lang: Lang) =>
  (lang === 'en' ? entry.unit_en : entry.unit) ?? ''
export const choiceLabel = (choice: Choice, lang: Lang) =>
  lang === 'en' ? choice.label_en : choice.label
