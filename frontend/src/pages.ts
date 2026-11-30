// Les pages du site : l'établi et trois pages annexes (16 novembre 2026).
// Pas de bibliothèque de routes : la page est dans l'ancre de l'adresse (`#manuel`), ce qui garde le
// bouton « retour » du navigateur et permet d'envoyer un lien direct.

export type Page = 'workbench' | 'manual' | 'about' | 'privacy'

const ANCHORS: Record<Exclude<Page, 'workbench'>, string> = {
  manual: '#manuel',
  about: '#a-propos',
  privacy: '#confidentialite',
}

export const anchorOf = (page: Page): string => (page === 'workbench' ? '#' : ANCHORS[page])

/** La page que désigne l'ancre de l'adresse ; une ancre inconnue ouvre l'établi. */
export function pageOf(hash: string): Page {
  const found = (Object.entries(ANCHORS) as [Exclude<Page, 'workbench'>, string][]).find(
    ([, anchor]) => anchor === hash,
  )
  return found ? found[0] : 'workbench'
}
