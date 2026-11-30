"""Le bouclage du Sankey : ce qui entre doit sortir.

Deux processus du modele ne bouclent pas d'eux-memes, et ce n'est pas un
defaut de calcul : ce sont des phenomenes physiques reels que le modele ne
represente pas poste par poste.

    les cultures   l'eau d'irrigation part par evapotranspiration, et la
                   biomasse recoltee se construit a partir de CO2, d'eau et
                   de mineraux du sol qui ne figurent pas en entree ;
    l'elevage      l'aliment et l'eau entrent, les animaux vivants sortent,
                   et la difference part en effluents, en respiration et en
                   evaporation.

Decision de l'utilisatrice du 9 novembre 2026 : plutot qu'un ecart cache ou
qu'un controle restreint, le Sankey porte **deux postes residuels nommes**,
`processus-biologiques-cultures` et `processus-biologiques-elevages`, qui
portent les masses liees a ces processus. Le diagramme boucle alors
exactement, et l'ampleur du phenomene est visible au lieu d'etre tue.

Le residu est **signe**, et c'est essentiel. Sur des cultures irriguees, les
entrees depassent les sorties : de la matiere quitte le processus, et l'arete
va des cultures vers le poste residuel. Sur des cultures non irriguees, la
recolte depasse l'azote apporte : de la matiere entre, et l'arete va du poste
residuel vers les cultures. Un meme quartier peut donc voir ses deux postes
pointer dans des sens opposes.

Un terme inconnu rend le bilan **non calculable**, et jamais nul. C'est le cas
de l'abattoir dans le perimetre : les coproduits d'abattage n'ont aucun ratio
publie, et le residu ne doit pas les absorber en silence.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType
from typing import Mapping

from .french_labels import french
from .modules.agriculture.crops import Crop

TOLERANCE_T = 1e-9


class Process(str, Enum):
    """Les deux processus biologiques du modele."""

    CROPS = "crops"
    LIVESTOCK = "livestock"


RESIDUAL_NODE: Mapping[Process, str] = MappingProxyType(
    {
        Process.CROPS: "processus-biologiques-cultures",
        Process.LIVESTOCK: "processus-biologiques-elevages",
    }
)

RESIDUE_NATURE: Mapping[Process, str] = MappingProxyType(
    {
        Process.CROPS: (
            "evapotranspiration de l'eau d'irrigation, et photosynthese : "
            "CO2 atmospherique, eau et mineraux du sol incorpores a la "
            "biomasse recoltee"
        ),
        Process.LIVESTOCK: (
            "effluents d'elevage, fumier et lisier, respiration et "
            "evaporation"
        ),
    }
)


class Direction(str, Enum):
    """Dans quel sens l'arete du poste residuel pointe."""

    TO_RESIDUE = "to_residue"
    FROM_RESIDUE = "from_residue"
    BALANCED = "balanced"


@dataclass(frozen=True, slots=True)
class Term:
    """Une masse qui entre dans un processus ou en sort."""

    label: str
    mass_t: float | None
    nature: str = ""


@dataclass(frozen=True, slots=True)
class Edge:
    """Une arete du Sankey : d'un noeud vers un autre, une masse."""

    source: str
    target: str
    mass_t: float


@dataclass(frozen=True, slots=True)
class ProcessBalance:
    """Les entrees, les sorties, et le poste residuel qui les egalise."""

    process: Process
    entries: tuple[Term, ...]
    outputs: tuple[Term, ...]
    explanations: tuple[str, ...] = ()

    @property
    def residual_node(self) -> str:
        return RESIDUAL_NODE[self.process]

    @staticmethod
    def _sum(terms: tuple[Term, ...]) -> float | None:
        """None des qu'un terme manque. Une somme partielle serait fausse."""
        total = 0.0
        empty = True
        for term in terms:
            if term.mass_t is None:
                return None
            total += term.mass_t
            empty = False
        return None if empty else total

    @property
    def inputs_t(self) -> float | None:
        return self._sum(self.entries)

    @property
    def outputs_t(self) -> float | None:
        return self._sum(self.outputs)

    @property
    def residue_t(self) -> float | None:
        """Entrees moins sorties. Positif : de la matiere quitte le processus."""
        entries = self.inputs_t
        outputs = self.outputs_t
        if entries is None or outputs is None:
            return None
        return entries - outputs

    @property
    def direction(self) -> Direction | None:
        residue = self.residue_t
        if residue is None:
            return None
        if abs(residue) <= TOLERANCE_T:
            return Direction.BALANCED
        return Direction.TO_RESIDUE if residue > 0 else Direction.FROM_RESIDUE

    @property
    def residue_edge(self) -> Edge | None:
        """L'arete a tracer, ou None si le bilan ne se calcule pas.

        Rend aussi None a l'equilibre exact : une arete de masse nulle n'a
        rien a montrer.
        """
        residue = self.residue_t
        if residue is None or abs(residue) <= TOLERANCE_T:
            return None
        if residue > 0:
            return Edge(self.process.value, self.residual_node, residue)
        return Edge(self.residual_node, self.process.value, -residue)

    @property
    def closed(self) -> bool:
        """Le bilan est-il ferme, residu compris ?

        Vrai par construction quand tout se calcule : c'est la verification
        que le residu a bien ete pose, et non une tautologie vide, car un
        terme inconnu la rend fausse.
        """
        entries = self.inputs_t
        outputs = self.outputs_t
        residue = self.residue_t
        if entries is None or outputs is None or residue is None:
            return False
        return abs(entries - (outputs + residue)) <= TOLERANCE_T

    @property
    def is_computable(self) -> bool:
        return self.residue_t is not None

    @property
    def missing_terms(self) -> tuple[str, ...]:
        return tuple(
            term.label
            for term in self.entries + self.outputs
            if term.mass_t is None
        )


# --- les champs de resultat que chaque bilan consomme ---------------------
#
# Declares ici pour qu'un test puisse verifier qu'AUCUN champ porteur de masse
# n'a ete oublie. Ajouter une masse a un module sans la verser au bilan doit
# faire echouer ce test, sans quoi le bouclage deviendrait faux en silence.
CONSUMED_MASS_FIELDS: Mapping[Process, frozenset[str]] = MappingProxyType(
    {
        Process.CROPS: frozenset(
            {"production_t", "nitrogen_t", "waste_t", "irrigation_water_t"}
        ),
        Process.LIVESTOCK: frozenset(
            {
                "produced_live_weight_t",
                "produced_carcass_weight_t",
                "imported_feed_detail_t",
                "total_imported_feed_t",
                "slaughter_co_products_t",
                "watering_water_t",
                "district_output_t",
            }
        ),
    }
)


def _less(a: float | None, b: float | None) -> float | None:
    return None if a is None or b is None else a - b


def crops_balance(
    result, internal_flow_t: float | None = 0.0
) -> ProcessBalance:
    """Le bilan du module vegetal.

    Deux entrees et trois familles de sorties, suivant la specification de
    l'utilisatrice du 9 novembre 2026 :

        entrees   l'eau d'irrigation, l'engrais azote
        sorties   la recolte, les dechets de recolte, le residu

    La recolte est la production BRUTE MOINS les pertes : le module donne
    `production_t` brute et `waste_t` comme une part de celle-ci. Les
    additionner sans soustraire compterait deux fois la meme matiere. La somme
    des deux familles redonne donc exactement la production brute.

    `internal_flow_t` est l'aliment cede a l'elevage du quartier, decision
    S46 (b). Il est DEJA COMPRIS dans la recolte : c'en est la part qui ne
    franchit pas la limite du quartier. Il est donc PRELEVE sur la recolte
    exportee, et non ajoute a cote -- sans quoi la meme matiere compterait
    deux fois. Il est preleve sur les CEREALES, puisque c'est d'elles que
    vient l'aliment du betail.
    """
    nitrogen = tuple(
        Term(
            f"engrais azote, {french(crop.crop)}",
            crop.nitrogen_t,
            "intrant mineral importe dans le quartier",
        )
        for crop in result.crops
    )

    remainder = internal_flow_t or 0.0
    exported: list[Term] = []
    for crop in result.crops:
        net = _less(crop.production_t, crop.waste_t)
        withdrawn = 0.0
        if remainder and net is not None and crop.crop is Crop.CEREALS:
            withdrawn = min(remainder, net)
            remainder -= withdrawn
        exported.append(
            Term(
                f"recolte exportee, {french(crop.crop)}",
                None if net is None else net - withdrawn,
                "production brute, moins les pertes a la recolte et moins "
                "l'aliment cede a l'elevage du quartier",
            )
        )

    internal = (
        (
            Term(
                "aliment cede a l'elevage du quartier",
                internal_flow_t,
                "flux interne : cette matiere ne franchit pas la limite du "
                "quartier, et n'est donc ni exportee ni importee",
            ),
        )
        if internal_flow_t
        else ()
    )

    waste = tuple(
        Term(
            f"dechets de recolte, {french(crop.crop)}",
            crop.waste_t,
            "pertes au stade de la production primaire, 1 % de la recolte",
        )
        for crop in result.crops
    )
    return ProcessBalance(
        process=Process.CROPS,
        entries=(
            Term(
                "eau d'irrigation",
                result.irrigation_water_t,
                "appliquee aux seuls hectares irrigues",
            ),
        )
        + nitrogen,
        outputs=tuple(exported) + internal + waste,
        explanations=(
            "la recolte et les dechets de recolte sont deux sorties "
            "distinctes, et leur somme redonne la production brute",
            "l'aliment cede a l'elevage du quartier est preleve sur la recolte "
            "exportee et non ajoute a cote : c'est la meme matiere",
            "la production quitte entierement le quartier, decision du "
            "7 novembre 2026, a l'exception de cet aliment",
            "residu : " + RESIDUE_NATURE[Process.CROPS],
        ),
    )


def livestock_balance(
    result, internal_flow_t: float | None = 0.0
) -> ProcessBalance:
    """Le bilan du module animal, toutes filieres confondues.

    L'aliment est pris en MASSE BRUTE : l'eau contenue dans l'ensilage est de
    la matiere qui entre dans le quartier.

    `district_output_t` porte deja le bon poste, poids vif ou carcasse
    selon que l'abattoir est hors du perimetre ou dedans. Y ajouter le poids
    vif compterait deux fois les memes animaux.

    `internal_flow_t` est l'aliment recu des cultures du quartier, decision
    S46 (b). Comme pour les cultures, il est DEJA COMPRIS dans l'aliment
    total : l'aliment importe de chaque filiere est donc reduit, et le flux
    interne ajoute une fois. La somme est inchangee, mais on sait desormais
    ce qui franchit la limite du quartier et ce qui non.

    La part a retrancher est DEDUITE DU FLUX EFFECTIF, et non de la part
    saisie : quand la recolte plafonne le flux interne, la part reellement
    locale est plus faible que celle demandee, et retrancher la part demandee
    ferait disparaitre de l'aliment que le troupeau mange bel et bien.
    """
    entries: list[Term] = []
    outputs: list[Term] = []

    # La part effectivement locale, deduite du flux retenu.
    total_raw = 0.0
    total_known = True
    for stream in result.streams:
        mass = stream.imported_feed_raw_mass_t
        if mass is None:
            total_known = False
            break
        total_raw += mass
    share_effective = 0.0
    if total_known and total_raw > 0 and internal_flow_t:
        share_effective = internal_flow_t / total_raw

    if internal_flow_t:
        entries.append(
            Term(
                "aliment recu des cultures du quartier",
                internal_flow_t,
                "flux interne : cette matiere ne franchit pas la limite du "
                "quartier, et n'est donc pas importee",
            )
        )
    for stream in result.streams:
        name = stream.stream.value
        raw = stream.imported_feed_raw_mass_t
        entries.append(
            Term(
                f"aliment importe, {name}",
                None if raw is None else raw * (1.0 - share_effective),
                "masse brute, matiere seche convertie, hors part locale",
            )
        )
        entries.append(
            Term(
                f"eau d'abreuvement, {name}",
                stream.watering_water_t,
                "eau reellement consommee dans le quartier",
            )
        )
        outputs.append(
            Term(
                f"sortie du quartier, {name}",
                stream.district_output_t,
                stream.output_nature,
            )
        )
        if result.slaughterhouse_in_scope:
            outputs.append(
                Term(
                    f"coproduits d'abattage, {name}",
                    stream.slaughter_co_products_t,
                    "aucun ratio par animal n'est publie : le bilan reste "
                    "non calculable plutot que de les verser au residu",
                )
            )
    return ProcessBalance(
        process=Process.LIVESTOCK,
        entries=tuple(entries),
        outputs=tuple(outputs),
        explanations=(
            "aliment en masse brute, la matiere seche etant convertie, car "
            "c'est la masse reelle qui entre dans le quartier",
            "l'aliment recu des cultures du quartier est preleve sur "
            "l'aliment importe et non ajoute a cote : c'est la meme matiere",
            "empreinte eau exclue : mondiale, majoritairement de pluie tombee "
            "hors du quartier",
            "aucun poste de dechets d'elevage n'est calcule. La mortalite est "
            "connue pour le poulet, 3,9 % selon l'ITAVI, mais les animaux "
            "meurent a des poids divers au cours du cycle et non au poids "
            "d'abattage : en deduire une masse serait une invention. Cette "
            "masse fait donc partie du residu, et non d'un poste de dechets "
            "chiffre a tort",
            "residu : " + RESIDUE_NATURE[Process.LIVESTOCK],
        ),
    )


def state_balances(state) -> tuple[ProcessBalance, ...]:
    """Les deux bilans d'un etat de quartier, dans l'ordre des processus.

    Un module absent donne un bilan vide, dont le residu est None : absent
    n'est pas nul, ici comme partout ailleurs dans le moteur.
    """
    balances: list[ProcessBalance] = []
    agri = getattr(state, "agriculture", None)
    crops = getattr(agri, "crops", None)
    livestock = getattr(agri, "livestock", None)
    internal = getattr(agri, "internal_flow_crops_to_livestock_t", 0.0)
    balances.append(
        crops_balance(crops, internal)
        if crops is not None
        else ProcessBalance(Process.CROPS, (), ())
    )
    balances.append(
        livestock_balance(livestock, internal)
        if livestock is not None
        else ProcessBalance(Process.LIVESTOCK, (), ())
    )
    return tuple(balances)


# --------------------------------------------------------------------------
# Le bilan du quartier entier : ce qui entre dans le Sankey en sort
# --------------------------------------------------------------------------
#
# Exigence de l'utilisatrice, 10 novembre 2026 : « le test input = output doit
# obligatoirement etre implemente, car sinon le Sankey ne peut pas
# fonctionner ». Les deux bilans biologiques ci-dessus bouclent par
# construction, leur residu etant defini comme l'ecart : ils ne prouvaient
# rien sur le quartier. Celui-ci reprend le controle de bouclage que le
# classeur fait lui-meme, l'ecart entre ses sorties et ses entrees :
#
#     entrees  = le stock total du quartier
#     sorties  = les flux annuels sortants
#              + le stock qui demeure
#              + l'alimentation et la boisson consommees
#              + les biens exportes
#
# Ce sont les quatre nœuds de droite des Sankey du classeur : « collected
# waste », « stock », « consumed » et « exported goods ».
#
# Il a fait tomber deux defauts le 10 novembre 2026 (S64) : les emballages
# metalliques sortaient sans etre entres, et les dechets de production
# industrielle n'etaient repris nulle part.
#
# L'agriculture n'y figure pas : sa production quitte le quartier (A6) et elle
# boucle a part, par ses deux postes residuels.


@dataclass(frozen=True, slots=True)
class DistrictBalance:
    """Le stock du quartier face a ses quatre destinations."""

    inputs_t: float | None
    annual_flows_t: float | None
    remaining_stock_t: float | None
    consumed_t: float | None
    exported_t: float | None
    # L'agriculture, raccrochee au quartier le 11 novembre 2026 (S72) : ce
    # qu'elle exporte (recolte, animaux, coproduits d'abattage) et le solde de
    # ses processus biologiques. Zero hors perimetre.
    exported_agricultural_t: float | None = 0.0
    bio_process_t: float | None = 0.0

    @property
    def outputs_t(self) -> float | None:
        terms = (
            self.annual_flows_t,
            self.remaining_stock_t,
            self.consumed_t,
            self.exported_t,
            self.exported_agricultural_t,
            self.bio_process_t,
        )
        if any(t is None for t in terms):
            return None
        return sum(terms)

    @property
    def gap_t(self) -> float | None:
        """Entrees moins sorties. Zero quand le quartier boucle."""
        if self.inputs_t is None or self.outputs_t is None:
            return None
        return self.inputs_t - self.outputs_t

    @property
    def closed(self) -> bool | None:
        """None si non calculable : on ne sait pas, ce n'est pas un echec."""
        gap = self.gap_t
        if gap is None:
            return None
        return abs(gap) < DISTRICT_BALANCE_TOLERANCE_T


# Les totaux portent sur des centaines de milliers de tonnes : l'arrondi des
# flottants y laisse des ecarts de l'ordre de 1e-10 t.
DISTRICT_BALANCE_TOLERANCE_T = 1e-6


def _consumed(state) -> float | None:
    """Ce qui est consomme : l'alimentation non gaspillee et l'eau de boisson."""
    consumption = state.consumption
    if consumption is None or consumption.not_wasted_feed_t is None:
        return None
    drink = consumption.item("eau_de_boisson")
    if not drink.selected:
        return consumption.not_wasted_feed_t
    if drink.mass_t is None:
        return None
    return consumption.not_wasted_feed_t + drink.mass_t


def _exported(state) -> float | None:
    """Les biens produits qui quittent le quartier.

    Le classeur exporte toute la production. En V1, la production perd
    d'abord ses dechets de fabrication, et seul le reste est exporte.
    """
    production = state.production
    if production is None:
        return None
    return production.total_remainder_t


def district_balance(state, stocks, flows) -> DistrictBalance:
    """Le controle de bouclage du classeur, etendu a l'agriculture en V1 (S72).

    Les intrants agricoles sont dans le stock, les pertes de recolte dans les
    flux annuels ; restent deux sorties propres a l'agriculture.
    """
    exported_agricultural: float | None = 0.0
    bio_process: float | None = 0.0
    terms = agricultural_terms(state)
    if terms is not None:
        exported_agricultural = (
            None if terms.export_t is None or terms.co_products_t is None
            else terms.export_t + terms.co_products_t
        )
        bio_process = terms.bio_process_t
    return DistrictBalance(
        inputs_t=stocks.total_t,
        annual_flows_t=flows.total_t,
        remaining_stock_t=flows.total_remaining_stock_t,
        consumed_t=_consumed(state),
        exported_t=_exported(state),
        exported_agricultural_t=exported_agricultural,
        bio_process_t=bio_process,
    )


# --------------------------------------------------------------------------
# L'agriculture dans le quartier (S72)
# --------------------------------------------------------------------------
#
# Decision de l'utilisatrice du 11 novembre 2026 : l'agriculture est
# raccrochee au reste du modele « comme l'industrie ». Ses intrants entrent
# dans le stock du quartier, comme la production industrielle ; ses
# pertes de recolte entrent dans les flux annuels et le module dechets ; ses
# exportations et ses processus biologiques sont deux sorties du bilan du
# quartier. Ce bloc lit les deux bilans biologiques une fois pour toutes.

# Chaque terme des bilans, range par le debut de son libelle. Un terme inconnu
# fait lever une erreur : rien ne doit tomber en silence.
AGRICULTURAL_TERM_NATURE: tuple[tuple[str, str], ...] = (
    ("eau d'irrigation", "irrigation"),
    ("engrais azote", "azote"),
    ("aliment importe", "aliment_importe"),
    ("eau d'abreuvement", "abreuvement"),
    ("aliment recu des cultures du quartier", "interne"),
    ("aliment cede a l'elevage du quartier", "interne"),
    ("recolte exportee", "exportation"),
    ("sortie du quartier", "exportation"),
    ("coproduits d'abattage", "coproduits"),
    ("dechets de recolte", "pertes"),
)


def agricultural_term_nature(label: str) -> str:
    for start, nature in AGRICULTURAL_TERM_NATURE:
        if label.startswith(start):
            return nature
    raise KeyError(f"terme agricole sans nature connue : {label!r}")


@dataclass(frozen=True, slots=True)
class AgriculturalTerms:
    """Les masses de l'agriculture, telles que le quartier les voit.

    Le flux interne des cultures vers l'elevage s'annule : il sort des
    cultures et entre dans l'elevage, sans franchir la limite du quartier.
    """

    irrigation_t: float | None
    nitrogen_t: float | None
    imported_feed_t: float | None
    watering_t: float | None
    export_t: float | None
    co_products_t: float | None
    losses_t: float | None
    bio_process_t: float | None

    @property
    def agricultural_inputs_t(self) -> float | None:
        terms = (self.irrigation_t, self.nitrogen_t, self.imported_feed_t,
                  self.watering_t)
        return None if any(t is None for t in terms) else sum(terms)


def agricultural_terms(state) -> AgriculturalTerms | None:
    """None si le quartier n'a pas de module agricole (hors perimetre).

    Optimisation 5 (11 novembre 2026) : les termes sont calcules une seule
    fois, a la construction de l'etat du quartier, puis relus. Le calcul ne se
    refait que pour un etat construit a la main, sans eux.
    """
    if getattr(state, "agriculture", None) is None:
        return None
    already = getattr(state, "agricultural_terms", None)
    if already is not None:
        return already
    return compute_agricultural_terms(state)


def compute_agricultural_terms(state) -> AgriculturalTerms | None:
    """Lit les deux bilans biologiques et range leurs termes."""
    if getattr(state, "agriculture", None) is None:
        return None
    sums: dict[str, float | None] = {
        nature: 0.0 for _, nature in AGRICULTURAL_TERM_NATURE
    }
    residue: float | None = 0.0
    for b in state_balances(state):
        if not b.entries and not b.outputs:
            # processus absent : rien n'est connu, et ce n'est pas zero
            for nature in sums:
                sums[nature] = None
            residue = None
            continue
        for term in b.entries + b.outputs:
            nature = agricultural_term_nature(term.label)
            if sums[nature] is None or term.mass_t is None:
                sums[nature] = None
            else:
                sums[nature] += term.mass_t
        r = b.residue_t
        residue = None if residue is None or r is None else residue + r
    return AgriculturalTerms(
        irrigation_t=sums["irrigation"],
        nitrogen_t=sums["azote"],
        imported_feed_t=sums["aliment_importe"],
        watering_t=sums["abreuvement"],
        export_t=sums["exportation"],
        co_products_t=sums["coproduits"],
        losses_t=sums["pertes"],
        bio_process_t=residue,
    )
