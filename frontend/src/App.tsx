// La page « établi » (maquette A, 16 novembre 2026) : bandeau, boîtes, Sankey.
//
// 6.7 : la page ; 6.8 : la saisie et le recalcul automatique. Les deux langues viennent en 6.9, le
// menu et les pages annexes en 6.10.

import { useEffect, useState } from 'react'
import type { CatalogueEntry } from './api/models'
import { loadCatalogue } from './catalogue'
import { Footer } from './components/Footer'
import { MarkdownPage } from './components/MarkdownPage'
import { TopMenu } from './components/TopMenu'
import { Workbench } from './components/Workbench'
import { useLanguage } from './i18n/LanguageContext'
import { pageOf, type Page } from './pages'
import { loadExample, loadExampleList, type ExampleList, type Study } from './study'
import './App.css'

// La page est toujours dans l'un de ces trois états.
type PageState =
  | { kind: 'loading' }
  | { kind: 'error'; message: string }
  | { kind: 'ready'; catalogue: CatalogueEntry[]; list: ExampleList; homeStudy: Study }

function App() {
  const { t } = useLanguage()
  const [state, setState] = useState<PageState>({ kind: 'loading' })

  useEffect(() => {
    // Si la page est quittée avant la réponse, on annule les appels.
    const controller = new AbortController()
    const { signal } = controller
    Promise.all([loadCatalogue(signal), loadExampleList(signal)])
      .then(async ([catalogue, list]) => {
        const homeStudy = await loadExample(list.homeCode, signal)
        setState({ kind: 'ready', catalogue, list, homeStudy })
      })
      .catch((error: unknown) => {
        if (signal.aborted) return
        const message = error instanceof Error ? error.message : String(error)
        setState({ kind: 'error', message })
      })
    return () => controller.abort()
  }, [])

  const page = usePage()

  return (
    <div className="page">
      <TopMenu page={page} />
      {/* L'établi reste monté, seulement caché, quand on lit une page annexe : la saisie en cours,
          les scénarios et l'onglet ouvert ne sont pas perdus. */}
      <div hidden={page !== 'workbench'}>
        <p className="tagline">{t.banner.tagline}</p>
        {state.kind === 'loading' && <p className="muted">{t.page.loading}</p>}
        {state.kind === 'error' && (
          <p className="error" role="alert">
            {t.page.loadError(state.message)}
          </p>
        )}
        {state.kind === 'ready' && (
          <Workbench catalogue={state.catalogue} list={state.list} homeStudy={state.homeStudy} />
        )}
      </div>
      {page === 'manual' && <MarkdownPage name="manuel" />}
      {/* À propos : texte relu le 20 novembre 2026. */}
      {page === 'about' && <MarkdownPage name="a-propos" />}
      {page === 'privacy' && <MarkdownPage name="confidentialite" />}
      <Footer page={page} />
    </div>
  )
}

// La page courante suit l'ancre de l'adresse ; on revient en haut à chaque changement de page.
function usePage(): Page {
  const [page, setPage] = useState<Page>(() => pageOf(window.location.hash))
  useEffect(() => {
    const onChange = () => {
      setPage(pageOf(window.location.hash))
      window.scrollTo(0, 0)
    }
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [])
  return page
}

export default App
