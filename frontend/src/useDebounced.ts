// Une valeur qui ne suit la valeur d'origine qu'après un temps de calme (recalcul automatique :
// une demi-seconde après la dernière frappe, 16 novembre 2026).
//
// `instantKey` : quand elle change (le visiteur change d'onglet), la valeur suit tout de suite, sans
// attente, pour ne pas montrer le résultat d'un autre onglet.

import { useEffect, useState } from 'react'

export function useDebounced<T>(value: T, delayMs: number, instantKey?: unknown): T {
  const [debounced, setDebounced] = useState({ value, key: instantKey })
  const keyChanged = debounced.key !== instantKey
  useEffect(() => {
    const timer = setTimeout(() => setDebounced({ value, key: instantKey }), keyChanged ? 0 : delayMs)
    return () => clearTimeout(timer)
  }, [value, delayMs, instantKey, keyChanged])
  return keyChanged ? value : debounced.value
}
