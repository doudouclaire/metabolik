// Les colonnes empilées d'un calcul, sur le modèle de la figure de l'article de Sustainability 2024
// (16(2), 603) : une colonne par répartition (matières, usages, déchets), en %
// du total, le total en titre. Couleurs (19 novembre) : bleu, orange, vert ; foncé pour les stocks,
// clair pour les flux.
//
// Lecture (décision du 19 novembre) : le nom et le % sont écrits dans les parts assez grandes ; une
// petite part porte un numéro, relié par un trait, et se lit dans les notes sous le diagramme, comme
// des notes de bas de page (en %, sans infobulle : décision du 19 novembre). Une part inconnue
// (null) rend la colonne « non calculable » : un trou ferait lire les autres parts plus grandes.

import type { Composition } from '../composition'
import { formatTonnes, numberFormat } from '../format'
import { useLanguage } from '../i18n/LanguageContext'
import type { Lang } from '../i18n/texts'
import type { Texts } from '../i18n/fr'
import { FAMILY_COLOR, type Measure } from '../palette'
import type { Family, GroupDisplay } from '../sankeyApi'

const COLUMNS: Record<Measure, { family: Family; title: keyof Texts['compare']['columns'] }[]> = {
  stock: [
    { family: 'material', title: 'materials' },
    { family: 'origin', title: 'uses' },
  ],
  flow: [
    { family: 'material', title: 'materials' },
    { family: 'origin', title: 'uses' },
    { family: 'destination', title: 'waste' },
  ],
}

// Une nuance par nom, toujours la même d'un scénario à l'autre (elle suit l'ordre des noms donné par
// l'API, jamais le rang de la part) : la couleur de la famille, éclaircie (+) ou assombrie (−).
const SHADES = [0, 0.35, -0.3, 0.6, -0.5, 0.2, 0.75, -0.15, 0.45, -0.4, 0.28, 0.85, -0.6, 0.1, 0.52, -0.22, 0.68, -0.05]

function shade(hex: string, amount: number): [number, number, number] {
  const n = parseInt(hex.replace('#', ''), 16)
  const target = amount >= 0 ? 255 : 0
  const t = Math.abs(amount)
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255].map((c) => Math.round(c + (target - c) * t)) as [number, number, number]
}
const css = ([r, g, b]: [number, number, number]) => `rgb(${r}, ${g}, ${b})`
// Texte foncé sur une nuance claire, blanc sur une nuance foncée.
const textOn = ([r, g, b]: [number, number, number]) => (0.299 * r + 0.587 * g + 0.114 * b > 150 ? '#1f2328' : '#ffffff')

const percentOf = (lang: Lang) => numberFormat(lang, { style: 'percent', maximumFractionDigits: 1 })
const capital = (text: string) => text.charAt(0).toUpperCase() + text.slice(1)

const HEIGHT = 300
const TOP = 8
const LEFT = 40
const COLUMN_WIDTH = 112
const GAP = 46
// Hauteurs (pixels) à partir desquelles une part porte son texte : deux lignes, puis une seule.
const TWO_LINES = 26
const ONE_LINE = 13
const MARK_SPACING = 11
const MAX_CHARS = 17

interface Part {
  key: string; label: string; value: number; share: number; fill: string; ink: string
  top: number; height: number; note: number | null
}

function partsOf(values: Record<string, number | null> | undefined, family: Family, base: string,
  display: GroupDisplay | null): Omit<Part, 'top' | 'height' | 'note'>[] | null {
  if (!values || Object.values(values).some((v) => v === null)) return null
  const total = Object.values(values).reduce<number>((sum, v) => sum + (v ?? 0), 0)
  if (!(total > 0)) return []
  const order = Object.keys(display?.names[family] ?? values)
  const rank = (key: string) => { const i = order.indexOf(key); return i < 0 ? order.length : i }
  return Object.entries(values)
    .filter(([, v]) => (v ?? 0) > 0)
    .sort(([a], [b]) => rank(a) - rank(b))
    .map(([key, v]) => {
      const rgb = shade(base, SHADES[rank(key) % SHADES.length])
      return {
        key,
        label: capital(display?.names[family]?.[key] ?? key),
        value: v as number,
        share: (v as number) / total,
        fill: css(rgb),
        ink: textOn(rgb),
      }
    })
}

// Les numéros des petites parts : chacun au plus près de sa part, sans se chevaucher.
function spread(centres: number[]): number[] {
  const ys = [...centres]
  for (let i = 1; i < ys.length; i++) ys[i] = Math.max(ys[i], ys[i - 1] + MARK_SPACING)
  const bottom = TOP + HEIGHT
  if (ys.length && ys[ys.length - 1] > bottom) {
    ys[ys.length - 1] = bottom
    for (let i = ys.length - 2; i >= 0; i--) ys[i] = Math.min(ys[i], ys[i + 1] - MARK_SPACING)
  }
  return ys
}

const short = (text: string) => (text.length > MAX_CHARS ? `${text.slice(0, MAX_CHARS - 1)}…` : text)

/** Les colonnes d'un calcul pour une mesure (stocks ou flux), avec leurs notes. */
export function ColumnsChart({ composition, measure, display }: {
  composition: Composition
  measure: Measure
  display: GroupDisplay | null
}) {
  const { t, lang } = useLanguage()
  const percent = percentOf(lang)
  const unit = measure === 'stock' ? 't' : t.results.perYear
  const total = composition.totals[measure]
  // Les parts placées de haut en bas ; les petites reçoivent un numéro de note, à la suite.
  const columns: { family: Family; title: keyof Texts['compare']['columns']; parts: Part[] | null }[] = []
  let note = 0
  for (const column of COLUMNS[measure]) {
    const raw = partsOf(composition[measure][column.family], column.family, FAMILY_COLOR[measure][column.family], display)
    if (raw === null) {
      columns.push({ ...column, parts: null })
      continue
    }
    const parts: Part[] = []
    let y = TOP
    for (const part of raw) {
      const height = part.share * HEIGHT
      if (height < ONE_LINE) note += 1
      parts.push({ ...part, top: y, height, note: height < ONE_LINE ? note : null })
      y += height
    }
    columns.push({ ...column, parts })
  }
  const width = LEFT + columns.length * (COLUMN_WIDTH + GAP)

  return (
    <figure className="columns-chart">
      <figcaption>
        {capital(composition.name)} :{' '}
        {total === null ? <span className="not-computable">{t.results.notComputable}</span> : (
          <span>{formatTonnes(total, lang)} <span className="unit">{unit}</span></span>
        )}
      </figcaption>
      <svg viewBox={`0 0 ${width} ${TOP + HEIGHT + 24}`} style={{ width, maxWidth: '100%' }} role="img"
        aria-label={t.compare.columnsAria(measure === 'stock' ? t.compare.stocks : t.compare.annualFlows, composition.name)}>
        {[0, 25, 50, 75, 100].map((tick) => {
          const y = TOP + HEIGHT * (1 - tick / 100)
          return (
            <g key={tick}>
              <line x1={LEFT - 4} x2={LEFT} y1={y} y2={y} className="grid-line" />
              <text x={LEFT - 6} y={y + 4} textAnchor="end" className="tick">{tick} %</text>
            </g>
          )
        })}
        <line x1={LEFT} x2={LEFT} y1={TOP} y2={TOP + HEIGHT} className="grid-line" />
        {columns.map(({ family, title, parts }, i) => {
          const x = LEFT + 8 + i * (COLUMN_WIDTH + GAP)
          const centre = x + COLUMN_WIDTH / 2
          if (parts === null) {
            return <text key={family} x={centre} y={TOP + HEIGHT / 2} textAnchor="middle" className="tick">{t.results.notComputable}</text>
          }
          const small = parts.filter((p) => p.note !== null)
          const marks = spread(small.map((p) => p.top + p.height / 2))
          return (
            <g key={family}>
              {parts.map((part) => (
                <g key={part.key}>
                  <rect x={x} y={part.top} width={COLUMN_WIDTH} height={Math.max(part.height - 0.6, 0.6)} fill={part.fill} />
                  {part.height >= TWO_LINES ? (
                    <text x={centre} y={part.top + part.height / 2 - 2} textAnchor="middle" className="segment-label" fill={part.ink} pointerEvents="none">
                      <tspan x={centre}>{short(part.label)}</tspan>
                      <tspan x={centre} dy="12">{percent.format(part.share)}</tspan>
                    </text>
                  ) : part.height >= ONE_LINE ? (
                    <text x={centre} y={part.top + part.height / 2 + 3.5} textAnchor="middle" className="segment-label" fill={part.ink} pointerEvents="none">
                      {short(part.label)} {percent.format(part.share)}
                    </text>
                  ) : null}
                </g>
              ))}
              {small.map((part, k) => {
                const y = part.top + part.height / 2
                return (
                  <g key={part.key}>
                    <polyline points={`${x + COLUMN_WIDTH},${y} ${x + COLUMN_WIDTH + 8},${y} ${x + COLUMN_WIDTH + 16},${marks[k]}`} className="leader" />
                    <text x={x + COLUMN_WIDTH + 19} y={marks[k] + 3.5} className="note-mark">{part.note}</text>
                  </g>
                )
              })}
              <text x={centre} y={TOP + HEIGHT + 18} textAnchor="middle" className="axis-title">{t.compare.columns[title]}</text>
            </g>
          )
        })}
      </svg>
      {note > 0 && (
        <ol className="columns-notes">
          {columns.flatMap(({ parts }) => (parts ?? []).filter((p) => p.note !== null)).map((part) => (
            <li key={`${part.note}`} value={part.note ?? undefined}>
              {part.label} <span className="unit">{percent.format(part.share)}</span>
            </li>
          ))}
        </ol>
      )}
    </figure>
  )
}
