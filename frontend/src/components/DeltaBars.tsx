// Barres des écarts : une ligne par origine, matière ou destination, partant d'un axe central.
//
// À droite de l'axe, le scénario ajoute ; à gauche, il retire. Un écart inconnu (`null`) n'a jamais
// de barre : il est écrit « inconnu », jamais 0 (règle 1 de S84). La couleur est celle de la
// colonne correspondante du Sankey (16 novembre 2026).

import type { DeltaModel } from '../api/models'
import { axisUnit, niceMax, tickText } from '../chartAxis'
import { formatTonnes, numberFormat } from '../format'
import { useLanguage } from '../i18n/LanguageContext'
import type { Lang } from '../i18n/texts'

export interface BarRow {
  key: string
  label: string
  delta: DeltaModel
}

const percent = (lang: Lang) => numberFormat(lang, {
  style: 'percent', maximumFractionDigits: 2, signDisplay: 'exceptZero',
})

function signed(value: number, lang: Lang): string {
  const text = formatTonnes(value, lang)
  return value > 0 && !text.startsWith('<') ? `+${text}` : text
}

// Une matière absente des deux côtés n'est pas dans le périmètre : pas de ligne. Une valeur
// inconnue (null) reste affichée, jamais écartée.
const inScope = (d: DeltaModel) => d.difference === null || d.base !== 0 || d.scenario !== 0

export function DeltaBars({
  title,
  unit,
  rows,
  color,
}: {
  title: string
  unit: string
  rows: BarRow[]
  color: string
}) {
  const { t, lang } = useLanguage()
  const inPerimeter = rows.filter((row) => inScope(row.delta))
  // Les lignes sans écart sont masquées (elles noieraient les écarts) ; un écart inconnu reste.
  const shown = inPerimeter
    .filter((row) => row.delta.difference !== 0)
    .sort((a, b) => Math.abs(b.delta.difference ?? -1) - Math.abs(a.delta.difference ?? -1))
  const unchanged = inPerimeter.length - shown.length
  // L'axe va de −max à +max, max étant une valeur ronde : les graduations se lisent sans calcul.
  const scale = niceMax(Math.max(0, ...shown.map((row) => Math.abs(row.delta.difference ?? 0))))
  // Trois graduations seulement (−max, 0, +max) : cinq se chevauchaient sur une piste étroite.
  const ticks = [-scale, 0, scale]

  return (
    <section className="delta-bars">
      <h3>
        {title} <span className="unit">({axisUnit(unit)})</span>
      </h3>
      {shown.length === 0 ? (
        <p className="muted">{t.compare.noDifference}</p>
      ) : (
        <ul>
          {shown.map(({ key, label, delta }) => {
            const diff = delta.difference
            const width = diff === null ? 0 : (Math.abs(diff) / scale) * 50
            return (
              <li key={key} className="delta-row">
                <span className="delta-label">{label}</span>
                <span className="delta-track" aria-hidden="true">
                  {diff !== null && diff !== 0 && (
                    <span
                      className="delta-bar"
                      style={{
                        background: color,
                        width: `${width}%`,
                        left: diff > 0 ? '50%' : `${50 - width}%`,
                      }}
                    />
                  )}
                </span>
                <span className={diff === null ? 'delta-value not-computable' : 'delta-value'}>
                  {diff === null ? t.compare.unknown : signed(diff, lang)}
                  {delta.relative !== null && diff !== null && (
                    <span className="unit"> ({percent(lang).format(delta.relative)})</span>
                  )}
                </span>
              </li>
            )
          })}
          <li className="delta-row delta-axis" aria-hidden="true">
            <span />
            <span className="axis-ticks">
              {ticks.map((tick, i) => (
                <span key={i} className="axis-tick" style={{ left: `${i * 50}%` }}>{tickText(tick, true, lang)}</span>
              ))}
            </span>
            <span />
          </li>
        </ul>
      )}
      {shown.length > 0 && (
        <p className="axis-caption">
          {t.compare.axisCaption(axisUnit(unit))}
        </p>
      )}
      {unchanged > 0 && (
        <p className="muted">
          {t.compare.unchangedLines(unchanged)}
        </p>
      )}
    </section>
  )
}
