// Le pied de page : confidentialité et version du moteur (lue sur `GET /health`).

import { useLanguage } from '../i18n/LanguageContext'
import { anchorOf, type Page } from '../pages'
import { useEngineVersion } from '../useEngineVersion'

export function Footer({ page }: { page: Page }) {
  const { t } = useLanguage()
  const version = useEngineVersion()

  return (
    <footer className="site-footer">
      <a
        href={anchorOf('privacy')}
        aria-current={page === 'privacy' ? 'page' : undefined}
      >
        {t.menu.privacy}
      </a>
      {version && <span> · {t.menu.engine(version)}</span>}
    </footer>
  )
}
