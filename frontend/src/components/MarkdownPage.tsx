// Une page de texte long : un fichier Markdown par langue (`content/<nom>.<langue>.md`).
// Si la langue demandée n'existe pas encore, on montre le français avec une note.
// `react-markdown` n'interprète pas le HTML brut : un texte ne peut rien injecter dans la page.

import type { ReactNode } from 'react'
import Markdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { useLanguage } from '../i18n/LanguageContext'
import { anchorOf } from '../pages'
import { slug } from '../slug'

export type ContentName = 'manuel' | 'a-propos' | 'confidentialite'

// Tous les fichiers Markdown, lus tels quels par Vite.
const FILES = import.meta.glob('../content/*.md', { query: '?raw', import: 'default', eager: true }) as Record<string, string>

/** Le texte d'une page dans une langue ; undefined si le fichier n'existe pas. */
const contentFor = (name: ContentName, lang: string): string | undefined =>
  FILES[`../content/${name}.${lang}.md`]

const textOf = (node: ReactNode): string =>
  typeof node === 'string' ? node
  : Array.isArray(node) ? node.map(textOf).join('')
  : ''

export function MarkdownPage({ name }: { name: ContentName }) {
  const { lang, t } = useLanguage()
  const own = contentFor(name, lang)
  const text = own ?? contentFor(name, 'fr') ?? ''

  return (
    <main className="annex-page markdown-page">
      {own === undefined && <p className="muted">{t.menu.notTranslated}</p>}
      {/* Aucun sommaire en tête de page (21 et 27 novembre 2026). */}
      <Markdown
        remarkPlugins={[remarkGfm]}
        components={{
          h2: ({ children }) => <h2 id={slug(textOf(children))}>{children}</h2>,
          // Un lien externe s'ouvre dans un nouvel onglet : la saisie en cours n'est pas perdue. Un
          // fichier du site (le classeur des sources, `public/`) se télécharge sans quitter la page.
          a: ({ href, children }) =>
            href?.startsWith('http')
              ? <a href={href} target="_blank" rel="noopener noreferrer">{children}</a>
              : href?.endsWith('.xlsx')
                ? <a href={href} download>{children}</a>
                : <a href={href}>{children}</a>,
        }}
      >
        {text}
      </Markdown>
      <p><a href={anchorOf('workbench')}>{t.menu.backToWorkbench}</a></p>
    </main>
  )
}
