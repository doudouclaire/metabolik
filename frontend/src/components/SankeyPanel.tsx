// La colonne de droite : stock total, flux annuel, et le Sankey dessiné par le serveur.

import { formatExactTonnes, formatTonnes } from '../format'
import { useLanguage } from '../i18n/LanguageContext'
import type { Computation } from '../useComputation'
import { ZoomableSankey } from './ZoomableSankey'

// Une valeur absente (null) veut dire « non calculable » : on l'écrit en toutes lettres,
// jamais « 0 », qui serait un zéro explicite.
function Total({ label, value, unit }: { label: string; value: number | null; unit: string }) {
  const { t, lang } = useLanguage()
  return (
    <div className="total">
      <dt>{label}</dt>
      {value === null ? (
        <dd className="not-computable">{t.results.notComputable}</dd>
      ) : (
        <dd title={`${formatExactTonnes(value, lang)} ${unit}`}>
          {formatTonnes(value, lang)} <span className="unit">{unit}</span>
        </dd>
      )}
    </div>
  )
}

export function SankeyPanel({
  result,
  loading,
  title,
}: {
  result: Computation | null
  loading: boolean
  title: string
}) {
  const { t } = useLanguage()
  return (
    <section className={loading ? 'results is-loading' : 'results'} aria-busy={loading}>
      <h2>{title}</h2>
      {result?.error ? (
        <p className="error" role="alert">
          {t.results.calculationFailed(result.error)}
        </p>
      ) : (
        <>
          <dl className="totals">
            <Total label={t.results.totalStock} value={result?.stock ?? null} unit="t" />
            <Total label={t.results.annualFlow} value={result?.flow ?? null} unit={t.results.perYear} />
          </dl>
          {result?.svg ? (
            <ZoomableSankey svg={result.svg} label={title} />
          ) : result ? (
            <p className="sankey-missing">
              {result.svgMessage ?? t.results.sankeyNotComputable}
              {!result.explained && t.results.completeProject}
            </p>
          ) : (
            <p className="muted">{t.results.calculating}</p>
          )}
        </>
      )}
    </section>
  )
}
