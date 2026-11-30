// Affichage des tonnages (14 novembre 2026) :
// pas de décimale, sauf pour un flux de moins d'une tonne sur le Sankey
// (le nombre de décimales de ces petits flux reste à décider).
//
// En attendant cette décision, une valeur non nulle de moins d'une tonne
// s'écrit « < 1 » : jamais « 0 », qui se confondrait avec un zéro explicite.
// La valeur exacte reste disponible (survol).

import type { CatalogueEntry, ValueModel } from './api/models'
import { choiceLabel, entryUnit } from './catalogue'
import { LOCALES, TEXTS, type Lang } from './i18n/texts'

// Un formateur par langue et par réglage, créé une fois (`en-GB` : 558,697 ; `fr-FR` : 558 697).
const cache = new Map<string, Intl.NumberFormat>()
export function numberFormat(lang: Lang, options: Intl.NumberFormatOptions): Intl.NumberFormat {
  const key = lang + JSON.stringify(options)
  let format = cache.get(key)
  if (!format) {
    format = new Intl.NumberFormat(LOCALES[lang], options)
    // Le séparateur de milliers français est une espace fine insécable (U+202F), que la police de
    // l'interface dessine sans largeur : « 1232922 ». On le remplace par une espace insécable ordinaire.
    const base = format.format.bind(format)
    Object.defineProperty(format, 'format', {
      value: (value: Parameters<Intl.NumberFormat['format']>[0]) => base(value).replace(/\u202f/g, '\u00a0'),
    })
    cache.set(key, format)
  }
  return format
}

const EXACT_DIGITS = 6

// Les calculs en virgule flottante laissent des miettes (-0,000000000001
// pour un zéro). Sous la précision de la valeur exacte affichée (6 décimales),
// la valeur s'affiche 0 : sans cela, on lirait « -0 » ou « < 1 ».
function withoutCrumbs(value: number): number {
  return Math.abs(value) < 0.5 * 10 ** -EXACT_DIGITS ? 0 : value
}

/** « 558 697 » : la valeur arrondie à la tonne (« 558,697 » en anglais). */
export function formatTonnes(value: number, lang: Lang): string {
  const v = withoutCrumbs(value)
  if (v !== 0 && Math.abs(v) < 1) return v > 0 ? '< 1' : '> −1'
  return numberFormat(lang, { maximumFractionDigits: 0 }).format(v)
}

/** « 558 677,168200 » : la valeur exacte, montrée au survol. */
export function formatExactTonnes(value: number, lang: Lang): string {
  return numberFormat(lang, { maximumFractionDigits: EXACT_DIGITS }).format(withoutCrumbs(value))
}

// --- Valeurs des boîtes de saisie (16 novembre 2026) ---

/**
 * « 94,1 » pour une part stockée 0,941 : la page affiche en % ce que le moteur garde en fraction.
 * On arrondit à 9 décimales avant d'afficher, pour effacer les miettes de la virgule flottante
 * (0,941 × 100 donne 94,10000000000001). `rounded` : valeurs imposées par le moteur (ratios
 * calculés, 11,452567… %), deux décimales suffisent ; la valeur exacte reste au survol.
 */
export function formatInputValue(value: number, percent: boolean, lang: Lang, rounded = false): string {
  const shown = percent ? Math.round(value * 100 * 1e9) / 1e9 : value
  // En anglais, pas de séparateur de milliers : une virgule serait refusée à la saisie (C4), donc
  // une valeur affichée « 7,325 » ne pourrait pas être retapée. Le français garde « 7 325 ».
  return numberFormat(lang, { maximumFractionDigits: rounded ? 2 : 6, useGrouping: lang === 'fr' }).format(shown)
}

// « avant » : ce que la boîte valait dans l'existant, dit comme la boîte le dit.
export function beforeText(entry: CatalogueEntry, before: ValueModel | undefined, lang: Lang): string {
  const t = TEXTS[lang].inputBox
  if (!before) return t.notFilled
  if (before.status === 'unknown') return t.unknown
  if (before.number == null) return t.notFilled
  const choice = entry.choices?.find((c) => c.value === before.number)
  const text = choice ? choiceLabel(choice, lang) : formatInputValue(before.number, entry.percent === true, lang)
  const unit = entryUnit(entry, lang)
  return unit && !choice ? `${text} ${unit}` : text
}

// La même chose sans fiche du catalogue (boîte inconnue de la page) : une valeur inconnue reste
// « inconnue », jamais « null » ni « non renseignée » (audit du 24 novembre 2026, point 5).
export function valueText(value: ValueModel | null | undefined, lang: Lang): string {
  const t = TEXTS[lang].inputBox
  if (!value) return t.notFilled
  if (value.status === 'unknown' || value.number == null) return t.unknown
  return formatInputValue(value.number, false, lang)
}
