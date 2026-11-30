// La langue de la page (français ou anglais) : un contexte, lu par `useLanguage()`.
//
// Ordre : l'adresse `?lang=en` prime, puis la langue gardée dans le navigateur, puis le français
// (par défaut ; à changer ici pour suivre la langue du navigateur). Changer de langue ne
// recharge pas la page : l'étude, les scénarios et l'onglet ouvert restent.

import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import type { Texts } from './fr'
import { isLang, LOCALES, setCurrentLang, TEXTS, type Lang } from './texts'

export type { Lang }

const STORAGE_KEY = 'metabolisme-urbain.lang'


// Le stockage du navigateur peut être absent ou refusé (fenêtre privée) : la page marche sans.
function storedLang(): Lang | null {
  try {
    const value = window.localStorage.getItem(STORAGE_KEY)
    return isLang(value) ? value : null
  } catch {
    return null
  }
}

function initialLang(): Lang {
  const fromAddress = new URLSearchParams(window.location.search).get('lang')
  if (isLang(fromAddress)) return fromAddress
  return storedLang() ?? 'fr'
}

interface LanguageValue {
  lang: Lang
  t: Texts
  /** Code de langue pour `Intl` : 'fr-FR' ou 'en-GB'. */
  locale: string
  setLang: (lang: Lang) => void
}

const LanguageContext = createContext<LanguageValue | null>(null)

export function LanguageProvider({ children }: { children: ReactNode }) {
  // La langue courante est tenue à jour tout de suite (pas dans un effet) : les effets des enfants,
  // dont le premier chargement de la page, s'exécutent avant ceux du parent.
  const [lang, setLangState] = useState<Lang>(() => {
    const initial = initialLang()
    setCurrentLang(initial)
    return initial
  })

  // Lecteurs d'écran et correcteurs orthographiques suivent l'attribut <html lang>.
  useEffect(() => {
    document.documentElement.lang = lang
    document.title = TEXTS[lang].banner.title
  }, [lang])

  const setLang = useCallback((next: Lang) => {
    setCurrentLang(next)
    setLangState(next)
    try {
      window.localStorage.setItem(STORAGE_KEY, next)
    } catch {
      // pas de stockage : le choix vaut pour cette visite
    }
    // L'adresse porte la langue, pour qu'un lien partagé s'ouvre dans la même langue.
    const url = new URL(window.location.href)
    url.searchParams.set('lang', next)
    window.history.replaceState(null, '', url)
  }, [])

  const value = useMemo(
    () => ({ lang, t: TEXTS[lang], locale: LOCALES[lang], setLang }),
    [lang, setLang],
  )
  return <LanguageContext.Provider value={value}>{children}</LanguageContext.Provider>
}

export function useLanguage(): LanguageValue {
  const value = useContext(LanguageContext)
  if (!value) throw new Error('useLanguage doit être utilisé dans un LanguageProvider')
  return value
}
