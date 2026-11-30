// Ce que les dessins savent de l'export : permis ou non (`exportRules.ts`), et le titre de l'étude
// pour nommer les fichiers. Fourni par l'établi, lu par chaque Sankey.

import { createContext, useContext } from 'react'

export interface ExportValue {
  allowed: boolean
  // Titre de l'étude, déjà réduit pour un nom de fichier.
  titleSlug: string
}

export const ExportContext = createContext<ExportValue>({ allowed: false, titleSlug: 'etude' })
export const useExport = (): ExportValue => useContext(ExportContext)
