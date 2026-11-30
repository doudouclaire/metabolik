// Le rapport PDF (A4), page par page (mise en page du 20 novembre 2026) :
//   1. page de garde : « Rapport d'analyse », quartier(s) comparé(s), date, version du moteur ;
//   2. les boîtes « Votre quartier », sur une seule page ;
//   3. une page pour l'existant, puis une par scénario (totaux, Sankey, modifications) ;
//   4. une page par comparaison (stocks et flux ; les barres sur une ligne) ;
//   5. une dernière page : les analyses complémentaires (existant seul s'il n'y a pas de scénario).
// Le numéro de page est écrit par la feuille de style (`@page`, App.css), même sans en-têtes du navigateur.
// Chaque `.report-page` est réduite pour tenir sur sa feuille (`reportFit.ts`). Il n'est monté que le
// temps de l'impression (`Workbench.tsx`). Aucun dessin n'est refait : les Sankey sont ceux du
// serveur, les écarts et graphiques ceux de `ComparisonContent` ; chaque Sankey n'apparaît qu'une fois.

import { useContext, useState, type ReactNode } from 'react'
import type { CatalogueEntry } from '../api/models'
import type { Blocks } from '../catalogue'
import { extraIndex, pairLabel, THREE_INDEX } from '../comparePairs'
import type { ComparisonResult } from '../comparison'
import { useLanguage } from '../i18n/LanguageContext'
import { LOCALES } from '../i18n/texts'
import { keyInputGroups, modifiedReferenceRows } from '../report'
import { svgDataUrl, type GroupDisplay } from '../sankeyApi'
import type { Scenario, Study } from '../study'
import { useEngineVersion } from '../useEngineVersion'
import { Changes, ComparisonContent, Total } from './ComparePanel'
import { DistrictContext, useExistingNames } from './DistrictContext'

interface Props {
  base: Study
  scenarios: Scenario[]
  blocks: Blocks
  originValues: Study['inputs']['values']
  entries: Map<string, CatalogueEntry>
  display: GroupDisplay | null
  result: ComparisonResult | null
}

const Page = ({ children, className = '' }: { children: ReactNode; className?: string }) => (
  <section className={`report-page ${className}`}>{children}</section>
)

export function Report({ base, scenarios, blocks, originValues, entries, display, result }: Props) {
  const { t, lang } = useLanguage()
  const existing = useExistingNames()
  const districtName = useContext(DistrictContext)
  const engineVersion = useEngineVersion()
  const [today] = useState(() => new Date())
  const date = new Intl.DateTimeFormat(LOCALES[lang], { dateStyle: 'long' }).format(today)
  const list = (items: string[]) => new Intl.ListFormat(LOCALES[lang], { type: 'conjunction' }).format(items)
  const values = base.inputs.values
  const groups = keyInputGroups(blocks.project, values, lang)
  const modified = modifiedReferenceRows(blocks.reference, values, originValues, lang)
  const title = base.title || t.workbench.defaultTitle
  const count = scenarios.length
  // Comparaison de deux quartiers : la page de garde les nomme tous les deux.
  const coverNames = districtName && count > 0
    ? list([districtName, scenarios[0].name])
    : list([base.title || existing.title, ...scenarios.map((s) => s.name)])

  function drawing(index: number, label: string) {
    const svg = result?.svgs[index] ?? null
    return svg
      ? <img className="sankey" src={svgDataUrl(svg)} alt={t.zoom.alt(label)} />
      : <p className="sankey-missing">{result?.drawingFailures[index] ?? result?.message ?? t.results.sankeyNotComputable}</p>
  }

  function totals(index: number) {
    const total = result?.totals[index]
    return (
      <dl className="totals">
        <Total label={t.results.totalStock} value={total?.stock ?? null} unit="t" />
        <Total label={t.results.annualFlow} value={total?.flow ?? null} unit={t.results.perYear} />
      </dl>
    )
  }

  // Une page par comparaison (essai du 20 novembre 2026 : stocks et flux ensemble,
  // la page est réduite pour tenir ; `measures` permettrait de revenir à deux pages).
  const pairPages: ReactNode[] = []
  for (let index = 0; index < extraIndex(count); index++) {
    const label = pairLabel(count, index, scenarios, t, existing)
    const heading = count === 2 && index === THREE_INDEX ? label : `${t.report.comparisons} · ${label}`
    pairPages.push(
      <Page key={index}>
        <h2>{heading}</h2>
        <ComparisonContent
          result={result} selected={index} scenarios={scenarios} display={display} entries={entries}
          showSankeys={false} showChanges={false}
        />
      </Page>,
    )
  }

  return (
    <article className="report">
      <Page className="report-cover">
        <p className="report-brand">{t.banner.title}</p>
        <p className="report-kicker">{t.report.coverTitle}</p>
        <h1>{t.report.coverHeading}</h1>
        {base.description && <p>{base.description}</p>}
        <p className="report-compared">
          {count > 0 ? t.report.coverCompared(coverNames) : title}
        </p>
        <p className="report-date">
          {t.report.generatedOn(date)}
          {engineVersion && ` · ${t.report.engine(engineVersion)}`}
        </p>
        {result?.error && <p className="error">{t.report.failed(result.error)}</p>}
      </Page>

      <Page>
        <h2>{t.report.keyInputs}</h2>
        <p className="muted">{t.report.columns.box} · {t.report.columns.value} · {t.report.columns.source}</p>
        <div className="report-inputs">
          {groups.map((group) => (
            <table key={group.name} className="report-table">
              <caption>{group.name}</caption>
              <tbody>
                {group.rows.map((row) => (
                  <tr key={row.label}><td>{row.label}</td><td>{row.value}</td><td>{row.source}</td></tr>
                ))}
              </tbody>
            </table>
          ))}
        </div>
        {/* Les paramètres de référence modifiés, seulement s'il y en a (sinon rien n'est écrit). */}
        {modified.length > 0 && (
          <section className="compare-section">
            <h2>{t.report.modifiedReference}</h2>
            <ul className="report-list">
              {modified.map((row) => (
                <li key={row.label}>{row.label} : {t.report.changeArrow(row.before, row.after)}</li>
              ))}
            </ul>
          </section>
        )}
      </Page>

      <Page>
        <h2>{existing.title}</h2>
        {totals(0)}
        {drawing(0, title)}
      </Page>

      {scenarios.map((scenario, index) => (
        <Page key={scenario.name}>
          <h2>{scenario.name}</h2>
          {scenario.description && <p>{scenario.description}</p>}
          {totals(index + 1)}
          {drawing(index + 1, scenario.name)}
          {result?.comparisons[index] && <Changes comparison={result.comparisons[index]} entries={entries} heading={t.report.changes} />}
        </Page>
      ))}

      {pairPages}

      {/* Les analyses complémentaires, avec ou sans scénario (sans : l'existant seul). */}
      <Page>
        <h2>{pairLabel(count, extraIndex(count), scenarios, t, existing)}</h2>
        <ComparisonContent
          result={result} selected={extraIndex(count)} scenarios={scenarios} display={display} entries={entries}
          showSankeys={false} showChanges={false}
        />
      </Page>
    </article>
  )
}
