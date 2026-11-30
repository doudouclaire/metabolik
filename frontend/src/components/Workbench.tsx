// L'établi (maquette A) : les boîtes à gauche, le Sankey à droite ; au-dessus, les onglets
// Existant / Scénario A / Scénario B / Comparer (16 novembre 2026).
//
// L'existant et les scénarios sont tenus à part. Un scénario est calculé comme un quartier
// ordinaire (existant + ses modifications) : mêmes boîtes manquantes, mêmes messages. L'onglet
// « Comparer » envoie l'étude complète et affiche les écarts du moteur.

import { useEffect, useMemo, useRef, useState } from 'react'
import type { CatalogueEntry, ValueModel } from '../api/models'
import { buildBlocks } from '../catalogue'
import { useComparison } from '../comparison'
import { useLanguage } from '../i18n/LanguageContext'
import { fetchGroupDisplay, type GroupDisplay } from '../sankeyApi'
import {
  SCENARIO_LETTERS, emptyStudy, fullStudy, loadExample, newScenario, nextScenarioLetter, scenarioStudy,
  districtAsScenario, scenarioValues, withScenarioChange, withValue, withoutScenarioChange,
  type ExampleList, type Scenario, type Study,
} from '../study'
import { useComputation } from '../useComputation'
import { useDebounced } from '../useDebounced'
import { ComparePanel } from './ComparePanel'
import { InputSection } from './InputSection'
import type { ScenarioView } from './InputBox'
import { SankeyPanel } from './SankeyPanel'
import { exportAllowed, type Origin } from '../exportRules'
import { slug } from '../slug'
import { ExportContext } from './ExportContext'
import { DistrictContext, ExistingNameContext } from './DistrictContext'
import { Report } from './Report'
import { fitReportPages } from '../reportFit'
import { ScenarioHeader, ScenarioTabs, type Tab } from './ScenarioBar'

const EMPTY = '__empty__'
const NO_MISSING: ReadonlySet<string> = new Set()
const NO_CHANGES: ReadonlySet<string> = new Set()
// Recalcul automatique : une demi-seconde après la dernière frappe.
const RECALCULATION_DELAY_MS = 500

// L'existant ne porte jamais de scénarios : la page les tient à part.
const withoutScenarios = (study: Study): Study => ({ ...study, scenarios: [] })

export function Workbench({
  catalogue,
  list,
  homeStudy,
}: {
  catalogue: CatalogueEntry[]
  list: ExampleList
  homeStudy: Study
}) {
  const { t, lang } = useLanguage()
  const blocks = buildBlocks(catalogue)
  const entries = useMemo(
    () => new Map(catalogue.map((entry) => [entry.identifier, entry])),
    [catalogue],
  )
  const [base, setBase] = useState<Study>(() => withoutScenarios(homeStudy))
  const [scenarios, setScenarios] = useState<Scenario[]>(() => homeStudy.scenarios ?? [])
  const [tab, setTab] = useState<Tab>('existing')
  const [picked, setPicked] = useState(list.homeCode)
  const [message, setMessage] = useState<string | null>(null)
  const [scenarioNote, setScenarioNote] = useState<string | null>(null)
  // Change à chaque nouveau quartier chargé (ou retour à l'existant) : les boîtes repartent de leurs valeurs.
  const [resetKey, setResetKey] = useState(0)
  const [display, setDisplay] = useState<GroupDisplay | null>(null)
  // D'où part l'étude : un exemple (export interdit, `exportRules.ts`) ou un quartier vide. Les valeurs
  // de départ servent au rapport, qui cite les paramètres de référence que le visiteur a modifiés.
  // Vrai quand l'étude est la comparaison directe de deux quartiers : le second est un « scénario » du premier.
  const [districtMode, setDistrictMode] = useState(false)
  const [origin, setOrigin] = useState<Origin>('example')
  const [originValues, setOriginValues] = useState<Record<string, ValueModel>>(() => homeStudy.inputs.values)

  const scenarioIndex = typeof tab === 'number' ? tab : null
  const scenario = scenarioIndex === null ? null : (scenarios[scenarioIndex] ?? null)

  // L'étude que montre l'onglet : l'existant, ou le scénario vu comme un quartier.
  const viewStudy = useMemo(
    () => (scenario ? scenarioStudy(base, scenario, districtMode ? scenario.name : undefined) : base),
    [base, scenario, districtMode],
  )
  const result = useComputation(useDebounced(viewStudy, RECALCULATION_DELAY_MS, tab), lang)
  // Tant que le résultat affiché n'est pas celui de l'onglet en cours, un calcul est en route.
  const loading = result?.forStudy !== viewStudy || result?.forLang !== lang

  // La comparaison n'est calculée que sur son onglet.
  const compareStudy = useMemo(
    () => (tab === 'compare' ? fullStudy(base, scenarios) : null),
    [tab, base, scenarios],
  )
  const comparison = useComparison(useDebounced(compareStudy, RECALCULATION_DELAY_MS, tab), lang, districtMode)
  const comparing = comparison?.forStudy !== compareStudy || (compareStudy !== null && comparison?.forLang !== lang)

  // Couleurs et noms des barres (dans la langue de la page) : lus une fois sur l'API. En cas d'échec, les barres
  // restent grises et gardent les codes, sans bloquer la page.
  useEffect(() => {
    const controller = new AbortController()
    fetchGroupDisplay(lang, controller.signal).then(setDisplay, () => {})
    return () => controller.abort()
  }, [lang])

  // Vos scénarios seront effacés : demandé avant tout changement de quartier.
  function confirmClearScenarios(): boolean {
    if (scenarios.length === 0) return true
    return window.confirm(t.workbench.clearScenariosConfirm)
  }

  function resetToExisting() {
    setScenarios([])
    setTab('existing')
    setScenarioNote(null)
    setResetKey((key) => key + 1)
  }

  // Un seul chargement de quartier à la fois : un nouveau choix annule le précédent, pour qu'une
  // réponse lente n'écrase jamais un choix plus récent (audit du 24 novembre 2026, point 4).
  const pendingLoad = useRef<AbortController | null>(null)
  function startLoading(): AbortSignal {
    pendingLoad.current?.abort()
    pendingLoad.current = new AbortController()
    return pendingLoad.current.signal
  }
  useEffect(() => () => pendingLoad.current?.abort(), [])

  async function pick(code: string) {
    // Revenir au quartier affiché annule un chargement en cours vers un autre.
    if (code === picked) {
      pendingLoad.current?.abort()
      return
    }
    if (!confirmClearScenarios()) return
    setMessage(null)
    const signal = startLoading()
    try {
      const loaded = await loadExample(code, signal)
      if (signal.aborted) return
      setBase(withoutScenarios(loaded))
      resetToExisting()
      setScenarios(loaded.scenarios ?? [])
      setOrigin('example')
      setOriginValues(loaded.inputs.values)
      setDistrictMode(false)
      setPicked(code)
    } catch (error) {
      if (signal.aborted) return
      setMessage(error instanceof Error ? error.message : String(error))
    }
  }

  function startEmpty() {
    if (!confirmClearScenarios()) return
    setMessage(null)
    startLoading()
    const empty = emptyStudy(homeStudy, blocks.keyIdentifiers, t.workbench.newDistrict)
    setBase(empty)
    resetToExisting()
    setOrigin('empty')
    setOriginValues(empty.inputs.values)
    setDistrictMode(false)
    setPicked(EMPTY)
  }

  // Les deux quartiers réels que l'API sert : le quartier d'accueil et un autre.
  const realExamples = list.examples.filter((example) => example.real)
  const otherExample = realExamples.find((example) => example.code !== list.homeCode)
  const homeExample = realExamples.find((example) => example.code === list.homeCode)

  async function compareDistricts() {
    if (!homeExample || !otherExample || !confirmClearScenarios()) return
    setMessage(null)
    const signal = startLoading()
    try {
      const [home, other] = await Promise.all([loadExample(homeExample.code, signal), loadExample(otherExample.code, signal)])
      if (signal.aborted) return
      const scenario = districtAsScenario(
        withoutScenarios(home), withoutScenarios(other), otherExample.name,
        t.workbench.districtJustification(otherExample.name),
      )
      setBase(withoutScenarios(home))
      resetToExisting()
      setScenarios([scenario])
      setOrigin('example')
      setOriginValues(home.inputs.values)
      setDistrictMode(true)
      setPicked(homeExample.code)
      setTab('compare')
    } catch (error) {
      if (signal.aborted) return
      setMessage(error instanceof Error ? error.message : String(error))
    }
  }

  function change(identifier: string, value: ValueModel | null) {
    if (scenarioIndex === null) {
      setBase((current) => withValue(current, identifier, value))
      return
    }
    const baseValue = base.inputs.values[identifier]
    // Un scénario ne sait pas retirer une valeur de l'existant : une boîte vidée garde sa valeur
    // précédente, et la page le dit au lieu de faire comme si de rien n'était.
    if (value === null && baseValue) {
      setScenarioNote(t.workbench.emptiedBoxNote)
      return
    }
    setScenarioNote(null)
    setScenarios((current) =>
      current.map((s, i) =>
        i === scenarioIndex
          ? withScenarioChange(s, identifier, value, baseValue, t.tabs.autoJustification(SCENARIO_LETTERS[i]))
          : s,
      ),
    )
  }

  function updateScenario(index: number, update: (s: Scenario) => Scenario) {
    setScenarios((current) => current.map((s, i) => (i === index ? update(s) : s)))
  }

  function addScenario() {
    setScenarios((current) => [...current, newScenario(t.tabs.scenarioName(nextScenarioLetter(current)))])
    setScenarioNote(null)
    setTab(scenarios.length)
  }

  function deleteScenario(index: number) {
    if (!window.confirm(t.workbench.deleteConfirm(scenarios[index].name))) return
    setScenarios((current) => current.filter((_, i) => i !== index))
    setScenarioNote(null)
    setTab('existing')
  }

  const values = scenario ? scenarioValues(base, scenario) : base.inputs.values
  const missing = result?.missing ?? NO_MISSING
  const scenarioView: ScenarioView | undefined =
    scenario && scenarioIndex !== null
      ? {
          base: base.inputs.values,
          modified: new Set((scenario.changes ?? []).map((c) => c.identifier)),
          revert: (identifier) => {
            updateScenario(scenarioIndex, (s) => withoutScenarioChange(s, identifier))
            setResetKey((key) => key + 1)
          },
        }
      : undefined
  // Les boîtes repartent de leurs valeurs quand on change de quartier, de scénario ou d'onglet.
  const boxesKey = (resetKey * 4 + (scenarioIndex === null ? 0 : scenarioIndex + 1)) * 2 + (lang === 'en' ? 1 : 0)
  const modified = scenarioView?.modified ?? NO_CHANGES
  const otherName =
    scenarioIndex === null ? null : (scenarios[1 - scenarioIndex]?.name ?? null)

  // Rapport PDF : monté seulement le temps de l'impression. Son calcul (existant, scénarios, écarts,
  // Sankey) part au clic et n'attend pas la frappe : c'est un autre appel que celui de l'onglet.
  const [printing, setPrinting] = useState(false)
  const reportRef = useRef<HTMLDivElement>(null)
  const reportStudy = useMemo(() => (printing ? fullStudy(base, scenarios) : null), [printing, base, scenarios])
  const reportResult = useComparison(reportStudy, lang, districtMode)
  const reportReady = reportStudy !== null && reportResult?.forStudy === reportStudy && reportResult?.forLang === lang
  const fileTitle = slug(base.title || t.workbench.defaultTitle) || 'etude'
  const reportName = t.report.fileName

  useEffect(() => {
    if (!printing || !reportReady) return
    let cancelled = false
    const previousTitle = document.title
    const finish = () => {
      document.title = previousTitle
      setPrinting(false)
    }
    void (async () => {
      // Les dessins du serveur doivent être chargés avant d'ouvrir la fenêtre d'impression.
      const images = [...(reportRef.current?.querySelectorAll('img') ?? [])]
      await Promise.all(images.map((image) => image.decode().catch(() => undefined)))
      await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)))
      if (cancelled || !reportRef.current) return
      // Chaque page réduite pour tenir sur sa feuille A4 (`reportFit.ts`).
      fitReportPages(reportRef.current)
      // Le navigateur propose le titre de la page comme nom du fichier PDF.
      document.title = `${t.banner.title}-${reportName}-${fileTitle}-${new Date().toISOString().slice(0, 10)}`
      window.addEventListener('afterprint', finish, { once: true })
      window.print()
    })()
    return () => { cancelled = true }
  }, [printing, reportReady, reportName, fileTitle, t.banner.title])

  const exportValue = useMemo(
    () => ({ allowed: exportAllowed(origin), titleSlug: slug(base.title || t.workbench.defaultTitle) || 'etude' }),
    [origin, base.title, t.workbench.defaultTitle],
  )

  return (
    <ExportContext.Provider value={exportValue}>
      <DistrictContext.Provider value={districtMode ? (homeExample?.name ?? null) : null}>
      <ExistingNameContext.Provider value={base.title?.trim() || null}>
      <ScenarioTabs
        tab={tab}
        scenarios={scenarios}
        onSelect={(next) => { setScenarioNote(null); setTab(next) }}
        onAdd={addScenario}
        nextLetter={nextScenarioLetter(scenarios)}
        onPrint={() => setPrinting(true)}
        printing={printing}
      />
      {tab === 'compare' ? (
        <main className="compare-page">
          <ComparePanel
            result={comparison}
            loading={comparing}
            scenarios={scenarios}
            display={display}
            entries={entries}
          />
        </main>
      ) : (
        <div className={scenario ? 'workbench is-scenario' : 'workbench'}>
          <aside className="inputs">
            {scenario && scenarioIndex !== null ? (
              <ScenarioHeader
                key={scenarioIndex}
                scenario={scenario}
                letter={SCENARIO_LETTERS[scenarioIndex]}
                otherName={otherName}
                modifiedCount={modified.size}
                note={scenarioNote}
                onRename={(name) => updateScenario(scenarioIndex, (s) => ({ ...s, name }))}
                onDescribe={(description) => updateScenario(scenarioIndex, (s) => ({ ...s, description }))}
                onDelete={() => deleteScenario(scenarioIndex)}
              />
            ) : (
              <div className="chooser">
                <label htmlFor="district">{t.workbench.district}</label>
                <select id="district" value={picked} onChange={(e) => void pick(e.target.value)}>
                  {picked === EMPTY && <option value={EMPTY}>{t.workbench.newDistrict}</option>}
                  {/* Les quartiers réels : Noisy-Champs (accueil) et République ; les quartiers d'essai restent cachés. */}
                  {list.examples.filter((example) => example.real).map((example) => (
                    <option key={example.code} value={example.code}>
                      {example.name}
                    </option>
                  ))}
                </select>
                <div className="district-name">
                  <label htmlFor="district-name">{t.workbench.districtName}</label>
                  <input
                    id="district-name"
                    type="text"
                    value={base.title ?? ''}
                    maxLength={80}
                    placeholder={t.workbench.defaultTitle}
                    onChange={(e) => {
                      const title = e.target.value
                      setBase((current) => ({ ...current, title }))
                    }}
                  />
                </div>
                <button type="button" onClick={startEmpty}>
                  {t.workbench.startEmpty}
                </button>
                {homeExample && otherExample && (
                  <button type="button" onClick={() => void compareDistricts()}>
                    {t.workbench.compareDistricts(homeExample.name, otherExample.name)}
                  </button>
                )}
                {message && (
                  <p className="error" role="alert">
                    {message}
                  </p>
                )}
              </div>
            )}

            <h2 className="block-title">{t.workbench.yourProject}</h2>
            {/* Toutes les rubriques sont fermées à l'arrivée (27 novembre 2026). */}
            {blocks.project.map((section) => (
              <InputSection
                key={section.name}
                section={section}
                values={values}
                resetKey={boxesKey}
                onChange={change}
                missing={missing}
                scenario={scenarioView}
              />
            ))}

            <h2 className="block-title reference">{t.workbench.referenceParams}</h2>
            <p className="muted">{t.workbench.referenceNote}</p>
            <div className="reference-sections">
              {blocks.reference.map((section) => (
                <InputSection
                  key={section.name}
                  section={section}
                  values={values}
                  resetKey={boxesKey}
                  onChange={change}
                  missing={missing}
                  scenario={scenarioView}
                />
              ))}
            </div>
          </aside>

          <main className="results-column">
            <SankeyPanel result={result} loading={loading} title={viewStudy.title || t.workbench.defaultTitle} />
          </main>
        </div>
      )}
      {printing && (
        <div ref={reportRef} className="print-only">
          <Report
            base={base} scenarios={scenarios} blocks={blocks} originValues={originValues}
            entries={entries} display={display} result={reportReady ? reportResult : null}
          />
        </div>
      )}
      </ExistingNameContext.Provider>
      </DistrictContext.Provider>
    </ExportContext.Provider>
  )
}
