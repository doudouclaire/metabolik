// L'onglet « Comparer », dans l'ordre arrêté le 19 novembre : les stocks (totaux, écarts,
// répartition), puis les flux (totaux, écarts, répartition), puis les Sankey.
//
// La page n'invente aucun écart : tout vient de `comparisons` (S84, S85). Existant → A, existant →
// B, puis A → B quand il y a deux scénarios ; avec deux scénarios, un quatrième choix montre les
// trois côte à côte (existant, A, B ; 18 novembre 2026).

import { useState, type ReactNode } from 'react'
import type { CatalogueEntry, ComparisonModel, DeltaModel } from '../api/models'
import type { ComparisonResult } from '../comparison'
import { entryLabel } from '../catalogue'
import { beforeText, formatTonnes, numberFormat, valueText } from '../format'
import { useLanguage } from '../i18n/LanguageContext'
import type { Texts } from '../i18n/fr'
import { compositionsOfComparison, type Composition } from '../composition'
import type { Family, GroupDisplay } from '../sankeyApi'
import type { Scenario } from '../study'
import { extraIndex, pairLabel, THREE_INDEX } from '../comparePairs'
import { useExistingNames } from './DistrictContext'
import { ColumnsChart } from './ColumnsChart'
import { DeltaBars, type BarRow } from './DeltaBars'
import { DeltaMatrix, IndicatorsTable, StockFlowMap, type Side } from './ThreeWay'
import { ZoomableSankey } from './ZoomableSankey'
import { FAMILY_COLOR, type Measure } from '../palette'

// Indices des dessins (existant, A, B) pour chaque comparaison, dans l'ordre de l'API.
function drawingPairs(count: number): [number, number][] {
  return count === 2 ? [[0, 1], [0, 2], [1, 2]] : [[0, 1]]
}

// Le serveur nomme le côté de référence « Existant » (`EXISTING_NAME`, comparison_format.py) : la page
// le dit dans sa langue. Un nom de scénario tapé par le visiteur ne change jamais.
const SERVER_EXISTING_NAME = 'Existant'
const sideName = (name: string, existing: string) => (name === SERVER_EXISTING_NAME ? existing : name)

const capital = (text: string) => text.charAt(0).toUpperCase() + text.slice(1)

function rowsOf(
  group: Record<string, DeltaModel>,
  names: Record<string, string> | undefined,
  capitalise: boolean,
): BarRow[] {
  return Object.entries(group).map(([key, delta]) => {
    const name = names?.[key] ?? key
    return { key, label: capitalise ? capital(name) : name, delta }
  })
}

function Card({ label, delta, kind, unit }: {
  label: string
  delta: DeltaModel
  kind: 'base' | 'scenario' | 'difference'
  unit: string
}) {
  const { t, lang } = useLanguage()
  const value = delta[kind]
  return (
    <div className="total">
      <dt>{label}</dt>
      {value === null ? (
        <dd className="not-computable">{t.results.notComputable}</dd>
      ) : (
        <dd>
          {kind === 'difference' && value > 0 && !formatTonnes(value, lang).startsWith('<') ? '+' : ''}
          {formatTonnes(value, lang)} <span className="unit">{unit}</span>
          {kind === 'difference' && delta.relative !== null && (
            <span className="unit"> ({numberFormat(lang, { maximumFractionDigits: 2, signDisplay: 'exceptZero' }).format(delta.relative * 100)} %)</span>
          )}
        </dd>
      )}
    </div>
  )
}

export function Changes({ comparison, entries, open = false, heading }: { comparison: ComparisonModel; entries: Map<string, CatalogueEntry>; open?: boolean; heading?: string }) {
  const { t, lang } = useLanguage()
  if (comparison.changes.length === 0) {
    return <p className="muted">{t.compare.noChanges}</p>
  }
  const list = (
    <ul>
      {comparison.changes.map((change) => {
        const entry = entries.get(change.identifier)
        return (
          <li key={change.identifier}>
            {entry ? entryLabel(entry, lang) : change.label} :{' '}
            {entry ? beforeText(entry, change.before ?? undefined, lang) : valueText(change.before, lang)}
            {' → '}
            {entry ? beforeText(entry, change.after, lang) : valueText(change.after, lang)}
          </li>
        )
      })}
    </ul>
  )
  // Rapport PDF : un intertitre comme « Stocks » et « Flux annuels », liste toujours ouverte.
  if (heading) {
    return (
      <section className="compare-section changes-section">
        <h2>{heading}</h2>
        {list}
      </section>
    )
  }
  return (
    <details className="changes" open={open || undefined}>
      <summary>
        {t.compare.changesSummary(comparison.changes.length, comparison.scenario_name)}
      </summary>
      {list}
    </details>
  )
}

// Les couleurs des trois (existant, A, B) sur la carte stock / flux : gris, puis deux couleurs du Sankey.
const SIDE_COLORS = ['#8a8f98', '#c4622d', '#5b8db8']
const unitOf = (measure: Measure, t: Texts) => (measure === 'stock' ? 't' : t.results.perYear)
const wordOf = (measure: Measure, t: Texts) => (measure === 'stock' ? t.compare.stock : t.compare.flow)

function Sankeys({ items, svgs, failures }: {
  items: { label: string; drawing: number }[]; svgs: (string | null)[]; failures: (string | null)[]
}) {
  const { t } = useLanguage()
  return (
    <section className="compare-section">
      <h2>{t.compare.sankey}</h2>
      <div className={`sankey-row count-${items.length}`}>
        {items.map(({ label, drawing }) => {
          const svg = svgs[drawing] ?? null
          return (
            <figure key={drawing} className="sankey-figure">
              <figcaption>{capital(label)}</figcaption>
              {svg
                ? <ZoomableSankey svg={svg} label={label} />
                : <p className="sankey-missing">{failures[drawing] ?? t.results.sankeyNotComputable}</p>}
            </figure>
          )
        })}
      </div>
    </section>
  )
}

export function Total({ label, value, unit }: { label: string; value: number | null; unit: string }) {
  const { t, lang } = useLanguage()
  return (
    <div className="total">
      <dt>{label}</dt>
      {value === null ? (
        <dd className="not-computable">{t.results.notComputable}</dd>
      ) : (
        <dd>{formatTonnes(value, lang)} <span className="unit">{unit}</span></dd>
      )}
    </div>
  )
}

// Les barres des écarts d'une mesure : par matière et par usage, et les déchets par destination (flux).
function MeasureBars({ comparison, measure, display }: { comparison: ComparisonModel; measure: Measure; display: GroupDisplay | null }) {
  const { t } = useLanguage()
  const groups: [Family, Record<string, DeltaModel>][] = measure === 'stock'
    ? [['material', comparison.stocks_by_material], ['origin', comparison.stocks_by_origin]]
    : [['material', comparison.flows_by_material], ['origin', comparison.flows_by_origin],
        ['destination', comparison.waste_by_destination]]
  return (
    <>
      <h3>{t.compare.deltas}</h3>
      <div className="bars">
        {groups.map(([family, group]) => (
          <DeltaBars key={family} title={t.compare.byFamily(t.compare.familyTitle[family])} unit={unitOf(measure, t)}
            color={FAMILY_COLOR[measure][family]}
            rows={rowsOf(group, display?.names[family], family === 'material')} />
        ))}
      </div>
    </>
  )
}

function Distribution({ items, measure, display }: { items: Composition[]; measure: Measure; display: GroupDisplay | null }) {
  const { t } = useLanguage()
  return (
    <>
      <h3>{t.compare.distribution}</h3>
      <div className="columns-row">
        {items.map((composition, i) => <ColumnsChart key={i} composition={composition} measure={measure} display={display} />)}
      </div>
    </>
  )
}

/**
 * Le contenu d'un bouton de l'onglet Comparer (écarts deux à deux, « Existant, A et B », analyses
 * complémentaires). Le rapport PDF l'affiche pour chaque bouton : `showSankeys` et `showChanges` à
 * faux évitent les doublons avec ses sections « Existant », « A » et « B ».
 */
export function ComparisonContent({
  result,
  selected,
  scenarios,
  display,
  entries,
  showSankeys = true,
  showChanges = true,
  measures = ['stock', 'flow'],
}: {
  result: ComparisonResult | null
  selected: number
  scenarios: Scenario[]
  display: GroupDisplay | null
  entries: Map<string, CatalogueEntry>
  showSankeys?: boolean
  showChanges?: boolean
  // Écarts deux à deux : les mesures montrées (le rapport met les stocks et les flux sur deux pages).
  measures?: Measure[]
}): ReactNode {
  const { t } = useLanguage()
  const existing = useExistingNames()
  const count = scenarios.length
  const extra = selected === extraIndex(count)
  const three = count === 2 && selected === THREE_INDEX
  const comparison = result?.comparisons[three ? 0 : selected]

  let content: ReactNode
  if (result?.error) {
    content = (
      <p className="error" role="alert">
        {t.compare.failed(result.error)}
      </p>
    )
  } else if (result?.impossible) {
    content = <p className="sankey-missing">{t.compare.impossible} {result.message ?? t.results.districtNotComputable}</p>
  } else if (extra) {
    // Analyses complémentaires : l'existant et chaque scénario, d'après leurs propres calculs ; elles
    // ne demandent aucun écart, donc marchent aussi sans scénario.
    if (!result || result.totals.length < count + 1) {
      content = <p className="muted">{t.results.calculating}</p>
    } else {
      const sides: Side[] = [
        { name: capital(existing.title), color: SIDE_COLORS[0] },
        ...scenarios.map((s, i) => ({ name: capital(s.name), color: SIDE_COLORS[i + 1] })),
      ]
      const totals = result.totals.slice(0, count + 1)
      content = (
        <>
          {result.comparisons.slice(0, count).some((c) => c.base_balance_closed === false || c.scenario_balance_closed === false) && (
            <p className="error" role="alert">{t.compare.balanceOne}</p>
          )}
          <section className="compare-section">
            <div className="three-row">
              <IndicatorsTable sides={sides} indicators={result.indicators} />
              <StockFlowMap sides={sides} stocks={totals.map((x) => x.stock)} flows={totals.map((x) => x.flow)} />
            </div>
          </section>
        </>
      )
    }
  } else if (!comparison || (three && !result?.comparisons[1])) {
    content = <p className="muted">{t.results.calculating}</p>
  } else if (three) {
    // Existant puis chaque scénario, chacun calculé depuis l'existant (S85).
    const toScenarios = result!.comparisons.slice(0, count)
    const sides: Side[] = [
      { name: capital(existing.title), color: SIDE_COLORS[0] },
      ...toScenarios.map((c, i) => ({ name: capital(c.scenario_name), color: SIDE_COLORS[i + 1] })),
    ]
    const totals = (measure: Measure) => {
      const pick = (c: ComparisonModel) => (measure === 'stock' ? c.stock_total : c.flow_total)
      return [pick(comparison).base, ...toScenarios.map((c) => pick(c).scenario)]
    }
    content = (
      <>
        {toScenarios.some((c) => c.base_balance_closed === false || c.scenario_balance_closed === false) && (
          <p className="error" role="alert">{t.compare.balanceOne}</p>
        )}
        <section className="compare-section">
          <DeltaMatrix comparisons={result!.comparisons} display={display} />
        </section>
        <section className="compare-section">
          <h2>{t.compare.totals}</h2>
          {(['stock', 'flow'] as const).map((measure) => (
            <dl key={measure} className="totals">
              {sides.map((side, i) => (
                <Total key={side.name} label={`${wordOf(measure, t)} · ${side.name}`} value={totals(measure)[i]} unit={unitOf(measure, t)} />
              ))}
            </dl>
          ))}
        </section>
        {showSankeys && (
          <Sankeys
            svgs={result!.svgs}
            failures={result!.drawingFailures}
            items={sides.map((side, i) => ({ label: side.name, drawing: i }))}
          />
        )}
        {showChanges && toScenarios.map((c) => <Changes key={c.scenario_name} comparison={c} entries={entries} />)}
      </>
    )
  } else {
    const [left, right] = drawingPairs(count)[selected]
    const items = compositionsOfComparison(comparison).map((c) => ({ ...c, name: sideName(c.name, existing.title) }))
    content = (
      <>
        {measures.includes('stock') && comparison.scenario_description && <p className="muted">{comparison.scenario_description}</p>}
        {measures.includes('stock') && (comparison.base_balance_closed === false || comparison.scenario_balance_closed === false) && (
          <p className="error" role="alert">{t.compare.balanceSide}</p>
        )}
        {measures.map((measure) => {
          const total = measure === 'stock' ? comparison.stock_total : comparison.flow_total
          return (
            <section key={measure} className="compare-section">
              <h2>{measure === 'stock' ? t.compare.stocks : t.compare.annualFlows}</h2>
              <dl className="totals">
                <Card label={`${wordOf(measure, t)} · ${sideName(comparison.base_name, existing.title)}`} delta={total} kind="base" unit={unitOf(measure, t)} />
                <Card label={`${wordOf(measure, t)} · ${comparison.scenario_name}`} delta={total} kind="scenario" unit={unitOf(measure, t)} />
                <Card label={`${wordOf(measure, t)} · ${t.compare.difference}`} delta={total} kind="difference" unit={unitOf(measure, t)} />
              </dl>
              <MeasureBars comparison={comparison} measure={measure} display={display} />
              <Distribution items={items} measure={measure} display={display} />
            </section>
          )
        })}
        {showSankeys && (
          <Sankeys
            svgs={result!.svgs}
            failures={result!.drawingFailures}
            items={[{ label: sideName(comparison.base_name, existing.title), drawing: left }, { label: comparison.scenario_name, drawing: right }]}
          />
        )}
        {showChanges && <Changes comparison={comparison} entries={entries} />}
      </>
    )
  }
  return content
}

export function ComparePanel({
  result,
  loading,
  scenarios,
  display,
  entries,
}: {
  result: ComparisonResult | null
  loading: boolean
  scenarios: Scenario[]
  display: GroupDisplay | null
  entries: Map<string, CatalogueEntry>
}) {
  const { t } = useLanguage()
  const existing = useExistingNames()
  const count = scenarios.length
  const [pair, setPair] = useState(0)

  const pairCount = extraIndex(count) + 1
  const selected = Math.min(pair, pairCount - 1)

  return (
    <section className={loading ? 'compare is-loading' : 'compare'} aria-busy={loading}>
      {count === 0 && <h2>{t.compare.extra}</h2>}
      {count > 0 && <div className="compare-controls">
        <span className="muted">{t.compare.compareColon}</span>
        {Array.from({ length: pairCount }, (_, index) => (
          <button
            key={index}
            type="button"
            className={index === selected ? 'chip is-active' : 'chip'}
            aria-pressed={index === selected}
            onClick={() => setPair(index)}
          >
            {pairLabel(count, index, scenarios, t, existing)}
          </button>
        ))}
      </div>}
      <ComparisonContent result={result} selected={selected} scenarios={scenarios} display={display} entries={entries} />
    </section>
  )
}
