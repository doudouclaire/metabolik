"""Module batiments : stocks de materiaux du parc bati.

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
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType
from typing import Mapping

from ...french_labels import french
from ...profiles import Profile
from ...values import Status, Value, estimated, unknown, explicit_zero
from .agricultural import (  # noqa: F401  (noms publics du module)
    AgriculturalBuildingAnomaly,
    AgriculturalBuildingInput,
    AgriculturalBuildingResult,
    compute_agricultural_buildings,
    WOOD_DENSITY_T_PER_M3,
    WOOD_DENSITY_SOURCE,
)
# Les coefficients (intensites materielles, sources, durees de vie) sont dans
# `coefficients.py` depuis le rangement R4 ; ils restent lisibles ici.
from .coefficients import (  # noqa: F401  (noms publics du module)
    BuildingsCoefficients,
    HOUSE_HEIGHT_M,
    HOUSE_PERIMETER_M,
    HOUSE_FLOOR_AREA_M2,
    HOUSE_LEVELS,
    CONCRETE_DENSITY_T_PER_M3,
    MILLSTONE_DENSITY_T_PER_M3,
    CONCRETE_WALL_THICKNESS_M,
    MILLSTONE_WALL_THICKNESS_M,
    wall_coefficient_t_per_m2,
    INDIVIDUAL_MILLSTONE_PER_M2,
    RASMI_SOURCE,
    RASMI_INDIVIDUAL_STEEL_T_PER_M2,
    MILLSTONE_LIFETIME_YEARS,
    BRICK_LIFETIME_YEARS,
    RASMI_INDIVIDUAL_TIMBER_FRAME_PER_M2,
    RASMI_COLLECTIVE_TIMBER_FRAME_PER_M2,
    CNDB_COLLECTIVE_WOOD_DM3_PER_M2,
    COLLECTIVE_TIMBER_FRAME_PER_M2,
    CNDB_INDIVIDUAL_WOOD_DM3_PER_M2,
    INDIVIDUAL_TIMBER_FRAME_PER_M2,
    CNDB_INDIVIDUAL_SOURCE,
    CNDB_INDIVIDUAL_CAVEAT,
    CNDB_SOURCE,
    CNDB_CAVEAT,
    RASMI_COMMERCIAL_TIMBER_FRAME_PER_M2,
    COMMERCIAL_TIMBER_FRAME_PER_M2,
    COMMERCIAL_TIMBER_FRAME_CAVEAT,
    TIMBER_FRAME_SOURCE,
    INDIVIDUAL_MASONRY_CONCRETE_PER_M2,
    COLLECTIVE_MASONRY_CONCRETE_PER_M2,
    COMMERCIAL_MASONRY_CONCRETE_PER_M2,
    INDIVIDUAL_TIMBER_FRAME_CONCRETE_PER_M2,
    COLLECTIVE_TIMBER_FRAME_CONCRETE_PER_M2,
    COMMERCIAL_TIMBER_FRAME_CONCRETE_PER_M2,
    VARIANTS_CONCRETE_SOURCE,
    VARIANTS_CONCRETE_CAVEAT,
    INDIVIDUAL_MASONRY_STEEL_PER_M2,
    COLLECTIVE_MASONRY_STEEL_PER_M2,
    COMMERCIAL_MASONRY_STEEL_PER_M2,
    INDIVIDUAL_TIMBER_FRAME_STEEL_PER_M2,
    COLLECTIVE_TIMBER_FRAME_STEEL_PER_M2,
    RASMI_COMMERCIAL_TIMBER_FRAME_STEEL_PER_M2,
    COMMERCIAL_TIMBER_FRAME_STEEL_PER_M2,
    VARIANTS_STEEL_SOURCE,
    VARIANTS_STEEL_CAVEAT,
    WOOD_LIFETIME_YEARS,
    WOOD_LIFETIME_SOURCE,
    INDIVIDUAL_BRICK_PER_M2,
    COLLECTIVE_BRICK_PER_M2,
    COMMERCIAL_BRICK_PER_M2,
    BRICK_WALL_THICKNESS_M,
    BRICK_DENSITY_T_PER_M3,
    V1_INDIVIDUAL_STEEL_PER_M2,
    WOOD_RATIO_DM3,
    WOOD_RATIO_SOURCE,
    HOUSE_ROOF_AREA_M2,
    HOUSE_INTERIOR_DOORS,
    HOUSE_STAIRS_ML,
    COLLECTIVE_LEVELS,
    MILLSTONE_WOOD_DM3_PER_M2,
    INDIVIDUAL_WOOD_DM3_PER_M2,
    COLLECTIVE_WOOD_DM3_PER_M2,
    INDUSTRIAL_WOOD_M3_PER_M2,
    V1_MILLSTONE_WOOD_PER_M2,
    V1_INDIVIDUAL_WOOD_PER_M2,
    V1_COLLECTIVE_WOOD_PER_M2,
    V1_INDUSTRIAL_WOOD_PER_M2,
    WOOD_TYPOLOGY_CAVEAT,
    COEFFICIENTS,
)


class Typology(str, Enum):
    RESIDENTIAL = "residential"
    COMMERCIAL_PUBLIC = "commercial_public"
    INDUSTRIAL = "industrial"


class BuildingMaterial(str, Enum):
    LIMESTONE = "limestone"
    MILLSTONE = "millstone"
    CONCRETE = "concrete"
    BRICK = "brick"
    TIMBER_FRAME = "timber_frame"
    # le beton des variantes V1 (S78), separe pour porter leur duree de vie
    BRICK_CONCRETE = "concrete_brick"
    WOOD_CONCRETE = "concrete_timber"
    # l'acier des variantes V1 (S86), separe pour la meme raison
    BRICK_STEEL = "steel_brick"
    WOOD_STEEL = "steel_timber"
    TERRACOTTA = "terracotta"
    IRON = "iron"
    STEEL = "steel"
    ZINC = "zinc"
    GLASS = "glass"
    WOOD = "wood"


class BuildingUse(str, Enum):
    """A quoi sert le batiment. Dimension relevable au cadastre."""

    COLLECTIVE_HOUSING = "collective_housing"
    INDIVIDUAL_HOUSING = "individual_housing"
    COMMERCIAL_PUBLIC = "commercial_public"
    INDUSTRIAL = "industrial"


class EnvelopeMaterial(str, Enum):
    """De quoi les murs sont faits. Dimension a relever sur le terrain.

    Elle remplace la dimension d'anciennete du classeur, decision S23 du
    9 novembre 2026, parce que c'est le materiau qui determine la masse. Et
    l'anciennete ne se perd pas : le materiau la porte. Le calcaire est
    haussmannien, la meuliere et la brique sont anciennes, le beton arme est
    post-1920. C'est ainsi que chaque paire retrouve sa duree de vie.

    Aucune base nationale ne porte cette donnee : ni la BD TOPO, ni les
    Fichiers Fonciers. C'est l'urbaniste qui la releve, au titre de sa
    connaissance du terrain, comme l'etat d'entretien.
    """

    LIMESTONE = "limestone"
    MILLSTONE = "millstone"
    BRICK = "brick"
    WOOD = "wood"
    CONCRETE = "concrete"


class InconsistentShares(ValueError):
    """Les parts d'un usage ne font pas 100 %."""


class BuildingAnomaly(str, Enum):
    MISSING_AREA = "missing_area"
    NEGATIVE_AREA = "negative_area"


# Les dix paires que le modele connait. Toutes les combinaisons n'existent
# pas : pas d'immeuble haussmannien en meuliere, pas de pavillon en pierre
# calcaire de taille, pas d'usine en brique dans ce modele.
MATERIALS_BY_USE: Mapping[BuildingUse, tuple[EnvelopeMaterial, ...]] = (
    MappingProxyType(
        {
            BuildingUse.COLLECTIVE_HOUSING: (
                EnvelopeMaterial.LIMESTONE,
                EnvelopeMaterial.BRICK,
                EnvelopeMaterial.CONCRETE,
                EnvelopeMaterial.WOOD,
            ),
            BuildingUse.INDIVIDUAL_HOUSING: (
                EnvelopeMaterial.MILLSTONE,
                EnvelopeMaterial.BRICK,
                EnvelopeMaterial.CONCRETE,
                EnvelopeMaterial.WOOD,
            ),
            BuildingUse.COMMERCIAL_PUBLIC: (
                EnvelopeMaterial.LIMESTONE,
                EnvelopeMaterial.BRICK,
                EnvelopeMaterial.CONCRETE,
                EnvelopeMaterial.WOOD,
            ),
            BuildingUse.INDUSTRIAL: (EnvelopeMaterial.CONCRETE,),
        }
    )
)

# Le champ de saisie qui porte chaque paire. Les noms gardent le vocabulaire
# du classeur, pour que la non-regression reste lisible.
PAIR_FIELD: Mapping[tuple[BuildingUse, EnvelopeMaterial], str] = (
    MappingProxyType(
        {
            (BuildingUse.COLLECTIVE_HOUSING, EnvelopeMaterial.LIMESTONE):
                "residential_haussmannian_m2",
            (BuildingUse.COLLECTIVE_HOUSING, EnvelopeMaterial.BRICK):
                "brick_collective_housing_m2",
            (BuildingUse.COLLECTIVE_HOUSING, EnvelopeMaterial.CONCRETE):
                "collective_housing_concrete_m2",
            (BuildingUse.INDIVIDUAL_HOUSING, EnvelopeMaterial.MILLSTONE):
                "millstone_individual_housing_m2",
            (BuildingUse.INDIVIDUAL_HOUSING, EnvelopeMaterial.BRICK):
                "brick_individual_housing_m2",
            (BuildingUse.INDIVIDUAL_HOUSING, EnvelopeMaterial.CONCRETE):
                "individual_housing_concrete_m2",
            (BuildingUse.COMMERCIAL_PUBLIC, EnvelopeMaterial.LIMESTONE):
                "commercial_haussmannian_m2",
            (BuildingUse.COMMERCIAL_PUBLIC, EnvelopeMaterial.BRICK):
                "commercial_brick_m2",
            (BuildingUse.COMMERCIAL_PUBLIC, EnvelopeMaterial.CONCRETE):
                "commercial_concrete_m2",
            (BuildingUse.INDUSTRIAL, EnvelopeMaterial.CONCRETE):
                "industrial_concrete_m2",
            (BuildingUse.COLLECTIVE_HOUSING, EnvelopeMaterial.WOOD):
                "wood_collective_housing_m2",
            (BuildingUse.INDIVIDUAL_HOUSING, EnvelopeMaterial.WOOD):
                "wood_individual_housing_m2",
            (BuildingUse.COMMERCIAL_PUBLIC, EnvelopeMaterial.WOOD):
                "commercial_wood_m2",
        }
    )
)

# Quelle duree de vie chaque paire porte. Le classeur l'indexait par
# anciennete, entrees 21 a 26 ; c'est le meme contenu, dit autrement. `None`
# renvoie a V1_MATERIAL_LIFETIME : le classeur n'a pas ces durees.
LIFETIME_ROW: Mapping[tuple[BuildingUse, EnvelopeMaterial], int | None] = (
    MappingProxyType(
        {
            (BuildingUse.COLLECTIVE_HOUSING, EnvelopeMaterial.LIMESTONE): 21,
            (BuildingUse.COLLECTIVE_HOUSING, EnvelopeMaterial.BRICK): None,
            (BuildingUse.COLLECTIVE_HOUSING, EnvelopeMaterial.CONCRETE): 22,
            (BuildingUse.INDIVIDUAL_HOUSING, EnvelopeMaterial.MILLSTONE): None,
            (BuildingUse.INDIVIDUAL_HOUSING, EnvelopeMaterial.BRICK): None,
            (BuildingUse.INDIVIDUAL_HOUSING, EnvelopeMaterial.CONCRETE): 23,
            (BuildingUse.COMMERCIAL_PUBLIC, EnvelopeMaterial.LIMESTONE): 24,
            (BuildingUse.COMMERCIAL_PUBLIC, EnvelopeMaterial.BRICK): None,
            (BuildingUse.COMMERCIAL_PUBLIC, EnvelopeMaterial.CONCRETE): 25,
            (BuildingUse.INDUSTRIAL, EnvelopeMaterial.CONCRETE): 26,
            (BuildingUse.COLLECTIVE_HOUSING, EnvelopeMaterial.WOOD): None,
            (BuildingUse.INDIVIDUAL_HOUSING, EnvelopeMaterial.WOOD): None,
            (BuildingUse.COMMERCIAL_PUBLIC, EnvelopeMaterial.WOOD): None,
        }
    )
)

V1_MATERIAL_LIFETIME: Mapping[EnvelopeMaterial, float] = (
    MappingProxyType(
        {
            EnvelopeMaterial.MILLSTONE: MILLSTONE_LIFETIME_YEARS,
            EnvelopeMaterial.BRICK: BRICK_LIFETIME_YEARS,
            EnvelopeMaterial.WOOD: WOOD_LIFETIME_YEARS,
        }
    )
)


def _number(value: Value | None) -> float | None:
    if value is None or value.status is Status.UNKNOWN:
        return None
    return value.number


@dataclass(frozen=True, slots=True)
class BuildingsInput:
    """Les surfaces de plancher, en metres carres.

    Les sept premieres sont celles du classeur et de la variante meuliere.
    Les trois dernieres sont les variantes brique, propres a la V1.
    """

    residential_haussmannian_m2: Value | None = None
    collective_housing_concrete_m2: Value | None = None
    individual_housing_concrete_m2: Value | None = None
    millstone_individual_housing_m2: Value | None = None
    commercial_haussmannian_m2: Value | None = None
    commercial_concrete_m2: Value | None = None
    industrial_concrete_m2: Value | None = None
    brick_collective_housing_m2: Value | None = None
    brick_individual_housing_m2: Value | None = None
    commercial_brick_m2: Value | None = None
    # La construction bois, variante V1 (S76).
    wood_collective_housing_m2: Value | None = None
    wood_individual_housing_m2: Value | None = None
    commercial_wood_m2: Value | None = None
    # Les batiments agricoles (S73), dans le module des batiments depuis S80.
    # None quand le quartier ne renseigne aucune entree agricole : hors
    # perimetre, comme l'agriculture elle-meme.
    agricultural: AgriculturalBuildingInput | None = None

    def area(
        self, use: BuildingUse, material: EnvelopeMaterial
    ) -> Value | None:
        """La surface d'une paire usage x materiau.

        Rend None quand la paire n'est pas renseignee, ce qui n'est pas un
        zero : la regle du moteur veut qu'une surface absente rende son bloc
        non calculable, et non qu'elle vaille rien.
        """
        field_name = PAIR_FIELD.get((use, material))
        if field_name is None:
            raise ValueError(
                f"paire inconnue du modele : {french(use)} en "
                f"{material.value}. Les paires admises sont "
                f"{tuple(m.value for m in MATERIALS_BY_USE[use])}"
            )
        return getattr(self, field_name)

    def use_area(self, use: BuildingUse) -> float | None:
        """La surface totale d'un usage, materiaux confondus.

        None des qu'un seul materiau de cet usage n'est pas calculable : une
        somme partielle serait un mensonge.
        """
        total = 0.0
        for material in MATERIALS_BY_USE[use]:
            value = self.area(use, material)
            if value is None or value.number is None:
                return None
            total += value.number
        return total

    @classmethod
    def from_shares(
        cls,
        areas_by_use: Mapping[BuildingUse, Value],
        shares_by_use: Mapping[BuildingUse, Mapping[EnvelopeMaterial, float]],
    ) -> "BuildingsInput":
        """La saisie de l'urbaniste : une surface par usage, puis des parts.

        C'est la forme demandee le 9 novembre 2026 (S23). L'urbaniste releve
        au cadastre les quatre surfaces d'usage, qui y figurent, puis repartit
        chacune entre ses materiaux d'enveloppe, qui n'y figurent pas. Une
        part est plus facile a estimer a l'oeil qu'une surface.

        Les regles de statut, qui ne doivent jamais se confondre :
          - un usage absent du dictionnaire des surfaces reste NON RENSEIGNE
            sur toutes ses paires ;
          - un usage dont la surface est INCONNUE rend ses paires inconnues ;
          - une part a zero, ou un materiau admis mais absent des parts,
            donne un ZERO EXPLICITE : declarer une composition, c'est aussi
            declarer ce qui n'y est pas ;
          - les parts d'un usage doivent faire 100 %, sauf si sa surface est
            un zero explicite, auquel cas elles peuvent etre omises.

        Les surfaces produites sont ESTIMEES, jamais declarees : elles sont
        le produit d'un releve et d'une repartition a vue.
        """
        field_names: dict[str, Value] = {}
        for use, area in areas_by_use.items():
            if use not in MATERIALS_BY_USE:
                raise ValueError(f"usage inconnu du modele : {use}")
            allowed = MATERIALS_BY_USE[use]
            shares = dict(shares_by_use.get(use, {}))

            unknown_items = set(shares) - set(allowed)
            if unknown_items:
                raise ValueError(
                    f"{french(use)} : materiaux non admis "
                    f"{tuple(m.value for m in unknown_items)}. Admis : "
                    f"{tuple(m.value for m in allowed)}"
                )

            zero_area = area.status is Status.EXPLICIT_ZERO
            if shares:
                subtotal = sum(shares.values())
                if abs(subtotal - 1.0) > 1e-9:
                    raise InconsistentShares(
                        f"{french(use)} : les parts font {subtotal:.6f}, pas 1. "
                        "Une repartition qui ne boucle pas perdrait de la "
                        "surface sans le dire"
                    )
            elif not zero_area and area.status is not Status.UNKNOWN:
                raise InconsistentShares(
                    f"{french(use)} : une surface de {area.number} m2 est "
                    "renseignee sans aucune repartition par materiau"
                )

            for material in allowed:
                field_name = PAIR_FIELD[(use, material)]
                share = shares.get(material, 0.0)
                if area.status is Status.UNKNOWN:
                    field_names[field_name] = unknown(
                        unit="m2",
                        source=area.source,
                        comment=(
                            f"surface de l'usage {french(use)} inconnue, donc "
                            f"part en {material.value} inconnue elle aussi"
                        ),
                    )
                elif share == 0.0:
                    field_names[field_name] = explicit_zero(
                        f"aucun batiment {french(use)} en {material.value} "
                        "dans le quartier, repartition de l'urbaniste",
                        unit="m2",
                    )
                else:
                    field_names[field_name] = estimated(
                        area.number * share,
                        estimation_method=(
                            f"{share:.1%} de la surface {french(use)} "
                            f"({area.number:g} m2), repartition par "
                            "materiau d'enveloppe relevee par l'urbaniste"
                        ),
                        unit="m2",
                        source=area.source,
                    )
        return cls(**field_names)


@dataclass(frozen=True, slots=True)
class TypologyResult:
    typology: Typology
    stocks_t: Mapping[BuildingMaterial, float | None]
    total_t: float | None
    anomalies: tuple[BuildingAnomaly, ...] = ()
    explanations: tuple[str, ...] = ()

    def stock(self, material: BuildingMaterial) -> float | None:
        return self.stocks_t.get(material)


@dataclass(frozen=True, slots=True)
class BuildingsResult:
    profile: Profile
    typologies: tuple[TypologyResult, ...]
    coefficients: BuildingsCoefficients
    explanations: tuple[str, ...] = ()
    # Les batiments agricoles (S80). Ils ne sont pas une typologie : leur
    # saisie est une surface au sol, et non une surface de plancher. Ils
    # comptent dans `total_t`, pas dans `floor_buildings_total_t`.
    agricultural: AgriculturalBuildingResult | None = None

    def by_typology(self, typology: Typology) -> TypologyResult:
        for result in self.typologies:
            if result.typology is typology:
                return result
        raise KeyError(f"typologie absente du resultat : {typology}")

    @property
    def floor_buildings_total_t(self) -> float | None:
        """Les trois typologies saisies en surface de plancher : logement,
        commercial et public, industriel. None des qu'une n'est pas
        calculable."""
        total = 0.0
        for result in self.typologies:
            if result.total_t is None:
                return None
            total += result.total_t
        return total

    @property
    def total_t(self) -> float | None:
        """Tous les batiments, agricoles compris (S80). None des qu'une
        partie n'est pas calculable."""
        total = self.floor_buildings_total_t
        if total is None or self.agricultural is None:
            return total
        agricultural = self.agricultural.stock_total_t
        return None if agricultural is None else total + agricultural


def _sum(*terms: float | None) -> float | None:
    """La somme, ou None des qu'un terme manque. Jamais un total partiel."""
    if any(t is None for t in terms):
        return None
    return sum(terms)  # type: ignore[arg-type]


def _product(area: float | None, coefficient: float) -> float | None:
    return None if area is None else area * coefficient


def compute_buildings(
    input_data: BuildingsInput,
    profile: Profile,
) -> BuildingsResult:
    """Calcule les stocks de materiaux du parc bati.

    `profile` est obligatoire, sans valeur par defaut, comme dans tout le
    moteur ; il choisit la table de coefficients.
    """
    k = COEFFICIENTS[profile]

    haussmannian = _number(input_data.residential_haussmannian_m2)
    collective = _number(input_data.collective_housing_concrete_m2)
    individual = _number(input_data.individual_housing_concrete_m2)
    millstone = _number(input_data.millstone_individual_housing_m2)
    commercial_h = _number(input_data.commercial_haussmannian_m2)
    commercial = _number(input_data.commercial_concrete_m2)
    industrial = _number(input_data.industrial_concrete_m2)
    collective_brick = _number(input_data.brick_collective_housing_m2)
    individual_brick = _number(input_data.brick_individual_housing_m2)
    commercial_brick = _number(input_data.commercial_brick_m2)
    collective_wood = _number(input_data.wood_collective_housing_m2)
    individual_wood = _number(input_data.wood_individual_housing_m2)
    commercial_wood = _number(input_data.commercial_wood_m2)

    areas = {
        "residentiel haussmannien": haussmannian,
        "residentiel collectif post-1920": collective,
        "residentiel individuel post-1920": individual,
        "commercial haussmannien": commercial_h,
        "commercial post-1920": commercial,
        "industriel": industrial,
    }
    v1_areas = {
        "residentiel individuel meuliere": millstone,
        "residentiel collectif brique": collective_brick,
        "residentiel individuel brique": individual_brick,
        "commercial brique": commercial_brick,
        "residentiel collectif bois": collective_wood,
        "residentiel individuel bois": individual_wood,
        "commercial bois": commercial_wood,
    }
    areas.update(v1_areas)
    missing = tuple(name for name, v in areas.items() if v is None)
    negative = tuple(name for name, v in areas.items() if v is not None and v < 0)

    def anomalies_of(*concerned_names: str) -> tuple[BuildingAnomaly, ...]:
        found: list[BuildingAnomaly] = []
        if any(n in missing for n in concerned_names):
            found.append(BuildingAnomaly.MISSING_AREA)
        if any(n in negative for n in concerned_names):
            found.append(BuildingAnomaly.NEGATIVE_AREA)
        return tuple(found)

    # --- residentiel, plus la variante meuliere ------------------------
    #
    # La maison en pierre meuliere suit le meme modele que la maison en
    # beton : meme geometrie, memes tuiles, meme charpente, meme verre.
    # Seuls ses murs changent de matiere.
    #
    # Elle n'apporte AUCUN acier. C'est une decision de l'utilisatrice du
    # 8 novembre 2026, et non une consequence subie : la structure acier est
    # retiree des pavillons en meuliere. Le ratio quatre fois plus faible que
    # le collectif ne vaut donc que pour les pavillons en beton.
    residential_concrete = _sum(
        _product(collective, k.collective_concrete),
        _product(individual, k.individual_concrete),
    )
    residential_steel = _sum(
        _product(
            _product(collective, k.collective_concrete), k.collective_steel_per_t_concrete
        ),
        _product(individual, k.individual_steel_per_m2),
    )
    # Les pavillons en brique suivent le modele de la maison en beton : memes
    # tuiles, meme charpente, meme verre, et comme la meuliere AUCUN acier ni
    # beton, decision de l'utilisatrice du 9 novembre 2026. L'immeuble et le
    # batiment commercial en brique gardent le verre et le bois de leur
    # typologie, sans beton ni acier non plus.
    #
    # La brique est un materiau de batiment distinct, pour qu'elle porte sa
    # propre duree de vie ; a l'agregation elle rejoint la terre cuite des
    # tuiles, decision du 9 novembre 2026. Les deux restent donc separables
    # par cle de stock, tout en formant une seule matiere du Sankey.
    v1_tiles = (
        (
            _product(millstone, k.individual_terracotta),
            _product(individual_brick, k.individual_terracotta),
            _product(individual_wood, k.individual_terracotta),
        )
    )
    v1_glass = (
        (
            _product(millstone, k.individual_glass),
            _product(individual_brick, k.individual_glass),
            _product(collective_brick, k.collective_glass),
            _product(individual_wood, k.individual_glass),
            _product(collective_wood, k.collective_glass),
        )
    )
    v1_wood = (
        (
            _product(millstone, k.millstone_wood),
            _product(individual_brick, k.individual_wood),
            _product(collective_brick, k.collective_wood),
            # pas de bois de typologie pour la maison et l'immeuble en bois :
            # le bois CNDB est total (S87)
        )
    )
    residential = {
        BuildingMaterial.LIMESTONE: _product(haussmannian, k.haussmannian_limestone),
        BuildingMaterial.CONCRETE: residential_concrete,
        BuildingMaterial.TERRACOTTA: _sum(
            _product(individual, k.individual_terracotta), *v1_tiles
        ),
        BuildingMaterial.IRON: _product(haussmannian, k.haussmannian_iron),
        BuildingMaterial.STEEL: residential_steel,
        BuildingMaterial.ZINC: _product(haussmannian, k.haussmannian_zinc),
        BuildingMaterial.GLASS: _sum(
            _product(haussmannian, k.haussmannian_glass),
            _product(collective, k.collective_glass),
            _product(individual, k.individual_glass),
            *v1_glass,
        ),
        BuildingMaterial.WOOD: _sum(
            _product(haussmannian, k.haussmannian_wood),
            _product(collective, k.collective_wood),
            _product(individual, k.individual_wood),
            *v1_wood,
        ),
    }
    residential[BuildingMaterial.MILLSTONE] = _product(
        millstone, k.individual_millstone
    )
    residential[BuildingMaterial.BRICK] = _sum(
        _product(collective_brick, k.collective_brick),
        _product(individual_brick, k.individual_brick),
    )
    residential[BuildingMaterial.TIMBER_FRAME] = _sum(
        _product(collective_wood, k.collective_timber_frame),
        _product(individual_wood, k.individual_timber_frame),
    )
    # le beton des variantes brique et bois, RASMI (S78)
    residential[BuildingMaterial.BRICK_CONCRETE] = _sum(
        _product(collective_brick, k.collective_masonry_concrete),
        _product(individual_brick, k.individual_masonry_concrete),
    )
    residential[BuildingMaterial.WOOD_CONCRETE] = _sum(
        _product(collective_wood, k.collective_timber_frame_concrete),
        _product(individual_wood, k.individual_timber_frame_concrete),
    )
    # l'acier des variantes brique et bois, RASMI (S86)
    residential[BuildingMaterial.BRICK_STEEL] = _sum(
        _product(collective_brick, k.collective_masonry_steel),
        _product(individual_brick, k.individual_masonry_steel),
    )
    residential[BuildingMaterial.WOOD_STEEL] = _sum(
        _product(collective_wood, k.collective_timber_frame_steel),
        _product(individual_wood, k.individual_timber_frame_steel),
    )

    # --- commercial et public ------------------------------------------
    commercial_concrete = _product(commercial, k.commercial_concrete)
    commercial_public = {
        BuildingMaterial.LIMESTONE: _product(
            commercial_h, k.commercial_haussmannian_limestone
        ),
        BuildingMaterial.CONCRETE: commercial_concrete,
        BuildingMaterial.IRON: _product(commercial_h, k.commercial_haussmannian_iron),
        BuildingMaterial.STEEL: _product(
            commercial_concrete, k.commercial_steel_per_t_concrete
        ),
        BuildingMaterial.GLASS: _sum(
            _product(commercial_h, k.commercial_haussmannian_glass),
            _product(commercial, k.commercial_glass),
            *(
                (
                    _product(commercial_brick, k.commercial_glass),
                    _product(commercial_wood, k.commercial_glass),
                )
            ),
        ),
        BuildingMaterial.WOOD: _sum(
            _product(commercial_h, k.commercial_haussmannian_wood),
            _product(commercial, k.commercial_wood),
            *(
                (
                    _product(commercial_brick, k.commercial_wood),
                    # pas de bois de typologie pour le commercial en bois :
                    # le bois CNDB est total (S87)
                )
            ),
        ),
    }
    commercial_public[BuildingMaterial.BRICK] = _product(
        commercial_brick, k.commercial_brick
    )
    commercial_public[BuildingMaterial.TIMBER_FRAME] = _product(
        commercial_wood, k.commercial_timber_frame
    )
    commercial_public[BuildingMaterial.BRICK_CONCRETE] = _product(
        commercial_brick, k.commercial_masonry_concrete
    )
    commercial_public[BuildingMaterial.WOOD_CONCRETE] = _product(
        commercial_wood, k.commercial_timber_frame_concrete
    )
    commercial_public[BuildingMaterial.BRICK_STEEL] = _product(
        commercial_brick, k.commercial_masonry_steel
    )
    commercial_public[BuildingMaterial.WOOD_STEEL] = _product(
        commercial_wood, k.commercial_timber_frame_steel
    )

    # --- industriel ----------------------------------------------------
    industrial_concrete = _product(industrial, k.industrial_concrete)
    industrial_stocks = {
        BuildingMaterial.CONCRETE: industrial_concrete,
        BuildingMaterial.STEEL: _product(
            industrial_concrete, k.industrial_steel_per_t_concrete
        ),
        BuildingMaterial.WOOD: _product(industrial, k.industrial_wood),
    }

    blocks = (
        (
            Typology.RESIDENTIAL,
            residential,
            (
                "residentiel haussmannien",
                "residentiel collectif post-1920",
                "residentiel individuel post-1920",
            )
            + (
                (
                    "residentiel individuel meuliere",
                    "residentiel collectif brique",
                    "residentiel individuel brique",
                    "residentiel collectif bois",
                    "residentiel individuel bois",
                )
            ),
        ),
        (
            Typology.COMMERCIAL_PUBLIC,
            commercial_public,
            ("commercial haussmannien", "commercial post-1920")
            + (("commercial brique", "commercial bois")),
        ),
        (Typology.INDUSTRIAL, industrial_stocks, ("industriel",)),
    )

    typologies = tuple(
        TypologyResult(
            typology=typology,
            stocks_t=MappingProxyType(dict(stocks)),
            total_t=_sum(*stocks.values()),
            anomalies=anomalies_of(*names),
            explanations=tuple(
                f"{name} : surface non renseignee, stock non calculable"
                for name in names
                if name in missing
            ),
        )
        for typology, stocks, names in blocks
    )

    return BuildingsResult(
        profile=profile,
        typologies=typologies,
        coefficients=k,
        agricultural=(
            None
            if input_data.agricultural is None
            else compute_agricultural_buildings(input_data.agricultural, profile)
        ),
        explanations=(
            "ces quantites sont des STOCKS de materiaux, pas des flux annuels",
            "les surfaces batries industrielles sont traitees ici ; le module "
            "industry ne couvre que les flux de production",
            f"profil {french(profile)}",
        ),
    )
