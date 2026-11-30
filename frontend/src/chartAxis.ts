// Graduations « rondes » d'un axe : 1, 2 ou 5 fois une puissance de dix.

/** La plus petite valeur ronde ≥ `value` (1, 2, 2,5, 5 ou 10 × 10ⁿ). */
export function niceMax(value: number): number {
  if (!(value > 0)) return 1
  const power = 10 ** Math.floor(Math.log10(value))
  const step = [1, 2, 2.5, 5, 10].find((s) => s * power >= value) ?? 10
  return step * power
}

import { numberFormat } from './format'
import type { Lang } from './i18n/texts'

/** Le texte d'une graduation, en kilotonnes (18 novembre : pas de centaines
 * de milliers de tonnes sur un axe), avec son signe si l'axe a deux côtés. `value` est en tonnes. */
export const tickText = (value: number, withSign: boolean, lang: Lang) =>
  numberFormat(lang, withSign ? { maximumFractionDigits: 2, signDisplay: 'exceptZero' } : { maximumFractionDigits: 2 })
    .format(value / 1000).replace('-', '−')

/** L'unité de l'axe : t → kt, t/an → kt/an. */
export const axisUnit = (unit: string) => `k${unit}`
