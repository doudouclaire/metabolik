// Ce que tape le visiteur dans une boîte, et la valeur qui en sort pour le moteur.
//
// Règles de saisie (16 novembre 2026) :
// - un nombre tapé est une valeur « déclarée » ; une boîte vidée est « non renseignée » (jamais 0) ;
// - taper 0 donne un « zéro explicite » tout de suite ; le justifier est facultatif (menu ⋯)
//   (une justification exigée à chaque fois finissait en « bla ») ;
// - « Je ne connais pas cette valeur » donne le statut « inconnue » ; « C'est une estimation » exige
//   sa méthode ;
// - une part se tape en % et part en fraction (le moteur garde 0,32 pour 32 %), de 0 à 100 %.
// Les mêmes règles sont refusées par l'API si la page se trompait (`values.py`, `input_kinds.py`).

import type { CatalogueEntry, ValueModel } from './api/models'
import { choiceLabel } from './catalogue'
import { formatInputValue } from './format'
import { TEXTS, type Lang } from './i18n/texts'

export type Mode = 'normal' | 'estimated' | 'unknown'

// Le moteur exige qu'un zéro explicite porte une provenance (`values.py`) : sans justification
// écrite, la provenance est la saisie elle-même.
// Cette phrase est une DONNÉE envoyée à l'API, pas un texte affiché : elle ne dépend pas de la
// langue de la page (la boîte la reconnaît par égalité, pour ne pas l'afficher comme justification).
export const TYPED_ZERO_MARK = 'Zero typed by the visitor.'

export interface Draft {
  text: string
  mode: Mode
  method: string
  why: string
  source: string
  comment: string
}

export type Built =
  | { kind: 'value'; value: ValueModel }
  | { kind: 'empty' } // boîte vidée : « non renseignée », la donnée est retirée
  | { kind: 'wait'; hint: string } // il manque une justification ou une méthode : rien n'est envoyé
  | { kind: 'invalid'; message: string } // saisie refusée : rien n'est envoyé

const isPercent = (entry: CatalogueEntry) => entry.percent === true

export function draftFrom(entry: CatalogueEntry, value: ValueModel | undefined, lang: Lang): Draft {
  const draft: Draft = {
    text: '', mode: 'normal', method: '', why: '', source: '', comment: '',
  }
  if (!value) return draft
  draft.source = value.source ?? ''
  draft.comment = value.comment ?? ''
  if (value.status === 'unknown') return { ...draft, mode: 'unknown' }
  if (value.number != null) {
    draft.text = entry.choices?.length
      ? String(value.number)
      : formatInputValue(value.number, isPercent(entry), lang)
  }
  if (value.status === 'estimated') {
    return { ...draft, mode: 'estimated', method: value.estimation_method ?? '' }
  }
  if (value.status === 'explicit_zero') {
    const why = value.comment === TYPED_ZERO_MARK ? '' : value.comment || value.source || ''
    return { ...draft, why, comment: '', source: '' }
  }
  return draft
}

/** « 1 250 », « 0,5 » ou « 0.5 » → nombre ; tout le reste → null. */
export function parseNumber(text: string, lang: Lang): number | null {
  const compact = text.replace(/[\s\u00a0\u202f]/g, '')
  // En anglais, « 1,250 » veut dire mille deux cent cinquante : une virgule est refusée plutôt que
  // lue comme une décimale (19 novembre 2026).
  if (lang === 'en' && compact.includes(',')) return null
  const cleaned = compact.replace(',', '.')
  if (!/^-?(\d+\.?\d*|\.\d+)$/.test(cleaned)) return null
  const number = Number(cleaned)
  return Number.isFinite(number) ? number : null
}

/** Vrai si la saisie vaut zéro : le menu ⋯ propose alors de justifier ce zéro. */
export function isZero(entry: CatalogueEntry, draft: Draft, lang: Lang): boolean {
  if (entry.choices?.length || draft.mode === 'unknown') return false
  return parseNumber(draft.text, lang) === 0
}

function withText(value: ValueModel): ValueModel {
  // On n'envoie pas de champ vide : le fichier d'étude reste lisible.
  return Object.fromEntries(
    Object.entries(value).filter(([, v]) => v !== '' && v !== undefined),
  ) as unknown as ValueModel
}

export function buildValue(entry: CatalogueEntry, draft: Draft, lang: Lang): Built {
  const t = TEXTS[lang].inputEdit
  const source = draft.source.trim()
  const comment = draft.comment.trim()

  if (draft.mode === 'unknown') {
    return { kind: 'value', value: withText({ status: 'unknown', number: null, source, comment }) }
  }
  if (draft.text.trim() === '') {
    return draft.mode === 'estimated'
      ? { kind: 'wait', hint: t.estimateValue }
      : { kind: 'empty' }
  }
  const typed = parseNumber(draft.text, lang)
  if (typed === null) {
    return { kind: 'invalid', message: t.notANumber }
  }
  if (typed < 0) return { kind: 'invalid', message: t.negative }
  if (isPercent(entry) && typed > 100) {
    return { kind: 'invalid', message: t.percentRange }
  }
  // 12 décimales : efface les miettes de la virgule flottante (32 / 100 = 0,32 exactement).
  const number = isPercent(entry) ? Math.round((typed / 100) * 1e12) / 1e12 : typed

  if (number === 0) {
    const chosen = entry.choices?.find((choice) => choice.value === 0)
    if (chosen) {
      // « non » est une vraie réponse, pas un oubli : zéro explicite, dont la justification est
      // la réponse elle-même.
      return {
        kind: 'value',
        value: withText({
          status: 'explicit_zero', number: 0, comment: t.answer(choiceLabel(chosen, lang)),
        }),
      }
    }
    if (draft.mode === 'estimated') {
      return {
        kind: 'invalid',
        message: t.zeroNotEstimate,
      }
    }
    return {
      kind: 'value',
      value: withText({
        status: 'explicit_zero', number: 0, comment: draft.why.trim() || TYPED_ZERO_MARK, source,
      }),
    }
  }

  if (draft.mode === 'estimated') {
    if (draft.method.trim() === '') {
      return { kind: 'wait', hint: t.estimateMethod }
    }
    return {
      kind: 'value',
      value: withText({
        status: 'estimated', number, estimation_method: draft.method.trim(), source, comment,
      }),
    }
  }
  return { kind: 'value', value: withText({ status: 'declared', number, source, comment }) }
}
