// Calculer l'étude en cours : les totaux (POST /compute) et le dessin (POST /sankey.svg).
//
// Le résultat porte l'étude pour laquelle il a été calculé (`forStudy`) : tant qu'il diffère de
// l'étude en cours, un calcul est en route et l'ancien résultat reste affiché, grisé (c'est à
// l'appelant de comparer, `Workbench.tsx`). Si la page
// est quittée ou l'étude change avant la réponse, les appels sont annulés.

import { useEffect, useState } from 'react'
import { computeComputePost } from './api/client'
import { errorTexts, TEXTS, type Lang } from './i18n/texts'
import { fetchSankeySvg, SankeyRefused } from './sankeyApi'
import type { Study } from './study'

const NONE: ReadonlySet<string> = new Set()

export interface Computation {
  forStudy: Study
  // La langue des phrases et du dessin : après un changement de langue, le résultat est refait.
  forLang: Lang
  stock: number | null
  flow: number | null
  svg: string | null
  svgMessage: string | null
  // Vrai quand le message dit déjà la cause précise (boîte manquante, parts ≠ 100 %) : la page
  // n'ajoute alors pas de conseil général.
  explained: boolean
  // Les boîtes que le serveur dit manquantes ou inconnues : la page les met en évidence.
  missing: ReadonlySet<string>
  error: string | null
}

// Le refus 422 : une phrase et, pour un quartier incomplet, les identifiants des boîtes manquantes
// (`{message, missing}`) ; ou la liste de Pydantic pour un fichier invalide.
export function refusalOf(data: unknown): { message: string | null; missing: string[] } {
  const detail = (data as { detail?: unknown } | null)?.detail
  if (typeof detail === 'string') return { message: detail, missing: [] }
  if (Array.isArray(detail)) {
    const first = (detail[0] as { msg?: unknown } | undefined)?.msg
    return { message: typeof first === 'string' ? first : null, missing: [] }
  }
  const object = detail as { message?: unknown; missing?: unknown } | undefined
  return {
    message: typeof object?.message === 'string' ? object.message : null,
    missing: Array.isArray(object?.missing) ? (object.missing as string[]) : [],
  }
}

/** La phrase d'un dessin qui n'a pas pu être obtenu (panne du serveur, coupure du réseau). */
export function drawingFailure(error: unknown, lang: Lang): string {
  return TEXTS[lang].results.drawingFailed(error instanceof Error ? error.message : String(error))
}

export function useComputation(study: Study, lang: Lang): Computation | null {
  const [result, setResult] = useState<Computation | null>(null)

  useEffect(() => {
    const controller = new AbortController()
    const { signal } = controller
    Promise.all([
      computeComputePost(study, { lang }, { signal }),
      // Un dessin qui échoue (panne, réseau) n'efface pas les totaux, calculés à part : seul le
      // dessin manque, et la page dit pourquoi (audit du 24 novembre 2026, point 2).
      fetchSankeySvg(study, lang, signal).then(
        (svg) => ({ svg, svgMessage: null, drawingFailed: false }),
        (error: unknown) => {
          if (error instanceof SankeyRefused) return { svg: null, svgMessage: error.message, drawingFailed: false }
          return { svg: null, svgMessage: drawingFailure(error, lang), drawingFailed: true }
        },
      ),
    ])
      .then(([computed, drawing]) => {
        // 422 : le quartier n'est pas calculable (donnée obligatoire non renseignée). Ce n'est pas
        // une panne : les totaux sont « non calculables », jamais 0, et on dit quelle boîte manque.
        if (computed.status === 422) {
          const refusal = refusalOf(computed.data)
          setResult({
            forStudy: study, forLang: lang, stock: null, flow: null, svg: null,
            svgMessage: refusal.message,
            explained: true, missing: new Set(refusal.missing), error: null,
          })
          return
        }
        // Le type engendré ne connaît que 200 et 422 ; un autre code (réponse JSON d'une panne)
        // reste possible, d'où la lecture du code comme un nombre quelconque.
        const status: number = computed.status
        if (status !== 200) throw new Error(errorTexts().failed(errorTexts().what.compute, status))
        const { stock_total_t: stock, annual_flow_total_t: flow } = computed.data.district.result
        setResult({
          forStudy: study, forLang: lang, stock, flow, error: null, missing: NONE,
          svg: drawing.svg, svgMessage: drawing.svgMessage, explained: drawing.drawingFailed,
        })
      })
      .catch((error: unknown) => {
        if (signal.aborted) return
        const message = error instanceof Error ? error.message : String(error)
        setResult({
          forStudy: study, forLang: lang, stock: null, flow: null, svg: null, svgMessage: null,
          explained: false, missing: NONE, error: message,
        })
      })
    return () => controller.abort()
  }, [study, lang])

  return result
}
