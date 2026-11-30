// Le menu du haut (maquette A) : Établi · Manuel · À propos, et le bouton FR | EN à droite.
// La confidentialité est en pied de page (`Footer.tsx`).

import { useLanguage } from '../i18n/LanguageContext'
import { anchorOf, type Page } from '../pages'
import { LanguageButton } from './LanguageButton'

const ITEMS: Page[] = ['workbench', 'manual', 'about']

export function TopMenu({ page }: { page: Page }) {
  const { t } = useLanguage()
  return (
    <header className="top-menu">
      <a className="site-title" href={anchorOf('workbench')}>{t.banner.title}</a>
      <nav aria-label={t.menu.ariaLabel}>
        {ITEMS.map((item) => (
          <a
            key={item}
            href={anchorOf(item)}
            aria-current={page === item ? 'page' : undefined}
            className={page === item ? 'is-active' : undefined}
          >
            {t.menu[item]}
          </a>
        ))}
      </nav>
      <LanguageButton />
    </header>
  )
}
