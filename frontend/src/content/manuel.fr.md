# Manuel

## Premiers pas

Le calculateur évalue le **métabolisme matière** d'un quartier : les **stocks** de matières qu'il contient (en tonnes) et les **flux annuels** qui le traversent (en tonnes par an).

À gauche de l’écran, une interface à remplir ; à droite, les totaux et le diagramme de Sankey. Tout se met à jour une demi-seconde après votre dernière frappe.

1. À l'arrivée, l'exemple d'accueil « Noisy-Champs », est chargé : toutes les boîtes sont remplies. Un deuxième exemple, « République » peut aussi être chargé à partir du menu déroulant. Ces deux exemples sont ceux mobilisés dans l’article scientifique issu du projet (voir À propos)
2. Changez une valeur, par exemple le nombre d'habitants : les totaux et le Sankey bougent.
3. Pour calculer le métabolisme d’un nouveau quartier, cliquez sur **« Partir d'un quartier vide »**. Les boîtes de « Votre quartier » sont alors vides et doivent être remplies.

## L’interface

- **Votre quartier** : les données propres à votre quartier ou nouveau projet d'urbanisme (population, surfaces bâties, espaces verts…). Elles sont toutes obligatoires.
- **Paramètres de référence** : les valeurs régionales et nationales et de la littérature (durées de vie, masses par habitant, traitement des déchets…). Elles sont préremplies d'après Noisy-Champs et République, en gris, en fin de liste ; vous pouvez toutes les modifier.

L'unité est écrite à côté de chaque boîte. Les **parts et les taux** se tapent en pour cent, de 0 à 100.

Certaines boîtes montrent une valeur que le modèle impose lui-même ; elle se remplace en tapant une autre valeur, et le menu **⋯** propose « Revenir à la valeur de référence ». Une boîte marquée « non appliqué » est en lecture seule : le modèle n'en tient pas compte.

## Règle d’état des boîtes et contraintes de calcul

| Ce que vous faites | Ce que l'outil retient |
| --- | --- |
| Taper un nombre | une valeur déclarée (rien n'est affiché) |
| Laisser la boîte vide | « non renseignée » : jamais 0 |
| Taper 0 | un zéro explicite, une vraie valeur (le menu ⋯ propose « Justifier le zéro… », facultatif) |
| ⋯ « Je ne connais pas cette valeur » | « inconnue » |
| ⋯ « C'est une estimation… » | « estimée » ; la méthode d'estimation est demandée |
| ⋯ « Source et commentaire… » | une source et un commentaire, facultatifs |

**Règle centrale :** l'outil ne remplace jamais une donnée manquante par zéro ni par une valeur de son choix. Si une donnée nécessaire est vide ou inconnue, le quartier est **« non calculable »**, et la page nomme les boîtes concernées, surlignées.

Certaines séries de boites (associées à des parts) découpent un tout et doivent faire exactement 100 % :

- les parts de matériaux d'un type de bâtiment ;
- le renouvellement d'un usage (maintenance, reconversion, démolition) ;
- les destinations des déchets d'une matière (incinérée, enfouie, exportée).

Sinon, la page le dit avant le calcul, avec la somme trouvée. La somme est exacte : 33,33 + 33,33 + 33,33 est refusé, 33,33 + 33,33 + 33,34 est accepté.

Une production sans bâtiment est refusée aussi : une production industrielle avec une surface industrielle nulle, ou des animaux élevés sans bâtiment agricole.

## Parts de matériaux par usage

Pour chaque usage (logements collectifs, logements individuels, commercial et public), vous indiquez la part de chaque matériau principal par bâtiment : pierre de taille (ou meulière), brique, béton, bois. Les bâtiments associés aux usages industriels et agricoles sont automatiquement construits en béton dans cette version du moteur.

Exemple : un quartier compte 10 bâtiments de logements collectifs en béton, qui représentent 60 000 m² au total, et 5 bâtiments en brique, qui représentent 40 000 m². La surface totale des logements collectifs est de 100 000 m². La part de béton est de 60 % et la part de brique de 40 %.

Seule la **surface** compte, pas le nombre de bâtiments.

## Renouvellement du bâti

Pour chaque usage (résidentiel, commercial et public, industriel, bâtiments agricoles) et pour les infrastructures, trois boîtes décrivent ce qui arrive au parc existant. Ensemble, elles font **100 %**.

- **Maintenance :** le bâtiment reste en place et est entretenu. Il perd chaque année une petite partie de ses matériaux, remplacés au fil de l'usure. Plus la durée de vie est courte, plus cette partie est grande.
- **Reconversion :** le bâtiment est gardé mais transformé ou réhabilité, par exemple des bureaux transformés en logements. Les travaux produisent des déchets : **20 % de la matière du bâtiment par défaut**. Les 80 % restants demeurent dans le stock. Ce pourcentage est modifiable, dans les paramètres de référence (« Part du stock mise au rebut lors d'une reconversion »).
- **Démolition :** le bâtiment disparaît. Toute sa matière quitte le stock et devient déchet.

Le calculateur ne déplace pas de surface d'un usage à l'autre. Dans un scénario de reconversion, indiquez donc aussi les nouvelles surfaces de plancher de chaque usage, en plus de la part de reconversion.

Le diagnostic d'un quartier existant, sans projet, compte 100 % de maintenance. Les infrastructures n'ont que deux boîtes, maintenance et démolition : il n'y a pas de reconversion d'une chaussée.

## État d'entretien

Il se règle séparément pour chaque usage, avec trois niveaux : **fort**, **moyen**, **bas**. Il ne concerne que la part en maintenance. Un entretien moins bon raccourcit la durée de vie du parc et le fait donc se renouveler plus vite.

- **Fort :** durée de vie inchangée ; flux de maintenance de référence.
- **Moyen :** durée de vie réduite de 10 % ; environ 11 % de matière en plus par an.
- **Bas :** durée de vie réduite de 20 % ; 25 % de matière en plus par an.

Aucune valeur n'est proposée par défaut : c'est à vous de la choisir, d'après ce que vous savez du terrain.


## Scénarios

Le bouton **« + Ajouter un scénario A »** crée une copie de l'existant, que vous modifiez. Un second scénario, B, part lui aussi de l'existant, jamais de A.

- Une boîte modifiée est surlignée et indique « avant : … » ; le bouton **↺** lui rend la valeur de l'existant.
- Le nom d'un scénario est obligatoire et doit différer de celui de l'autre ; la description est facultative.
- Dans un scénario, une boîte vidée garde sa valeur précédente : tapez une valeur, ou utilisez ↺.
- Changer de quartier efface les scénarios, après confirmation.

## Comparer

L'onglet **Comparer** apparaît dès qu'il y a un scénario. Il montre, pour les stocks puis pour les flux : les totaux, les écarts (par matière, par usage, et par destination des déchets pour les flux), la répartition en %, puis les Sankey.

- Les écarts sont ceux du modèle : la page n'en calcule aucun.
- Un écart inconnu s'écrit « inconnu ». Les lignes sans écart sont masquées, leur nombre est indiqué.
- Les axes des barres sont en kilotonnes (kt).
- Avec deux scénarios, le choix **« Existant, A et B »** place les trois côte à côte.
- **« Analyses complémentaires »** donne des indicateurs de circularité et un diagramme stock / flux (indices de renouvellement).

## Lire un Sankey

Chaque bande est un flux de matière : plus elle est épaisse, plus le tonnage est grand, avec la même échelle pour tout le diagramme. La lecture va **des matières premières, à gauche, au traitement des déchets, à droite**. Dans la page, les noms sont abrégés ; la clé des abréviations est en bas du dessin. Un clic sur le dessin, ou sur la loupe, l'agrandit ; un second clic l'affiche à taille réelle, et vous le déplacez en le faisant glisser.

## Export des résultats

Deux exports sont possibles pour les quartiers partis d'un quartier vide.

- **Rapport PDF** (bouton à droite des onglets) : la fenêtre d'impression de votre navigateur s'ouvre ; choisissez « Enregistrer au format PDF », sur papier A4. Le rapport réunit les valeurs saisies pour votre quartier, les paramètres de référence que vous avez modifiés, les totaux et le Sankey de l'existant et de chaque scénario, les comparaisons et les analyses complémentaires. Il est rédigé dans la langue affichée.
- **Sankey au format SVG** (bouton « SVG » de chaque diagramme) : une image vectorielle, que vous pouvez agrandir sans perte de qualité et retoucher dans un logiciel de dessin.

Les fichiers sont préparés pour vous, dans votre navigateur. Le calculateur n'enregistre pas votre étude : exportez vos résultats avant de fermer ou de recharger la page.

## Questions fréquentes

**Pourquoi mon quartier est-il « non calculable » ?**

Une donnée nécessaire est vide ou inconnue, ou une série de parts ne fait pas 100 %. Le message nomme les boîtes à compléter.

**Mes données sont-elles conservées ?**

Non : le serveur calcule et oublie. Voir la page *Confidentialité*.

**Pourquoi un zéro et une boîte vide sont-ils différents ?**

Un zéro est une information (« il n'y en a pas ») ; une boîte vide est une absence d'information. Les confondre fausserait le calcul.

**Les valeurs de référence sont-elles celles de mon quartier ?**

Non : ce sont des valeurs régionales et de la littérature, préremplies d'après Noisy-Champs et République. Remplacez-les si vous avez mieux.

**Pourquoi ne puis-je pas télécharger de rapport avec les données de République et de Noisy-Champs ?**

Ces deux quartiers sont des exemples, issus de l'article scientifique (voir *À propos*) : ils servent à découvrir le calculateur. L'export (rapport PDF et Sankey SVG) est réservé à vos propres études. Il reste bloqué pour toute étude commencée à partir de ces deux exemples. Pour exporter vos résultats, cliquez sur « Partir d'un quartier vide » et saisissez vos données.
