// Faire tenir chaque page du rapport sur une feuille A4 (20 novembre 2026).
//
// Chaque page est mise en forme à la largeur de l'écran (les barres des écarts restent sur une ligne,
// comme dans la page), puis réduite d'un seul facteur (`zoom`) pour tenir dans la feuille. Rien n'est
// redessiné : c'est la même page, en plus petit.
//
// Depuis le 21 novembre, la feuille n'a plus de marge d'impression (`@page { margin: 0 }`) : les marges
// sont dans la page elle-même (`padding`). La page de garde peut ainsi être entièrement grise, et le
// navigateur n'a plus de place pour son en-tête et son pied de page (adresse, date) : l'utilisateur n'a
// rien à décocher. Chaque page remplit la feuille et porte son numéro (« 2 / 7 »), écrit par la page.

/** Largeur de mise en page d'une page du rapport, en pixels (celle de l'établi à l'écran). */
export const PAGE_LAYOUT_WIDTH = 1200

const PX_PER_MM = 96 / 25.4
export const SHEET_WIDTH = 210 * PX_PER_MM
// Un peu de marge de sécurité en hauteur : les arrondis du navigateur ne doivent pas déborder.
export const SHEET_HEIGHT = 297 * PX_PER_MM * 0.99

/** Le facteur qui fait tenir une page de cette hauteur (mise en page à PAGE_LAYOUT_WIDTH). */
export const fitZoom = (height: number): number =>
  Math.min(SHEET_WIDTH / PAGE_LAYOUT_WIDTH, height > 0 ? SHEET_HEIGHT / height : 1)

/** Mesure chaque `.report-page` (sans réduction), puis lui donne son facteur, sa hauteur et son numéro. */
export function fitReportPages(root: HTMLElement): void {
  const pages = [...root.querySelectorAll<HTMLElement>('.report-page')]
  for (const page of pages) {
    page.style.zoom = ''
    page.style.minHeight = ''
    page.style.marginLeft = ''
  }
  const heights = pages.map((page) => page.scrollHeight)
  pages.forEach((page, index) => {
    const zoom = fitZoom(heights[index])
    page.style.zoom = String(zoom)
    // La page remplit la feuille en hauteur, et se centre en largeur si la hauteur l'a réduite.
    page.style.minHeight = `${SHEET_HEIGHT / zoom}px`
    page.style.marginLeft = `${(SHEET_WIDTH - PAGE_LAYOUT_WIDTH * zoom) / 2 / zoom}px`
    page.dataset.pageNumber = `${index + 1} / ${pages.length}`
  })
}
