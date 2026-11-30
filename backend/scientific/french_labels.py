"""Les anciens codes francais des enumerations, pour l'affichage.

Le 13 novembre 2026 (chantier 2 de la traduction), les valeurs texte des
enumerations sont devenues des codes anglais stables, destines a la base de
donnees et a l'API : `Status.DECLARED` vaut "declared", et non plus
"declaree". Ce module garde, pour chaque code traduit, le mot francais
d'avant. Il sert a deux choses :

- les messages, explications et documents engendres, ecrits en francais,
  continuent d'afficher le mot francais (`french(Status.DECLARED)` rend
  "declaree") : leur texte n'a pas change d'un caractere ;
- il documente la correspondance entre anciens et nouveaux codes.

Il ne depend d'aucun autre module du moteur.
"""

from __future__ import annotations

from enum import Enum

# (nom de l'enumeration, nom du membre) -> ancien code francais
FRENCH_CODE: dict[tuple[str, str], str] = {
    ("Status", "DECLARED"): "declaree",
    ("Status", "ESTIMATED"): "estimee",
    ("Status", "EXPLICIT_ZERO"): "zero_explicite",
    ("Status", "UNKNOWN"): "inconnue",
    ("Profile", "V1"): "scientifique_v1",
    ("Origin", "BUILDINGS"): "batiments",
    ("Origin", "INFRASTRUCTURE"): "infrastructures",
    ("Origin", "CONSUMPTION"): "consommation",
    ("Origin", "TRANSPORT"): "transports",
    ("Origin", "INDUSTRIAL_PRODUCTION"): "production_industrielle",
    ("Origin", "AGRICULTURAL_PRODUCTION"): "agriculture",
    ("AggregationAnomaly", "NOT_COMPUTABLE_SOURCE"): "source_non_calculable",
    ("AggregationAnomaly", "MISSING_MODULE"): "module_absent",
    ("Category", "RESIDENTIAL"): "residentiel",
    ("Category", "INDUSTRIAL"): "industriel",
    ("Category", "AGRICULTURAL"): "agricole",
    ("Regime", "FULL"): "complet",
    ("Regime", "NO_TRANSITION"): "sans_transition",
    ("TransitionAnomaly", "MISSING_STOCK"): "stock_manquant",
    ("TransitionAnomaly", "NEGATIVE_STOCK"): "stock_negatif",
    ("TransitionAnomaly", "MISSING_LIFETIME"): "duree_de_vie_manquante",
    ("TransitionAnomaly", "INVALID_LIFETIME"): "duree_de_vie_invalide",
    ("TransitionAnomaly", "MISSING_RATE"): "taux_manquant",
    ("TransitionAnomaly", "MISSING_RATES"): "taux_absents",
    ("TransitionAnomaly", "RATE_OUTSIDE_INTERVAL"): "taux_hors_intervalle",
    ("TransitionAnomaly", "RATES_DO_NOT_SUM_TO_ONE"): "taux_ne_somment_pas_a_un",
    ("TransitionAnomaly", "RENEWAL_ABOVE_STOCK"): "renouvellement_superieur_au_stock",
    ("Process", "CROPS"): "cultures",
    ("Process", "LIVESTOCK"): "elevage",
    ("Direction", "TO_RESIDUE"): "vers_le_residu",
    ("Direction", "FROM_RESIDUE"): "depuis_le_residu",
    ("Direction", "BALANCED"): "equilibre",
    ("Fleet", "CARS"): "voitures",
    ("Unit", "KILOGRAM_PER_VEHICLE"): "kg/vehicule",
    ("Unit", "TONNE_PER_VEHICLE"): "t/vehicule",
    ("TransportAnomaly", "MISSING_HEADCOUNT"): "effectif_manquant",
    ("TransportAnomaly", "NEGATIVE_HEADCOUNT"): "effectif_negatif",
    ("TransportAnomaly", "MISSING_UNIT_MASS"): "masse_unitaire_manquante",
    ("TransportAnomaly", "NEGATIVE_UNIT_MASS"): "masse_unitaire_negative",
    ("TransportAnomaly", "MISSING_LIFETIME"): "duree_de_vie_manquante",
    ("TransportAnomaly", "INVALID_LIFETIME"): "duree_de_vie_invalide",
    ("TransportAnomaly", "OUTSIDE_V1_PROFILE"): "hors_profil_v1",
    ("AgricultureAnomaly", "MISSING_LOCAL_SHARE"): "part_locale_manquante",
    ("AgricultureAnomaly", "LOCAL_SHARE_OUTSIDE_BOUNDS"): "part_locale_hors_bornes",
    ("AgricultureAnomaly", "LOCAL_SHARE_ABOVE_HARVEST"): "part_locale_superieure_a_la_recolte",
    ("LivestockType", "BROILER"): "poulet_chair",
    ("LivestockType", "FATTENING_PIG"): "porc_charcutier",
    ("LivestockType", "BEEF_CATTLE"): "bovin_viande",
    ("LivestockAnomaly", "MISSING_HEADCOUNT"): "effectif_manquant",
    ("LivestockAnomaly", "NEGATIVE_HEADCOUNT"): "effectif_negatif",
    ("LivestockAnomaly", "NOT_COMPUTABLE_CARCASS"): "carcasse_non_calculable",
    ("LivestockAnomaly", "NOT_COMPUTABLE_CO_PRODUCTS"): "coproduits_non_calculables",
    ("LivestockAnomaly", "HETEROGENEOUS_UNITS_FEED"): "aliment_unites_heterogenes",
    ("LivestockAnomaly", "NOT_VALIDATED_PARAMETERS"): "parametres_non_valides",
    ("Crop", "CEREALS"): "cereales",
    ("Crop", "FRUIT_VEGETABLES"): "fruits_legumes",
    ("CropAnomaly", "MISSING_AREA"): "surface_manquante",
    ("CropAnomaly", "MISSING_IRRIGATED_AREA"): "surface_irriguee_manquante",
    ("CropAnomaly", "IRRIGATED_ABOVE_TOTAL_AREA"): "irriguee_superieure_a_la_surface_totale",
    ("CropAnomaly", "NEGATIVE_AREA"): "surface_negative",
    ("Typology", "RESIDENTIAL"): "residentiel",
    ("Typology", "INDUSTRIAL"): "industriel",
    ("BuildingUse", "COLLECTIVE_HOUSING"): "residentiel_collectif",
    ("BuildingUse", "INDIVIDUAL_HOUSING"): "residentiel_individuel",
    ("BuildingUse", "INDUSTRIAL"): "industriel",
    ("BuildingAnomaly", "MISSING_AREA"): "surface_manquante",
    ("BuildingAnomaly", "NEGATIVE_AREA"): "surface_negative",
    ("Destination", "RECYCLING"): "recyclage",
    ("Destination", "COMPOSTING"): "compostage",
    ("Destination", "LANDFILL"): "enfouissement",
    ("WasteAnomaly", "MISSING_FLOW"): "flux_manquant",
    ("WasteAnomaly", "SHARE_OUTSIDE_FLOW"): "part_hors_du_flux",
    ("WasteAnomaly", "NEGATIVE_FLOW"): "flux_negatif",
    ("WasteAnomaly", "MISSING_RATE"): "taux_manquant",
    ("WasteAnomaly", "RATE_OUTSIDE_INTERVAL"): "taux_hors_intervalle",
    ("WasteAnomaly", "REMAINDER_DOES_NOT_SUM_TO_ONE"): "reste_ne_somme_pas_a_un",
    ("WasteAnomaly", "NOT_CLOSED_BALANCE"): "bilan_non_boucle",
    ("Base", "RESIDENT"): "habitant",
    ("Base", "HOUSEHOLD"): "menage",
    ("Group", "FOOD"): "alimentation_et_boisson",
    ("Group", "PACKAGING"): "emballages",
    ("Group", "FURNITURE"): "mobilier",
    ("Group", "CURRENT_PRODUCTS"): "produits_courants",
    ("Group", "CLOTHING"): "habillement",
    ("Group", "APPLIANCES"): "electromenager",
    ("ConsumptionRegime", "ANNUAL"): "annuel",
    ("ConsumptionRegime", "AMORTIZED"): "amorti",
    ("ConsumptionAnomaly", "MISSING_POPULATION"): "population_manquante",
    ("ConsumptionAnomaly", "MISSING_RATIO"): "ratio_manquant",
    ("ConsumptionAnomaly", "NEGATIVE_RATIO"): "ratio_negatif",
    ("ConsumptionAnomaly", "MISSING_LIFETIME"): "duree_de_vie_manquante",
    ("ConsumptionAnomaly", "ZERO_LIFETIME"): "duree_de_vie_nulle",
    ("ConsumptionAnomaly", "NEGATIVE_LIFETIME"): "duree_de_vie_negative",
    ("ConsumptionAnomaly", "MISSING_WASTAGE_RATE"): "taux_gaspillage_manquant",
    ("ConsumptionAnomaly", "WASTAGE_RATE_OUTSIDE_INTERVAL"): "taux_gaspillage_hors_intervalle",
    ("FoodOrigin", "PLANT_BASED"): "vegetale",
    ("FoodOrigin", "ANIMAL"): "animale",
    ("FoodOrigin", "DRINK"): "boisson",
    ("OtherOutputsOrigin", "INPUT"): "saisie",
    ("OtherOutputsOrigin", "COMPUTED_BY_DIFFERENCE"): "calculee_par_solde",
    ("OtherOutputsOrigin", "NOT_COMPUTABLE"): "non_calculable",
    ("IndustryAnomaly", "NEGATIVE_DIFFERENCE"): "solde_negatif",
    ("IndustryAnomaly", "UNCLOSED_BALANCE"): "bilan_non_ferme",
    ("IndustryAnomaly", "MISSING_DATA"): "donnee_manquante",
    ("IndustryAnomaly", "NEGATIVE_OTHER_OUTPUTS"): "autres_sorties_negatives",
    ("IndustrialProductionAnomaly", "MISSING_PRODUCTION"): "production_manquante",
    ("IndustrialProductionAnomaly", "MISSING_RATE"): "taux_manquant",
    ("IndustrialProductionAnomaly", "RATE_OUTSIDE_INTERVAL"): "taux_hors_intervalle",
    ("IndustrialProductionAnomaly", "NO_RATE_FOR_MATERIAL"): "aucun_taux_pour_cette_matiere",
    ("Component", "ROADWAY"): "chaussee",
    ("Component", "IMPERVIOUS_SPACE"): "espace_impermeable",
    ("Component", "ROADWAY_AGGREGATE"): "granulats_chaussee",
    ("Component", "PARKING_AGGREGATE"): "granulats_parking",
    ("InfrastructureAnomaly", "MISSING_DATA"): "donnee_manquante",
    ("InfrastructureAnomaly", "NEGATIVE_QUANTITY"): "quantite_negative",
    ("VegetationAnomaly", "MISSING_DATA"): "donnee_manquante",
    ("VegetationAnomaly", "ZERO_LIFETIME"): "duree_de_vie_nulle",
    ("VegetationAnomaly", "NEGATIVE_AREA"): "surface_negative",
    ("AgriculturalBuildingAnomaly", "MISSING_AREA"): "surface_manquante",
    ("AgriculturalBuildingAnomaly", "MISSING_PAVED_SHARE"): "part_dallee_manquante",
    ("AgriculturalBuildingAnomaly", "PAVED_SHARE_OUTSIDE_BOUNDS"): "part_dallee_hors_bornes",
    ("AgriculturalBuildingAnomaly", "MISSING_RATE"): "taux_manquant",
    ("AgriculturalBuildingAnomaly", "UNKNOWN_STATE"): "etat_inconnu",
}


def french(member: Enum) -> str:
    """Le mot francais d'un membre d'enumeration, pour un texte affiche.

    Un membre dont le code n'a pas ete traduit (les matieres, deja en anglais)
    rend son code tel quel.
    """
    return FRENCH_CODE.get((type(member).__name__, member.name), str(member.value))


def from_french(enum_type: type[Enum], french_code: str) -> Enum:
    """Le membre d'une enumeration a partir de son ancien code francais.

    Sert a lire les fichiers de reference, qui gardent leurs mots francais.
    """
    for member in enum_type:
        if french(member) == french_code:
            return member
    raise ValueError(f"code francais inconnu pour {enum_type.__name__} : {french_code!r}")
