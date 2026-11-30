// Une section de boîtes, repliable (un titre, le nombre de boîtes, les boîtes).

import type { Section } from '../catalogue'
import type { ValueModel } from '../api/models'
import { useLanguage } from '../i18n/LanguageContext'
import { isNotApplicable } from '../notApplicable'
import { InputBox, type ScenarioView } from './InputBox'

export function InputSection({
  section,
  values,
  resetKey,
  onChange,
  missing,
  scenario,
}: {
  section: Section
  values: Record<string, ValueModel>
  // Change quand on charge un autre quartier : les boîtes repartent de ses valeurs.
  resetKey: number
  onChange: (identifier: string, value: ValueModel | null) => void
  // Les boîtes que le serveur dit manquantes ou inconnues.
  missing: ReadonlySet<string>
  // Présent seulement dans un scénario.
  scenario?: ScenarioView
}) {
  const { t } = useLanguage()
  const modifiedCount = scenario
    ? section.entries.filter((entry) => scenario.modified.has(entry.identifier)).length
    : 0
  return (
    <details className="section">
      <summary>
        {t.sections.names[section.name] ?? section.name}
        <span className="count">
          {modifiedCount > 0 && (
            <span className="count-modified">
              {t.sections.modified(modifiedCount)} ·{' '}
            </span>
          )}
          {section.entries.length}
        </span>
      </summary>
      <ul className="boxes">
        {section.entries.map((entry) => (
          <InputBox
            key={`${resetKey}:${entry.identifier}`}
            entry={entry}
            value={values[entry.identifier]}
            onChange={onChange}
            missing={missing.has(entry.identifier)}
            notApplicable={isNotApplicable(entry, values)}
            scenario={scenario}
          />
        ))}
      </ul>
    </details>
  )
}
