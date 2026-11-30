#!/bin/sh
# Prépare la mise en ligne sur Cloudflare (voir README.md de ce dossier).
#  1. construit la page (frontend/dist) ;
#  2. copie le code de l'API à côté du point d'entrée, sans les tests ni la base de données.
set -e
ICI="$(cd "$(dirname "$0")" && pwd)"
RACINE="$(cd "$ICI/../.." && pwd)"

(cd "$RACINE/frontend" && npm run build)

rm -rf "$ICI/src/backend"
rsync -a \
  --exclude '__pycache__' --exclude 'tests' --exclude 'database' \
  "$RACINE/backend/" "$ICI/src/backend/"
echo "Prêt : depuis $ICI, lancer  ~/.local/bin/uvx --from workers-py==1.17.9 pywrangler dev"
