// Les onglets au-dessus de l'établi (Existant, Scénario A, B, Comparer) et l'en-tête d'un scénario.
//
// Maquette validée le 16 novembre 2026 : un scénario est une copie de l'existant ; B part
// aussi de l'existant, jamais de A (S85).

import { LONG_TEXT, SHORT_TEXT } from '../limits'
import { useContext, useState } from 'react'
import { useLanguage } from '../i18n/LanguageContext'
import { DistrictContext, useExistingNames } from './DistrictContext'
import { useExport } from './ExportContext'
import { MAX_SCENARIOS, type Scenario } from '../study'

// 'existing' : l'existant ; un nombre : le scénario n° i (0 pour A) ; 'compare' : les écarts, ou les
// analyses de l'existant seul quand il n'y a pas de scénario.
export type Tab = 'existing' | 'compare' | number

export function ScenarioTabs({
  tab,
  scenarios,
  onSelect,
  onAdd,
  nextLetter,
  onPrint,
  printing,
}: {
  tab: Tab
  scenarios: Scenario[]
  onSelect: (tab: Tab) => void
  onAdd: () => void
  // La lettre que prendra le prochain scénario (la première libre).
  nextLetter: string
  // Le rapport PDF : permis ou non selon `exportRules.ts` ; `printing` : sa préparation est en cours.
  onPrint: () => void
  printing: boolean
}) {
  const { t } = useLanguage()
  const { allowed } = useExport()
  const existingName = useExistingNames().title
  const item = (target: Tab, label: string, extra = '') => (
    <button
      key={String(target)}
      type="button"
      role="tab"
      aria-selected={tab === target}
      className={tab === target ? `tab is-active ${extra}` : `tab ${extra}`}
      onClick={() => onSelect(target)}
    >
      {label}
    </button>
  )
  return (
    <div className="tabs" role="tablist" aria-label={t.tabs.ariaLabel}>
      {item('existing', existingName)}
      {scenarios.map((scenario, index) => item(index, scenario.name, 'tab-scenario'))}
      {scenarios.length < MAX_SCENARIOS && (
        <button type="button" className="tab tab-add" onClick={onAdd}>
          {t.tabs.add(nextLetter)}
        </button>
      )}
      <span className="tabs-spacer" />
      {/* Sans scénario : « Analyses » de l'existant seul (20 novembre 2026). */}
      {item('compare', scenarios.length > 0 ? t.tabs.compare : t.tabs.analysis)}
      <button
        type="button"
        className="tab tab-report"
        aria-disabled={!allowed || printing}
        aria-busy={printing}
        title={allowed ? t.report.buttonTitle : t.export.blocked}
        onClick={() => { if (allowed && !printing) onPrint() }}
      >
        {printing ? t.report.preparing : t.report.button}
      </button>
    </div>
  )
}

export function ScenarioHeader({
  scenario,
  letter,
  otherName,
  modifiedCount,
  note,
  onRename,
  onDescribe,
  onDelete,
}: {
  scenario: Scenario
  letter: string
  otherName: string | null
  modifiedCount: number
  note: string | null
  onRename: (name: string) => void
  onDescribe: (description: string) => void
  onDelete: () => void
}) {
  const { t } = useLanguage()
  const districtName = useContext(DistrictContext)
  const [text, setText] = useState(scenario.name)
  const trimmed = text.trim()
  // Le serveur exige un nom non vide et différent de celui de l'autre scénario.
  const problem =
    trimmed === '' ? t.scenarioHeader.nameEmpty
    : trimmed === otherName ? t.scenarioHeader.nameTaken
    : null

  return (
    <div className="scenario-header">
      <div className="scenario-title">
        <label htmlFor={`scenario-name-${letter}`}>{t.scenarioHeader.name}</label>
        <input
          id={`scenario-name-${letter}`}
          type="text"
          maxLength={SHORT_TEXT}
          value={text}
          aria-invalid={problem !== null}
          onChange={(event) => {
            setText(event.target.value)
            const next = event.target.value.trim()
            if (next !== '' && next !== otherName) onRename(next)
          }}
        />
        <button type="button" className="link-danger" onClick={onDelete}>
          {t.scenarioHeader.remove}
        </button>
      </div>
      {problem && <p className="box-note error" role="alert">{problem} {t.scenarioHeader.previousKept}</p>}
      <input
        type="text"
        className="scenario-description"
        maxLength={LONG_TEXT}
        aria-label={t.scenarioHeader.descriptionLabel(letter)}
        placeholder={t.scenarioHeader.descriptionPlaceholder}
        value={scenario.description ?? ''}
        onChange={(event) => onDescribe(event.target.value)}
      />
      <p className="muted">
        {districtName
          ? t.scenarioHeader.districtNote(scenario.name, districtName)
          : <>
              {t.scenarioHeader.startsFromExisting}{' '}
              {modifiedCount === 0 ? t.scenarioHeader.noneModified : t.scenarioHeader.boxesModified(modifiedCount)}{' '}
              {t.scenarioHeader.revertHint}
            </>}
      </p>
      {note && <p className="box-note" role="status">{note}</p>}
    </div>
  )
}
