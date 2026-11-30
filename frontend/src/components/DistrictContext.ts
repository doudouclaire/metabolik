// Dans la comparaison de deux quartiers, « l'existant » est Noisy-Champs : tous les libellés qui
// disaient « Existant » disent son nom. Le contexte porte ce nom (null : étude ordinaire).

import { createContext, useContext } from 'react'
import { useLanguage } from '../i18n/LanguageContext'

export const DistrictContext = createContext<string | null>(null)

/** Le nom que l'utilisateur a donné à son quartier existant (null : pas de nom, on dit « Existant »). */
export const ExistingNameContext = createContext<string | null>(null)

/** Le nom du côté de référence : en tête de phrase (« Existant ») et en milieu de phrase (« existant »). */
export function useExistingNames(): { title: string; lower: string } {
  const { t } = useLanguage()
  const district = useContext(DistrictContext)
  const named = useContext(ExistingNameContext)
  return {
    title: district ?? named ?? t.tabs.existing,
    lower: district ?? named ?? t.tabs.existingLower,
  }
}
