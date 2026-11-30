"""Le registre des sources : un seul fichier, engendre depuis le moteur.

Ce module ne calcule rien. Il parcourt le moteur et ses donnees des quartiers
de reference, et en tire un document unique qui dit, pour chaque nombre du
modele, d'ou il vient et comment il a ete obtenu.

Il est **engendre** et non ecrit a la main, pour une raison simple : un
document ecrit a la main se desynchronise du code au premier changement de
coefficient. Ici le document ne peut pas mentir, puisqu'il lit les memes
objets que le calcul. Un test verifie a chaque execution que le fichier
present dans le depot est bien celui que ce module produit.

Trois sortes de nombres cohabitent dans le modele, et le document les
distingue partout :

- les **entrees** saisies pour un quartier, dont la source et le mode de
  calcul sont documentes par le classeur d'origine, et reportes dans les
  fichiers de donnees du moteur
  (`backend/scientific/data/`) ;
- les **coefficients** internes au moteur, qui portent leur source dans le
  code, comme attribut des objets qui les definissent ;
- les **valeurs derivees**, que j'ai calculees a partir des precedentes et qui
  ne sont publiees nulle part en l'etat. Elles sont signalees comme telles,
  conformement a la regle posee au depart : un coefficient n'est pas invente
  par le developpeur, et un calcul du developpeur ne se fait pas passer pour
  une donnee publiee.
"""

from __future__ import annotations

import importlib
from dataclasses import dataclass, fields, is_dataclass
from datetime import date
from enum import Enum
from pathlib import Path
from typing import Any, Iterable, Mapping

from .french_labels import french
from . import compositions
from .inputs import PROJECT_ROOT, InputSet, load_reference_sets
from .reference_data import load_workbook_rows
from .profiles import Profile
from .values import Status

SOURCES_FILE = PROJECT_ROOT / "docs" / "SOURCES.md"

# Les sections du formulaire, avec leur premier et dernier numero d'entree.
SECTIONS: tuple[tuple[str, int, int], ...] = (
    ("POPULATION", 1, 5),
    ("CONSTRUCTION", 6, 39),
    ("GREEN SPACES", 40, 47),
    ("PRODUCTION", 48, 60),
    ("ACTIVITIES AND GOODS", 61, 98),
    ("TRANSPORT", 99, 122),
    ("TRANSITION", 123, 146),
    ("WASTE", 147, 214),
)

# Les modules du moteur, dans l'ordre ou le document les presente.
MODULES: tuple[tuple[str, str], ...] = (
    ("Batiments", "backend.scientific.modules.buildings"),
    (
        "Batiments — batiments agricoles",
        "backend.scientific.modules.buildings.agricultural",
    ),
    ("Infrastructures", "backend.scientific.modules.infrastructure"),
    ("Espaces vegetalises", "backend.scientific.modules.vegetation"),
    ("Agriculture — production vegetale", "backend.scientific.modules.agriculture"),
    (
        "Agriculture — production animale",
        "backend.scientific.modules.agriculture.livestock",
    ),
    ("Industrie", "backend.scientific.modules.industry"),
    (
        "Consommation des habitants",
        "backend.scientific.modules.household_consumption",
    ),
    ("Dechets", "backend.scientific.modules.waste"),
    ("Transports", "backend.scientific.modules.transport"),
    ("Annualisation des stocks", "backend.scientific.transitions"),
)

STATUS_LABEL: Mapping[Status, str] = {
    Status.DECLARED: "declaree",
    Status.ESTIMATED: "estimee",
    Status.EXPLICIT_ZERO: "zero explicite",
    Status.UNKNOWN: "**inconnue**",
}


# --------------------------------------------------------------------------
# Les valeurs que j'ai calculees moi-meme, et qui ne sont publiees nulle part
# --------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class DerivedValue:
    label: str
    value: str
    derivation: str
    caveat: str


def derived_values() -> tuple[DerivedValue, ...]:
    """Lues dans les modules, pour que la liste ne s'oublie pas."""
    hc = importlib.import_module(
        "backend.scientific.modules.household_consumption"
    )
    buildings = importlib.import_module("backend.scientific.modules.buildings")
    agricultural = importlib.import_module(
        "backend.scientific.modules.buildings.agricultural"
    )
    masses = agricultural.masses_per_m2(1.0)
    derived_agricultural = (
        DerivedValue(
            label="Beton du batiment agricole, par m2 au sol",
            value=(
                f"{agricultural.PAVING_CONCRETE_T_PER_M2:.3f} x part dallee + "
                f"{agricultural.FIXED_CONCRETE_T_PER_M2:.3f} t/m2"
            ),
            derivation=(
                f"dallage de {agricultural.PAVING_THICKNESS_M:g} m x "
                f"{agricultural.CONCRETE_DENSITY_T_PER_M3:g} t/m3 ; plus "
                f"{agricultural.NUMBER_OF_POSTS} plots de "
                f"{agricultural.PIER_VOLUME_M3:g} m3 et {agricultural.NUMBER_OF_POSTS} "
                f"poteaux de {agricultural.POST_SECTION_M:g} x "
                f"{agricultural.POST_SECTION_M:g} x {agricultural.HEIGHT_M:g} m, "
                f"rapportes aux {agricultural.TYPICAL_AREA_M2:g} m2 du hangar type"
            ),
            caveat=agricultural.ASSUMPTION_CAVEAT + " ; " + agricultural.PAVING_CAVEAT,
        ),
        DerivedValue(
            label="Acier du batiment agricole, par m2 au sol",
            value=f"{masses['steel']:.4f} t/m2 pour un hangar entierement dalle",
            derivation=(
                f"tole de {agricultural.STEEL_SHEET_METAL_KG_PER_M2:g} kg/m2 en couverture "
                f"(divisee par cos {agricultural.SLOPE_DEGREES:g} degres) et en bardage "
                f"({agricultural.CLADDING_AREA_M2:.1f} m2 de murs et pignons, "
                "hangar ferme), plus "
                f"{agricultural.REINFORCEMENT_T_PER_T_CONCRETE:g} t d'armatures par t de beton"
            ),
            caveat=agricultural.ASSUMPTION_CAVEAT,
        ),
        DerivedValue(
            label="Bois du batiment agricole, par m2 au sol",
            value=f"{masses['wood']:.4f} t/m2",
            derivation=(
                f"{agricultural.WOOD_FRAMING_M3_PER_M2_COVERED:g} m3 de charpente "
                f"par m2 couvert x {agricultural.WOOD_DENSITY_T_PER_M3:g} t/m3, divise "
                f"par cos {agricultural.SLOPE_DEGREES:g} degres"
            ),
            caveat=agricultural.FRAMING_CAVEAT,
        ),
    )
    derived_wood = (
        DerivedValue(
            label="Bois du logement individuel en bois, profil V1",
            value=f"{buildings.INDIVIDUAL_TIMBER_FRAME_PER_M2:.4f} t/m2",
            derivation=(
                f"{buildings.CNDB_INDIVIDUAL_WOOD_DM3_PER_M2:g} dm3/m2 x "
                f"{buildings.WOOD_DENSITY_T_PER_M3:g} t/m3. "
                + buildings.CNDB_INDIVIDUAL_SOURCE
            ),
            caveat=buildings.CNDB_INDIVIDUAL_CAVEAT,
        ),
        DerivedValue(
            label="Bois du logement collectif en bois, profil V1",
            value=f"{buildings.COLLECTIVE_TIMBER_FRAME_PER_M2:.4f} t/m2",
            derivation=(
                f"{buildings.CNDB_COLLECTIVE_WOOD_DM3_PER_M2:g} dm3/m2 x "
                f"{buildings.WOOD_DENSITY_T_PER_M3:g} t/m3. "
                + buildings.CNDB_SOURCE
            ),
            caveat=buildings.CNDB_CAVEAT,
        ),
        DerivedValue(
            label="Bois du commercial et public en bois, profil V1",
            value=f"{buildings.COMMERCIAL_TIMBER_FRAME_PER_M2:.4f} t/m2",
            derivation=(
                "proxy : bois du logement collectif en bois (decisions S77 "
                "et S87). " + buildings.CNDB_SOURCE
            ),
            caveat=buildings.COMMERCIAL_TIMBER_FRAME_CAVEAT,
        ),
        DerivedValue(
            label="Duree de vie des batiments a ossature bois, profil V1",
            value=f"{buildings.WOOD_LIFETIME_YEARS:g} ans",
            derivation=buildings.WOOD_LIFETIME_SOURCE,
            caveat=(
                "duree de vie de reference modelisee (ISO 15686), non mesuree ; "
                "la meme pour la maison, l'immeuble et le commercial"
            ),
        ),
    )
    infrastructure = importlib.import_module(
        "backend.scientific.modules.infrastructure"
    )
    k = infrastructure.COEFFICIENTS[Profile.V1]
    density = infrastructure.UNBOUND_GRAVEL_DENSITY_T_PER_M3
    derived_aggregate = (
        DerivedValue(
            label="Granulats sous les chaussees, profil V1",
            value=f"{k.roadway_aggregate_t_per_m2:.3f} t/m2",
            derivation=(
                f"{infrastructure.ROADWAY_AGGREGATE_THICKNESS_M:g} m de grave non "
                f"traitee x {density:g} t/m3. "
                + infrastructure.AGGREGATE_THICKNESS_SOURCE + ". "
                + infrastructure.UNBOUND_GRAVEL_DENSITY_SOURCE
            ),
            caveat=infrastructure.UNBOUND_GRAVEL_DENSITY_CAVEAT,
        ),
        DerivedValue(
            label="Granulats sous les parkings, profil V1",
            value=f"{k.parking_aggregate_t_per_m2:.3f} t/m2",
            derivation=(
                f"{infrastructure.PARKING_AGGREGATE_THICKNESS_M:g} m de grave non "
                f"traitee x {density:g} t/m3. "
                + infrastructure.AGGREGATE_THICKNESS_SOURCE + ". "
                + infrastructure.UNBOUND_GRAVEL_DENSITY_SOURCE
            ),
            caveat=infrastructure.UNBOUND_GRAVEL_DENSITY_CAVEAT,
        ),
        DerivedValue(
            label="Duree de vie des granulats de voirie, profil V1",
            value=f"{infrastructure.AGGREGATE_LIFETIME_YEARS:g} ans",
            derivation=infrastructure.AGGREGATE_LIFETIME_SOURCE,
            caveat=(
                infrastructure.AGGREGATE_LIFETIME_CAVEAT + " ; fin de vie : "
                + importlib.import_module(
                    "backend.scientific.modules.waste"
                ).AGGREGATE_RATES_REASON
            ),
        ),
    )
    def typology_wood(label, t_per_m2, derivation):
        return DerivedValue(
            label=label,
            value=f"{t_per_m2:.4f} t/m2",
            derivation=derivation + ". " + buildings.WOOD_RATIO_SOURCE,
            caveat=buildings.WOOD_TYPOLOGY_CAVEAT,
        )

    r = buildings.WOOD_RATIO_DM3
    derived_typology_wood = (
        typology_wood(
            "Bois de la maison en meuliere, profil V1",
            buildings.V1_MILLSTONE_WOOD_PER_M2,
            f"{buildings.MILLSTONE_WOOD_DM3_PER_M2:.1f} dm3/m2 x "
            f"{buildings.WOOD_DENSITY_T_PER_M3:g} t/m3 : plancher bois a l'etage "
            f"({r['plancher bois porteur (m2)']:g} dm3/m2), charpente "
            f"traditionnelle ({r['charpente traditionnelle (m2)']:g}), couverture, "
            "parquet aux deux niveaux, 6 portes, 3 m d'escalier",
        ),
        typology_wood(
            "Bois de la maison en beton ou en brique, profil V1",
            buildings.V1_INDIVIDUAL_WOOD_PER_M2,
            f"{buildings.INDIVIDUAL_WOOD_DM3_PER_M2:.1f} dm3/m2 x "
            f"{buildings.WOOD_DENSITY_T_PER_M3:g} t/m3 : charpente industrielle, "
            "couverture, parquet, 6 portes, 3 m d'escalier",
        ),
        typology_wood(
            "Bois du collectif et du commercial en beton ou en brique, profil V1",
            buildings.V1_COLLECTIVE_WOOD_PER_M2,
            f"{buildings.COLLECTIVE_WOOD_DM3_PER_M2:.1f} dm3/m2 x "
            f"{buildings.WOOD_DENSITY_T_PER_M3:g} t/m3 : charpente industrielle et "
            f"couverture rapportees a {buildings.COLLECTIVE_LEVELS} niveaux, parquet, "
            "portes aussi denses que dans la maison",
        ),
        typology_wood(
            "Bois du batiment industriel, profil V1",
            buildings.V1_INDUSTRIAL_WOOD_PER_M2,
            f"{buildings.INDUSTRIAL_WOOD_M3_PER_M2:.4f} m3/m2 (215 000 m3 pour "
            "16 millions de m2, ratio du classeur dont le 0,13 m3/m2 est une "
            f"erreur de virgule) x {buildings.WOOD_DENSITY_T_PER_M3:g} t/m3",
        ),
    )
    return (derived_agricultural + derived_wood + derived_typology_wood
            + derived_aggregate + (
        DerivedValue(
            label="Alimentation vegetale, profil V1",
            value=f"{hc.PLANT_FOOD_KG_PER_RESIDENT:g} kg/hab/an",
            derivation=(
                "somme des sept categories vegetales publiees : cereales 112, "
                "pommes de terre 48, sucre 28, pommes 24, tomates 24, "
                "oranges 21, huiles 11"
            ),
            caveat=hc.INCOMPLETE_SCOPE_CAVEAT,
        ),
        DerivedValue(
            label="Alimentation animale, profil V1",
            value=f"{hc.ANIMAL_FOOD_KG_PER_RESIDENT:g} kg/hab/an",
            derivation=(
                "somme des trois categories animales publiees : produits "
                "laitiers 119, viandes 88, oeufs 14"
            ),
            caveat=hc.CARCASS_EQUIVALENT_CAVEAT,
        ),
        DerivedValue(
            label="Boisson, profil V1",
            value=f"{hc.DRINK_KG_PER_RESIDENT:g} kg/hab/an",
            derivation=(
                f"{hc.WORKBOOK_DRINK_WATER_KG_PER_RESIDENT:g} kg d'eau "
                f"repris du classeur + {hc.WINE_KG_PER_RESIDENT:g} kg de vin "
                "publies par le ministere, a raison d'un kilogramme par litre"
            ),
            caveat=hc.MIXED_PROVENANCE_DRINK_CAVEAT,
        ),
        DerivedValue(
            label="Taux de gaspillage alimentaire, profil V1",
            value=f"{hc.V1_WASTAGE_RATE:.4f} ({hc.V1_WASTAGE_RATE:.2%})",
            derivation=(
                f"{hc.HOUSEHOLDS_WASTAGE_KG_PER_RESIDENT:g} kg de gaspillage "
                "menager publies par l'ADEME, divises par l'alimentation "
                "solide du profil V1 "
                f"({hc.PLANT_FOOD_KG_PER_RESIDENT:g} + "
                f"{hc.ANIMAL_FOOD_KG_PER_RESIDENT:g} kg)"
            ),
            caveat=hc.DERIVED_RATE_CAVEAT,
        ),
        DerivedValue(
            label="Part de l'aluminium dans les emballages",
            value=f"{hc.ALUMINUM_SHARE_IN_PACKAGING:.1%}",
            derivation=(
                f"{hc.PACKAGING_MATERIALS_SHARE['metal']:.1%} de metal au "
                "total selon France Strategie, moins "
                f"{hc.STEEL_SHARE_IN_PACKAGING:.1%} d'acier selon Citeo"
            ),
            caveat=hc.DERIVED_ALUMINUM_SHARE_CAVEAT,
        ),
        DerivedValue(
            label="Coefficient du mur en pierre meuliere",
            value=f"{buildings.INDIVIDUAL_MILLSTONE_PER_M2:.6f} t/m2",
            derivation=(
                f"{buildings.MILLSTONE_WALL_THICKNESS_M:g} m d'epaisseur x "
                f"{buildings.HOUSE_HEIGHT_M:g} m de hauteur x "
                f"{buildings.HOUSE_PERIMETER_M:g} m de perimetre x "
                f"{buildings.MILLSTONE_DENSITY_T_PER_M3:g} t/m3, divises par "
                f"{buildings.HOUSE_FLOOR_AREA_M2:g} m2 x "
                f"{buildings.HOUSE_LEVELS:g} niveaux. Geometrie de la maison "
                "type du classeur, densite validee par l'utilisatrice"
            ),
            caveat=(
                "variante propre au profil V1 : le classeur ignore cette "
                "categorie"
            ),
        ),
        DerivedValue(
            label="Brique du logement individuel, profil V1",
            value=f"{buildings.INDIVIDUAL_BRICK_PER_M2:.4f} t/m2",
            derivation=(
                "mediane RASMI de la brique pour la maison individuelle en "
                "maconnerie d'Europe de l'Ouest, 693,3 kg/m2, fourchette "
                "interquartile 640,0 a 852,6. Retenue le 9 novembre 2026. "
                + buildings.RASMI_SOURCE
            ),
            caveat=(
                "la geometrie du classeur appliquee a un mur de "
                f"{buildings.BRICK_WALL_THICKNESS_M:g} m a "
                f"{buildings.BRICK_DENSITY_T_PER_M3:g} t/m3, valeurs que "
                "l'utilisatrice avait d'abord retenues "
                "(conseils-thermiques.org, comparatif des materiaux de "
                "construction), donne 0,7364 t/m2, soit 6 % de plus. Les deux "
                "routes convergent ; c'est RASMI qui est retenue pour que "
                "toute la ligne brique vienne d'une seule reference"
            ),
        ),
        DerivedValue(
            label="Brique du logement collectif, profil V1",
            value=f"{buildings.COLLECTIVE_BRICK_PER_M2:.4f} t/m2",
            derivation=(
                "mediane RASMI de la brique pour le logement collectif en "
                "maconnerie d'Europe de l'Ouest, 639,5 kg/m2, fourchette "
                "interquartile 411,8 a 964,5. " + buildings.RASMI_SOURCE
            ),
            caveat=(
                "le classeur n'a aucun coefficient pour cette variante : son "
                "1,0 t/m2 du collectif est un ratio volumetrique global, "
                "0,4 m3 de beton par m2 de plancher, qui melange dalles, "
                "poteaux et murs sans les decomposer. On ne pouvait donc pas "
                "en soustraire la part des murs"
            ),
        ),
        DerivedValue(
            label="Brique du batiment commercial et public, profil V1",
            value=f"{buildings.COMMERCIAL_BRICK_PER_M2:.4f} t/m2",
            derivation=(
                "mediane RASMI de la brique pour le non residentiel en "
                "maconnerie d'Europe de l'Ouest, 973,4 kg/m2, fourchette "
                "interquartile 727,7 a 1 294,7. " + buildings.RASMI_SOURCE
            ),
            caveat=(
                "meme reserve que pour le collectif : le classeur n'a pas de "
                "coefficient de mur a substituer"
            ),
        ),
        DerivedValue(
            label="Duree de vie de la maison en pierre meuliere, profil V1",
            value=f"{buildings.MILLSTONE_LIFETIME_YEARS:g} ans",
            derivation=(
                "decision de l'utilisatrice du 9 novembre 2026 : 200 ans, "
                "comme le haussmannien, une maison en pierre massive ne "
                "vieillissant pas comme un pavillon en beton"
            ),
            caveat=(
                "parametre V1, non mesure. Les entrees 21 a 26 du classeur ne "
                "connaissent que l'anciennete du batiment, pas la matiere de "
                "ses murs"
            ),
        ),
        DerivedValue(
            label="Duree de vie du batiment en brique, profil V1",
            value=f"{buildings.BRICK_LIFETIME_YEARS:g} ans",
            derivation=(
                "decision de l'utilisatrice du 9 novembre 2026 : 150 ans, "
                "entre le beton et la pierre"
            ),
            caveat=(
                "parametre V1, non mesure. C'est la raison pour laquelle la "
                "brique est un materiau de batiment distinct : elle rejoint la "
                "terre cuite des tuiles a l'agregation, mais s'annualise sur "
                "150 ans quand les tuiles s'annualisent sur 100"
            ),
        ),
        DerivedValue(
            label="Acier du logement individuel, profil V1",
            value=f"{buildings.V1_INDIVIDUAL_STEEL_PER_M2:g} t/m2",
            derivation=(
                "mediane RASMI pour la maison individuelle en beton arme "
                "d'Europe de l'Ouest, 32,45 kg/m2, retenue le 9 novembre 2026. "
                "Le classeur applique, lui, le ratio du logement collectif a "
                "10 % du parc seulement, soit 0,00395 t/m2 ; le facteur quatre "
                "retenu le 8 novembre donnait 0,0079 t/m2, encore sous le "
                "quartile bas de RASMI. " + buildings.RASMI_SOURCE
            ),
            caveat=(
                "rapportee au volume de beton, cette valeur aligne le pavillon "
                "sur l'immeuble collectif : 101 kg d'acier par m3 contre 99. "
                "C'est une consequence de la litterature, pas une hypothese"
            ),
        ),
    ))


# --------------------------------------------------------------------------
# Lecture des entrees
# --------------------------------------------------------------------------


def _workbook_inputs() -> dict[str, InputSet]:
    """Les entrees des deux quartiers telles que le classeur les ecrit.

    Les donnees du moteur (`load_reference_sets`), dont les batiments sont au
    formulaire V1 (lignes 300 et suivantes, hors des sections ci-dessous),
    completees des lignes 9 a 18 du classeur (`load_workbook_rows`), que le
    moteur ne lit plus (S83) mais que ce registre montre.
    """
    engine = load_reference_sets()
    rows = load_workbook_rows()
    return {
        district: InputSet(
            district=district,
            values={**engine[district].values, **rows[district].values},
            labels={**engine[district].labels, **rows[district].labels},
        )
        for district in engine
    }


# --------------------------------------------------------------------------
# Mise en forme
# --------------------------------------------------------------------------


def _cell(text: Any) -> str:
    """Neutralise ce qui casserait un tableau markdown."""
    if text is None:
        return "—"
    text = str(text).replace("|", "\\|").replace("\n", " ").strip()
    return text or "—"


def _number(text: str) -> str:
    try:
        value = float(text)
    except (TypeError, ValueError):
        return _cell(text)
    if value == int(value) and abs(value) < 1e15:
        return f"{int(value):,}".replace(",", " ")
    return f"{value:g}"


def _truncated(text: str, limit: int = 260) -> str:
    text = _cell(text)
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def _status(input_sets, num: int) -> str:
    """Le statut dans chaque quartier, et un seul libelle s'ils coincident.

    Les deux quartiers n'ont pas toujours la meme qualification pour la meme
    entree : le nombre de trains est declare a Noisy Champ et inconnu a
    Republique. Afficher le seul statut de Noisy Champ masquerait ces
    differences, qui sont precisement ce que le document doit montrer.
    """
    labels = []
    for district in ("noisy_champ", "republique"):
        value = input_sets[district].value(num)
        labels.append(
            STATUS_LABEL[value.status] if value else "—"
        )
    if labels[0] == labels[1]:
        return labels[0]
    return f"{labels[0]} / {labels[1]}"


def _inputs_section() -> Iterable[str]:
    input_sets = _workbook_inputs()
    groups = {
        num: {district: input_sets[district] for district in input_sets
              if input_sets[district].is_filled(num)}
        for num in sorted(set().union(*(s.values for s in input_sets.values())))
    }

    yield "## 2. Les entrées saisies pour un quartier"
    yield ""
    yield (
        "Les 151 entrées numériques du formulaire, désignées par leur numéro. "
        "La colonne **mode de calcul** reprend le commentaire du classeur "
        "d'origine, la colonne **source** sa référence."
    )
    yield ""

    total, sourced = 0, 0
    for name, start, end in SECTIONS:
        nums = sorted(n for n in groups if start <= n <= end)
        if not nums:
            continue
        with_source = sum(
            1 for n in nums
            if (groups[n]["noisy_champ"].value(n).source or "").strip()
        )
        total += len(nums)
        sourced += with_source

        yield f"### {name}"
        yield ""
        yield f"{len(nums)} entrées, dont **{with_source} sourcées**."
        yield ""
        yield (
            "| N° | Libellé | Noisy-Champs | République | Statut "
            "(Noisy / République) | Mode de calcul | Source |"
        )
        yield "| --- | --- | --- | --- | --- | --- | --- |"
        for num in nums:
            noisy = groups[num]["noisy_champ"].value(num)
            rep = groups[num].get("republique")
            rep_value = rep.value(num).number_in_workbook if rep else ""
            yield (
                f"| {num} "
                f"| {_cell(groups[num]['noisy_champ'].labels[num])} "
                f"| {_number(noisy.number_in_workbook)} "
                f"| {_number(rep_value)} "
                f"| {_status(input_sets, num)} "
                f"| {_truncated(noisy.comment, 150)} "
                f"| {_truncated(noisy.source, 180)} |"
            )
        yield ""

    yield (
        f"**Couverture d'ensemble : {sourced} entrées sourcées sur {total}.** "
        "Les entrées sans source sont, pour l'essentiel, celles de la section "
        "PRODUCTION, qui sont propres au site et n'ont pas de référence "
        "nationale, et le taux de gaspillage alimentaire du classeur, remplacé "
        "en profil V1 par une valeur sourcée."
    )
    yield ""


# --------------------------------------------------------------------------
# Les coefficients internes au moteur
# --------------------------------------------------------------------------


def _coefficient_fields(obj: Any) -> Iterable[tuple[str, Any]]:
    if not is_dataclass(obj):
        return
    for field_name in fields(obj):
        if field_name.name == "source":
            continue
        yield field_name.name, getattr(obj, field_name.name)


def _coefficients_dun_module(module: Any) -> Iterable[str]:
    """Les tables de coefficients portant une source."""
    table = getattr(module, "COEFFICIENTS", None)
    if isinstance(table, Mapping) and table:
        coefficients = table.get(Profile.V1)
        if is_dataclass(coefficients) and hasattr(coefficients, "source"):
            yield "| Coefficient | Valeur |"
            yield "| --- | --- |"
            for name, value in _coefficient_fields(coefficients):
                yield f"| `{name}` | {_number(str(value))} |"
            yield ""
            yield f"*Source* : {_cell(coefficients.source)}"
            yield ""

    for table_name in ("DEFAULT_PARAMETERS", "DEFAULT_LIVESTOCK_PARAMETERS"):
        parameters = getattr(module, table_name, None)
        if not isinstance(parameters, Mapping) or not parameters:
            continue
        yield f"**`{table_name}`**"
        yield ""
        for key, value in parameters.items():
            display_label = french(key) if isinstance(key, Enum) else key
            yield f"- **{display_label}**"
            for name, content in _coefficient_fields(value):
                if isinstance(content, Mapping):
                    detail = ", ".join(
                        f"{k} {v:g}" for k, v in content.items()
                    )
                    yield f"    - `{name}` : {detail}"
                else:
                    yield f"    - `{name}` : {_cell(content)}"
            source = getattr(value, "source", "")
            if source:
                yield f"    - *source* : {_cell(source)}"
            valid = getattr(value, "validated_by_user", None)
            if valid is False:
                yield (
                    "    - ⚠ **non validé par l'utilisatrice** : ces "
                    "paramètres ne sont pas utilisés en production"
                )
        yield ""


def _agricultural_building_parameters() -> Iterable[str]:
    """Le hangar type et ses materiaux, decision S73."""
    a = importlib.import_module("backend.scientific.modules.buildings.agricultural")
    yield "| Parametre | Valeur | Source |"
    yield "| --- | --- | --- |"
    rows = (
        ("Hangar type", f"{a.WIDTH_M:g} x {a.LENGTH_M:g} m, {a.HEIGHT_M:g} m "
         f"sous toiture, pente {a.SLOPE_DEGREES:g} degres, portique tous les "
         f"{a.PORTAL_FRAMES_SPACING_M:g} m", a.TYPICAL_SHED_SOURCE + " ; "
         + a.ASSUMPTION_CAVEAT),
        ("Epaisseur du dallage", f"{a.PAVING_THICKNESS_M:g} m", a.PAVING_SOURCE),
        ("Densite du beton", f"{a.CONCRETE_DENSITY_T_PER_M3:g} t/m3",
         a.CONCRETE_DENSITY_SOURCE),
        ("Tole d'acier, couverture et bardage", f"{a.STEEL_SHEET_METAL_KG_PER_M2:g} kg/m2",
         a.SHEET_METAL_SOURCE),
        ("Armatures", f"{a.REINFORCEMENT_T_PER_T_CONCRETE:g} t/t de beton",
         a.REINFORCEMENT_SOURCE),
        ("Charpente bois", f"{a.WOOD_FRAMING_M3_PER_M2_COVERED:g} m3/m2 couvert",
         a.FRAMING_SOURCE + " ; " + a.FRAMING_CAVEAT),
        ("Densite du bois", f"{a.WOOD_DENSITY_T_PER_M3:g} t/m3",
         a.WOOD_DENSITY_SOURCE),
        ("Duree de vie", f"{a.LIFETIME_YEARS:g} ans", a.LIFETIME_SOURCE),
    )
    for name, value, source in rows:
        yield f"| {name} | {value} | {_truncated(source, 400)} |"
    yield ""


def _consumption_ratios() -> Iterable[str]:
    hc = importlib.import_module(
        "backend.scientific.modules.household_consumption"
    )
    excel = hc._workbook_ratios()
    v1 = hc.REFERENCE_RATIOS[Profile.V1]

    yield "**Les 25 ratios de référence, comparés à ceux du classeur**"
    yield ""
    yield "| N° | Classeur | Modèle V1 | Écart | Source V1 |"
    yield "| --- | --- | --- | --- | --- |"
    for row in sorted(excel):
        a, b = excel[row].value, v1[row].value
        revised = row in hc.SOURCED_ROWS_IN_V1
        gap = "—" if not revised else f"{(b - a) / a:+.1%}"
        source = _truncated(v1[row].source, 200) if revised else "idem"
        marked = "**" if revised else ""
        yield (
            f"| {row} | {_number(str(a))} | {marked}{_number(str(b))}{marked} "
            f"| {gap} | {source} |"
        )
    yield ""

    yield "**Les postes ajoutés en profil V1**"
    yield ""
    yield "| Poste | Ratio | Source |"
    yield "| --- | --- | --- |"
    for key, ratio in hc.NEW_V1_RATIOS.items():
        yield (
            f"| `{key}` | {ratio.value:g} {ratio.unit} "
            f"| {_truncated(ratio.source, 220)} |"
        )
    rate = hc.V1_STEEL_PACKAGING_RECYCLING_RATE
    yield (
        f"| recyclage de l'acier d'emballage (S61) | {rate.value:.0%} "
        f"| {_truncated(rate.source, 220)} |"
    )
    yield ""

    yield "**La recomposition de l'alimentation, catégorie par catégorie**"
    yield ""
    yield "| Catégorie publiée | Quantité | Origine retenue | Remarque |"
    yield "| --- | --- | --- | --- |"
    for category in hc.FOOD_CONSUMPTION:
        yield (
            f"| {category.label} | {category.quantity:g} {category.unit} "
            f"| {french(category.origin)} | {_truncated(category.note, 140)} |"
        )
    yield ""
    yield f"*Source* : {_cell(hc.FOOD_CONSUMPTION_SOURCE)}"
    yield ""


def _complementary_sources(path: str) -> Iterable[str]:
    """Les sources et réserves écrites dans les modules mais rattachées à aucune table.

    Audit du 24 novembre 2026, point 16 : ces textes existaient dans le code sans paraître
    ici, si bien que leur provenance se perdait (le béton et l'acier des variantes en brique
    et en bois, par exemple, semblaient venir du classeur).
    """
    entries: list[tuple[str, str, str]] = []  # (valeur, source, réserve)
    if path.endswith("modules.buildings"):
        b = importlib.import_module(path)
        entries = [
            ("Béton des variantes en brique et en bois (`*_masonry_concrete`, "
             "`*_timber_frame_concrete`)", b.VARIANTS_CONCRETE_SOURCE, b.VARIANTS_CONCRETE_CAVEAT),
            ("Acier des variantes en brique et en bois (`*_masonry_steel`, "
             "`*_timber_frame_steel`)", b.VARIANTS_STEEL_SOURCE, b.VARIANTS_STEEL_CAVEAT),
            (f"Bois de structure du non-résidentiel selon RASMI, "
             f"{b.RASMI_COMMERCIAL_TIMBER_FRAME_PER_M2 * 1000:g} kg/m2 : **valeur écartée**",
             b.TIMBER_FRAME_SOURCE, b.COMMERCIAL_TIMBER_FRAME_CAVEAT),
        ]
    elif path.endswith("modules.agriculture"):
        crops = importlib.import_module("backend.scientific.modules.agriculture.crops")
        entries = [
            (f"Eau d'irrigation, {crops.IRRIGATION_T_PER_HA_IRRIGATED:g} t par hectare irrigué",
             crops.IRRIGATION_SOURCE, ""),
        ]
    elif path.endswith("agriculture.livestock"):
        lv = importlib.import_module(path)
        entries = [
            (f"Teneur en matière sèche de l'ensilage de maïs, {lv.MAIZE_SILAGE_DM_CONTENT:g}",
             lv.DM_CONTENT_SOURCE, ""),
            ("Abreuvement du poulet de chair", lv.WATERING_SOURCE, lv.CHICKEN_WATERING_CAVEAT),
            ("Abreuvement du porc charcutier", lv.WATERING_SOURCE, lv.PIG_WATERING_CAVEAT),
            ("Abreuvement du bovin à l'engrais", lv.WATERING_SOURCE, lv.CATTLE_WATERING_CAVEAT),
        ]
    elif path.endswith("household_consumption"):
        ratios = importlib.import_module(
            "backend.scientific.modules.household_consumption.ratios"
        )
        entries = [
            ("Poissons et produits de la mer, ajoutés le 9 novembre 2026", "", ratios.FISH_CAVEAT),
            ("Légumes secs, ajoutés le 9 novembre 2026", "", ratios.PULSES_CAVEAT),
        ]
    if not entries:
        return
    yield "**Sources et réserves complémentaires**"
    yield ""
    for value, source, caveat in entries:
        yield f"- {value}"
        if source:
            yield f"    - *source* : {_cell(source)}"
        if caveat:
            yield f"    - *réserve* : {_cell(caveat)}"
    yield ""


def _coefficients_section() -> Iterable[str]:
    yield "## 3. Les coefficients internes au moteur"
    yield ""
    yield (
        "Ces nombres ne sont pas saisis par l'utilisateur : ils vivent dans le "
        "code, et chacun y porte sa source comme attribut. Les valeurs **en "
        "gras** diffèrent d'un profil à l'autre."
    )
    yield ""

    for title, path in MODULES:
        module = importlib.import_module(path)
        block = list(_coefficients_dun_module(module))
        if path.endswith("household_consumption"):
            block = list(_consumption_ratios())
        if path.endswith("buildings.agricultural"):
            block = list(_agricultural_building_parameters())
        block += list(_complementary_sources(path))
        if not block:
            continue
        yield f"### {title}"
        yield ""
        yield from block


def _derived_section() -> Iterable[str]:
    yield "## 4. Les valeurs que j'ai calculées moi-même"
    yield ""
    yield (
        "Aucune de ces valeurs n'est publiée en l'état. Elles sont dérivées de "
        "valeurs publiées ou de décisions de l'utilisatrice, et le calcul est "
        "donné en entier pour qu'il soit refaisable à la main. La règle posée "
        "au départ reste tenue : un coefficient n'est pas inventé par le "
        "développeur, et un calcul du développeur ne se fait pas passer pour "
        "une donnée publiée."
    )
    yield ""
    for derived in derived_values():
        yield f"### {derived.label} — {derived.value}"
        yield ""
        yield f"**Dérivation.** {_cell(derived.derivation)}"
        yield ""
        yield f"**Réserve.** {_cell(derived.caveat)}"
        yield ""


def _calculation_modes_section() -> Iterable[str]:
    yield "## 5. Les modes de calcul, module par module"
    yield ""
    yield (
        "Ce qui suit est repris **mot pour mot de l'en-tête de chaque module** "
        "du moteur. C'est voulu : ces textes portent les formules du classeur, "
        "les décisions prises et les réserves qui les accompagnent, et les "
        "recopier ici garantit qu'ils ne contrediront jamais le code. Les "
        "accents y manquent, les fichiers du moteur étant écrits sans."
    )
    yield ""
    for title, path in MODULES:
        module = importlib.import_module(path)
        doc = (module.__doc__ or "").strip()
        if not doc:
            continue
        yield f"### {title}"
        yield ""
        yield f"*`{path}`*"
        yield ""
        yield from doc.splitlines()
        yield ""


def _header() -> Iterable[str]:
    yield "# Sources des données et modes de calcul"
    yield ""
    yield (
        "> **Fichier engendré.** Il est produit par "
        "`backend/scientific/sources.py` et ne doit pas être modifié à la "
        "main : la commande `python -m backend.scientific.sources` le "
        "réécrit, et un test du dépôt vérifie qu'il correspond au code. Un "
        "document écrit à la main se désynchroniserait au premier changement "
        "de coefficient ; celui-ci lit les mêmes objets que le calcul."
    )
    yield ""
    yield f"Engendré le {date.today().isoformat()}."
    yield ""
    yield "## 1. Comment lire ce document"
    yield ""
    yield (
        "Trois sortes de nombres cohabitent dans le modèle, et ce document les "
        "distingue partout."
    )
    yield ""
    yield (
        "1. **Les entrées** (§ 2), saisies pour un quartier. Leur source et "
        "leur mode de calcul sont documentés par le classeur d'origine."
    )
    yield (
        "2. **Les coefficients** (§ 3), internes au moteur. Chacun porte sa "
        "source dans le code, comme attribut de l'objet qui le définit."
    )
    yield (
        "3. **Les valeurs dérivées** (§ 4), que j'ai calculées à partir des "
        "précédentes et qui ne sont publiées nulle part en l'état. Elles sont "
        "signalées comme telles, avec leur calcul en entier."
    )
    yield ""
    yield (
        "Le § 5 reprend les modes de calcul module par module, mot pour mot "
        "depuis le code."
    )
    yield ""
    yield "### Le profil de calcul"
    yield ""
    yield (
        "Un seul profil, `scientifique_v1` : il reprend le classeur partout où "
        "celui-ci tient, et s'en écarte là où une source publique le justifie "
        "ou une décision de l'utilisatrice le demande. Le profil de "
        "compatibilité Excel, qui reproduisait le classeur au dernier "
        "chiffre, a été supprimé le 12 novembre 2026 ; il reste dans "
        "l'historique Git (étiquette `classeur-excel-reproduit`)."
    )
    yield ""
    yield (
        "Le profil reste un paramètre **obligatoire et sans valeur par "
        "défaut** dans tout le moteur."
    )
    yield ""
    yield "### Les quatre statuts d'une donnée"
    yield ""
    yield (
        "| Statut | Sens |\n| --- | --- |\n"
        "| `declaree` | Relevée ou communiquée, avec sa provenance |\n"
        "| `estimee` | Reconstituée, et qui conserve sa méthode |\n"
        "| `zero explicite` | Une absence constatée et justifiée |\n"
        "| **`inconnue`** | Une valeur manquante. **Jamais traitée comme un "
        "zéro.** |"
    )
    yield ""
    yield (
        "L'absence d'enregistrement est une cinquième situation, distincte de "
        "`inconnue` : la donnée n'a pas été saisie du tout."
    )
    yield ""


def _compositions_section() -> Iterable[str]:
    yield "## 5. De quelles matières premières chaque matière est faite"
    yield ""
    yield (
        "Le Sankey ne part pas des matières du quartier mais des matières "
        "premières extraites. Entre les deux, cinq matières portent une "
        "composition. Les autres remontent 1 pour 1 vers leur matière "
        "première, et n'ont donc rien à décrire ici."
    )
    yield ""
    yield (
        "Onze des trente-deux arêtes amont du diagramme sortent de cette "
        "couche, et un test les compare une par une au classeur, sur les deux "
        "quartiers de référence."
    )
    yield ""
    yield "Les compositions ci-dessous sont celles du **profil scientifique V1**."
    yield ""

    v1_inputs = compositions.COMPOSITIONS[Profile.V1]
    for material, composition in v1_inputs.items():
        yield f"### {material.value}"
        yield ""
        yield "| Composant | Part |"
        yield "| --- | ---: |"
        for component, share in composition.shares.items():
            bold = "**" if share.share == 0.0 else ""
            yield f"| {component.value} | {bold}{share.share:.0%}{bold} |"
        yield ""
        yield f"*Source* : {composition.source}"
        yield ""
        caveats = tuple(
            r
            for share in v1_inputs[material].shares.values()
            for r in share.caveats
        )
        for caveat in dict.fromkeys(caveats):
            yield f"> **Réserve.** {caveat}"
            yield ""


def generate() -> str:
    """Le document complet, en markdown."""
    pieces: list[str] = []
    for block in (
        _header(),
        _inputs_section(),
        _coefficients_section(),
        _derived_section(),
        _calculation_modes_section(),
        _compositions_section(),
    ):
        pieces.extend(block)
    return "\n".join(pieces).rstrip() + "\n"


def write(path: Path | None = None) -> Path:
    destination = path or SOURCES_FILE
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(generate(), encoding="utf-8")
    return destination


if __name__ == "__main__":  # pragma: no cover
    writes = write()
    print(f"{writes} : {len(writes.read_text(encoding='utf-8').splitlines())} lignes")
