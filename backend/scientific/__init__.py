"""Moteur scientifique du metabolisme urbain.

Ce paquet ne depend ni de React, ni de FastAPI, ni de PostgreSQL.
Il recoit des instantanes de donnees et des parametres explicites, et rend
des resultats structures. Il se teste sans serveur et sans base.
"""

# Numero de version du moteur, tenu a la main : il change quand un resultat
# change (decision scientifique), jamais pour un simple renommage. Les
# resultats renvoyes par l'API le portent.
ENGINE_VERSION = "1.0"
