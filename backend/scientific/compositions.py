"""Couche amont : de quelles matieres premieres chaque matiere est faite.

Le Sankey ne part pas des matieres du quartier mais des matieres premieres
extraites : `clay`, `sand`, `limestone`, `water`, `others`, `plant`, `oil`,
`timber`. Entre les deux, le classeur interpose une couche de composition, qu'il
documente avec ses sources.

Sept matieres sont composees. Les autres remontent 1 pour 1 vers leur matiere
premiere -- `metal` vers l'acier, `granite` vers les paves -- et leur part
valant 1, elles n'ont pas de composition a decrire ici.

    beton        = 15 % ciment + 65 % granulat + 20 % eau
      ciment     = 80 % calcaire + 20 % argile
      granulat   = 70 % sable   + 30 % calcaire
    verre        = 75 % sable + 10 % calcaire + 15 % autres
    terre cuite  = 100 % argile
    papier       = 100 % bois
    caoutchouc   = selon le profil

**La couche est sensible au profil**, decision S47 de l'utilisatrice du
9 novembre 2026. Le caoutchouc est la premiere matiere dont la composition
differe d'un profil a l'autre, et la structure suit celle des coefficients de
batiment plutot que de creer une exception.

Les parts du ciment et du granulat sont emboitees : le classeur les exprime
par rapport au beton, et ses parts du calcaire, de l'argile et du sable dans
le beton portent donc le produit des deux niveaux. On garde ici les deux
niveaux separes, et un controle verifie qu'ils redonnent bien les parts du
classeur.

Remarque sur le ciment, consignee sans etre corrigee. Le commentaire du
classeur sur le ciment ecrit « The limestone is ~90%, and clay ~8% », alors que le
modele applique 80 % et 20 %. Mais l'ancre de l'URL citee juste a cote dit
« % limestone and 20 % clay » : le commentaire melange deux phrases d'un meme
fil de discussion, et c'est bien le 80/20 qui correspond a la source citee.
Valeurs retenues : celles du modele.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType
from typing import Mapping

from .profiles import Profile

TOLERANCE_T = 1e-9


class RawMaterial(str, Enum):
    """Les noeuds d'entree du Sankey, sous le nom que le classeur leur donne."""

    CLAY = "clay"
    SAND = "sand"
    LIMESTONE = "limestone"
    WATER = "water"
    OTHERS = "others"
    PLANT = "plant"
    OIL = "oil"
    WOOD = "timber"
    NITROGEN = "nitrogen"


class CompositeMaterial(str, Enum):
    """Les matieres dont le classeur decrit la composition."""

    CONCRETE = "concrete"
    CEMENT = "cement"
    AGGREGATE = "aggregate"
    GLASS = "glass"
    TERRACOTTA = "terracotta"
    PAPER = "paper"
    RUBBER = "rubber"
    FERTILISER = "fertiliser"


# --- sources ---------------------------------------------------------------

GLASS_SOURCE = (
    "composition optimale du verre sodocalcique : 75 % de silice, 10 % de "
    "chaux, 15 % de soude ; Encyclopaedia Britannica, article « glass » ; "
    "citee dans la documentation du classeur d'origine"
)
CEMENT_SOURCE = (
    "80 % de calcaire et 20 % d'argile dans le cru du ciment ; fil "
    "researchgate.net cite dans la documentation du classeur d'origine, dont "
    "l'ancre donne « % limestone "
    "and 20 % clay »"
)
AGGREGATE_SOURCE = (
    "70 % de sable et 30 % de calcaire, part des autres mineraux diluee dans "
    "le melange ; documentation du classeur d'origine"
)
CONCRETE_SOURCE = (
    "15 % de ciment, 65 % de granulat et 20 % d'eau ; documentation et calcul "
    "du classeur d'origine"
)

# --- le papier, decision S13 du 9 novembre 2026 ---------------------------
#
# Le classeur pose une part de 1 : une tonne de papier compte pour une tonne
# de bois. Sa documentation dit pourtant tout autre
# chose : « 1 ton = 2*1134 = 2268 kg », soit 2,268 t de bois par tonne de
# papier, d'apres The Handy Biology Answer Book.
#
# L'ecart n'est pas une approximation mais un facteur 2,27. Appliquer la
# documentation ferait entrer dans le quartier 2,27 fois plus de bois pour le
# meme papier, et il faudrait alors un poste de sortie pour la difference --
# l'eau, la lignine et les rejets de la papeterie, qui partent en usine et non
# dans le quartier.
#
# Decision de l'utilisatrice : on garde 1 PARTOUT, et
# on documente la simplification. Le bois du papier est donc compte comme la
# masse du papier lui-meme, non comme la masse d'arbre qu'il a fallu abattre.
DOCUMENTED_PAPER_WOOD_FACTOR = 2.268
PAPER_SOURCE = (
    "une tonne de papier compte pour une tonne de bois, comme dans le classeur, "
    "simplification retenue par l'utilisatrice le 9 novembre 2026"
)
PAPER_CAVEAT = (
    "la documentation du classeur d'origine indique 2,268 t de bois par "
    "tonne de papier (The Handy Biology Answer Book), "
    "soit 2,27 fois ce que le modele applique. La documentation n'est donc PAS "
    "suivie, et c'est volontaire : la masse d'arbre abattue au-dela du papier "
    "produit -- eau, lignine, rejets de papeterie -- part en usine et non dans "
    "le quartier, et lui donner une entree sans lui donner de sortie "
    "desequilibrerait le Sankey"
)

# --- le caoutchouc, decision S14 du 9 novembre 2026 -----------------------
#
# Le classeur trace deux aretes, 0,8 vers `plant` et 0,2 vers `oil`. Sa
# documentation donne pourtant trois parts :
# 41 % de caoutchouc naturel, 29 % de derives petroliers, 30 % d'autres
# materiaux, d'apres Continental.
#
# Decision de l'utilisatrice : suivre la documentation en V1.
#
# Le noeud `others` existe deja dans le Sankey : la troisieme arete n'en cree
# aucun.
V1_RUBBER_SOURCE = (
    "41 % de caoutchouc naturel, 29 % de derives petroliers et 30 % d'autres "
    "materiaux ; Continental, composition des pneus, citee et detaillee dans "
    "la documentation du classeur d'origine. Retenu en V1 le 9 novembre 2026"
)

# --- la terre cuite, decision S35 (a) du 9 novembre 2026 -------------------
#
# Le classeur pose une part d'argile de 1 sans rien documenter : la terre cuite
# est la seule matiere composee dont sa documentation ne dit rien. L'utilisatrice a demande
# une decomposition argile + sable sourcee. La recherche du 9 novembre 2026
# donne le resultat suivant, qui confirme le 100 % du classeur :
#
#   - l'ACV de la brique de terre cuite de la Clay Brick Association (2017)
#     publie l'inventaire par kilogramme de brique crue pour six types de
#     four. L'argile extraite y pese de 0,770 a 0,905 kg, et le SABLE de
#     5,7e-09 a 3,0e-08 kg : huit ordres de grandeur plus bas. Le reste est
#     de l'eau et du charbon.
#   - la fiche du service geologique britannique sur l'argile a brique ne cite
#     le sable siliceux que comme traitement de surface, et decrit le quartz
#     comme un constituant non plastique de l'argile elle-meme, qui limite le
#     retrait, non comme un ajout.
#   - le CTMNC et les FDES francaises de Rairies et d'Edilians nomment bien
#     « argiles et sables » parmi les matieres premieres, mais aucune ne
#     publie de ratio : il est dans le rapport de projet confidentiel.
#
# Les 50 % de silice souvent cites sont la composition CHIMIQUE du produit
# cuit, en oxydes, et non son melange de matieres premieres : cette silice
# vient de l'argile. C'est la difference avec le verre, qui est reellement
# fait de sable de carriere, et que le classeur decompose a juste titre.
#
# L'eau de faconnage reste hors de cette composition. Elle pese 10 a 15 % du
# melange en extrusion ferme et 20 a 30 % en pate molle (Brick Industry
# Association, Technical Notes 9), mais elle PART : le sechage ne laisse que
# 2 % d'humidite residuelle, puis viennent 2 a 4 % de retrait au sechage et
# 2,5 a 4 % a la cuisson. Elle n'est pas dans le produit fini. Le beton, lui,
# garde son eau, et c'est pourquoi le classeur lui donne une arete `water`
# de 20 % quand la terre cuite n'en a aucune. La difference est physique, non
# une incoherence du classeur.
TERRACOTTA_SOURCE = (
    "argile 100 %, sable 0 %. Inventaire de l'ACV de la brique de terre cuite, "
    "Clay Brick Association, 2017 : 0,770 a 0,905 kg d'argile extraite par kg "
    "de brique crue, contre 5,7e-09 a 3,0e-08 kg de sable ; corrobore par "
    "British Geological Survey, « Brick clay: Mineral Planning Factsheet », "
    "2022, qui ne cite le sable que comme traitement de surface. Retenu le "
    "9 novembre 2026"
)
TERRACOTTA_CAVEAT = (
    "les 50 a 60 % de silice souvent cites sont la composition chimique du "
    "produit cuit, en oxydes, non son melange de matieres premieres : cette "
    "silice vient de l'argile. L'eau de faconnage est hors composition, "
    "s'evaporant au sechage et a la cuisson"
)
EXTRACTION_FACTOR_CAVEAT = (
    "il faut plus d'une tonne d'argile pour une tonne de terre cuite cuite : "
    "le service geologique britannique donne 3 t d'argile pour 1 000 briques, "
    "soit environ 1,2 a 1,3 t par tonne cuite, et l'ACV sud-africaine un "
    "facteur de 1,34 kg en place par kg extrait. Le classeur pose 1,0, ses "
    "aretes amont conservant la masse et les pertes d'extraction et de cuisson "
    "restant hors du quartier. Convention conservee le 9 novembre 2026"
)


@dataclass(frozen=True, slots=True)
class Share:
    """Une part de composition, et sa source."""

    share: float
    source: str
    caveats: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not 0.0 <= self.share <= 1.0:
            raise ValueError(f"part hors de [0, 1] : {self.share}")


@dataclass(frozen=True, slots=True)
class Composition:
    """De quoi une matiere est faite, en parts de sa propre masse."""

    material: CompositeMaterial
    shares: Mapping[RawMaterial | CompositeMaterial, Share]
    source: str

    def __post_init__(self) -> None:
        total = sum(p.share for p in self.shares.values())
        if abs(total - 1.0) > 1e-12:
            raise ValueError(
                f"{self.material.value} : les parts font {total}, pas 1. Une "
                "composition qui ne boucle pas casserait le bilan du Sankey"
            )

    def mass(self, component, total_mass_t: float | None) -> float | None:
        """La masse d'un composant, ou None si le total n'est pas calculable."""
        if total_mass_t is None:
            return None
        return total_mass_t * self.shares[component].share


FERTILISER_SOURCE = (
    "decision S68 de l'utilisatrice, 10 novembre 2026 : « azote > engrais > "
    "crops, avec quantite d'azote = quantite d'engrais ». L'engrais est donc "
    "compte pour sa seule masse d'azote, celle que le module vegetal calcule "
    "(besoin en azote des cultures)"
)
FERTILISER_CAVEAT = (
    "convention de masse : un engrais du commerce ne contient pas que de "
    "l'azote, et sa masse reelle depasse celle de l'azote qu'il apporte. Le "
    "modele ne compte que l'azote, faute de connaitre l'engrais employe"
)

_MP = RawMaterial
_MC = CompositeMaterial


def _common() -> dict:
    """Les compositions communes a toutes les matieres composees."""
    return {
        _MC.CONCRETE: Composition(
            material=_MC.CONCRETE,
            shares=MappingProxyType(
                {
                    _MC.CEMENT: Share(0.15, CONCRETE_SOURCE),
                    _MC.AGGREGATE: Share(0.65, CONCRETE_SOURCE),
                    _MP.WATER: Share(0.20, CONCRETE_SOURCE),
                }
            ),
            source=CONCRETE_SOURCE,
        ),
        _MC.CEMENT: Composition(
            material=_MC.CEMENT,
            shares=MappingProxyType(
                {
                    _MP.LIMESTONE: Share(0.80, CEMENT_SOURCE),
                    _MP.CLAY: Share(0.20, CEMENT_SOURCE),
                }
            ),
            source=CEMENT_SOURCE,
        ),
        _MC.AGGREGATE: Composition(
            material=_MC.AGGREGATE,
            shares=MappingProxyType(
                {
                    _MP.SAND: Share(0.70, AGGREGATE_SOURCE),
                    _MP.LIMESTONE: Share(0.30, AGGREGATE_SOURCE),
                }
            ),
            source=AGGREGATE_SOURCE,
        ),
        _MC.GLASS: Composition(
            material=_MC.GLASS,
            shares=MappingProxyType(
                {
                    _MP.SAND: Share(0.75, GLASS_SOURCE),
                    _MP.LIMESTONE: Share(0.10, GLASS_SOURCE),
                    _MP.OTHERS: Share(0.15, GLASS_SOURCE),
                }
            ),
            source=GLASS_SOURCE,
        ),
        _MC.TERRACOTTA: Composition(
            material=_MC.TERRACOTTA,
            shares=MappingProxyType(
                {
                    _MP.CLAY: Share(
                        1.00,
                        TERRACOTTA_SOURCE,
                        (TERRACOTTA_CAVEAT, EXTRACTION_FACTOR_CAVEAT),
                    ),
                    _MP.SAND: Share(
                        0.00,
                        TERRACOTTA_SOURCE,
                        (TERRACOTTA_CAVEAT,),
                    ),
                }
            ),
            source=TERRACOTTA_SOURCE,
        ),
        _MC.FERTILISER: Composition(
            material=_MC.FERTILISER,
            shares=MappingProxyType(
                {
                    _MP.NITROGEN: Share(
                        1.00, FERTILISER_SOURCE, (FERTILISER_CAVEAT,)
                    )
                }
            ),
            source=FERTILISER_SOURCE,
        ),
        _MC.PAPER: Composition(
            material=_MC.PAPER,
            shares=MappingProxyType(
                {
                    _MP.WOOD: Share(
                        1.00, PAPER_SOURCE, (PAPER_CAVEAT,)
                    )
                }
            ),
            source=PAPER_SOURCE,
        ),
    }



_V1_RUBBER = Composition(
    material=_MC.RUBBER,
    shares=MappingProxyType(
        {
            _MP.PLANT: Share(0.41, V1_RUBBER_SOURCE),
            _MP.OIL: Share(0.29, V1_RUBBER_SOURCE),
            _MP.OTHERS: Share(0.30, V1_RUBBER_SOURCE),
        }
    ),
    source=V1_RUBBER_SOURCE,
)


COMPOSITIONS: Mapping[Profile, Mapping[CompositeMaterial, Composition]] = (
    MappingProxyType(
        {
            Profile.V1: MappingProxyType(
                {**_common(), _MC.RUBBER: _V1_RUBBER}
            ),
        }
    )
)


def composition(profile: Profile, material: CompositeMaterial) -> Composition:
    """La composition d'une matiere dans un profil. `profile` est obligatoire."""
    return COMPOSITIONS[profile][material]


def concrete_share(profile: Profile, raw_material: RawMaterial) -> float:
    """La part d'une matiere premiere dans le beton, les deux niveaux cumules.

    Le classeur n'ecrit que ce produit : sa part du calcaire du ciment vaut
    0,12, soit 0,15 x 0,80.
    """
    inputs = COMPOSITIONS[profile]
    total = 0.0
    for component, share in inputs[_MC.CONCRETE].shares.items():
        if component is raw_material:
            total += share.share
        elif isinstance(component, CompositeMaterial):
            under = inputs[component].shares.get(raw_material)
            if under is not None:
                total += share.share * under.share
    return total


# Controle : les parts cumulees redonnent celles du classeur.
for _profile in Profile:
    assert abs(concrete_share(_profile, _MP.LIMESTONE) - (0.12 + 0.195)) < 1e-12
    assert abs(concrete_share(_profile, _MP.CLAY) - 0.03) < 1e-12
    assert abs(concrete_share(_profile, _MP.SAND) - 0.455) < 1e-12
    assert abs(concrete_share(_profile, _MP.WATER) - 0.20) < 1e-12
