// Un Sankey avec sa loupe à deux niveaux (19 novembre) :
// 1. un clic sur le dessin ou sur la loupe l'ouvre en grand, ajusté à l'écran (vue d'ensemble) ;
// 2. un second clic l'affiche à taille réelle, lisible ; on le déplace en le faisant glisser.
// Échap, le bouton « Fermer » ou un clic à côté du dessin le referment.

import { useEffect, useRef, useState, type PointerEvent } from 'react'
import { useLanguage } from '../i18n/LanguageContext'
import { downloadText } from '../download'
import { slug } from '../slug'
import { svgDataUrl } from '../sankeyApi'
import { useExport } from './ExportContext'

type Level = 'closed' | 'fit' | 'full'

// Au-delà de ce déplacement (en pixels), un appui est un glissement, pas un clic.
const DRAG_THRESHOLD = 5

export function ZoomableSankey({ svg, label }: { svg: string; label: string }) {
  const { t } = useLanguage()
  const [level, setLevel] = useState<Level>('closed')
  const scroller = useRef<HTMLDivElement>(null)
  const drag = useRef<{ x: number; y: number; left: number; top: number; moved: boolean } | null>(null)
  const alt = t.zoom.alt(label)
  const { allowed, titleSlug } = useExport()

  useEffect(() => {
    if (level === 'closed') return
    const close = (event: KeyboardEvent) => { if (event.key === 'Escape') setLevel('closed') }
    window.addEventListener('keydown', close)
    return () => window.removeEventListener('keydown', close)
  }, [level])

  function start(event: PointerEvent<HTMLDivElement>) {
    const box = scroller.current
    if (!box || level !== 'full') return
    drag.current = { x: event.clientX, y: event.clientY, left: box.scrollLeft, top: box.scrollTop, moved: false }
  }
  function move(event: PointerEvent<HTMLDivElement>) {
    const box = scroller.current
    const d = drag.current
    if (!box || !d) return
    const dx = event.clientX - d.x
    const dy = event.clientY - d.y
    if (Math.abs(dx) + Math.abs(dy) > DRAG_THRESHOLD) d.moved = true
    box.scrollLeft = d.left - dx
    box.scrollTop = d.top - dy
  }
  function imageClick() {
    const dragged = drag.current?.moved
    drag.current = null
    if (!dragged) setLevel(level === 'fit' ? 'full' : 'fit')
  }

  return (
    <div className="zoomable">
      <button type="button" className="sankey-button" title={t.zoom.enlarge} onClick={() => setLevel('fit')}>
        <img className="sankey" src={svgDataUrl(svg)} alt={alt} />
      </button>
      <button type="button" className="zoom-button" aria-label={t.zoom.enlargeLabel(label)} onClick={() => setLevel('fit')}>
        <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true">
          <circle cx="10" cy="10" r="6.5" fill="none" stroke="currentColor" strokeWidth="2" />
          <path d="M15 15l5.5 5.5M7 10h6M10 7v6" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
        </svg>
      </button>
      {/* Non permis : le bouton reste visible et dit pourquoi (aria-disabled, pas disabled : un bouton
          désactivé n'affiche pas son infobulle). */}
      <button
        type="button"
        className="svg-button"
        aria-disabled={!allowed}
        aria-label={t.export.svgLabel(label)}
        title={allowed ? t.export.svgTitle : t.export.blocked}
        onClick={() => {
          if (allowed) downloadText(`sankey-${titleSlug}-${slug(label)}.svg`, svg, 'image/svg+xml')
        }}
      >
        {t.export.svg}
      </button>
      {level !== 'closed' && (
        <div className="zoom-overlay" role="dialog" aria-modal="true" aria-label={alt}>
          <div className="zoom-toolbar">
            <span className="zoom-hint">
              {level === 'fit' ? t.zoom.hintFit : t.zoom.hintFull}
            </span>
            <button type="button" onClick={() => setLevel(level === 'fit' ? 'full' : 'fit')}>
              {level === 'fit' ? t.zoom.actualSize : t.zoom.fitScreen}
            </button>
            <button type="button" onClick={() => setLevel('closed')}>{t.zoom.close}</button>
          </div>
          <div
            ref={scroller}
            className={level === 'fit' ? 'zoom-scroller is-fit' : 'zoom-scroller is-full'}
            onClick={(event) => { if (event.target === event.currentTarget) setLevel('closed') }}
            onPointerDown={start}
            onPointerMove={move}
            onPointerLeave={() => { if (drag.current) drag.current.moved = true }}
          >
            <img className="sankey zoomed" src={svgDataUrl(svg)} alt={alt} draggable={false} onClick={imageClick} />
          </div>
        </div>
      )}
    </div>
  )
}
