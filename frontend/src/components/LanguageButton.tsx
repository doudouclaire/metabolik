// Le bouton « FR | EN » : deux boutons côte à côte, celui de la langue courante est appuyé.

import { useLanguage, type Lang } from '../i18n/LanguageContext'

const CHOICES: { lang: Lang; short: string }[] = [
  { lang: 'fr', short: 'FR' },
  { lang: 'en', short: 'EN' },
]

export function LanguageButton() {
  const { lang, setLang, t } = useLanguage()
  return (
    <div className="language-button" role="group" aria-label={t.language.label}>
      {CHOICES.map(({ lang: choice, short }, index) => (
        <span key={choice}>
          {index > 0 && <span aria-hidden="true"> | </span>}
          <button
            type="button"
            aria-pressed={lang === choice}
            lang={choice}
            title={t.language[choice]}
            onClick={() => setLang(choice)}
          >
            {short}
          </button>
        </span>
      ))}
    </div>
  )
}
