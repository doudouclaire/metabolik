"""Les formats d'echange (Pydantic) : ce qui entre dans le moteur et en sort, en JSON.

Chaque format se lit et s'ecrit en texte JSON. A la lecture, toute donnee
repasse par `backend.scientific.values.Value`, qui refuse les valeurs
incoherentes : les regles ne sont pas recopiees ici.
"""
