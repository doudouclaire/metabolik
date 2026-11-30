// Mesure d'audience : Cloudflare Web Analytics.
//
// Sans cookie. Les réglages du site se donnent au moment de construire la page, dans des
// « variables de construction » (fichier `frontend/.env.production`, ou variables du terminal) :
//   - VITE_ANALYTICS_TOKEN : le jeton qui désigne le site chez Cloudflare (pas secret : tout
//     visiteur le voit) ;
//   - VITE_ANALYTICS_HOSTS : les noms de domaine mesurés, séparés par des virgules.
// Les deux sont vides par défaut : rien n'est mesuré. Le script n'est chargé que sur ces noms
// de domaine : ni en développement, ni sur une adresse d'essai.
//
// La page Confidentialité (`content/confidentialite.*.md`) décrit la mesure : la tenir à jour si
// ceci change. Dans le tableau de bord Cloudflare, garder « Enable with JS Snippet installation »
// (pas d'insertion automatique, sinon les visites seraient comptées deux fois).

export const BEACON_URL = 'https://static.cloudflareinsights.com/beacon.min.js'

export type AnalyticsSettings = { token: string; hosts: string[] }

/** Lit les deux réglages ; une variable absente ou vide donne un réglage vide. */
export function analyticsSettings(token: string | undefined, hosts: string | undefined): AnalyticsSettings {
  return {
    token: (token ?? '').trim(),
    hosts: (hosts ?? '').split(',').map((host) => host.trim().toLowerCase()).filter(Boolean),
  }
}

const BUILD_SETTINGS = analyticsSettings(
  import.meta.env.VITE_ANALYTICS_TOKEN,
  import.meta.env.VITE_ANALYTICS_HOSTS,
)

/** Ajoute le script de mesure à la page, seulement avec un jeton et sur un domaine déclaré. */
export function startAnalytics(hostname: string, doc: Document, settings: AnalyticsSettings = BUILD_SETTINGS): void {
  if (!settings.token || !settings.hosts.includes(hostname)) return
  const script = doc.createElement('script')
  script.type = 'module'
  script.src = BEACON_URL
  script.setAttribute('data-cf-beacon', JSON.stringify({ token: settings.token }))
  doc.body.appendChild(script)
}
