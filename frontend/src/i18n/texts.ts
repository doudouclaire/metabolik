// Les langues de la page et leurs dictionnaires, sans React : utilisables par les fichiers de
// règles (`inputEdit.ts`, `format.ts`) comme par les composants.

import { en } from './en'
import { fr, type Texts } from './fr'

export type Lang = 'fr' | 'en'

export const TEXTS: Record<Lang, Texts> = { fr, en }
/** Code de langue pour `Intl` : 'fr-FR' ou 'en-GB'. */
export const LOCALES: Record<Lang, string> = { fr: 'fr-FR', en: 'en-GB' }

// La langue courante, lisible hors de React : les erreurs levées par les fichiers d'appel à l'API
// (`study.ts`, `catalogue.ts`…) n'ont pas accès au contexte. Le LanguageProvider la tient à jour.
let current: Lang = 'fr'
export const currentLang = (): Lang => current
export const setCurrentLang = (lang: Lang): void => { current = lang }
/** Les textes d'erreur dans la langue du moment. */
export const errorTexts = () => TEXTS[current].errors

export const isLang = (value: unknown): value is Lang => value === 'fr' || value === 'en'
