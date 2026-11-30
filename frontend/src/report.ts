// Les lignes du rapport PDF (« Votre quartier » et paramètres de référence modifiés). Rien n'est
// calculé : on met en mots ce que le visiteur a saisi, avec les mêmes fonctions que les boîtes
// (`beforeText`).

import type { CatalogueEntry, ValueModel } from './api/models'
import type { Section } from './catalogue'
import { entryLabel } from './catalogue'
import { beforeText } from './format'
import type { Lang } from './i18n/texts'
import { TEXTS } from './i18n/texts'
import { isNotApplicable } from './notApplicable'
import { sameValue } from './study'

export interface InputRow {
  label: string
  value: string
  source: string
}

export interface InputGroup {
  name: string
  rows: InputRow[]
}

export interface ChangedRow {
  label: string
  before: string
  after: string
}

// Une boîte préremplie par le moteur et jamais touchée n'a pas de valeur dans l'étude : elle ne
// serait pas « non renseignée », elle prend la valeur du moteur. Le rapport ne la cite pas.
const hasNoOwnValue = (entry: CatalogueEntry, value: ValueModel | undefined) =>
  entry.engine_value != null && !value

/** « Votre quartier » : une ligne par boîte, rangée par section. */
export function keyInputGroups(
  sections: Section[],
  values: Record<string, ValueModel>,
  lang: Lang,
): InputGroup[] {
  const t = TEXTS[lang]
  return sections.map((section) => ({
    name: t.sections.names[section.name] ?? section.name,
    rows: section.entries
      .filter((entry) => !hasNoOwnValue(entry, values[entry.identifier]))
      .map((entry) => {
        const value = values[entry.identifier]
        // Usage sans bâtiment : la valeur restée d'avant ne compte pas (S94), on ne l'écrit pas.
        if (isNotApplicable(entry, values)) {
          return { label: entryLabel(entry, lang), value: t.inputBox.notApplicable, source: '' }
        }
        const text = beforeText(entry, value, lang)
        return {
          label: entryLabel(entry, lang),
          value: value?.status === 'estimated' ? `${text} (${t.inputBox.estimated})` : text,
          source: value?.source ?? '',
        }
      }),
  })).filter((group) => group.rows.length > 0)
}

/** Les paramètres de référence que le visiteur a changés depuis le départ : avant → après. */
export function modifiedReferenceRows(
  sections: Section[],
  values: Record<string, ValueModel>,
  originValues: Record<string, ValueModel>,
  lang: Lang,
): ChangedRow[] {
  return sections.flatMap((section) =>
    section.entries
      .filter((entry) => !sameValue(values[entry.identifier], originValues[entry.identifier]))
      .map((entry) => ({
        label: entryLabel(entry, lang),
        before: beforeText(entry, originValues[entry.identifier], lang),
        after: beforeText(entry, values[entry.identifier], lang),
      })),
  )
}
