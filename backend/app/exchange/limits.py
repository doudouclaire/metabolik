"""Les tailles maximales de ce que l'API accepte (audit du 24 novembre 2026, point 33).

Une API ouverte a tous ne doit pas accepter des textes sans fin. Les limites sont larges : les
plus longs textes des sept exemples font 246 caracteres (description), 175 (source) et 33 (titre).
La page applique les memes limites dans ses boites (`maxLength`), pour qu'un visiteur ne
rencontre jamais le refus de l'API.
"""

SHORT_TEXT = 200  # titre, nom de scenario, nom du quartier, unite, periode, code
LONG_TEXT = 2000  # description, justification, source, commentaire, methode d'estimation
MAX_BODY_BYTES = 1_000_000  # une etude complete avec deux scenarios fait moins de 200 ko
