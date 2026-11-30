import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // Relais de développement : la page demande /api/examples, Vite transmet
    // /examples à l'API (port 8000). Le navigateur ne voit qu'une seule
    // adresse, donc aucune autorisation (CORS) n'est à ajouter à l'API.
    proxy: {
      '/api': {
        // API_TARGET : pour viser une API lancée sur un autre port (8000 déjà pris, par exemple).
        target: process.env.API_TARGET ?? 'http://127.0.0.1:8000',
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
  },
})
