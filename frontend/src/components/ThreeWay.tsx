// Les « analyses complémentaires » de l'onglet Comparer (19 novembre 2026), qui
// montrent ce que les comparaisons deux à deux ne montrent pas, avec un ou deux scénarios.
//   1. un tableau d'indicateurs de circularité, calculés par l'API (`scientific/indicators.py`) ;
//   2. une carte stock / flux : les trois sur un même plan, avec des lignes de renouvellement égal ;
//   3. une matrice des écarts en % : les trois comparaisons d'un seul coup d'œil.
// Rien n'est calculé ici, sauf la mise à l'échelle des dessins.

import { niceMax, tickText } from '../chartAxis'
import { numberFormat } from '../format'
import { useLanguage } from '../i18n/LanguageContext'
import { useExistingNames } from './DistrictContext'
import type { Texts } from '../i18n/fr'
import { TEXTS, type Lang } from '../i18n/texts'
import type { ComparisonModel, DeltaModel, IndicatorsModel } from '../api/models'
import { FAMILY_COLOR, type Measure } from '../palette'
import type { Family, GroupDisplay } from '../sankeyApi'

export interface Side { name: string; color: string }

const capital = (text: string) => text.charAt(0).toUpperCase() + text.slice(1)

// --- Option 1 : indicateurs de circularité ---

function indicatorRows(t: Texts['threeWay'], lang: Lang): { key: keyof IndicatorsModel; label: string; format: (v: number) => string; note: string }[] {
  const percent = numberFormat(lang, { style: 'percent', maximumFractionDigits: 1 })
  const decimal = numberFormat(lang, { maximumFractionDigits: 1 })
  return [
    { key: 'renewal_rate', label: t.renewal.label, note: t.renewal.note, format: (v) => t.renewal.value(percent.format(v)) },
    { key: 'apparent_lifetime_years', label: t.lifetime.label, note: t.lifetime.note, format: (v) => t.lifetime.value(decimal.format(v)) },
    { key: 'recycled_share', label: t.recycled.label, note: t.recycled.note, format: (v) => percent.format(v) },
    { key: 'composted_share', label: t.composted.label, note: t.composted.note, format: (v) => percent.format(v) },
    { key: 'stock_per_resident_t', label: t.stockPerResident.label, note: t.stockPerResident.note, format: (v) => `${decimal.format(v)} t` },
    { key: 'flow_per_resident_t', label: t.flowPerResident.label, note: t.flowPerResident.note, format: (v) => `${decimal.format(v)} ${TEXTS[lang].results.perYear}` },
  ]
}

export function IndicatorsTable({ sides, indicators }: { sides: Side[]; indicators: (IndicatorsModel | null)[] }) {
  const { t, lang } = useLanguage()
  const ROWS = indicatorRows(t.threeWay, lang)
  return (
    <section className="three-option">
      <h3>{t.threeWay.indicatorsTitle}</h3>
      <table className="indicators">
        <thead>
          <tr><th>{t.threeWay.indicatorColumn}</th>{sides.map((s) => <th key={s.name}>{s.name}</th>)}</tr>
        </thead>
        <tbody>
          {ROWS.map((row) => (
            <tr key={row.key}>
              <td>{row.label} <span className="unit">({row.note})</span></td>
              {sides.map((s, i) => {
                const value = indicators[i]?.[row.key] ?? null
                return <td key={s.name}>{value === null ? <span className="not-computable">{t.results.notComputable}</span> : row.format(value)}</td>
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  )
}

// --- Indices de renouvellement (carte stock / flux, renommée le 19 novembre) ---

const MAP_W = 640
const MAP_H = 300
const M = { left: 60, right: 72, top: 14, bottom: 46 }
// Les taux de renouvellement tracés, de 0,5 % à 10 % par an.
const RATES_FINE = [0.005, 0.01, 0.015, 0.02, 0.025, 0.03, 0.035, 0.04, 0.05, 0.06, 0.08, 0.1]

// Une forme par quartier (rond, carré, triangle), en plus de la couleur : deux points proches ou
// superposés restent reconnaissables. Contour blanc et légère transparence : on voit le point caché.
type Shape = 'circle' | 'square' | 'triangle'
const SHAPES: Shape[] = ['circle', 'square', 'triangle']

function Marker({ shape, x, y, size, color }: { shape: Shape; x: number; y: number; size: number; color: string }) {
  const common = { fill: color, fillOpacity: 0.85, stroke: '#fff', strokeWidth: 1.5 }
  if (shape === 'square') return <rect x={x - size} y={y - size} width={2 * size} height={2 * size} {...common} />
  if (shape === 'triangle') {
    const h = size * 1.2
    return <polygon points={`${x},${y - h} ${x + h},${y + h * 0.8} ${x - h},${y + h * 0.8}`} {...common} />
  }
  return <circle cx={x} cy={y} r={size} {...common} />
}

// Un intervalle d'axe autour des valeurs, bordé de valeurs rondes, avec quatre pas égaux.
function range(values: number[]): [number, number] {
  const lo = Math.min(...values)
  const hi = Math.max(...values)
  const pad = Math.max((hi - lo) * 0.35, hi * 0.05, 1)
  const step = niceMax((hi - lo + 2 * pad) / 4)
  const start = Math.max(0, Math.floor((lo - pad) / step) * step)
  return [start, start + 4 * step]
}

export function StockFlowMap({ sides, stocks, flows }: { sides: Side[]; stocks: (number | null)[]; flows: (number | null)[] }) {
  const { t, lang } = useLanguage()
  const percent = numberFormat(lang, { style: 'percent', maximumFractionDigits: 1 })
  const known = sides.map((s, i) => ({ ...s, shape: SHAPES[i % SHAPES.length], stock: stocks[i], flow: flows[i] }))
    .filter((p): p is Side & { shape: Shape; stock: number; flow: number } => p.stock !== null && p.flow !== null)
  const [x0, x1] = known.length ? range(known.map((p) => p.stock)) : [0, 1]
  const [y0, y1] = known.length ? range(known.map((p) => p.flow)) : [0, 1]
  const plotW = MAP_W - M.left - M.right
  const plotH = MAP_H - M.top - M.bottom
  const X = (v: number) => M.left + ((v - x0) / (x1 - x0)) * plotW
  const Y = (v: number) => M.top + plotH - ((v - y0) / (y1 - y0)) * plotH
  // Les lignes de renouvellement égal (flux = taux × stock), coupées au bord du cadre.
  const segments = RATES_FINE.flatMap((r) => {
    const from = Math.max(x0, y0 / r)
    const to = Math.min(x1, y1 / r)
    return to > from ? [{ r, from, to }] : []
  })
  const ticks = [0, 0.25, 0.5, 0.75, 1]
  return (
    <section className="three-option">
      <h3>{t.threeWay.mapTitle}</h3>
      {known.length < sides.length && <p className="muted">{t.threeWay.mapUnplaced}</p>}
      <svg viewBox={`0 0 ${MAP_W} ${MAP_H}`} style={{ width: MAP_W, maxWidth: '100%' }} role="img"
        aria-label={t.threeWay.mapAria}>
        {ticks.map((fraction) => {
          const xv = x0 + fraction * (x1 - x0)
          const yv = y0 + fraction * (y1 - y0)
          return (
            <g key={fraction}>
              <line x1={X(xv)} x2={X(xv)} y1={M.top} y2={M.top + plotH} className="grid-line" />
              <text x={X(xv)} y={M.top + plotH + 16} textAnchor="middle" className="tick">{tickText(xv, false, lang)}</text>
              <line x1={M.left} x2={M.left + plotW} y1={Y(yv)} y2={Y(yv)} className="grid-line" />
              <text x={M.left - 6} y={Y(yv) + 4} textAnchor="end" className="tick">{tickText(yv, false, lang)}</text>
            </g>
          )
        })}
        <text x={M.left + plotW / 2} y={MAP_H - 6} textAnchor="middle" className="axis-title">{t.threeWay.axisStock}</text>
        <text x={14} y={M.top + plotH / 2} textAnchor="middle" className="axis-title" transform={`rotate(-90 14 ${M.top + plotH / 2})`}>{t.threeWay.axisFlow}</text>
        {segments.map(({ r, from, to }) => (
          <g key={r}>
            <line x1={X(from)} y1={Y(r * from)} x2={X(to)} y2={Y(r * to)} className="iso-line" />
            <text x={X(to) + 4} y={Y(r * to) + 4} className="tick">{t.threeWay.ratePerYear(percent.format(r))}</text>
          </g>
        ))}
        {known.map((p) => <Marker key={p.name} shape={p.shape} x={X(p.stock)} y={Y(p.flow)} size={7} color={p.color} />)}
      </svg>
      {/* La légende sous le diagramme (19 novembre) : forme, couleur, nom. */}
      <p className="map-legend">
        {sides.map((side, i) => (
          <span key={side.name} className="legend-item">
            <svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true">
              <Marker shape={SHAPES[i % SHAPES.length]} x={7} y={7} size={5} color={side.color} />
            </svg>
            {side.name}
          </span>
        ))}
      </p>
      <p className="muted">{t.threeWay.mapNote}</p>
    </section>
  )
}

// --- Option 3 : matrice des écarts en % ---

function Matrix({ measure, comparisons, display }: { measure: Measure; comparisons: ComparisonModel[]; display: GroupDisplay | null }) {
  const { t, lang } = useLanguage()
  const signedPercent = numberFormat(lang, { style: 'percent', maximumFractionDigits: 1, signDisplay: 'exceptZero' })
  const groups: [Family, (c: ComparisonModel) => Record<string, DeltaModel>][] = measure === 'stock'
    ? [['origin', (c) => c.stocks_by_origin], ['material', (c) => c.stocks_by_material]]
    : [['origin', (c) => c.flows_by_origin], ['material', (c) => c.flows_by_material], ['destination', (c) => c.waste_by_destination]]
  const existing = useExistingNames().lower
  const titles = [t.compare.minusExisting(comparisons[0].scenario_name, existing), t.compare.minusExisting(comparisons[1].scenario_name, existing),
    t.compare.minus(comparisons[1].scenario_name, comparisons[0].scenario_name)]
  const rows = groups.flatMap(([family, pick]) => {
    const keys = Object.keys(pick(comparisons[0]))
    return keys
      .map((key) => ({ family, key, deltas: comparisons.map((c) => pick(c)[key]) }))
      // Une ligne sans aucun écart n'apprend rien : masquée ; une ligne inconnue reste.
      .filter((row) => row.deltas.some((d) => d && d.difference !== 0))
  })
  return (
    <div>
      <p className="matrix-title">{measure === 'stock' ? t.compare.stocks : t.compare.annualFlows}</p>
      {rows.length === 0 ? <p className="muted">{t.compare.noDifference}</p> : (
        <table className="matrix">
          <thead><tr><th />{titles.map((title) => <th key={title}>{title}</th>)}</tr></thead>
          <tbody>
            {rows.map(({ family, key, deltas }) => {
              const name = display?.names[family]?.[key] ?? key
              return (
                <tr key={`${family}-${key}`}>
                  <td><span className="swatch" style={{ background: FAMILY_COLOR[measure][family] }} /> {capital(name)}</td>
                  {deltas.map((d, i) => {
                    const rel = d?.relative ?? null
                    const strength = rel === null ? 0 : Math.min(Math.abs(rel) / 0.4, 1)
                    return (
                      <td key={i} style={{ background: `color-mix(in srgb, ${FAMILY_COLOR[measure][family]} ${Math.round(strength * 70)}%, transparent)` }}>
                        {d === undefined || d.difference === null ? <span className="not-computable">{t.compare.unknown}</span>
                          : rel === null ? (d.difference === 0 ? '0 %' : t.threeWay.newWord)
                          : signedPercent.format(rel)}
                      </td>
                    )
                  })}
                </tr>
              )
            })}
          </tbody>
        </table>
      )}
    </div>
  )
}

export function DeltaMatrix({ comparisons, display }: { comparisons: ComparisonModel[]; display: GroupDisplay | null }) {
  const { t } = useLanguage()
  return (
    <section className="three-option">
      <h3>{t.threeWay.matrixTitle}</h3>
      <div className="matrices">
        <Matrix measure="stock" comparisons={comparisons} display={display} />
        <Matrix measure="flow" comparisons={comparisons} display={display} />
      </div>
      <p className="muted">{t.threeWay.matrixNote}</p>
    </section>
  )
}
