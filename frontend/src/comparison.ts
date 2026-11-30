// Calculer la comparaison de l'existant et de ses scénarios (POST /compute, champ `comparisons`),
// avec les Sankey de l'existant et de chaque scénario (POST /sankey.svg).
//
// La page ne calcule aucun écart : elle affiche ceux du moteur (S84). Un côté inconnu rend l'écart
// `null` (« inconnu »), jamais 0.

import { useEffect, useState } from 'react'
import { computeComputePost } from './api/client'
import type { ComparisonModel, IndicatorsModel } from './api/models'
import { errorTexts, type Lang } from './i18n/texts'
import { fetchSankeySvg, SankeyRefused } from './sankeyApi'
import type { Study } from './study'
import { drawingFailure, refusalOf } from './useComputation'
import { scenarioStudy } from './study'

export interface ComparisonResult {
  forStudy: Study
  forLang: Lang
  // Existant → A, existant → B, puis A → B s'il y a deux scénarios.
  comparisons: ComparisonModel[]
  // Les dessins : existant, A, B (null : non calculable, ou dessin qui a échoué).
  svgs: (string | null)[]
  // Pour chaque dessin qui a échoué (panne, réseau), sa phrase ; null sinon. Les totaux et les
  // écarts restent affichés (audit du 24 novembre 2026, point 2).
  drawingFailures: (string | null)[]
  // Les totaux (t, t/an) de l'existant, de A, de B ; null : non calculable.
  totals: { stock: number | null; flow: number | null }[]
  // Les indicateurs : existant, A, B.
  indicators: (IndicatorsModel | null)[]
  // Phrase du serveur quand la comparaison est impossible (un côté non calculable).
  message: string | null
  // Un côté est non calculable : la page écrit sa phrase, le serveur ajoute la cause s'il la donne.
  impossible: boolean
  error: string | null
}

/** `districtMode` : comparaison de deux quartiers ; le dessin du second porte son seul nom. */
export function useComparison(study: Study | null, lang: Lang, districtMode = false): ComparisonResult | null {
  const [result, setResult] = useState<ComparisonResult | null>(null)

  useEffect(() => {
    if (!study) return
    const controller = new AbortController()
    const { signal } = controller
    // Chaque scénario est dessiné comme un quartier ordinaire, avec le même titre que dans son onglet :
    // le serveur, lui, donnerait au dessin d'un scénario le titre de l'existant.
    const scenarios = study.scenarios ?? []
    const studies = [study, ...scenarios.map((s) => scenarioStudy(study, s, districtMode ? s.name : undefined))]
    const drawings = studies.map((drawn, index) =>
      fetchSankeySvg(index === 0 ? { ...drawn, scenarios: [] } : drawn, lang, signal).then(
        (svg) => ({ svg, failure: null }),
        (error: unknown) => ({
          svg: null,
          failure: error instanceof SankeyRefused ? null : drawingFailure(error, lang),
        }),
      ),
    )
    Promise.all([computeComputePost(study, { lang }, { signal }), Promise.all(drawings)])
      .then(([computed, drawn]) => {
        const svgs = drawn.map((d) => d.svg)
        const drawingFailures = drawn.map((d) => d.failure)
        if (computed.status === 422) {
          const refusal = refusalOf(computed.data)
          setResult({
            forStudy: study, forLang: lang, comparisons: [], svgs, drawingFailures, totals: [], indicators: [],
            message: refusal.message, impossible: true, error: null,
          })
          return
        }
        const status: number = computed.status
        if (status !== 200) throw new Error(errorTexts().failed(errorTexts().what.comparison, status))
        const districts = [computed.data.district, ...(computed.data.scenarios ?? [])]
        const indicators = districts.map((d) => d.indicators ?? null)
        const totals = districts.map((d) => ({
          stock: d.result.stock_total_t, flow: d.result.annual_flow_total_t,
        }))
        setResult({
          forStudy: study, forLang: lang, comparisons: computed.data.comparisons ?? [], svgs, drawingFailures, totals, indicators,
          message: null, impossible: false, error: null,
        })
      })
      .catch((error: unknown) => {
        if (signal.aborted) return
        setResult({
          forStudy: study, forLang: lang, comparisons: [], svgs: [], drawingFailures: [], totals: [], indicators: [],
          message: null, impossible: false,
          error: error instanceof Error ? error.message : String(error),
        })
      })
    return () => controller.abort()
  }, [study, lang, districtMode])

  return result
}
