"""La base des quartiers de reference (etape 5 du plan base de donnees et API).

Seuls les quartiers de reference y vivent, versionnes : une correction cree
une version nouvelle, une version publiee est figee. Les etudes des visiteurs
n'y entrent jamais (modele A : le serveur calcule et oublie), ni les
resultats (on recalcule), ni les parametres scientifiques (dans le moteur).

Le moteur ne connait pas la base : la base rend un jeu d'entrees, qui
repasse par les formats d'echange et donc par `values.py`.
"""
