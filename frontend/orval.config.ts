import { defineConfig } from 'orval'

// Orval lit la description de l'API (openapi.json) et écrit des fonctions
// TypeScript prêtes à l'emploi dans src/api/. Ces fichiers sont engendrés :
// ne pas les modifier à la main, relancer `npm run api:generate`.
export default defineConfig({
  metabolisme: {
    input: './openapi.json',
    output: {
      target: './src/api/client.ts',
      schemas: './src/api/models',
      client: 'fetch',
      mode: 'single',
      clean: true,
      // Les adresses commencent par /api : le relais de Vite les transmet à l'API ;
      // en ligne, src/apiBase.ts peut remplacer ce préfixe (VITE_API_BASE).
      baseUrl: '/api',
      // Notre fonction d'appel : une réponse qui n'est pas du JSON (panne du
      // serveur) devient une erreur claire. Voir src/apiFetch.ts.
      override: {
        mutator: { path: './src/apiFetch.ts', name: 'apiFetch' },
      },
    },
  },
})
