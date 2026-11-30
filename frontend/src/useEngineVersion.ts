// La version du moteur, lue sur `GET /health` (pied de page et rapport). null tant qu'elle n'est pas
// connue, ou si le serveur ne répond pas : la page n'en dépend pas.

import { useEffect, useState } from 'react'
import { healthHealthGet } from './api/client'

export function useEngineVersion(): string | null {
  const [version, setVersion] = useState<string | null>(null)
  useEffect(() => {
    const controller = new AbortController()
    healthHealthGet({ signal: controller.signal }).then(
      (response) => { if (response.status === 200) setVersion(response.data.engine_version) },
      () => {},
    )
    return () => controller.abort()
  }, [])
  return version
}
