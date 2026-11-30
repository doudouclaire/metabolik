# Sources des données et modes de calcul

> **Fichier engendré.** Il est produit par `backend/scientific/sources.py` et ne doit pas être modifié à la main : la commande `python -m backend.scientific.sources` le réécrit, et un test du dépôt vérifie qu'il correspond au code. Un document écrit à la main se désynchroniserait au premier changement de coefficient ; celui-ci lit les mêmes objets que le calcul.

Engendré le 2026-11-28.

## 1. Comment lire ce document

Trois sortes de nombres cohabitent dans le modèle, et ce document les distingue partout.

1. **Les entrées** (§ 2), saisies pour un quartier. Leur source et leur mode de calcul sont documentés par le classeur d'origine.
2. **Les coefficients** (§ 3), internes au moteur. Chacun porte sa source dans le code, comme attribut de l'objet qui le définit.
3. **Les valeurs dérivées** (§ 4), que j'ai calculées à partir des précédentes et qui ne sont publiées nulle part en l'état. Elles sont signalées comme telles, avec leur calcul en entier.

Le § 5 reprend les modes de calcul module par module, mot pour mot depuis le code.

### Le profil de calcul

Un seul profil, `scientifique_v1` : il reprend le classeur partout où celui-ci tient, et s'en écarte là où une source publique le justifie ou une décision de l'utilisatrice le demande. Le profil de compatibilité Excel, qui reproduisait le classeur au dernier chiffre, a été supprimé le 12 novembre 2026 ; il reste dans l'historique Git (étiquette `classeur-excel-reproduit`).

Le profil reste un paramètre **obligatoire et sans valeur par défaut** dans tout le moteur.

### Les quatre statuts d'une donnée

| Statut | Sens |
| --- | --- |
| `declaree` | Relevée ou communiquée, avec sa provenance |
| `estimee` | Reconstituée, et qui conserve sa méthode |
| `zero explicite` | Une absence constatée et justifiée |
| **`inconnue`** | Une valeur manquante. **Jamais traitée comme un zéro.** |

L'absence d'enregistrement est une cinquième situation, distincte de `inconnue` : la donnée n'a pas été saisie du tout.

## 2. Les entrées saisies pour un quartier

Les 151 entrées numériques du formulaire, désignées par leur numéro. La colonne **mode de calcul** reprend le commentaire du classeur d'origine, la colonne **source** sa référence.

### POPULATION

2 entrées, dont **2 sourcées**.

| N° | Libellé | Noisy-Champs | République | Statut (Noisy / République) | Mode de calcul | Source |
| --- | --- | --- | --- | --- | --- | --- |
| 3 | Number of residents | 7 325 | 7 680 | declaree | 8187 (IRIS) - 20*4=80 (south pavillions) - 326 (number of housing units north west of site)*2,4 (average number of pers per housing unit)=782 | BD IRIS Population APUR + BD Topo IGN (batiments) |
| 4 | Number of households | 2 637 | 4 009 | declaree | 2983 - 20 (south pavillions) - 326 (number of housing units north west of site) | BD IRIS Ménage  APUR |

### CONSTRUCTION

20 entrées, dont **17 sourcées**.

| N° | Libellé | Noisy-Champs | République | Statut (Noisy / République) | Mode de calcul | Source |
| --- | --- | --- | --- | --- | --- | --- |
| 9 | Floor area collective housing haussmanian buildings and equivalent (m2) | 0 | 393 080 | zero explicite / declaree | — | Not on site |
| 10 | Floor area collective housing post-1920 buildings (m2) | 150 246 | 50 890 | declaree | 26359*5,7 (average 5,7 floors) | BD Emprise bâtie métropole du Grand Paris  APUR + BD Topo (batiment) |
| 11 | Floor area individual housing post-1920 buildings (m2) | 75 127 | 0 | declaree | 62606*1,2 (average 1,2 floors) | BD Emprise bâtie métropole du Grand Paris  APUR + BD Topo (batiment) |
| 14 | Floor area commercial and public haussmanian buildings and equivalent (m2) | 0 | 82 635 | zero explicite / declaree | — | Not on site |
| 15 | Floor area commercial and public post-1920 buildings (m2) | 27 013 | 63 488 | declaree | 25246*1,07 (average 1, 07 floors) | BD Emprise bâtie métropole du Grand Paris  APUR + BD Topo (batiment) |
| 18 | Floor area industrial post-1920 building (m2) | 39 359 | 0 | declaree | — | BD Emprise bâtie métropole du Grand Paris  APUR + BD Topo (batiment) |
| 21 | Life cycle collective housing haussmanian buildings and equivalent (y) | 200 | 200 | declaree | — | Average age of buildings around 175+ years |
| 22 | Life cycle collective housing post-1920 buildings (y) | 100 | 100 | declaree | — | https://journals.openedition.org/crau/587 |
| 23 | Life cycle individual housing post-1920 buildings (y) | 100 | 100 | declaree | — | https://journals.openedition.org/crau/587 |
| 24 | Life cycle commercial haussmanian buildings and equivalent (y) | 200 | 200 | declaree | — | Average age of buildings around 175+ years |
| 25 | Life cycle commercial and public post-1920 buildings (y) | 91 | 91 | declaree | — | https://www.apur.org/sites/default/files/documents/recensement_dynamique_parc_bureaux_paris_mgp.pdf |
| 26 | Life cycle industrial post-1920 building (y) | 100 | 100 | declaree | — | https://journals.openedition.org/crau/587 |
| 29 | Asphalt roads (m2) | 204 656 | 37 844 | declaree | 18282*8 (small streets) + 1460*(40) (highway) | BD Routes IGN |
| 30 | Parking lots (m2) | 31 531 | 3 163 | declaree | 784+181+1200+775+766+460+765+618+356+970+1491+1530+1229+7588+3870+2783+4225+1940 | — |
| 31 | Impermeable public space (m2) | 5 000 | 6 200 | declaree | — | — |
| 32 | Railways rails length (m) | 1 500 | 0 | declaree | — | BD Routes IGN |
| 35 | Life cycle asphalt roads (y) | 15 | 15 | declaree | — | — |
| 36 | Life cycle parking lots (y) | 50 | 50 | declaree | — | https://www.builderspace.com/how-often-do-roads-need-to-be-paved#:~:text=Final%20Thoughts,structural%20integrity%20of%20the%20asphalt. |
| 37 | Life cycle impermeable public space (y) | 38 | 38 | declaree | 2 years of conception * 95/5 | https://www.cairn.info/revue-cahiers-du-developpement-social-urbain-2018-1-page-30.htm |
| 38 | Life cycle railways rails (y) | 50 | 50 | declaree | — | https://astron-parking.fr/solutions-parking-silo/services-maintenance/ |

### GREEN SPACES

6 entrées, dont **4 sourcées**.

| N° | Libellé | Noisy-Champs | République | Statut (Noisy / République) | Mode de calcul | Source |
| --- | --- | --- | --- | --- | --- | --- |
| 41 | Leisure land area herbaceous strata  (m2) | 724 500 | 1 037 | declaree | Estimated from Google earth | — |
| 42 | Leisure land area shrub strata (m2) | 11 600 | 443 | declaree | Estimated from Google earth | — |
| 43 | Leisure number of trees | 9 056 | 221 | declaree | Estimated from Google earth | https://www.apur.org/fr/nos-travaux/canopee-arbres-plantes-espaces-publics-parisiens-etude-comparative-8-essences-principales |
| 44 | Life cycle trees (y) | 100 | 100 | declaree | — | https://www.cosmovisions.com/monuParisChampsElysees.htm |
| 45 | Life cycle shrub strata (y) | 25 | 25 | declaree | — | https://www.thespruce.com/the-difference-between-trees-and-shrubs-3269804 |
| 46 | Life cycle herbaceous strata (y) | 1 | 1 | declaree | — | https://www.namgrass.com.au/complete-guide-purchasing-artificial-grass |

### PRODUCTION

10 entrées, dont **5 sourcées**.

| N° | Libellé | Noisy-Champs | République | Statut (Noisy / République) | Mode de calcul | Source |
| --- | --- | --- | --- | --- | --- | --- |
| 50 | Produced plant (t/y) | 0 | 0 | zero explicite | — | valide par l'utilisatrice le 9 novembre 2026 : le site ne produit aucune de ces matieres. Un quartier sans industrie ni agriculture est un cas normal, pas une donnee manquante |
| 51 | Produced animal (t/y) | 0 | 0 | zero explicite | — | valide par l'utilisatrice le 9 novembre 2026 : le site ne produit aucune de ces matieres. Un quartier sans industrie ni agriculture est un cas normal, pas une donnee manquante |
| 52 | Produced aluminum (t/y) | 0 | 0 | zero explicite | — | valide par l'utilisatrice le 9 novembre 2026 : le site ne produit aucune de ces matieres. Un quartier sans industrie ni agriculture est un cas normal, pas une donnee manquante |
| 53 | Produced  iron (t/y) | 0 | 0 | zero explicite | — | valide par l'utilisatrice le 9 novembre 2026 : le site ne produit aucune de ces matieres. Un quartier sans industrie ni agriculture est un cas normal, pas une donnee manquante |
| 54 | Produced steel (t/y) | 43.8 | 0 | declaree / zero explicite | Décobaie : based on the company's data  sent to the research team | — |
| 55 | Produced wood (t/y) | 0 | 0 | zero explicite | — | valide par l'utilisatrice le 9 novembre 2026 : le site ne produit aucune de ces matieres. Un quartier sans industrie ni agriculture est un cas normal, pas une donnee manquante |
| 56 | Produced paper (t/y) | 882 | 0 | declaree / zero explicite | In Store Factory + Nisse Cartonnage (same production factory,  31% production paper | — |
| 57 | Produced plastic (t/y) | 473 | 0 | declaree / zero explicite | Décobaie (11,2t) + In Store Factory + Nisse Cartonnage (22% production plastic, 462 t) | — |
| 58 | Produced glass (t/y) | 82.9 | 0 | declaree / zero explicite | Décobaie : based on the company's data  sent to the research team | — |
| 59 | Produced others  (t/y) | 1 579 | 0 | declaree / zero explicite | In Store Factory + Nisse Cartonnage (same production factory) ; 47% production other (oil based products mostly), hypothesis of 0,8t/m3 for this cate… | — |

### ACTIVITIES AND GOODS

25 entrées, dont **24 sourcées**.

| N° | Libellé | Noisy-Champs | République | Statut (Noisy / République) | Mode de calcul | Source |
| --- | --- | --- | --- | --- | --- | --- |
| 63 | Average consumption of plant based food per capita (kg/y) | 182.5 | 182.5 | declaree | 500 grams per day * 365 | https://www.sialparis.fr/Le-Salon/Les-secteurs-de-l-alimentation/Fruits-Legumes |
| 64 | Average consumption of animal based food per capita (kg/y) | 84.5 | 84.5 | declaree | — | https://www.france-assos-sante.org/2021/08/31/consommation-de-viande-moins-et-mieux/ |
| 65 | Average consumption of water per capita (kg/y) | 547.5 | 547.5 | declaree | 1,5L = 1,5 kg of water per capita per day * 365 | https://www.passeportsante.net/fr/Actualites/Dossiers/DossierComplexe.aspx?doc=besoins-quotidiens-en-eau |
| 66 | Organic food waste (%) | 0.3 | 0.3 | declaree | — | — |
| 69 | Average consumption of plastic in packages per capita (kg/y) | 31.5 | 31.5 | declaree | 70kg of plastic per capita per year, 45% of which are for packaging > 0,45*70Kg | https://www.carbiolice.com/blog/les-francais-et-le-plastique/ |
| 70 | Average consumption of paper in packages per capita (kg/y) | 69.4 | 69.4 | declaree | 51% of paper use in France > 0,51 * 136 kg of paper per capita per year | https://www.economie.gouv.fr/files/files/directions_services/cgefi/2021-01_Rapport-filiere-papier-carton.pdf + https://www.planetoscope.com/papier/380-consommation-de-papier-en-fr… |
| 71 | Average consumption of glass in packages per capita (kg/y) | 85.9 | 85.9 | declaree | 46% of packages in glass in France > produit en croix | https://www.citeo.com/le-mag/les-chiffres-du-recyclage-en-france |
| 74 | Average weight of plastic in furniture per capita (kg) | 5.2 | 5.2 | declaree | 1600kg of furniture during a french person life time, between 18 and 80 yo > 1600/(80-18)*0,20 (proxy based on ikea) | https://www.planetoscope.com/habitat/1158-ventes-de-meubles-en-france.html +. https://www.eco-mobilier.fr/wp-content/uploads/ETUDE-LES_FRANCAIS_ET_LEURS_MEUBLES.pdf + https://youm… |
| 75 | Average weight of wood in furniture per capita (kg) | 17 | 17 | declaree | 1600kg of furniture during a french person life time, between 18 and 80 yo > 1600/(80-18)*0,66 (2/3 of furniture in wood, proxy ikea) | https://www.planetoscope.com/habitat/1158-ventes-de-meubles-en-france.html +. https://www.eco-mobilier.fr/wp-content/uploads/ETUDE-LES_FRANCAIS_ET_LEURS_MEUBLES.pdf + https://youm… |
| 76 | Life cycle furniture and furnishing (y) | 20 | 20 | declaree | — | https://www.eco-mobilier.fr/wp-content/uploads/ETUDE-LES_FRANCAIS_ET_LEURS_MEUBLES.pdf |
| 79 | Average weight of plastic in consumer and institutional products per capita (kg) | 8.4 | 8.4 | declaree | 70kg per year per capita, goods consumption is 12% | https://www.carbiolice.com/blog/les-francais-et-le-plastique/ + https://www.oecd.org/fr/environnement/la-pollution-plastique-ne-cesse-de-croitre-tandis-que-la-gestion-et-le-recycl… |
| 80 | Average weight of paper in consumer and institutional products per capita (kg) | 66.6 | 66.6 | declaree | 136kg per year per capita - packages | https://www.economie.gouv.fr/files/files/directions_services/cgefi/2021-01_Rapport-filiere-papier-carton.pdf |
| 81 | Average weight of glass in consumer and institutional products per capita (kg) | 50 | 50 | declaree | — | https://www.cercle-recyclage.asso.fr/54-cercle-national/publi/dossiers/materiaux/635-verre02-le-verre-dans-les-dechets-menagers.html |
| 82 | Life cycle plastic consumer and institutional products (y) | 6 | 6 | declaree | 6 years on average for small plastic equipment and tech | https://aio.caqe.com/4430/lesperance-de-vie-des-petits-appareils-menagers |
| 83 | Life cycle paper consumer and institutional products (y) | 2 | 2 | declaree | weight equivalent of 3 reams of paper on average > 7,5 kg, meaning 136 - 69,36 (packages)-7,5 = 58,14 is kept | https://www.quechoisir.org/conseils-papier-mettre-fin-au-gaspillage-n10569/ |
| 84 | Life cycle glass consumer and institutional products (y) | 2 | 2 | declaree | 30kg of glass thrown per year per capita out of 60 kg | https://lesjoyeuxrecycleurs.com/recyclage-en-entreprise-mode-demploi/comment-se-recycle-le-verre-en-france-tri-collecte-consigne-le-verre-est-un-materiau-a-privilegier/ + https://… |
| 87 | Average weight of plant products in clothing per capita (kg) | 2.3 | 2.3 | declaree | 0,25*consumption clothing > 25% of all fibers are made of cotton, and represent 17,7 millions ton | https://multimedia.ademe.fr/infographies/infographie-mode-qqf/ |
| 88 | Average weight of animal products in clothing per capita (kg) | 0.11 | 0.11 | declaree | 0,012*consumption clothing > wool represent  900 000 ton > cross multiplication with wool : 0,25*900000/17700000 = 1,2% | https://multimedia.ademe.fr/infographies/infographie-mode-qqf/ |
| 89 | Average weight of plastic in clothing per capita (kg) | 4.8 | 4.8 | declaree | 0,517*consumption clothing > 70% of all synthetic fibers are from plastic >  0,7*(100-25-1,2) = 51,7 % | https://multimedia.ademe.fr/infographies/infographie-mode-qqf/ |
| 90 | Average weight of other products in clothing per capita (kg) | 2 | 2 | declaree | 0,221*consumption clothing > Other represent 100-cotton-wool-plastic > 100-25-1,2-51,7= 22,1% | https://multimedia.ademe.fr/infographies/infographie-mode-qqf/ |
| 91 | Life cycle of clothing (y) | 5 | 5 | declaree | — | https://www.slate.fr/story/192678/vetements-recyclage-industrie-textile-duree-vie |
| 94 | Average consumption of steel in major appliances per household (kg) | 140 | 140 | declaree | % of steel (0,50)* by Average weight of laundry machine (70kg), TV (25kg), fridge (45kg), oven/microwave/stove (80kg), shower (60kg) > 280 kg | https://www.insee.fr/fr/statistiques/4277714?sommaire=4318291 + https://www.epa.gov/sites/default/files/2016-01/documents/msw_task8-1_timelagandcompositionofdurablegoods_508_fnl.p… |
| 95 | Average consumption of plastic in major appliances  per household (kg) | 56 | 56 | declaree | % of plastic (0,20) * by Average weight of laundry machine (70kg), TV (25kg), fridge (45kg), oven/microwave/stove (80kg), shower (60kg) > 280 kg | https://www.insee.fr/fr/statistiques/4277714?sommaire=4318291 + http://www.materialflows.eu/assets/Material_Flows_of_the_HA_Industry_LR.pdf |
| 96 | Average consumption of aluminum in major appliances per household (kg) | 11.2 | 11.2 | declaree | % of aluminum (0,04) * by Average weight of laundry machine (70kg), TV (25kg), fridge (45kg), oven/microwave/stove (80kg), shower (60kg) > 280 kg | https://www.insee.fr/fr/statistiques/4277714?sommaire=4318291 + http://www.materialflows.eu/assets/Material_Flows_of_the_HA_Industry_LR.pdf +http://www.materialflows.eu/assets/Mat… |
| 97 | Life cycle of appliances (y) | 12 | 12 | declaree | — | https://www.europe1.fr/economie/electromenager-la-duree-de-vie-des-appareils-reste-stable-4077756 |

### TRANSPORT

17 entrées, dont **15 sourcées**.

| N° | Libellé | Noisy-Champs | République | Statut (Noisy / République) | Mode de calcul | Source |
| --- | --- | --- | --- | --- | --- | --- |
| 101 | Number of cars | 2 400 | 4 009 | declaree | 53% of households*1 + 19% of households*2 | — |
| 102 | Average weight of steel used per car (kg) | 900 | 900 | declaree | — | https://worldsteel.org/steel-topics/steel-markets/automotive/ |
| 103 | Average weight of plastic used per car (kg) | 151 | 151 | declaree | 8% of the vehicle's weight | https://www.investopedia.com/ask/answers/062315/what-types-raw-materials-would-be-used-auto-manufacturer.asp |
| 104 | Average weight of aluminum used per car (kg) | 211 | 211 | declaree | — | https://www.investopedia.com/ask/answers/062315/what-types-raw-materials-would-be-used-auto-manufacturer.asp |
| 105 | Average weight of rubber used per car (kg) | 212 | 212 | declaree | 117.5lb*4 | https://www.goodyear.com/mileage/pdf/goodyear_transit_tires.pdf |
| 106 | Life cycle cars (y) | 9.1 | 9.1 | declaree | — | https://www.insee.fr/fr/statistiques/4277714?sommaire=4318291 |
| 109 | Number of buses | 32 | 71 | declaree | line 212(15)+line320(12)+line310(5) | — |
| 110 | Average weight of steel used per bus (t) | 6.1 | 6.1 | declaree | 12-meter-long urban transit bus | https://www.researchgate.net/publication/263429106_Carbon_footprint_of_the_raw_materials_of_an_urban_transit_bus_case_study_diesel_hybrid_electric_and_converted_electric_bus |
| 111 | Average weight of plastic used per bus (t) | 1.5 | 1.5 | declaree | 12-meter-long urban transit bus | https://www.researchgate.net/publication/263429106_Carbon_footprint_of_the_raw_materials_of_an_urban_transit_bus_case_study_diesel_hybrid_electric_and_converted_electric_bus |
| 112 | Average weight of aluminum used per bus (t) | 0.9 | 0.9 | declaree | 12-meter-long urban transit bus | https://www.researchgate.net/publication/263429106_Carbon_footprint_of_the_raw_materials_of_an_urban_transit_bus_case_study_diesel_hybrid_electric_and_converted_electric_bus |
| 113 | Average weight of rubber used per bus (t) | 0.3 | 0.3 | declaree | 174lb * 4 | https://www.goodyear.com/mileage/pdf/goodyear_transit_tires.pdf |
| 114 | Life cycle buses (y) | 13 | 8 | declaree | total mileage 320,000 km / average mileage per year 24,000 km | https://en.wikipedia.org/wiki/Car_longevity#cite_note-5 |
| 117 | Number of trains | 122 | 0 | declaree / **inconnue** | — | https://fr.wikipedia.org/wiki/MI_09 / https://fr.wikipedia.org/wiki/Alt%C3%A9o |
| 118 | Average weight of steel used per train (t) | 256.3 | 256.3 | declaree | RER A  , 288 tons per train,  89% of weight for steel | https://fr.wikipedia.org/wiki/MI_09 / https://fr.wikipedia.org/wiki/Alt%C3%A9o |
| 119 | Average weight of plastic used per train (t) | 18.1 | 18.1 | declaree | RER A , 288 tons per train   6,3% of weight | https://fr.wikipedia.org/wiki/MI_09 / https://fr.wikipedia.org/wiki/Alt%C3%A9o |
| 120 | Average weight of aluminum used per train (t) | 13.5 | 13.5 | declaree | RER A , 288 tons per train   4,7% of weight | https://fr.wikipedia.org/wiki/MI_09 / https://fr.wikipedia.org/wiki/Alt%C3%A9o |
| 121 | Life cycle trains (y) | 14 | 14 | declaree | Time between the two generations of trains | https://fr.wikipedia.org/wiki/MI_09 / https://fr.wikipedia.org/wiki/Alt%C3%A9o |

### TRANSITION

16 entrées, dont **13 sourcées**.

| N° | Libellé | Noisy-Champs | République | Statut (Noisy / République) | Mode de calcul | Source |
| --- | --- | --- | --- | --- | --- | --- |
| 125 | % of maintenance residential | 1 | 0.995 | declaree | — | — |
| 126 | % of repurposed residential | 0 | 0.005 | declaree | — | No deep retrofit in the area, which was built in the  1980s-1990s |
| 127 | % of demolished residential | 0 | 0 | zero explicite / declaree | — | valide par l'utilisatrice le 8 novembre 2026 : rien n'etait demoli ni reconverti a Noisy Champ en annee de reference |
| 129 | % of maintenance commercial and public | 0.987 | 0.993 | declaree | — | — |
| 130 | % of repurposed commercial and public | 0.013 | 0.007 | declaree | 1 partially retrofitted commercial building and adaptive reuse into housing (3409m2) in 2012 > 2409/27013*(1/12) | https://www.agencerva.com/projet/noisy-le-grand-butte-verte/ |
| 131 | % of demolished commercial and public | 0 | 0 | zero explicite / declaree | — | valide par l'utilisatrice le 8 novembre 2026 : rien n'etait demoli ni reconverti a Noisy Champ en annee de reference |
| 133 | % of maintenance industrial | 1 | 0 | declaree / zero explicite | — | Relatively new industrial area |
| 134 | % of repurposed industrial | 0 | 0 | zero explicite | — | valide par l'utilisatrice le 8 novembre 2026 : rien n'etait demoli ni reconverti a Noisy Champ en annee de reference |
| 135 | % of demolished industrial | 0 | 1 | zero explicite / declaree | — | valide par l'utilisatrice le 8 novembre 2026 : rien n'etait demoli ni reconverti a Noisy Champ en annee de reference |
| 137 | % of maintenance infrastructure | 1 | 1 | declaree | — | — |
| 138 | % of demolished infrastructure | 0 | 0 | zero explicite / declaree | — | valide par l'utilisatrice le 8 novembre 2026 : rien n'etait demoli ni reconverti a Noisy Champ en annee de reference |
| 140 | % of waste produced in repurposed compared to stock | 0.2 | 0.2 | declaree | range from 10-30% | https://www.ecologie.gouv.fr/dechets-du-batiment |
| 142 | Maintenance condition residential (H=1 ; M=0,9 ; L=0,8) | 0.9 | 1 | declaree | Not optimal depending on the housing type | Google street map observations |
| 143 | Maintenance condition commercial and public (H=1 ; M=0,9 ; L=0,8) | 1 | 1 | declaree | Seem well maintained | Google street map observations |
| 144 | Maintenance condition industrial (H=1 ; M=0,9 ; L=0,8) | 0.9 | 1 | declaree | Not optimal depending on the building | Google street map observations |
| 145 | Maintenance condition infrastructure (H=1 ; M=0,9 ; L=0,8) | 0.9 | 0.9 | declaree | Not optimal depending on the street | Google street map observations |

### WASTE

55 entrées, dont **53 sourcées**.

| N° | Libellé | Noisy-Champs | République | Statut (Noisy / République) | Mode de calcul | Source |
| --- | --- | --- | --- | --- | --- | --- |
| 149 | % paper | 0.32 | 0.32 | declaree | 32% of paper is recycled (Ile de France, proxy ménager) | https://www.ordif.fr/fileadmin/DataStorageKit/ORDIF/Etudes/pdf/rapport_dma2017_ordif.pdf |
| 150 | % plastic | 0.14 | 0.14 | declaree | 14% of plastic is recycled (Ile de France, proxy ménager) | https://www.lesechos.fr/pme-regions/ile-de-france/ile-de-france-8-dechets-menagers-sur-10-non-recycles-1382745 |
| 151 | % aluminum | 0.59 | 0.59 | declaree | 49% of aluminum is recycled (France) | https://www.planetoscope.com/matieres-premieres/1793-recyclage-de-l-aluminium-en-france.html |
| 152 | % iron | 0.95 | 0.95 | declaree | 95% of iron is recycled (France) | https://www.franceenvironnement.com/sous-rubrique/recyclage-de-metaux-ferreux |
| 153 | % steel | 0.62 | 0.62 | declaree | 62% of steel is recycled (Europe) | https://www.actu-environnement.com/ae/dossiers/matieres-recyclees/recyclage-ferrailles.php |
| 154 | % zinc | 0.98 | 0.98 | declaree | 98% of zinc is recycled (France) | https://www.vmzinc.com/fr-fr/solution-durable/le-cycle-de-vie-du-zinc/fin-de-vie |
| 155 | % limestone | 0.6 | 0.6 | declaree | range from 60 % - 80% of material is mined in France when demolition | https://www.ecologie.gouv.fr/dechets-du-batiment |
| 156 | % concrete | 0.6 | 0.6 | declaree | range from 60 % - 80% of material is mined in France when demolition | https://www.ecologie.gouv.fr/dechets-du-batiment |
| 157 | % terracotta | 0.6 | 0.6 | declaree | range from 60 % - 80% of material is mined in France when demolition | https://www.ecologie.gouv.fr/dechets-du-batiment |
| 158 | % granite | 0.6 | 0.6 | declaree | range from 60 % - 80% of material is mined in France when demolition | https://www.ecologie.gouv.fr/dechets-du-batiment |
| 159 | % asphalt | 0.6 | 0.6 | declaree | range from 60 % - 80% of material is mined in France when demolition | https://www.ecologie.gouv.fr/dechets-du-batiment |
| 160 | % wood | 0.61 | 0.61 | declaree | 61% of wood is recycled (France) | https://lemontri.fr/le-recyclage-du-bois/ |
| 161 | % glass | 0.59 | 0.59 | declaree | 59% of glass is recycled (Ile de France, proxy ménager) | https://www.ordif.fr/fileadmin/DataStorageKit/ORDIF/Etudes/pdf/rapport_dma2017_ordif.pdf |
| 162 | % clothing | 0.2 | 0.2 | declaree | 20% of clothing is recycled (France) | https://multimedia.ademe.fr/infographies/infographie-mode-qqf/ |
| 163 | % rubber | 0.55 | 0.55 | declaree | 55% of the ruber from tires is recycled (France) | https://climate.selectra.com/fr/recyclage/pneu |
| 166 | % industrial waste from organic material (plant + animal) | 0.26 | 0.26 | declaree | — | https://www.actu-environnement.com/media/pdf/news-35407-chiffres-cles-dechets-2019.pdf |
| 167 | %  industrial waste from aluminum | 0.27 | 0.27 | declaree | — | https://www.actu-environnement.com/media/pdf/news-35407-chiffres-cles-dechets-2019.pdf |
| 168 | %  industrial waste from iron | 0.27 | 0.27 | declaree | — | https://www.actu-environnement.com/media/pdf/news-35407-chiffres-cles-dechets-2019.pdf |
| 169 | %  industrial waste from steel | 0.27 | 0.27 | declaree | — | https://www.actu-environnement.com/media/pdf/news-35407-chiffres-cles-dechets-2019.pdf |
| 170 | %  industrial waste from wood | 0.1 | 0.1 | declaree | — | https://www.actu-environnement.com/media/pdf/news-35407-chiffres-cles-dechets-2019.pdf |
| 171 | %  industrial waste from paper | 0.34 | 0.34 | declaree | — | https://www.actu-environnement.com/media/pdf/news-35407-chiffres-cles-dechets-2019.pdf |
| 172 | %  industrial waste from plastic | 0.13 | 0.13 | declaree | — | https://www.actu-environnement.com/media/pdf/news-35407-chiffres-cles-dechets-2019.pdf |
| 173 | %  industrial waste from glass | 0.13 | 0.13 | declaree | — | https://www.actu-environnement.com/media/pdf/news-35407-chiffres-cles-dechets-2019.pdf |
| 174 | %  industrial waste from rubber | 0.05 | 0.05 | declaree | — | https://www.actu-environnement.com/media/pdf/news-35407-chiffres-cles-dechets-2019.pdf |
| 177 | % organic waste food | 0.009 | 0.009 | declaree | For Paris, 28 970 / 900 000  ton is composted (0,03%), meaning 0,97 is thrown away  and 30% of what we consume is wasted (0,30*(consumption plant+ani… | https://www.ordif.fr/fileadmin/DataStorageKit/ORDIF/Etudes/pdf/rapport_dma2017_ordif.pdf |
| 178 | % organic waste greenspaces | 0.17 | 0.17 | declaree | — | https://www.apur.org/sites/default/files/documents/dechets_proximite.pdf |
| 181 | % paper | 0.87 | 0.87 | declaree | 87% of paper is incinerated (proxy Ile de France emballage) and remain 1-0,32 from recycled | https://www.ordif.fr/fileadmin/DataStorageKit/ORDIF/Etudes/pdf/rapport_dma2017_ordif.pdf |
| 182 | % plastic | 0.87 | 0.87 | declaree | 87% of plastic  is incinerated (proxy Ile de France emballage) and remain 1-0,14 from recycled | https://www.ordif.fr/fileadmin/DataStorageKit/ORDIF/Etudes/pdf/rapport_dma2017_ordif.pdf |
| 183 | %  aluminum | 0.9 | 0.9 | declaree | 90% of aluminum incinerated in France > 10% going to the landfill | https://www.senat.fr/rap/o98-415/o98-41523.html |
| 184 | % wood | 0.28 | 0.28 | declaree | 61% of wood in France is recycled, 28% is incinerated, 11% to landfill. | https://lemontri.fr/le-recyclage-du-bois/ |
| 185 | % clothing | 0.941 | 0.941 | declaree | 94,1% of all waste (proxy) is incinerated in Ile de France and remain (1-0,20) from recycled | https://www.ordif.fr/fileadmin/DataStorageKit/ORDIF/Etudes/pdf/rapport_dma2017_ordif.pdf |
| 186 | % rubber | 0.941 | 0.941 | declaree | 94,1% of all waste (proxy) is incinerated in Ile de France and remain (1-0,55) from recycled | https://www.ordif.fr/fileadmin/DataStorageKit/ORDIF/Etudes/pdf/rapport_dma2017_ordif.pdf |
| 189 | % paper | 0.13 | 0.13 | declaree | 13% of paper is going to the landfill (proxy Ile de France emballage) and remain 1-0,32 from recycled | https://www.ordif.fr/fileadmin/DataStorageKit/ORDIF/Etudes/pdf/rapport_dma2017_ordif.pdf |
| 190 | % plastic | 0.13 | 0.13 | declaree | 13% of plastic  is igoing to the landfill  (proxy Ile de France emballage) and remain 1-0,14 from recycled | — |
| 191 | % aluminum | 0.1 | 0.1 | declaree | 90% of aluminum incinerated in France > 10% going to the landfill | https://www.senat.fr/rap/o98-415/o98-41523.html |
| 192 | % steel | 0.62 | 0.62 | declaree | 62%  of steel  is going to the landfill (proxy construction Paris metabolism, removed packaging which is minor quantity) remain 1-0,59 from recycled | http://metabolisme.paris.fr/#article/matter/paris |
| 193 | % iron | 0.62 | 0.62 | declaree | 62%  of iron  is going to the landfill (proxy construction Paris metabolism, removed packaging which is minor quantity) remain 1-0,59 from recycled | http://metabolisme.paris.fr/#article/matter/paris |
| 194 | % zinc | 0.62 | 0.62 | declaree | 62%  of zinc  is going to the landfill (proxy construction Paris metabolism, removed packaging which is minor quantity) remain 1-0,59 from recycled | http://metabolisme.paris.fr/#article/matter/paris |
| 195 | % concrete | 0.62 | 0.62 | declaree | 62%  of concrete  is going to the landfill (proxy construction Paris metabolism, removed packaging which is minor quantity) remain 1-0,02 from recycl… | http://metabolisme.paris.fr/#article/matter/paris |
| 196 | % limestone | 0.62 | 0.62 | declaree | 62%  of limestone  is going to the landfill (proxy construction Paris metabolism, removed packaging which is minor quantity) remain 1-0,02 from recyc… | http://metabolisme.paris.fr/#article/matter/paris |
| 197 | % terracotta | 0.62 | 0.62 | declaree | 62%  of terracotta  is going to the landfill (proxy construction Paris metabolism, removed packaging which is minor quantity) remain 1-0,02 from recy… | http://metabolisme.paris.fr/#article/matter/paris |
| 198 | % granite | 0.62 | 0.62 | declaree | 62%  of granite  is going to the landfill (proxy construction Paris metabolism, removed packaging which is minor quantity) remain 1-0,02 from recycled | http://metabolisme.paris.fr/#article/matter/paris |
| 199 | %  asphalt | 0.62 | 0.62 | declaree | 62%  of asphalt  is going to the landfill (proxy construction Paris metabolism, removed packaging which is minor quantity) no remain cause none is re… | http://metabolisme.paris.fr/#article/matter/paris |
| 200 | %  wood | 0.72 | 0.72 | declaree | 61% of wood in France is recycled, 28% is incinerated, 11% to landfill. | https://lemontri.fr/le-recyclage-du-bois/ |
| 201 | % glass | 1 | 1 | declaree | only option apart from recycling | — |
| 202 | % clothing | 0.059 | 0.059 | declaree | 5,9% of all waste (proxy with methan + compost added to landfill <0,9%) is going to the landfill  in Ile de France and remain (1-0,20) from recycled | https://www.ordif.fr/fileadmin/DataStorageKit/ORDIF/Etudes/pdf/rapport_dma2017_ordif.pdf |
| 203 | %  rubber | 0.059 | 0.059 | declaree | 5,9% of all waste (proxy with methan + compost added to landfill <0,9%) is going to the landfill  in Ile de France and remain (1-0,55) from recycled | https://www.ordif.fr/fileadmin/DataStorageKit/ORDIF/Etudes/pdf/rapport_dma2017_ordif.pdf |
| 206 | % steel | 0.38 | 0.38 | declaree | 38% of steel  is exported (proxy construction Paris metabolism) | http://metabolisme.paris.fr/#article/matter/paris |
| 207 | % iron | 0.38 | 0.38 | declaree | 38% of iron  is exported (proxy construction Paris metabolism) | http://metabolisme.paris.fr/#article/matter/paris |
| 208 | % zinc | 0.38 | 0.38 | declaree | 38% of zinc  is exported (proxy construction Paris metabolism) | http://metabolisme.paris.fr/#article/matter/paris |
| 209 | % concrete | 0.38 | 0.38 | declaree | 38% of concrete is exported (proxy construction Paris metabolism) | http://metabolisme.paris.fr/#article/matter/paris |
| 210 | % limestone | 0.38 | 0.38 | declaree | 38% of limestone is exported (proxy construction Paris metabolism) | http://metabolisme.paris.fr/#article/matter/paris |
| 211 | % terracotta | 0.38 | 0.38 | declaree | 38% of terracotta  is exported (proxy construction Paris metabolism) | http://metabolisme.paris.fr/#article/matter/paris |
| 212 | % granite | 0.38 | 0.38 | declaree | 38% of granite  is exported (proxy construction Paris metabolism) | http://metabolisme.paris.fr/#article/matter/paris |
| 213 | % asphalt | 0.38 | 0.38 | declaree | 38% of asphalt is exported (proxy construction Paris metabolism) | http://metabolisme.paris.fr/#article/matter/paris |

**Couverture d'ensemble : 133 entrées sourcées sur 151.** Les entrées sans source sont, pour l'essentiel, celles de la section PRODUCTION, qui sont propres au site et n'ont pas de référence nationale, et le taux de gaspillage alimentaire du classeur, remplacé en profil V1 par une valeur sourcée.

## 3. Les coefficients internes au moteur

Ces nombres ne sont pas saisis par l'utilisateur : ils vivent dans le code, et chacun y porte sa source comme attribut. Les valeurs **en gras** diffèrent d'un profil à l'autre.

### Batiments

| Coefficient | Valeur |
| --- | --- |
| `haussmannian_limestone` | 0.74 |
| `collective_concrete` | 1 |
| `individual_concrete` | 0.8 |
| `individual_millstone` | 1.30909 |
| `collective_brick` | 0.639513 |
| `individual_brick` | 0.693333 |
| `collective_timber_frame` | 0.06048 |
| `individual_timber_frame` | 0.04494 |
| `collective_masonry_concrete` | 0.238 |
| `individual_masonry_concrete` | 0.621 |
| `collective_timber_frame_concrete` | 0.2185 |
| `individual_timber_frame_concrete` | 0.343 |
| `collective_masonry_steel` | 0.02165 |
| `individual_masonry_steel` | 0.03621 |
| `collective_timber_frame_steel` | 0.0175 |
| `individual_timber_frame_steel` | 0.03409 |
| `individual_terracotta` | 0.045 |
| `haussmannian_iron` | 0.054 |
| `collective_steel_per_t_concrete` | 0.0395 |
| `individual_steel_per_m2` | 0.03245 |
| `haussmannian_zinc` | 0.099 |
| `haussmannian_glass` | 0.043 |
| `collective_glass` | 0.015 |
| `individual_glass` | 0.015 |
| `haussmannian_wood` | 0.034 |
| `collective_wood` | 0.00981273 |
| `individual_wood` | 0.01491 |
| `millstone_wood` | 0.02751 |
| `commercial_haussmannian_limestone` | 0.98 |
| `commercial_concrete` | 1 |
| `commercial_brick` | 0.97336 |
| `commercial_timber_frame` | 0.06048 |
| `commercial_masonry_concrete` | 0.46524 |
| `commercial_timber_frame_concrete` | 0.3735 |
| `commercial_masonry_steel` | 0.0236 |
| `commercial_timber_frame_steel` | 0.0175 |
| `commercial_haussmannian_iron` | 0.054 |
| `commercial_steel_per_t_concrete` | 0.0395 |
| `commercial_haussmannian_glass` | 0.01 |
| `commercial_glass` | 0.0085 |
| `commercial_haussmannian_wood` | 0.016 |
| `commercial_wood` | 0.00981273 |
| `industrial_concrete` | 1.25 |
| `industrial_steel_per_t_concrete` | 0.0395 |
| `industrial_wood` | 0.00564375 |

*Source* : coefficients du classeur, sauf l'acier du logement individuel : 0,03245 t/m2 au lieu de 0,00395, mediane RASMI pour la maison individuelle en beton arme d'Europe de l'Ouest, retenue le 9 novembre 2026. Fishman, Mastrucci, Peled, Saxe, van Ruijven, RASMI: Global Ranges of Building Material Intensities Differentiated by Region, Structure, and Function, Scientific Data 11:418 (2024), https://doi.org/10.1038/s41597-024-03190-7 ; jeu de donnees https://doi.org/10.5281/zenodo.10782341, version 20230905, region OECD_EU15, medianes Bois des typologies en beton, en brique et en meuliere, et de l'industriel : decision S89. ratios de volume de bois par element d'ouvrage (methode de classement du ministere de l'Equipement pour l'article 21-V de la loi sur l'air), tels qu'appliques par le CNDB, « Construire avec le bois n° 3 -- Logement individuel », 2005, tableaux « Evaluation des cubages de bois utilises » ; https://www.cndb.org/site/wp-content/uploads/2018/10/etude-de-cas-3-logement_individuel-2005.pdf ; masse volumique : norme EN 338, bois de structure resineux de classe C24 : masse volumique moyenne de 420 kg/m3 (valeur de la norme, non verifiee en ligne le 11 novembre 2026) ; decision S89, 13 novembre 2026

**Sources et réserves complémentaires**

- Béton des variantes en brique et en bois (`*_masonry_concrete`, `*_timber_frame_concrete`)
    - *source* : RASMI, structures M (maconnerie) et T (bois), region OECD_EU15, medianes du fichier MI_ranges_20230905.xlsx (Zenodo 10.5281/zenodo.10782341) ; decision S78 de l'utilisatrice, 11 novembre 2026
    - *réserve* : RASMI ne separe pas les fondations : c'est tout le beton du batiment (fondations, dalles, planchers) ; la mediane du non-residentiel en bois repose sur un seul point de donnees reel ; l'acier est compte a part depuis S86
- Acier des variantes en brique et en bois (`*_masonry_steel`, `*_timber_frame_steel`)
    - *source* : RASMI, structures M (maconnerie) et T (bois), region OECD_EU15, medianes de l'acier du fichier MI_ranges_20230905.xlsx (Zenodo 10.5281/zenodo.10782341) ; decision S86, 13 novembre 2026
    - *réserve* : RASMI ne separe pas les armatures : c'est tout l'acier du batiment ; le commercial et public en bois prend la mediane du logement collectif en bois (17,5 kg/m2), celle du non-residentiel (29,02 kg/m2) ne reposant sur aucun point de donnees reel ; pas d'acier pour la meuliere
- Bois de structure du non-résidentiel selon RASMI, 5 kg/m2 : **valeur écartée**
    - *source* : RASMI, structure T (bois), region OECD_EU15, medianes du fichier MI_ranges_20230905.xlsx (Zenodo 10.5281/zenodo.10782341), lu le 11 novembre 2026
    - *réserve* : proxy : bois du logement collectif en bois (CNDB, 60,5 kg/m2, tout le bois du batiment), decisions S77 et S87. La mediane RASMI du non-residentiel (5 kg/m2) n'est pas retenue : elle repose sur un seul point de donnees reel, complete par des donnees synthetiques d'autres regions

### Batiments — batiments agricoles

| Parametre | Valeur | Source |
| --- | --- | --- |
| Hangar type | 20 x 30 m, 6 m sous toiture, pente 15 degres, portique tous les 6 m | hangar type valide par l'utilisatrice le 11 novembre 2026 (S73), d'apres Terre Solaire, « Hangar agricole : regles de construction et prix du batiment », 2022, mis a jour en 2025 : ossature, bardage en tole ou bois, couverture en bacs acier nervures ; exemple de toiture de 600 m2. https://terresolaire.com/Blog/batiment-solaire/hangar-agricole-regles-de-construction-et-prix-du-batiment/ ; hypothes… |
| Epaisseur du dallage | 0.12 m | Chambre d'agriculture de Bretagne, enquete sur les sols beton en volailles de chair : epaisseur moyenne de 12 cm, de 8 a 15 cm. Retenu par l'utilisatrice le 11 novembre 2026 (S73). https://bretagne.chambres-agriculture.fr/fileadmin/user_upload/Bretagne/179_Inst-Bretagne/2-Accompagnements/PDF/enquete_sol_beton_volailles_de_chair.pdf |
| Densite du beton | 2.5 t/m3 | densite du beton du module batiments, 2,5 t/m3 |
| Tole d'acier, couverture et bardage | 7.18 kg/m2 | Tata Steel, fiche technique Cobacier 1003 : 7,18 kg/m2 pour une tole de 0,75 mm ; meme valeur pour le Coveo 4.40, dans une fourchette de 6,9 a 8 kg/m2 selon les profils. https://www.tatasteeleurope.com/sites/default/files/Fiche%20technique%20Cobacier%201003.pdf |
| Armatures | 0.0395 t/t de beton | ratio d'acier du bati industriel du classeur, 0,0395 t par t de beton (son acier divise par son beton), applique au dallage, aux plots et aux poteaux |
| Charpente bois | 0.025 m3/m2 couvert | calculateur de cubage de charpente (DTU 31.1, Eurocode 5) : 0,025 a 0,045 m3 de bois par m2 de toiture selon le type de charpente ; bas de la fourchette, les poteaux etant en beton. https://travail-industrie.com/outils/calculateur-cubage-bois-charpente ; ratio general de charpente, non specifique aux hangars agricoles ; une note de calcul de charpentier le preciserait |
| Densite du bois | 0.42 t/m3 | norme EN 338, bois de structure resineux de classe C24 : masse volumique moyenne de 420 kg/m3 (valeur de la norme, non verifiee en ligne le 11 novembre 2026) |
| Duree de vie | 40 ans | decision de l'utilisatrice du 11 novembre 2026 (S73), entre les 20 ans de la duree fiscale des batiments d'elevage (BOFiP, BOI-BA-BASE-20-30-10-30) et les 50 ans de duree de vie de conception des Eurocodes |

### Infrastructures

| Coefficient | Valeur |
| --- | --- |
| `roadway_asphalt_t_per_m2` | 0.36 |
| `parking_asphalt_t_per_m2` | 0.144 |
| `granite_t_per_m2` | 0.4 |
| `rails_steel_t_per_m` | 0.2412 |
| `roadway_aggregate_t_per_m2` | 0.56 |
| `parking_aggregate_t_per_m2` | 0.336 |

*Source* : enrobe, granit et rails repris a l'identique du classeur, qui les documente avec leur raisonnement ; aucun ecart entre documentation et formule active. Granulats sous l'enrobe : profil V1, decision S88 (epaisseurs du guide de Nantes Metropole, masse volumique FHWA)

### Espaces vegetalises

| Coefficient | Valeur |
| --- | --- |
| `biomass_by_tree_t` | 3 |
| `herbaceous_biomass_t_per_m2` | 0.001 |
| `shrub_biomass_t_per_m2` | 0.00164 |
| `trees_lifetime_years` | 40 |
| `trees_lifetime_source` | Grenoble-Alpes Metropole, « Charte de l'arbre : guide technique en faveur de la protection et du developpement du patrimoine arbore sur les espaces publics », 2019 : « un arbre en ville vit en moyenne 40 ans », 40 a 50 ans ailleurs dans le document, maximum d'environ 80 ans sous le microclimat urbain, contre au moins 100 ans pour un arbre se developpant librement hors ville. Les 100 ans du classeur sont cette derniere valeur. Retenu le 9 novembre 2026 |

*Source* : biomasse arboree : hypothese moyenne de 3 t par arbre validee le 7 novembre 2026, a affiner selon essences, diametres et hauteurs ; coefficient herbace repris du classeur (1 kg/m2, observation de terrain) ; strate arbustive : Poley, Laskin et McDermid, « Quantifying Aboveground Biomass of Shrubs Using Spectral and Structural Metrics Derived from UAS Imagery », Remote Sensing 12(14), 2199 (2020), https://doi.org/10.3390/rs12142199 : environ 17 600 kg de biomasse aerienne sur environ 10 800 m2 couverts d'arbustes (bouleaux et saules de moins de 2 m, prairie de montagne du parc national de Banff), soit 1,64 kg par m2 de surface couverte. Mesure hors ville ; l'article ne precise pas s'il s'agit de masse seche. Decision S93, 20 novembre 2026

### Agriculture — production vegetale

**`DEFAULT_PARAMETERS`**

- **cereales**
    - `yield_t_ha` : 7.0
    - `nitrogen_t_ha` : 0.15
    - `validated` : 2026-11-09
    - *source* : Agreste, Statistique agricole annuelle 2022, chiffres definitifs, « Chiffres et donnees » n. 19, decembre 2023 : 60 633 266 t sur 9 005 013 ha en 2022, soit 67 q/ha, et 67 632 378 t sur 9 317 739 ha en 2021, soit 72,6 q/ha. La moyenne des deux annees fait 69,8 q/ha, soit les 7 t/ha retenus a 0,3 % pres. Par culture en 2022 : ble tendre 71 q/ha, orge 66, mais grain 76 ; Agreste, « Enquete Pratiques culturales en grandes cultures 2021, principaux resultats », Chiffres et donnees n. 13, septembre 2024, azote mineral seul : ble tendre 166,2 kg/ha, mais grain 143,0, orge d'hiver 130,2, orge de printemps 118,2. Les 150 kg/ha retenus tombent au milieu de cette fourchette
- **fruits_legumes**
    - `yield_t_ha` : 20.1
    - `nitrogen_t_ha` : 0.15
    - `validated` : 2026-11-09
    - *source* : FranceAgriMer, « Les chiffres-cles de la filiere Fruits & Legumes frais et transformes en 2024 » : legumes 5 938 410 t sur 272 621 ha, soit 21,8 t/ha, et fruits 2 578 186 t sur 150 509 ha, soit 17,1 t/ha. L'utilisatrice a confirme le 9 novembre 2026 que sa categorie couvre les fruits : l'ensemble donne 8 516 596 t sur 423 130 ha, soit 20,1 t/ha. C'est cette valeur qui est retenue, au lieu des 25 t/ha de travail ; aucune moyenne nationale n'existe pour l'azote des cultures legumieres. Le CTIFL le constate lui-meme dans « Fertilisation azotee des cultures legumieres », INFOSCTIFL hors-serie n. 11, novembre 2021, coordonne par F. Lecompte (INRAE) : la publication ne donne aucune moyenne d'ensemble, et ses plafonds regionaux vont de 20 kg N/ha pour le navet en Ile-de-France a 750 pour la tomate sous abri en Occitanie. Decision S52 de l'utilisatrice du 9 novembre 2026 : on prend la dose cerealiere en proxy, soit 0,15 t/ha ; proxy, non une mesure. Les valeurs par espece que le CTIFL cite encadrent ce proxy sans le confirmer : 70 kg N/ha pour la mache, 100 pour la laitue sous abri, dont le prelevement reel n'est que de 50 a 80, mais jusqu'a 300 de plafond pour la courgette dans trois regions

**`DEFAULT_LIVESTOCK_PARAMETERS`**

- **poulet_chair**
    - `rotations_per_year` : 7.2
    - `live_weight_kg` : 1.93
    - `feed_per_cycle_kg` : aliment_complet 3.11
    - `homogeneous_feed_units` : True
    - `water_footprint_l_per_kg_meat` : 4325.0
    - `day_per_animal_per_water_watering` : 0.28
    - `carcass_weight_kg` : 1.5
    - `cycle_duration_days` : 35.7
    - `mortality` : 0.039
    - `validated_by_user` : True
    - *source* : ITAVI, performances techniques et couts de production en volailles de chair, resultats 2022, type standard. Aliment par cycle calcule (indice de consommation 1,612 x poids vif). Poids pret a cuire de 1,5 kg : volaille-francaise.fr, retenu par l'utilisatrice le 9 novembre 2026 ; c'est le milieu d'une fourchette de 1,2 a 1,7 kg donnee pour des poulets de 42 a 110 jours, quand nos 1,93 kg de poids vif sont ceux du standard a 35,7 jours : les deux populations ne coincident pas, et le rendement de 77,7 % qui en resulte est haut pour un pret a cuire. Empreinte eau : OiEau, 2023, moyenne mondiale, principalement verte. Abreuvement : Ward et McKague, « Les exigences en eau des animaux d'elevage », fiche technique 23-024, fevrier 2023, ministere de l'Agriculture de l'Ontario (MAAARO)
- **porc_charcutier**
    - `rotations_per_year` : 2.27
    - `live_weight_kg` : 122.4
    - `feed_per_cycle_kg` : aliment_complet 222
    - `homogeneous_feed_units` : True
    - `water_footprint_l_per_kg_meat` : 5988.0
    - `day_per_animal_per_water_watering` : 9.0
    - `carcass_weight_kg` : 95.5
    - `cycle_duration_days` : 161.0
    - `mortality` : —
    - `validated_by_user` : True
    - *source* : IFIP GT-Porc 2024 pour le poids vif et la duree de presence ; Agreste infos rapides n. 74, juin 2024, pour le poids de carcasse. Rotations et aliment calcules. Empreinte eau : OiEau, 2023. Abreuvement : Ward et McKague, « Les exigences en eau des animaux d'elevage », fiche technique 23-024, fevrier 2023, ministere de l'Agriculture de l'Ontario (MAAARO)
- **bovin_viande**
    - `rotations_per_year` : 0.75
    - `live_weight_kg` : 650.0
    - `feed_per_cycle_kg` : mais_ensilage_matiere_seche 2775, paille_brut 130, ble_brut 260, tourteau_soja_brut 450, mineraux_vitamines_brut 38
    - `homogeneous_feed_units` : False
    - `water_footprint_l_per_kg_meat` : 15415.0
    - `day_per_animal_per_water_watering` : 50.0
    - `carcass_weight_kg` : 350.0
    - `cycle_duration_days` : 426.0
    - `mortality` : —
    - `validated_by_user` : True
    - *source* : Institut de l'Elevage, reperes techniques et economiques pour produire des jeunes bovins a partir de veaux sevres. Systeme jeunes bovins mixtes abattus a 17 mois ; reperes issus d'une compilation de 2011. Rotations calculees (165 animaux pour 220 places). Empreinte eau : OiEau, 2023. Abreuvement : 50 L/jour retenus par l'utilisatrice le 9 novembre 2026, dans la fourchette de 27 a 55 de Ward et McKague, « Les exigences en eau des animaux d'elevage », fiche technique 23-024, fevrier 2023, ministere de l'Agriculture de l'Ontario (MAAARO)

**Sources et réserves complémentaires**

- Eau d'irrigation, 1900 t par hectare irrigué
    - *source* : SDES, « L'irrigation des surfaces agricoles : evolution entre 2010 et 2020 », Datalab Essentiel, fevrier 2024 : 1 900 m3 par hectare irrigue en 2020, contre 1 920 en 2010, sur 1,8 million d'hectares irrigues en France metropolitaine. Retenu le 9 novembre 2026

### Agriculture — production animale

**`DEFAULT_PARAMETERS`**

- **poulet_chair**
    - `rotations_per_year` : 7.2
    - `live_weight_kg` : 1.93
    - `feed_per_cycle_kg` : aliment_complet 3.11
    - `homogeneous_feed_units` : True
    - `water_footprint_l_per_kg_meat` : 4325.0
    - `day_per_animal_per_water_watering` : 0.28
    - `carcass_weight_kg` : 1.5
    - `cycle_duration_days` : 35.7
    - `mortality` : 0.039
    - `validated_by_user` : True
    - *source* : ITAVI, performances techniques et couts de production en volailles de chair, resultats 2022, type standard. Aliment par cycle calcule (indice de consommation 1,612 x poids vif). Poids pret a cuire de 1,5 kg : volaille-francaise.fr, retenu par l'utilisatrice le 9 novembre 2026 ; c'est le milieu d'une fourchette de 1,2 a 1,7 kg donnee pour des poulets de 42 a 110 jours, quand nos 1,93 kg de poids vif sont ceux du standard a 35,7 jours : les deux populations ne coincident pas, et le rendement de 77,7 % qui en resulte est haut pour un pret a cuire. Empreinte eau : OiEau, 2023, moyenne mondiale, principalement verte. Abreuvement : Ward et McKague, « Les exigences en eau des animaux d'elevage », fiche technique 23-024, fevrier 2023, ministere de l'Agriculture de l'Ontario (MAAARO)
- **porc_charcutier**
    - `rotations_per_year` : 2.27
    - `live_weight_kg` : 122.4
    - `feed_per_cycle_kg` : aliment_complet 222
    - `homogeneous_feed_units` : True
    - `water_footprint_l_per_kg_meat` : 5988.0
    - `day_per_animal_per_water_watering` : 9.0
    - `carcass_weight_kg` : 95.5
    - `cycle_duration_days` : 161.0
    - `mortality` : —
    - `validated_by_user` : True
    - *source* : IFIP GT-Porc 2024 pour le poids vif et la duree de presence ; Agreste infos rapides n. 74, juin 2024, pour le poids de carcasse. Rotations et aliment calcules. Empreinte eau : OiEau, 2023. Abreuvement : Ward et McKague, « Les exigences en eau des animaux d'elevage », fiche technique 23-024, fevrier 2023, ministere de l'Agriculture de l'Ontario (MAAARO)
- **bovin_viande**
    - `rotations_per_year` : 0.75
    - `live_weight_kg` : 650.0
    - `feed_per_cycle_kg` : mais_ensilage_matiere_seche 2775, paille_brut 130, ble_brut 260, tourteau_soja_brut 450, mineraux_vitamines_brut 38
    - `homogeneous_feed_units` : False
    - `water_footprint_l_per_kg_meat` : 15415.0
    - `day_per_animal_per_water_watering` : 50.0
    - `carcass_weight_kg` : 350.0
    - `cycle_duration_days` : 426.0
    - `mortality` : —
    - `validated_by_user` : True
    - *source* : Institut de l'Elevage, reperes techniques et economiques pour produire des jeunes bovins a partir de veaux sevres. Systeme jeunes bovins mixtes abattus a 17 mois ; reperes issus d'une compilation de 2011. Rotations calculees (165 animaux pour 220 places). Empreinte eau : OiEau, 2023. Abreuvement : 50 L/jour retenus par l'utilisatrice le 9 novembre 2026, dans la fourchette de 27 a 55 de Ward et McKague, « Les exigences en eau des animaux d'elevage », fiche technique 23-024, fevrier 2023, ministere de l'Agriculture de l'Ontario (MAAARO)

**Sources et réserves complémentaires**

- Teneur en matière sèche de l'ensilage de maïs, 0.325
    - *source* : ARVALIS, « Oui, le stade 32-33 % MS plante entiere est le meilleur compromis pour recolter du mais », 25 aout 2022 ; valeur retenue au milieu de la cible publiee, fourchette silo de 30 a 35 %
- Abreuvement du poulet de chair
    - *source* : Ward et McKague, « Les exigences en eau des animaux d'elevage », fiche technique 23-024, fevrier 2023, ministere de l'Agriculture de l'Ontario (MAAARO)
    - *réserve* : 0,28 L/jour est la consommation courante en hiver, automne et printemps ; la fiche donne 0,45 L/jour en ete. Aucune moyenne annuelle n'est publiee, et je n'en calcule pas
- Abreuvement du porc charcutier
    - *source* : Ward et McKague, « Les exigences en eau des animaux d'elevage », fiche technique 23-024, fevrier 2023, ministere de l'Agriculture de l'Ontario (MAAARO)
    - *réserve* : 9 L/jour est la moyenne de la fourchette 7,3 a 10 publiee pour la classe 70 a 110 kg, qui couvre nos 122,4 kg de poids vif par son extremite haute
- Abreuvement du bovin à l'engrais
    - *source* : Ward et McKague, « Les exigences en eau des animaux d'elevage », fiche technique 23-024, fevrier 2023, ministere de l'Agriculture de l'Ontario (MAAARO)
    - *réserve* : 50 L/jour est la valeur retenue par l'utilisatrice le 9 novembre 2026. La fiche ontarienne donne 27 a 55 L/jour en finition de 364 a 636 kg, de moyenne 41 : les 50 L sont dans la fourchette, un peu au-dessus de la moyenne

### Consommation des habitants

**Les 25 ratios de référence, comparés à ceux du classeur**

| N° | Classeur | Modèle V1 | Écart | Source V1 |
| --- | --- | --- | --- | --- |
| 63 | 182.5 | **269.6** | +47.7% | ministere de l'Agriculture et de la Souverainete alimentaire, infographie « La consommation alimentaire », juin 2026, chiffres 2023-2024, d'apres Agreste Graph'Agri 2025 ; https://agriculture.gouv.fr… |
| 64 | 84.5 | **254.3** | +200.9% | ministere de l'Agriculture et de la Souverainete alimentaire, infographie « La consommation alimentaire », juin 2026, chiffres 2023-2024, d'apres Agreste Graph'Agri 2025 ; https://agriculture.gouv.fr… |
| 65 | 547.5 | **582.5** | +6.4% | eau : 1,5 litre par jour x 365, d'apres passeportsante.net, source du classeur pour l'entree n° 65 ; vin : ministere de l'Agriculture et de la Souverainete alimentaire, infographie « La consommation… |
| 66 | 0.3 | **0.114526** | -61.8% | ADEME, dossier « Gaspillage alimentaire », chiffres 2021 d'apres Eurostat : 4 083 000 t pour les menages, soit 60 kg par habitant et par an ; https://economie-circulaire.ademe.fr/gaspillage-alimentai… |
| 69 | 31.5 | **17.222** | -45.3% | France Strategie, « Emballages menagers : quel cadre d'organisation ? », note d'analyse n° 131, janvier 2024, d'apres Citeo et Adelphe, Rapport d'activite 2021 (79 kg/habitant en 2021) et SYDEREP (AD… |
| 70 | 69.4 | **17.222** | -75.2% | France Strategie, « Emballages menagers : quel cadre d'organisation ? », note d'analyse n° 131, janvier 2024, d'apres Citeo et Adelphe, Rapport d'activite 2021 (79 kg/habitant en 2021) et SYDEREP (AD… |
| 71 | 85.9 | **39.026** | -54.6% | France Strategie, « Emballages menagers : quel cadre d'organisation ? », note d'analyse n° 131, janvier 2024, d'apres Citeo et Adelphe, Rapport d'activite 2021 (79 kg/habitant en 2021) et SYDEREP (AD… |
| 74 | 5.2 | 5.2 | — | idem |
| 75 | 17 | 17 | — | idem |
| 76 | 20 | 20 | — | idem |
| 79 | 8.4 | 8.4 | — | idem |
| 80 | 66.6 | 66.6 | — | idem |
| 81 | 50 | 50 | — | idem |
| 82 | 6 | 6 | — | idem |
| 83 | 2 | 2 | — | idem |
| 84 | 2 | 2 | — | idem |
| 87 | 2.3 | 2.3 | — | idem |
| 88 | 0.11 | 0.11 | — | idem |
| 89 | 4.8 | 4.8 | — | idem |
| 90 | 2 | 2 | — | idem |
| 91 | 5 | 5 | — | idem |
| 94 | 140 | 140 | — | idem |
| 95 | 56 | 56 | — | idem |
| 96 | 11.2 | 11.2 | — | idem |
| 97 | 12 | **10** | -16.7% | hypothese de l'analyse de cycle de vie de l'ADEME (2018), 10 ans, citee par HOP, « Lave-linge : une durabilite qui prend l'eau ? », 2019. Le meme rapport donne 7 a 8 ans de duree mesuree pour le lave… |

**Les postes ajoutés en profil V1**

| Poste | Ratio | Source |
| --- | --- | --- |
| `emballages_acier` | 3.555 kg/habitant/an | France Strategie, « Emballages menagers : quel cadre d'organisation ? », note d'analyse n° 131, janvier 2024, d'apres Citeo et Adelphe, Rapport d'activite 2021 (79 kg/habitant en 2021) et SYDEREP (ADEME, 2022) pour la r… |
| `emballages_aluminium` | 1.58 kg/habitant/an | France Strategie, « Emballages menagers : quel cadre d'organisation ? », note d'analyse n° 131, janvier 2024, d'apres Citeo et Adelphe, Rapport d'activite 2021 (79 kg/habitant en 2021) et SYDEREP (ADEME, 2022) pour la r… |
| recyclage de l'acier d'emballage (S61) | 92% | taux de recyclage de l'acier d'emballage : Citeo, « Emballages en acier : tri, reemploi et recyclage » : l'acier represente 4,5 % des emballages menagers mis sur le marche en France, soit environ 241 000 t, recyclees a… |

**La recomposition de l'alimentation, catégorie par catégorie**

| Catégorie publiée | Quantité | Origine retenue | Remarque |
| --- | --- | --- | --- |
| produits laitiers | 119 kg | animale | fromages et laits compris ; masse brute, eau du lait incluse |
| cereales | 112 kg | vegetale | pain et produits transformes compris |
| viandes | 88 kg | animale | equivalent carcasse, et non masse achetee par le menage |
| pommes de terre | 48 kg | vegetale | — |
| vins | 35 l | boisson | ajoutee a l'eau de boisson sur decision du 8 novembre 2026 : la nomenclature ne connait que vegetal, animal et boisson, et le vin entre ree… |
| sucre | 28 kg | vegetale | — |
| pommes | 24 kg | vegetale | — |
| tomates | 24 kg | vegetale | — |
| oranges | 21 kg | vegetale | — |
| oeufs | 14 kg | animale | — |
| huiles | 11 kg | vegetale | — |
| poissons et produits de la mer | 33.3 kg | animale | ajoute le 9 novembre 2026 a la demande de l'utilisatrice. FranceAgriMer, « Peche et aquaculture, fiche filiere », edition de janvier 2023 :… |
| legumes secs | 1.6 kg | vegetale | ajoute le 9 novembre 2026 a la demande de l'utilisatrice. Etude Nutrimetrie 2024, menee par C-Ways et financee par treize interprofessions… |

*Source* : ministere de l'Agriculture et de la Souverainete alimentaire, infographie « La consommation alimentaire », juin 2026, chiffres 2023-2024, d'apres Agreste Graph'Agri 2025 ; https://agriculture.gouv.fr/infographie-la-consommation-alimentaire

**Sources et réserves complémentaires**

- Poissons et produits de la mer, ajoutés le 9 novembre 2026
    - *réserve* : les 33,3 kg sont un EQUIVALENT POIDS VIF : l'animal entier, aretes et visceres compris, quand une bonne part de cette masse n'entre jamais dans un logement. La categorie animale melange donc desormais trois bases -- equivalent carcasse pour la viande, equivalent poids vif pour le poisson, poids de produit pour les laitages et les oeufs. L'utilisatrice l'a accepte le 9 novembre 2026 (S49 a) : c'est la seule valeur publiee, et la reserve pesait deja sur le reste de la categorie.
- Légumes secs, ajoutés le 9 novembre 2026
    - *réserve* : les 1,6 kg sont une moyenne par ADULTE et non par habitant : les enfants ne sont pas dans l'echantillon, et le chiffre est donc legerement surestime rapporte a la population entiere. L'etude ne dit pas non plus s'il s'agit de poids sec ou de poids cuit, ce qui change la masse d'un facteur deux a trois. Le poste est petit -- 0,6 % de l'alimentation vegetale -- donc l'incertitude ne porte pas loin.

## 4. Les valeurs que j'ai calculées moi-même

Aucune de ces valeurs n'est publiée en l'état. Elles sont dérivées de valeurs publiées ou de décisions de l'utilisatrice, et le calcul est donné en entier pour qu'il soit refaisable à la main. La règle posée au départ reste tenue : un coefficient n'est pas inventé par le développeur, et un calcul du développeur ne se fait pas passer pour une donnée publiée.

### Beton du batiment agricole, par m2 au sol — 0.300 x part dallee + 0.067 t/m2

**Dérivation.** dallage de 0.12 m x 2.5 t/m3 ; plus 12 plots de 0.8 m3 et 12 poteaux de 0.3 x 0.3 x 6 m, rapportes aux 600 m2 du hangar type

**Réserve.** hypothese de modelisation, sans source publiee : dimensions, pente, trame des poteaux, section des poteaux et taille des plots ; l'enquete porte sur des batiments d'elevage avicole ; un hangar a engins peut demander un dallage plus epais

### Acier du batiment agricole, par m2 au sol — 0.0298 t/m2 pour un hangar entierement dalle

**Dérivation.** tole de 7.18 kg/m2 en couverture (divisee par cos 15 degres) et en bardage (653.6 m2 de murs et pignons, hangar ferme), plus 0.0395 t d'armatures par t de beton

**Réserve.** hypothese de modelisation, sans source publiee : dimensions, pente, trame des poteaux, section des poteaux et taille des plots

### Bois du batiment agricole, par m2 au sol — 0.0109 t/m2

**Dérivation.** 0.025 m3 de charpente par m2 couvert x 0.42 t/m3, divise par cos 15 degres

**Réserve.** ratio general de charpente, non specifique aux hangars agricoles ; une note de calcul de charpentier le preciserait

### Bois du logement individuel en bois, profil V1 — 0.0449 t/m2

**Dérivation.** 107 dm3/m2 x 0.42 t/m3. CNDB, « Construire avec le bois n° 3 -- Logement individuel », 2005 (J.-M. Pauget et J.-P. Cousin) : 4 operations de maisons bois ; 89, 101, 105 et 133 dm3 de bois par m2 de SHON d'apres les tableaux de volumes, moyenne 107 ; https://www.cndb.org/site/wp-content/uploads/2018/10/etude-de-cas-3-logement_individuel-2005.pdf ; masse volumique : norme EN 338, bois de structure resineux de classe C24 : masse volumique moyenne de 420 kg/m3 (valeur de la norme, non verifiee en ligne le 11 novembre 2026) ; decision S87, 13 novembre 2026

**Réserve.** tout le bois de la maison (planchers, ossature, charpente, bardage, portes, escalier, parquet) : il remplace le bois de la typologie au lieu de s'y ajouter ; le texte du document annonce 85 dm3/m2 pour deux operations ou ses tableaux donnent 101 et 105 ; deux operations melent ossature bois et voiles beton ; operations de 2005, logements groupes pour trois d'entre elles

### Bois du logement collectif en bois, profil V1 — 0.0605 t/m2

**Dérivation.** 144 dm3/m2 x 0.42 t/m3. CNDB, « Retour d'experiences -- Logements collectifs bois », 2013 : 144 dm3 de bois par m2 de SHON, moyenne retenue par le document sur 8 operations (volume selon l'arrete du 13 septembre 2010) ; https://www.cndb.org/site/wp-content/uploads/2018/10/retour-dexperience-Logements-bois-2013.pdf ; masse volumique : norme EN 338, bois de structure resineux de classe C24 : masse volumique moyenne de 420 kg/m3 (valeur de la norme, non verifiee en ligne le 11 novembre 2026) ; decision S87, 13 novembre 2026

**Réserve.** tout le bois du batiment (structure, menuiseries, bardages, isolants en fibre de bois) : il remplace le bois de la typologie au lieu de s'y ajouter ; volume rapporte a la SHON, un peu plus grande que la surface de plancher ; 8 operations seulement, de 45 a 238 dm3/m2

### Bois du commercial et public en bois, profil V1 — 0.0605 t/m2

**Dérivation.** proxy : bois du logement collectif en bois (decisions S77 et S87). CNDB, « Retour d'experiences -- Logements collectifs bois », 2013 : 144 dm3 de bois par m2 de SHON, moyenne retenue par le document sur 8 operations (volume selon l'arrete du 13 septembre 2010) ; https://www.cndb.org/site/wp-content/uploads/2018/10/retour-dexperience-Logements-bois-2013.pdf ; masse volumique : norme EN 338, bois de structure resineux de classe C24 : masse volumique moyenne de 420 kg/m3 (valeur de la norme, non verifiee en ligne le 11 novembre 2026) ; decision S87, 13 novembre 2026

**Réserve.** proxy : bois du logement collectif en bois (CNDB, 60,5 kg/m2, tout le bois du batiment), decisions S77 et S87. La mediane RASMI du non-residentiel (5 kg/m2) n'est pas retenue : elle repose sur un seul point de donnees reel, complete par des donnees synthetiques d'autres regions

### Duree de vie des batiments a ossature bois, profil V1 — 100 ans

**Dérivation.** CODIFAB, « Etude preliminaire sur la duree de vie des structures bois dans le cadre de l'elaboration des FDES » (FCBA, 2020) : duree de vie de reference de 100 ans, d'apres une revue bibliographique et la serie ISO 15686 ; https://codifab.fr/uploads/media/61e091d7e4eaa/synthese-diffusable-evaluation-duree-de-vie-des-produits-de-structure-dans-les-fdes.pdf

**Réserve.** duree de vie de reference modelisee (ISO 15686), non mesuree ; la meme pour la maison, l'immeuble et le commercial

### Bois de la maison en meuliere, profil V1 — 0.0275 t/m2

**Dérivation.** 65.5 dm3/m2 x 0.42 t/m3 : plancher bois a l'etage (50 dm3/m2), charpente traditionnelle (40), couverture, parquet aux deux niveaux, 6 portes, 3 m d'escalier. ratios de volume de bois par element d'ouvrage (methode de classement du ministere de l'Equipement pour l'article 21-V de la loi sur l'air), tels qu'appliques par le CNDB, « Construire avec le bois n° 3 -- Logement individuel », 2005, tableaux « Evaluation des cubages de bois utilises » ; https://www.cndb.org/site/wp-content/uploads/2018/10/etude-de-cas-3-logement_individuel-2005.pdf ; masse volumique : norme EN 338, bois de structure resineux de classe C24 : masse volumique moyenne de 420 kg/m3 (valeur de la norme, non verifiee en ligne le 11 novembre 2026) ; decision S89, 13 novembre 2026

**Réserve.** valeurs derivees : ratios forfaitaires francais appliques a une maison type (55 m2 au sol, deux niveaux, toit egal a l'emprise, 6 portes, 3 m d'escalier) et a un immeuble R+4 ; parquet suppose partout ; menuiseries exterieures non comptees (les ratios ne les donnent pas) ; l'industriel garde la source non tracee du classeur, corrigee de son erreur de virgule

### Bois de la maison en beton ou en brique, profil V1 — 0.0149 t/m2

**Dérivation.** 35.5 dm3/m2 x 0.42 t/m3 : charpente industrielle, couverture, parquet, 6 portes, 3 m d'escalier. ratios de volume de bois par element d'ouvrage (methode de classement du ministere de l'Equipement pour l'article 21-V de la loi sur l'air), tels qu'appliques par le CNDB, « Construire avec le bois n° 3 -- Logement individuel », 2005, tableaux « Evaluation des cubages de bois utilises » ; https://www.cndb.org/site/wp-content/uploads/2018/10/etude-de-cas-3-logement_individuel-2005.pdf ; masse volumique : norme EN 338, bois de structure resineux de classe C24 : masse volumique moyenne de 420 kg/m3 (valeur de la norme, non verifiee en ligne le 11 novembre 2026) ; decision S89, 13 novembre 2026

**Réserve.** valeurs derivees : ratios forfaitaires francais appliques a une maison type (55 m2 au sol, deux niveaux, toit egal a l'emprise, 6 portes, 3 m d'escalier) et a un immeuble R+4 ; parquet suppose partout ; menuiseries exterieures non comptees (les ratios ne les donnent pas) ; l'industriel garde la source non tracee du classeur, corrigee de son erreur de virgule

### Bois du collectif et du commercial en beton ou en brique, profil V1 — 0.0098 t/m2

**Dérivation.** 23.4 dm3/m2 x 0.42 t/m3 : charpente industrielle et couverture rapportees a 5 niveaux, parquet, portes aussi denses que dans la maison. ratios de volume de bois par element d'ouvrage (methode de classement du ministere de l'Equipement pour l'article 21-V de la loi sur l'air), tels qu'appliques par le CNDB, « Construire avec le bois n° 3 -- Logement individuel », 2005, tableaux « Evaluation des cubages de bois utilises » ; https://www.cndb.org/site/wp-content/uploads/2018/10/etude-de-cas-3-logement_individuel-2005.pdf ; masse volumique : norme EN 338, bois de structure resineux de classe C24 : masse volumique moyenne de 420 kg/m3 (valeur de la norme, non verifiee en ligne le 11 novembre 2026) ; decision S89, 13 novembre 2026

**Réserve.** valeurs derivees : ratios forfaitaires francais appliques a une maison type (55 m2 au sol, deux niveaux, toit egal a l'emprise, 6 portes, 3 m d'escalier) et a un immeuble R+4 ; parquet suppose partout ; menuiseries exterieures non comptees (les ratios ne les donnent pas) ; l'industriel garde la source non tracee du classeur, corrigee de son erreur de virgule

### Bois du batiment industriel, profil V1 — 0.0056 t/m2

**Dérivation.** 0.0134 m3/m2 (215 000 m3 pour 16 millions de m2, ratio du classeur dont le 0,13 m3/m2 est une erreur de virgule) x 0.42 t/m3. ratios de volume de bois par element d'ouvrage (methode de classement du ministere de l'Equipement pour l'article 21-V de la loi sur l'air), tels qu'appliques par le CNDB, « Construire avec le bois n° 3 -- Logement individuel », 2005, tableaux « Evaluation des cubages de bois utilises » ; https://www.cndb.org/site/wp-content/uploads/2018/10/etude-de-cas-3-logement_individuel-2005.pdf ; masse volumique : norme EN 338, bois de structure resineux de classe C24 : masse volumique moyenne de 420 kg/m3 (valeur de la norme, non verifiee en ligne le 11 novembre 2026) ; decision S89, 13 novembre 2026

**Réserve.** valeurs derivees : ratios forfaitaires francais appliques a une maison type (55 m2 au sol, deux niveaux, toit egal a l'emprise, 6 portes, 3 m d'escalier) et a un immeuble R+4 ; parquet suppose partout ; menuiseries exterieures non comptees (les ratios ne les donnent pas) ; l'industriel garde la source non tracee du classeur, corrigee de son erreur de virgule

### Granulats sous les chaussees, profil V1 — 0.560 t/m2

**Dérivation.** 0.25 m de grave non traitee x 2.24 t/m3. Nantes Metropole, « Structures et revetements de voirie -- Guide technique » (2006, mis a jour en 2012), § 5-2.1 : couche de base en GNT de 15 cm pour les chaussees a faible trafic ; couche de fondation en GNT B de 15 cm sur PF3, 25 cm sur PF2, 45 cm sur PF1. Chaussees : 25 cm (couche de fondation, valeur centrale) ; parkings : 15 cm (couche de base). Decision S88, 13 novembre 2026. FHWA, « Inverted Pavements Synthesis », rapport FHWA-HIF-24-023, fevrier 2024, tableau 44 (d'apres Qamhia, 2019) : masse volumique moyenne en place de la couche de base en grave non traitee des sections C3S2, C3S3 et C3S4 (133,7 ; 143,9 ; 142,6 lb/ft3), soit 2,24 t/m3 ; https://www.fhwa.dot.gov/pavement/pubs/hif24023.pdf ; decision S88, 13 novembre 2026

**Réserve.** mesures americaines sur une grave de dolomie (Illinois) : aucun guide francais consulte (Setra 2004, NF EN 13285, guide GNT de Nice Cote d'Azur) ne chiffre la masse volumique d'une GNT compactee, qui se mesure chantier par chantier ; la densite seche maximale Proctor du meme materiau vaut 2,11 t/m3

### Granulats sous les parkings, profil V1 — 0.336 t/m2

**Dérivation.** 0.15 m de grave non traitee x 2.24 t/m3. Nantes Metropole, « Structures et revetements de voirie -- Guide technique » (2006, mis a jour en 2012), § 5-2.1 : couche de base en GNT de 15 cm pour les chaussees a faible trafic ; couche de fondation en GNT B de 15 cm sur PF3, 25 cm sur PF2, 45 cm sur PF1. Chaussees : 25 cm (couche de fondation, valeur centrale) ; parkings : 15 cm (couche de base). Decision S88, 13 novembre 2026. FHWA, « Inverted Pavements Synthesis », rapport FHWA-HIF-24-023, fevrier 2024, tableau 44 (d'apres Qamhia, 2019) : masse volumique moyenne en place de la couche de base en grave non traitee des sections C3S2, C3S3 et C3S4 (133,7 ; 143,9 ; 142,6 lb/ft3), soit 2,24 t/m3 ; https://www.fhwa.dot.gov/pavement/pubs/hif24023.pdf ; decision S88, 13 novembre 2026

**Réserve.** mesures americaines sur une grave de dolomie (Illinois) : aucun guide francais consulte (Setra 2004, NF EN 13285, guide GNT de Nice Cote d'Azur) ne chiffre la masse volumique d'une GNT compactee, qui se mesure chantier par chantier ; la densite seche maximale Proctor du meme materiau vaut 2,11 t/m3

### Duree de vie des granulats de voirie, profil V1 — 30 ans

**Dérivation.** Nantes Metropole, guide technique de voirie (2006, 2012) : duree de dimensionnement des chaussees de 20 a 30 ans ; haut de la fourchette retenu, decision S88, 13 novembre 2026

**Réserve.** duree de dimensionnement de la chaussee, appliquee a la grave : en pratique, l'assise dure souvent plus longtemps que l'enrobe, renouvele seul ; la duree retenue pese lourd sur les flux annuels ; fin de vie : taux du beton (entrees n° 156, 195, 209) appliques aux granulats sous l'enrobe, decision S88, 13 novembre 2026 : faute de taux propres sources, la grave de chaussee suit la filiere minerale du beton, comme la meuliere suit celle du calcaire (S33)

### Alimentation vegetale, profil V1 — 269.6 kg/hab/an

**Dérivation.** somme des sept categories vegetales publiees : cereales 112, pommes de terre 48, sucre 28, pommes 24, tomates 24, oranges 21, huiles 11

**Réserve.** perimetre incomplet : l'infographie ne publie que onze categories. Poissons et produits de la mer, legumes autres que tomates et pommes de terre, fruits autres que pommes et oranges, legumes secs et matieres grasses autres que les huiles n'y figurent pas. Les deux totaux sont donc des planchers, non des totaux complets.

### Alimentation animale, profil V1 — 254.3 kg/hab/an

**Dérivation.** somme des trois categories animales publiees : produits laitiers 119, viandes 88, oeufs 14

**Réserve.** les 88 kg de viande sont un equivalent carcasse, qui inclut os et parties non consommees. La masse reellement entree dans les logements est inferieure. Aucun rendement de conversion n'est applique ici : il faudrait une source propre.

### Boisson, profil V1 — 582.5 kg/hab/an

**Dérivation.** 547.5 kg d'eau repris du classeur + 35 kg de vin publies par le ministere, a raison d'un kilogramme par litre

**Réserve.** les 582,5 kg de boisson melangent deux provenances : 547,5 kg d'eau reprise du classeur, qui ne porte aucune source et vaut 1,5 litre par jour, et 35 kg de vin issus de l'infographie du ministere. Le terme d'eau reste donc a sourcer.

### Taux de gaspillage alimentaire, profil V1 — 0.1145 (11.45%)

**Dérivation.** 60 kg de gaspillage menager publies par l'ADEME, divises par l'alimentation solide du profil V1 (269.6 + 254.3 kg)

**Réserve.** taux calcule et non publie : 60 kg de gaspillage menager divises par l'alimentation solide du profil V1. Le denominateur compte la viande en equivalent carcasse, donc plus lourde que la masse entree dans les logements : le taux en ressort plutot sous-estime.

### Part de l'aluminium dans les emballages — 2.0%

**Dérivation.** 6.5% de metal au total selon France Strategie, moins 4.5% d'acier selon Citeo

**Réserve.** part de l'aluminium obtenue par soustraction : 6,5 % de metal au total selon France Strategie, moins 4,5 % d'acier selon Citeo. Ce 2,0 % n'est publie nulle part en l'etat.

### Coefficient du mur en pierre meuliere — 1.309091 t/m2

**Dérivation.** 0.4 m d'epaisseur x 6 m de hauteur x 30 m de perimetre x 2 t/m3, divises par 55 m2 x 2 niveaux. Geometrie de la maison type du classeur, densite validee par l'utilisatrice

**Réserve.** variante propre au profil V1 : le classeur ignore cette categorie

### Brique du logement individuel, profil V1 — 0.6933 t/m2

**Dérivation.** mediane RASMI de la brique pour la maison individuelle en maconnerie d'Europe de l'Ouest, 693,3 kg/m2, fourchette interquartile 640,0 a 852,6. Retenue le 9 novembre 2026. Fishman, Mastrucci, Peled, Saxe, van Ruijven, RASMI: Global Ranges of Building Material Intensities Differentiated by Region, Structure, and Function, Scientific Data 11:418 (2024), https://doi.org/10.1038/s41597-024-03190-7 ; jeu de donnees https://doi.org/10.5281/zenodo.10782341, version 20230905, region OECD_EU15, medianes

**Réserve.** la geometrie du classeur appliquee a un mur de 0.3 m a 1.5 t/m3, valeurs que l'utilisatrice avait d'abord retenues (conseils-thermiques.org, comparatif des materiaux de construction), donne 0,7364 t/m2, soit 6 % de plus. Les deux routes convergent ; c'est RASMI qui est retenue pour que toute la ligne brique vienne d'une seule reference

### Brique du logement collectif, profil V1 — 0.6395 t/m2

**Dérivation.** mediane RASMI de la brique pour le logement collectif en maconnerie d'Europe de l'Ouest, 639,5 kg/m2, fourchette interquartile 411,8 a 964,5. Fishman, Mastrucci, Peled, Saxe, van Ruijven, RASMI: Global Ranges of Building Material Intensities Differentiated by Region, Structure, and Function, Scientific Data 11:418 (2024), https://doi.org/10.1038/s41597-024-03190-7 ; jeu de donnees https://doi.org/10.5281/zenodo.10782341, version 20230905, region OECD_EU15, medianes

**Réserve.** le classeur n'a aucun coefficient pour cette variante : son 1,0 t/m2 du collectif est un ratio volumetrique global, 0,4 m3 de beton par m2 de plancher, qui melange dalles, poteaux et murs sans les decomposer. On ne pouvait donc pas en soustraire la part des murs

### Brique du batiment commercial et public, profil V1 — 0.9734 t/m2

**Dérivation.** mediane RASMI de la brique pour le non residentiel en maconnerie d'Europe de l'Ouest, 973,4 kg/m2, fourchette interquartile 727,7 a 1 294,7. Fishman, Mastrucci, Peled, Saxe, van Ruijven, RASMI: Global Ranges of Building Material Intensities Differentiated by Region, Structure, and Function, Scientific Data 11:418 (2024), https://doi.org/10.1038/s41597-024-03190-7 ; jeu de donnees https://doi.org/10.5281/zenodo.10782341, version 20230905, region OECD_EU15, medianes

**Réserve.** meme reserve que pour le collectif : le classeur n'a pas de coefficient de mur a substituer

### Duree de vie de la maison en pierre meuliere, profil V1 — 200 ans

**Dérivation.** decision de l'utilisatrice du 9 novembre 2026 : 200 ans, comme le haussmannien, une maison en pierre massive ne vieillissant pas comme un pavillon en beton

**Réserve.** parametre V1, non mesure. Les entrees 21 a 26 du classeur ne connaissent que l'anciennete du batiment, pas la matiere de ses murs

### Duree de vie du batiment en brique, profil V1 — 150 ans

**Dérivation.** decision de l'utilisatrice du 9 novembre 2026 : 150 ans, entre le beton et la pierre

**Réserve.** parametre V1, non mesure. C'est la raison pour laquelle la brique est un materiau de batiment distinct : elle rejoint la terre cuite des tuiles a l'agregation, mais s'annualise sur 150 ans quand les tuiles s'annualisent sur 100

### Acier du logement individuel, profil V1 — 0.03245 t/m2

**Dérivation.** mediane RASMI pour la maison individuelle en beton arme d'Europe de l'Ouest, 32,45 kg/m2, retenue le 9 novembre 2026. Le classeur applique, lui, le ratio du logement collectif a 10 % du parc seulement, soit 0,00395 t/m2 ; le facteur quatre retenu le 8 novembre donnait 0,0079 t/m2, encore sous le quartile bas de RASMI. Fishman, Mastrucci, Peled, Saxe, van Ruijven, RASMI: Global Ranges of Building Material Intensities Differentiated by Region, Structure, and Function, Scientific Data 11:418 (2024), https://doi.org/10.1038/s41597-024-03190-7 ; jeu de donnees https://doi.org/10.5281/zenodo.10782341, version 20230905, region OECD_EU15, medianes

**Réserve.** rapportee au volume de beton, cette valeur aligne le pavillon sur l'immeuble collectif : 101 kg d'acier par m3 contre 99. C'est une consequence de la litterature, pas une hypothese

## 5. Les modes de calcul, module par module

Ce qui suit est repris **mot pour mot de l'en-tête de chaque module** du moteur. C'est voulu : ces textes portent les formules du classeur, les décisions prises et les réserves qui les accompagnent, et les recopier ici garantit qu'ils ne contrediront jamais le code. Les accents y manquent, les fichiers du moteur étant écrits sans.

### Batiments

*`backend.scientific.modules.buildings`*

Module batiments : stocks de materiaux du parc bati.

Trois typologies, reprises du classeur : residentiel, commercial et public,
industriel. Les surfaces baties industrielles figurent dans la section
CONSTRUCTION du formulaire (entree n° 18) : leur stock de materiaux est donc calcule
ici, le module `industry` ne traitant que les flux de production.

Les vingt-cinq coefficients sont ceux des formules actives du classeur,
documentes dans le classeur d'origine avec leur raisonnement et leurs sources
(donnees APUR, mesures QGIS). Ils sont repris a l'identique,
par decision du 7 novembre 2026, **a une exception pres** : l'acier du logement individuel, revise en V1. Voir plus bas.

Les materiaux de chaque typologie, comme dans le classeur :

    residentiel         commercial et public      industriel
    calcaire            calcaire                  beton
    beton               beton                     acier
    terre cuite         fer                       bois
    fer                 acier
    acier               verre
    zinc                bois
    verre
    bois

Chaque typologie a aussi son total.

Une variante V1 est ajoutee le 8 novembre 2026 : la maison individuelle en
pierre meuliere. Elle garde le modele de la maison en beton, ses tuiles et sa
charpente ; seuls ses murs changent de matiere, a 2 000 kg/m3.

Deux remarques sur le classeur, consignees sans etre corrigees.

Les gardes `IF(surface=0, 0, ...)` des formules actives sont sans effet
arithmetique : multiplier par zero donne deja zero. Elles sont donc ignorees
ici, ce qui ne change aucun resultat.

La ligne resume de la documentation du classeur ecrit 0,63 pour le calcaire
haussmannien residentiel, la formule active applique 0,74, et le calcul
detaille de la documentation conclut bien a 0,74. C'est la ligne resume qui n'a pas ete mise a jour. Valeur
retenue le 7 novembre 2026 : **0,74**. A Republique, l'ecart aurait represente
43 238,8 t, soit 6,8 % du total du quartier.

### Batiments — batiments agricoles

*`backend.scientific.modules.buildings.agricultural`*

Les batiments agricoles : un stock de beton, d'acier et de bois.

Decision S73 de l'utilisatrice, 11 novembre 2026 : une section « batiment
agricole », qui rejoint la categorie agriculture comme le bati industriel
rejoint l'industrie. Le classeur n'en a pas : c'est une addition de la V1.

Decision S80, 12 novembre 2026 : les batiments agricoles font partie du
module des batiments, comme les batiments industriels. Leurs stocks ont
l'origine « batiments » ; la production agricole, elle, reste une origine a
part, comme la production industrielle.

Un seul type de batiment, pour rester simple : on ne demande pas a
l'urbaniste la structure de chaque hangar. **Structure en beton (poteaux
prefabriques) et charpente en bois, couverture et bardage en tole d'acier,
hangar ferme.** C'est la construction decrite par Terre Solaire, panneaux
solaires exclus a la demande de l'utilisatrice, avec une ossature en beton
plutot qu'en metal.

Comme pour la maison en pierre meuliere, la masse par metre carre se deduit
d'un **hangar type**, dont les dimensions ont ete validees par
l'utilisatrice le 11 novembre 2026 :

    20 m x 30 m au sol (600 m2), 6 m sous la toiture, deux pentes a 15 degres,
    un portique tous les 6 m, soit 12 poteaux

Masses par metre carre au sol, `p` etant la part dallee saisie :

    beton  = p x 0,12 m x 2,5 t/m3                     dallage
           + 12 x (1 x 1 x 0,8 m3) x 2,5 / 600         plots de fondation
           + 12 x (0,30 x 0,30 x 6 m3) x 2,5 / 600     poteaux
    acier  = 7,18 kg/m2 / cos 15                        couverture
           + 7,18 kg/m2 x surface de bardage / 600      bardage, hangar ferme
           + 0,0395 x beton                             armatures
    bois   = 0,025 m3/m2 x 0,42 t/m3 / cos 15            charpente

    soit environ 0,30 p + 0,067 t de beton, 0,018 + 0,012 p t d'acier et
    0,011 t de bois par m2 : 0,41 t/m2 pour un hangar entierement dalle,
    trois fois et demie moins que le bati industriel du classeur.

Les saisies, propres au bati agricole (S73) : la surface au sol, la part
dallee, les taux de maintenance, de reconversion et de demolition, et l'etat
d'entretien. La duree de vie est de 40 ans (S73).

### Infrastructures

*`backend.scientific.modules.infrastructure`*

Module infrastructures : chaussees, parkings, espaces impermeables, rails.

Quatre composants, quatre coefficients, tous documentes dans le classeur
d'origine, et tous concordants avec ses formules actives. Aucun arbitrage n'a ete necessaire ici, contrairement au
module `buildings`.

Le calcul, comme dans le classeur (surfaces en m2, longueur en m) :

    chaussees asphalte     = surface des chaussees (entree n° 29) x 0,36
    parkings asphalte      = surface des parkings (entree n° 30) x 0,144
    espaces impermeables   = leur surface (entree n° 31) x 0,4      (granit)
    rails                  = longueur de voie (entree n° 32) x 60,3/1000 x 4   (acier)
    total                  = somme des quatre

Raisonnements du classeur :

  chaussees   15 cm d'epaisseur x 2,4 de densite de l'asphalte, moyenne
              entre autoroute et petite rue
  parkings    6 cm d'epaisseur x 2,4
  granit      1 x 0,15 m d'epaisseur de pave x 2,7 de densite
  rails       60,3 kg par metre, divise par 1000, multiplie par 4 car il y a
              deux rails par voie et deux voies

Les granulats sous l'enrobe, profil V1 (S88, 13 novembre 2026)

Le classeur ne compte que l'enrobe. Decision V1 : une couche de grave
non traitee (matiere « granulats », noeud `aggregate` du Sankey) sous les
chaussees et sous les parkings, d'apres le guide de Nantes Metropole :

  chaussees   25 cm de grave (couche de fondation, valeur centrale, sol PF2)
  parkings    15 cm de grave (couche de base des chaussees a faible trafic)
  densite     2,24 t/m3 de grave compactee en place (FHWA, tableau 44)

soit 0,56 t/m2 sous les chaussees et 0,336 t/m2 sous les parkings. Duree de
vie : 30 ans, haut de la duree de dimensionnement du guide (20 a 30 ans). En
fin de vie, les granulats suivent les taux de devenir du beton (meme regle
que la meuliere, qui suit le calcaire, S33) mais restent une matiere a part.

Deux limites de perimetre, consignees sans etre comblees.

Le ferroviaire ne compte que **l'acier des rails**. Ni ballast, ni traverses,
ni catenaire, ni quais ne figurent dans le classeur. Le perimetre V1 conserve
les infrastructures ferroviaires fixes, mais il faut savoir qu'elles s'y
reduisent aux rails.

Les durees de vie (entrees n° 35 a 38) ne servent pas aux stocks : elles
n'interviennent que dans les transitions, codees plus tard. Une incoherence
du classeur y est deja reperee : les chaussees, parkings et espaces
impermeables sont annualises avec le taux de maintenance (entree n° 137) et
l'etat d'entretien (entree n° 145), tandis que les rails le sont par un
simple 1 / duree de vie, sans l'un ni l'autre.

### Espaces vegetalises

*`backend.scientific.modules.vegetation`*

Module espaces vegetalises : strate herbacee, strate arbustive, arbres.

La V1 s'y ecarte du classeur, et l'ecart est considerable : 30 790,4 t sur
le seul stock de Noisy Champ.

Le calcul du classeur :

    strate herbacee  (t) = surface herbacee (entree n° 41, m2) / 1000
    strate arbustive (t) = 0,01 x surface arbustive (entree n° 42, m2) / 3
    biomasse arboree (t) = 6,4 x nombre d'arbres (entree n° 43)
    stock total      (t) = somme des trois

    renouvellement annuel = somme, par strate, de son stock / sa duree de vie
                            (entrees n° 44 a 46)
    stock restant         = somme, par strate, de son stock x (1 - 1 / duree de vie)

Les coefficients de l'herbace et de l'arbustif SONT documentes dans le
classeur d'origine : 1 kg d'herbe par m2 par observation de
terrain, conserve tel quel, et pour l'arbustif une surface moyenne de 3 m2 par
arbuste pesant 0,01 t. Ce dernier calcul ne retombe pas sur sa valeur : la V1
retient a la place 1,64 kg/m2, valeur publiee (decision S93, voir plus bas).

La meme documentation explique aussi le 6,4 t par arbre, et son raisonnement eclaire
la decision V1 : 0,3 x 0,3 x 3,14 (tronc de 0,6 m de diametre) x 15 m de
hauteur x 1,5 de densite. Le tronc y est traite comme un cylindre plein sur
toute la hauteur, et la densite de 1,5 t/m3 depasse largement celle d'un bois,
meme vert. Le forfait de 3 t retenu en V1 corrige donc une surestimation que
le calcul d'origine rend visible.

Deux coefficients s'ecartent du classeur : la biomasse par arbre, 6,4 t dans
la formule historique, 3 t en V1 (hypothese moyenne, pas une mesure
geometrique), et la strate arbustive, 3,33 kg/m2 dans le classeur, 1,64 kg/m2
en V1 (S93). Ce sont des STOCKS, pas des flux annuels.

La strate herbacee a une duree de vie d'un an : elle se renouvelle donc
integralement chaque annee et ne laisse aucun stock residuel. C'est voulu
par le classeur, et le calcul le reproduit.

### Agriculture — production vegetale

*`backend.scientific.modules.agriculture`*

Module agricole : production vegetale et elevage.

Le sous-module vegetal est opérationnel. Le sous-module animal calcule les
flux a partir des effectifs presents, avec des parametres sources mais non
encore valides par l'utilisatrice.

### Agriculture — production animale

*`backend.scientific.modules.agriculture.livestock`*

Module agricole, sous-module production animale.

Trois filieres : poulets de chair (type standard), porcs charcutiers,
jeunes bovins mixtes.

La regle centrale, posee par l'utilisatrice : **le nombre d'animaux presents
n'est pas le nombre d'animaux produits dans l'annee.** On passe de l'un a
l'autre par le taux de rotation propre a chaque filiere. Un poulailler de
1 000 places produit 7 200 poulets par an ; un atelier de 220 places produit
165 jeunes bovins.

Decisions de perimetre du 7 novembre 2026 :

- L'abattoir est **hors du perimetre par defaut**. Les animaux sortent alors
  du quartier en poids vif, et aucun coproduit d'abattage n'y est produit.
  Un quartier qui possede un abattoir coche l'option.
- L'eau d'abreuvement **n'est pas representee** : aucune source francaise
  publiee n'a ete trouvee pour les trois filieres.
- L'aliment consomme entre dans le quartier comme du **vegetal importe**,
  au meme titre que les entrees du module industriel.
- L'empreinte eau de la viande est un **indicateur separe**, jamais un flux
  du bilan matiere. Voir la classe WaterFootprint et le commentaire qui
  l'accompagne.

**Statut des parametres : sources mais non encore valides** par
l'utilisatrice. Chaque jeu porte sa source, et le resultat le signale.

### Industrie

*`backend.scientific.modules.industry`*

Module industriel : bilan matiere simplifie sur une annee de reference.

Specification de l'utilisatrice, 7 novembre 2026.

Pour chaque matiere, le bilan s'ecrit :

    E = PF + D + AS

ou E designe les matieres entrantes, PF les produits finis, D les dechets et
AS les autres sorties.

Les autres sorties peuvent etre saisies. Quand elles ne le sont pas, le moteur
les calcule par solde : AS = E - PF - D. Trois cas sont alors distingues, et
un solde negatif est signale sans jamais etre corrige.

Trois choses que ce module ne fait pas, par decision de perimetre : il ne suit
pas les variations de stocks de matieres, il ne modelise pas les
transformations internes des entreprises, et il ne deduit jamais un flux d'une
donnee absente.

Le calcul est conduit **matiere par matiere**. C'est essentiel : un excedent de
bois ne doit pas compenser un deficit d'acier. Un test le verifie.

### Consommation des habitants

*`backend.scientific.modules.household_consumption`*

Module consommation des habitants : ce que les menages font entrer et sortir.

Dix-huit postes repartis en six groupes. Chaque poste est le produit d'un ratio
par capita (ou par menage) et de la population du quartier.

    masse (t) = ratio (kg par personne) / 1000 x nombre d'habitants

Les six groupes, et leurs postes :

    alimentation et boisson   vegetal, animal, eau de boisson
    emballages                plastique, papier, verre
    mobilier                  plastique, bois
    produits courants         plastique, papier, verre
    habillement               vegetal, animal, plastique, autres
    electromenager            acier, plastique, aluminium

Chaque groupe est la somme de ses postes. Par exemple, l'alimentation vegetale
est le ratio de l'entree n° 63, en kilogrammes par habitant, divise par 1000
et multiplie par le nombre d'habitants (entree n° 3).

**Deux points demandent votre attention.**

Premier point : l'electromenager est compte **par menage**, pas par habitant.
Ses trois postes multiplient par le nombre de menages (entree n° 4), tandis
que les quinze autres postes multiplient par le nombre d'habitants (entree
n° 3). Ce n'est pas une erreur du classeur : un lave-linge equipe un
logement, pas une personne. Mais cela rend le module dependant de deux
donnees de population, et un quartier ou seul le nombre d'habitants serait
renseigne ne pourrait pas calculer son electromenager.

Second point : le total « secteur residentiel » du classeur **n'est pas le
total de ce module**. Il additionne les six groupes et le stock de materiaux
des batiments residentiels : c'est un total de secteur, batiments compris, et
non un total de consommation. Le classeur en est conscient : il calcule
precisement la part de la consommation dans ce total, soit 3,48 % a Noisy
Champ. Ce module expose `total_mass_t`, qui est la somme des six groupes
**sans** les batiments ; reconstituer le total du secteur est le travail de la
couche d'agregation.

Deux regimes de renouvellement, et c'est le classeur qui les distingue.

Les postes **annuels** sont consommes dans l'annee : alimentation, boisson et
emballages. Ils ne portent aucune duree de vie et ne laissent aucun stock
residuel. Le classeur reporte tels quels en flux les emballages et l'eau,
sans contrepartie en stock restant.

Les postes **amortis** sont des stocks renouveles selon une duree de vie :
mobilier 20 ans, plastique des produits courants 6 ans, papier et verre
2 ans, habillement 5 ans, electromenager 12 ans. Le classeur en tire deux
grandeurs, comme pour la vegetation :

    flux annuel   = masse / duree de vie
    stock restant = masse x (1 - 1 / duree de vie)

L'alimentation a un traitement propre. Le taux de gaspillage (entree n° 66),
de 30 %, partage l'alimentation vegetale et animale en deux :

    dechet organique    = taux de gaspillage x (vegetal + animal)
    part non gaspillee  = (1 - taux de gaspillage) x (vegetal + animal)

Le classeur range la part non gaspillee dans sa colonne de stock restant, ce qui est
discutable sur le plan physique : la nourriture mangee n'est pas un stock qui
demeure dans le quartier. Le calcul est reproduit a l'identique, et la
reserve est consignee ici.

Le profil ne modifie pas le calcul : les vingt-cinq valeurs de la section
ACTIVITIES AND GOODS sont des **entrees utilisateur**, pas des coefficients
internes au moteur. Il choisit en revanche le jeu de ratios de reference
propose quand le quartier n'a pas de donnee locale, et les deux jeux
divergent sur les trois lignes d'alimentation.

Les vingt-cinq valeurs du classeur **sont sourcees**, a une exception pres :
la source et le mode de calcul de chacune figurent dans le classeur
d'origine, et sont reportes dans le fichier de reference
des statuts. Seul le taux de gaspillage alimentaire (entree n° 66) n'a ni source ni
commentaire. Les trois lignes revues en V1 le sont pour une question de
perimetre et de qualite de source, non d'absence.

La nomenclature alimentaire ne connait que trois origines, **vegetal, animal
et boisson** (decision du 8 novembre 2026). Les 35 litres de vin publies par
le ministere rejoignent donc l'eau dans la boisson, a raison d'un kilogramme
par litre : le profil V1 porte la boisson a 582,5 kg par habitant et par an,
contre 547,5 dans le classeur.

Trois choix methodologiques ont ete confirmes le 8 novembre 2026.

Le **nombre de menages est une donnee obligatoire** de l'interface. Il n'est
pas deductible du nombre d'habitants, et sans lui l'electromenager n'est pas
calculable.

Seule la consommation des **residents** est comptee. Celle des personnes qui
viennent travailler, se restaurer ou faire des courses dans le quartier sans
y habiter ne l'est pas : les ratios sont des moyennes annuelles par personne,
prises dans leur ensemble, et les compter aussi aux lieux de passage
reviendrait a compter plusieurs fois la meme consommation.

La **part non gaspillee de l'alimentation est rangee parmi les stocks
restants**, afin que le Sankey presente autant de matiere sortante
qu'entrante. La nourriture mangee ne demeure pas physiquement dans le
quartier ; c'est une convention de bouclage du diagramme, et non une
affirmation sur le devenir de la matiere.

### Dechets

*`backend.scientific.modules.waste`*

Module dechets : ou part chaque tonne qui quitte le quartier chaque annee.

C'est la plus grosse section du classeur, 55 entrees, et la seule qui ne
calcule aucune masse : elle **oriente** des flux annuels calcules ailleurs.

Le module recoit dix-sept flux annuels sortants, en tonnes par an, et les
repartit entre cinq destinations. Il ne les calcule pas : c'est le travail des
modules batiments, infrastructures, vegetation, transports, industrie et
consommation des habitants, puis de la couche d'agregation qui les additionne
matiere par matiere.

**Le classeur procede en cascade, et non par parts d'un total.** C'est le
point structurel a retenir :

    recycle     = taux_recyclage x flux
    incinere    = taux_incineration    x (1 - taux_recyclage) x flux
    enfoui      = taux_enfouissement   x (1 - taux_recyclage) x flux
    exporte     = taux_export          x (1 - taux_recyclage) x flux

Les taux d'incineration, d'enfouissement et d'export ne portent donc pas sur
le flux entrant mais sur le **reste non recycle**. C'est pour cela qu'ils
somment a 1 entre eux, matiere par matiere, et que lire la section WASTE comme
une table de parts d'un total conduirait a des totaux de 132 % a 195 %.

Les matieres organiques suivent la meme forme avec une etape de moins :

    composte = taux_compostage x flux
    incinere = (1 - taux_compostage) x flux

Chaque matiere n'a pas toutes les destinations, et c'est le classeur qui en
decide. Les mineraux et les metaux vont a l'enfouissement ou a l'export, mais
jamais a l'incineration. Les combustibles vont a l'incineration ou a
l'enfouissement, mais jamais a l'export. Le verre n'a que l'enfouissement.

Le calcul reprend celui du classeur d'origine : cinq totaux de destination et
quarante-six postes.

**Le bilan se boucle exactement.** La somme des cinq destinations egale
le total des flux annuels sortants : dans le classeur, 16 118,498 t/an a Noisy
Champ, 8 938,340 t/an a Republique. Aucune tonne ne disparait ni n'apparait.
Le module le verifie et le signale si ce n'est plus vrai.

**Neuf des cinquante-cinq entrees ne sont pas lues par ce module** : les taux
de dechets industriels collectes, entrees n° 166 a 174. Aucune formule du
classeur ne les lisait ; depuis le 9 novembre 2026, c'est le module de
production industrielle (`industry/production.py`) qui les applique, en profil
V1. Elles restent declarees ici comme hors de ce module, avec un test qui le
verifie.

**Une consequence de l'ajout des emballages metalliques.** Le profil V1 compte
depuis le 8 novembre 2026 deux postes d'emballage que le classeur ignorait,
l'acier et l'aluminium. Leurs flux annuels rejoignent les flux d'acier et
d'aluminium du bati, des vehicules et de l'electromenager, puisque ce module
ne connait que des matieres. Ils subiraient donc les memes taux : 62 % de
recyclage pour l'acier, 59 % pour l'aluminium. Or Citeo annonce **92 % de
recyclage pour le seul acier d'emballage**.

C'est une limite de forme, pas une erreur de calcul : le classeur traite deja
ainsi toutes ses matieres — le plastique d'emballage suit la meme filiere que
celui des voitures. A Noisy Champ l'enjeu est de l'ordre de 8 t par an sur
8 153 t recyclees, soit un dixieme de pour cent.

**Decision du 8 novembre 2026 : on reste au plus pres du classeur**, avec un
seul taux par matiere. Trois raisons, dans l'ordre de leur poids.

La premiere est que les taux par origine ne sont pas disponibles. Il en
faudrait jusqu'a cinq par matiere — bati, vehicules, electromenager,
mobilier, emballage — soit une quarantaine de coefficients. Seuls ceux des
emballages sont publies, par Citeo, et quelques filieres a responsabilite
elargie en donnent d'autres. Pour l'acier du bati, l'acier des voitures ou le
bois du mobilier, aucune source francaise ne publie de taux de traitement
distinct. Les trente coefficients manquants devraient donc etre inventes, ce
que la regle posee au depart interdit.

La deuxieme est que l'ecart se concentre la ou il pese le moins. Les deux
matieres dont le taux d'emballage publie s'ecarte le plus du taux du modele,
l'acier et l'aluminium, sont justement celles ou l'emballage ne represente
qu'une petite part du flux : 1 % pour l'acier, 6 % pour l'aluminium. A
l'inverse, pour le papier, le plastique et le verre, l'emballage fait de 34 a
57 % du flux, et les taux du classeur y sont deja des taux de dechet menager
et non des taux de chantier.

La troisieme est que la structure actuelle n'interdit rien pour plus tard.
Chaque poste de consommation et de transport porte son `material_aggregate`, la
matiere sous laquelle le classeur l'additionne : la composition de chaque flux par
origine est donc calculable. Le jour ou un taux par origine serait publie
pour une filiere, il pourrait etre ajoute pour elle seule, sans toucher aux
dix autres.

**Amendement S61 du 10 novembre 2026 : l'acier d'emballage reprend Citeo.**
L'utilisatrice a tranche : « Recyclage : reprends Citeo ». La troisieme raison
ci-dessus a donc joue : un taux par origine est ajoute pour cette seule
filiere, sans toucher aux autres. En profil V1, une matiere peut porter une
**part a taux propre** (`ShareWithOwnRate`) : une fraction de son flux, connue,
prelevee en amont a son propre taux. Pour l'acier :

    recycle = 0,62 x (flux d'acier - acier d'emballage)
            + 0,92 x acier d'emballage
    reste   = flux d'acier - recycle

Le reste non recycle suit ensuite la cascade ordinaire de l'acier
(enfouissement et export, entrees n° 192 et 206) : la source ne dit rien de son
devenir, et rien n'est invente pour lui. Le bilan boucle toujours, puisque le
reste est defini comme le complement du recycle. L'aluminium d'emballage garde
le taux de l'aluminium, faute de taux d'emballage retenu.

Deux petites incoherences du classeur, sans effet aujourd'hui et consignees
pour memoire. Le classeur lit le flux de granit dans sa source unique (les
espaces impermeables) pour le recyclage et l'enfouissement, mais dans le total
du granit pour l'export ; il lit le zinc dans sa source unique (les toitures)
pour le recyclage, mais dans le total du zinc pour l'enfouissement et l'export.
Les deux matieres n'ayant qu'une seule source, total et source sont egaux par
definition, et les quatre lectures donnent le meme nombre. Le module lit partout le
total, ce qui reproduit le classeur a l'identique, et resterait correct si une
deuxieme source de granit ou de zinc apparaissait un jour.

### Transports

*`backend.scientific.modules.transport`*

Module transports : les vehicules presents dans le quartier.

Trois flottes, onze postes. Chaque poste est le produit d'une masse unitaire
par un effectif de vehicules.

Le calcul du classeur, flotte par flotte :

    voitures particulieres   acier, plastique, aluminium, caoutchouc
    bus                      acier, plastique, aluminium, caoutchouc
    trains                   acier, plastique, aluminium

Chaque flotte est la somme de ses postes, et le total des transports la somme
des trois flottes. Par exemple, l'acier des voitures est la masse d'acier par
voiture (entree n° 102, en kg) divisee par 1000 et multipliee par le nombre de
voitures (entree n° 101).

**Attention aux unites, c'est un piege du classeur.** Les masses unitaires des
voitures sont en **kilogrammes par vehicule**, donc divisees par mille. Celles
des bus et des trains sont en **tonnes par vehicule**, et ne le sont pas. Les
libelles le disent, mais rien dans la structure ne l'impose : chaque poste
porte donc ici son unite, et un controle verifie la coherence.

Les trains n'ont **pas de poste caoutchouc**, alors que la documentation du
classeur en decrit un. Le classeur ne l'a jamais ecrit, et son total du
caoutchouc le confirme : il n'additionne que les voitures et les bus. Ce module ne l'invente pas.

L'annualisation passe par la piece commune `transitions`, en regime **sans
transition** : un simple `1/duree de vie`, sans taux de maintenance ni etat
d'entretien. C'est bien ce que fait le classeur pour les vehicules, et cela se
defend — un vehicule n'est pas un parc bati que l'on entretient.

    flux annuel   = stock / duree de vie
    stock restant = stock x (1 - 1/duree de vie)

**Decision de l'utilisatrice, et son motif.** Le profil V1 ne retient que les
**voitures particulieres**. Les bus et les trains ne font que passer dans un
quartier : ils ne lui sont pas attaches. Les infrastructures fixes, elles,
restent — chaussees, parkings et rails sont dans le sol, et le module
`infrastructure` les porte. Les voitures particulieres sont associees aux
logements du quartier, donc conservees.

Le **caoutchouc reste dans la nomenclature**, alimente par les seuls pneus de
voiture. Ce n'est pas une regle supplementaire mais la consequence du retrait
des bus : les trains n'en avaient deja pas.

L'enjeu est considerable. A Noisy Champ, bus et trains pesent 35 405,4 t, soit
**90,9 % du stock de transport** et 6,7 % du metabolisme total du classeur.

Deux effectifs du classeur portent un calcul non documente dans leur champ de
saisie : 1 398 + 1 002 pour les voitures (entree n° 101) et 2/3 x 183 pour les
trains (entree n° 117), dont le facteur deux tiers reste inexplique.

A **Republique**, le nombre de trains (entree n° 117) est enregistre comme **inconnu**
avec un zero dans le classeur. Le profil V1 refuserait de calculer, mais la
question ne se pose pas puisqu'il ne compte pas les trains.

### Annualisation des stocks

*`backend.scientific.transitions`*

L'annualisation : comment un stock de materiaux produit un flux chaque annee.

C'est la piece commune aux modules batiments, infrastructures et industrie.
Elle ne connait aucune matiere : elle recoit un stock en tonnes et une duree de
vie, et rend un flux annuel sortant et le stock qui demeure.

Formule du classeur, documentee dans le classeur d'origine :

    flux annuel   = %maintenance  x 1/(duree de vie x etat)        x stock
                  + %reconversion x taux de dechet de reconversion x stock
                  + %demolition   x 1                              x stock

    stock restant = %maintenance  x (1 - 1/(duree de vie x etat))      x stock
                  + %reconversion x (1 - taux de dechet de reconversion) x stock

Trois canaux, et le canal de demolition ne laisse rien derriere lui : un
batiment demoli quitte entierement le quartier dans l'annee. Les trois taux
doivent sommer a 1, et le module le verifie.

L'etat d'entretien **divise** la duree de vie. Un parc en mauvais etat se
renouvelle donc plus vite : a duree de vie egale, passer de bon a mauvais
augmente le flux annuel de 25 %. C'est le sens attendu, et c'est aussi
pourquoi cette donnee ne peut pas etre devinee.

Decisions de l'utilisatrice du 8 novembre 2026, toutes encodees ici.

L'**etat d'entretien est renseigne par l'urbaniste**, au titre de sa
connaissance du terrain et du diagnostic. Il n'a donc **aucune valeur par
defaut** : comme le profil de calcul, c'est un parametre obligatoire, et un
appel qui l'omet ne compile pas. Il ne prend que les trois valeurs du
classeur, bon, moyen ou mauvais, ce qui en fait un choix a trois branches dans
l'interface plutot qu'un nombre libre.

Le **diagnostic de l'existant** se calcule avec 100 % de maintenance, aucune
reconversion et aucune demolition : `TransitionRate.diagnostic(state)`. Un
projet d'amenagement surcharge ces trois taux. Le diagnostic reste donc
autonome, conformement a la regle posee au depart.

Le **taux de dechet de reconversion** vaut 0,2 pour les trois categories
baties, comme dans le classeur, mais il est modifiable par categorie. La
structure est en place pour le differencier le jour ou une source le
justifiera : reconvertir un entrepot en logements ne produit probablement pas
la meme proportion de dechets que reconvertir un bureau.

Les **rails sont alignes sur la formule complete en profil V1**. Le classeur
les annualise par un simple `1/duree de vie`, sans taux de maintenance, sans
etat d'entretien et **sans canal de demolition** : sa documentation le
decrit ainsi, l'exception etait donc voulue et non une faute
de frappe. Elle a pourtant une consequence genante pour les scenarios, qui
sont la raison d'etre de l'outil : un projet qui demolit des infrastructures
laisserait les rails en place. Le profil V1 l'aligne. L'ecart est faible, 7,24 contre
8,04 t/an d'acier a Noisy Champ, mais le comportement en scenario devient
juste.

**Un constat sur les donnees de reference, qui demande un arbitrage.** A Noisy
Champ, cinq taux de transition sont enregistres comme **inconnus** avec un
zero dans le classeur : la demolition residentielle (entree n° 127), la
demolition commerciale (131), la reconversion et la demolition industrielles
(134 et 135) et la demolition des infrastructures (138). Les cases sont vides
dans la documentation d'origine : rien ne dit si ce zero signifie « rien n'est
demoli » ou « nous ne savons pas ». A Republique, les memes cases sont
declarees ou portent un zero explicite justifie.

Le profil V1 refuse de calculer : un taux
inconnu n'est pas un taux nul, et Noisy Champ n'aura de flux annuels en V1
qu'une fois ces cinq zeros confirmes. C'est voulu, et c'est visible.

## 5. De quelles matières premières chaque matière est faite

Le Sankey ne part pas des matières du quartier mais des matières premières extraites. Entre les deux, cinq matières portent une composition. Les autres remontent 1 pour 1 vers leur matière première, et n'ont donc rien à décrire ici.

Onze des trente-deux arêtes amont du diagramme sortent de cette couche, et un test les compare une par une au classeur, sur les deux quartiers de référence.

Les compositions ci-dessous sont celles du **profil scientifique V1**.

### concrete

| Composant | Part |
| --- | ---: |
| cement | 15% |
| aggregate | 65% |
| water | 20% |

*Source* : 15 % de ciment, 65 % de granulat et 20 % d'eau ; documentation et calcul du classeur d'origine

### cement

| Composant | Part |
| --- | ---: |
| limestone | 80% |
| clay | 20% |

*Source* : 80 % de calcaire et 20 % d'argile dans le cru du ciment ; fil researchgate.net cite dans la documentation du classeur d'origine, dont l'ancre donne « % limestone and 20 % clay »

### aggregate

| Composant | Part |
| --- | ---: |
| sand | 70% |
| limestone | 30% |

*Source* : 70 % de sable et 30 % de calcaire, part des autres mineraux diluee dans le melange ; documentation du classeur d'origine

### glass

| Composant | Part |
| --- | ---: |
| sand | 75% |
| limestone | 10% |
| others | 15% |

*Source* : composition optimale du verre sodocalcique : 75 % de silice, 10 % de chaux, 15 % de soude ; Encyclopaedia Britannica, article « glass » ; citee dans la documentation du classeur d'origine

### terracotta

| Composant | Part |
| --- | ---: |
| clay | 100% |
| sand | **0%** |

*Source* : argile 100 %, sable 0 %. Inventaire de l'ACV de la brique de terre cuite, Clay Brick Association, 2017 : 0,770 a 0,905 kg d'argile extraite par kg de brique crue, contre 5,7e-09 a 3,0e-08 kg de sable ; corrobore par British Geological Survey, « Brick clay: Mineral Planning Factsheet », 2022, qui ne cite le sable que comme traitement de surface. Retenu le 9 novembre 2026

> **Réserve.** les 50 a 60 % de silice souvent cites sont la composition chimique du produit cuit, en oxydes, non son melange de matieres premieres : cette silice vient de l'argile. L'eau de faconnage est hors composition, s'evaporant au sechage et a la cuisson

> **Réserve.** il faut plus d'une tonne d'argile pour une tonne de terre cuite cuite : le service geologique britannique donne 3 t d'argile pour 1 000 briques, soit environ 1,2 a 1,3 t par tonne cuite, et l'ACV sud-africaine un facteur de 1,34 kg en place par kg extrait. Le classeur pose 1,0, ses aretes amont conservant la masse et les pertes d'extraction et de cuisson restant hors du quartier. Convention conservee le 9 novembre 2026

### fertiliser

| Composant | Part |
| --- | ---: |
| nitrogen | 100% |

*Source* : decision S68 de l'utilisatrice, 10 novembre 2026 : « azote > engrais > crops, avec quantite d'azote = quantite d'engrais ». L'engrais est donc compte pour sa seule masse d'azote, celle que le module vegetal calcule (besoin en azote des cultures)

> **Réserve.** convention de masse : un engrais du commerce ne contient pas que de l'azote, et sa masse reelle depasse celle de l'azote qu'il apporte. Le modele ne compte que l'azote, faute de connaitre l'engrais employe

### paper

| Composant | Part |
| --- | ---: |
| timber | 100% |

*Source* : une tonne de papier compte pour une tonne de bois, comme dans le classeur, simplification retenue par l'utilisatrice le 9 novembre 2026

> **Réserve.** la documentation du classeur d'origine indique 2,268 t de bois par tonne de papier (The Handy Biology Answer Book), soit 2,27 fois ce que le modele applique. La documentation n'est donc PAS suivie, et c'est volontaire : la masse d'arbre abattue au-dela du papier produit -- eau, lignine, rejets de papeterie -- part en usine et non dans le quartier, et lui donner une entree sans lui donner de sortie desequilibrerait le Sankey

### rubber

| Composant | Part |
| --- | ---: |
| plant | 41% |
| oil | 29% |
| others | 30% |

*Source* : 41 % de caoutchouc naturel, 29 % de derives petroliers et 30 % d'autres materiaux ; Continental, composition des pneus, citee et detaillee dans la documentation du classeur d'origine. Retenu en V1 le 9 novembre 2026
