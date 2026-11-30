"""Module dechets : ou part chaque tonne qui quitte le quartier chaque annee.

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
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Mapping

from ...french_labels import french
from ...profiles import Profile
from ...values import Status, Value

TOLERANCE = 1e-9

# Tolerance sur le controle « les taux du reste somment a 1 ». Le classeur
# ecrit 0,941 et 0,059 : la somme est exacte, mais en flottants elle ne vaut
# pas 1 au bit pres.
RATE_SUM_TOLERANCE = 1e-9


class WasteMaterial(str, Enum):
    """Les dix-sept flux annuels sortants, nomenclature du classeur."""

    LIMESTONE = "limestone"
    CONCRETE = "concrete"
    GRANITE = "granite"
    TERRACOTTA = "terracotta"
    IRON = "iron"
    STEEL = "steel"
    ZINC = "zinc"
    WOOD = "wood"
    BITUMEN = "asphalt"
    RUBBER = "rubber"
    ALUMINUM = "aluminum"
    PLASTIC = "plastic"
    PAPER = "paper"
    GLASS = "glass"
    TEXTILE = "clothing"
    ORGANIC_FOOD = "organic_food_waste"
    ORGANIC_GREEN_SPACES = "organic_green_waste"
    # Les granulats sous l'enrobe, profil V1 (S88).
    AGGREGATE = "aggregate"


class Destination(str, Enum):
    RECYCLING = "recycling"
    COMPOSTING = "composting"
    INCINERATION = "incineration"
    LANDFILL = "landfill"
    EXPORT = "export"


class WasteAnomaly(str, Enum):
    MISSING_FLOW = "missing_flow"
    SHARE_OUTSIDE_FLOW = "share_outside_flow"
    NEGATIVE_FLOW = "negative_flow"
    MISSING_RATE = "missing_rate"
    RATE_OUTSIDE_INTERVAL = "rate_outside_interval"
    REMAINDER_DOES_NOT_SUM_TO_ONE = "remainder_does_not_sum_to_one"
    NOT_CLOSED_BALANCE = "not_closed_balance"


# --- deux taux de compostage du profil V1 (S78, 11 novembre 2026) ---------
#
# 1. Le compostage alimentaire. La documentation du classeur indique
#    « 0,03 x 0,30 x consommation alimentaire » : 3 % des dechets
#    alimentaires, qui font 30 % de ce qui est mange. Son taux (entree
#    n° 177), 0,009,
#    est ce produit, un taux par rapport a la CONSOMMATION ; or le modele
#    l'applique au flux de DECHETS alimentaires, qui porte deja les 30 %. Le
#    0,30 est donc applique deux fois, et le compostage sous-estime d'un
#    facteur 3,3. La V1 retient le taux documente, 3 % des dechets.
FOOD_COMPOSTING_ROW = 177
V1_FOOD_COMPOSTING_RATE = 0.03
V1_FOOD_COMPOSTING_SOURCE = (
    "ORDIF, rapport sur les dechets menagers et assimiles 2017, cite par le "
    "classeur dans sa documentation : 28 970 t compostees pour environ 900 000 t "
    "de dechets alimentaires a Paris, soit 3 %. Le classeur saisit 0,009 = "
    "0,03 x 0,30, taux rapporte a la consommation et non aux dechets ; "
    "correction S78 de l'utilisatrice, 11 novembre 2026. "
    "https://www.ordif.fr/fileadmin/DataStorageKit/ORDIF/Etudes/pdf/"
    "rapport_dma2017_ordif.pdf"
)

# 2. Les pertes a la recolte. Le meme passage du classeur indique que « 66 %
#    des dechets agricoles sont organiques et compostes ». La V1 donne aux
#    pertes de recolte ce taux propre (S78), au lieu de celui des dechets
#    alimentaires (S70) ; le reste est incinere, comme tout l'organique.
V1_HARVEST_LOSSES_COMPOSTING_RATE = 0.66
V1_HARVEST_LOSSES_COMPOSTING_SOURCE = (
    "documentation du classeur d'origine : « 66 % of agricultural waste are "
    "organic and composted » ; taux propre des pertes de recolte, decision S78 "
    "de l'utilisatrice, 11 novembre 2026"
)
V1_HARVEST_LOSSES_COMPOSTING_CAVEAT = (
    "la phrase du classeur peut aussi se lire « 66 % des dechets agricoles "
    "sont organiques, et ceux-la sont compostes » ; appliquee aux pertes de "
    "recolte, entierement organiques, elle est lue comme un taux de compostage"
)


# Les neuf taux que ce module ne lit pas. Verifie par un test.
INACTIVE_INDUSTRIAL_ROWS: tuple[int, ...] = tuple(range(166, 175))
INDUSTRIAL_INACTIVITY_REASON = (
    "taux de dechets industriels collectes (entrees n° 166 a 174) : aucune "
    "formule du classeur ne les lit, et ce module non plus. Le module de "
    "production industrielle les applique en profil V1 depuis le 9 novembre "
    "2026."
)


@dataclass(frozen=True, slots=True)
class RemainderShare:
    """Une destination du reste non preleve en amont.

    `row` est le numero d'entree du taux. `None` signifie que la
    destination recoit l'integralite du reste, sans taux : c'est le cas de
    l'incineration des matieres organiques.
    """

    destination: Destination
    row: int | None


@dataclass(frozen=True, slots=True)
class WasteStream:
    """Comment une matiere se repartit.

    `new_in_v1` marque une filiere absente du classeur d'origine (les granulats).
    """

    material: WasteMaterial
    label: str
    upstream_destination: Destination
    upstream_row: int
    remainder_shares: tuple[RemainderShare, ...]
    new_in_v1: bool = False

    def __post_init__(self) -> None:
        if not self.remainder_shares:
            raise ValueError(f"{self.material} : aucune destination pour le reste")
        destinations = [p.destination for p in self.remainder_shares]
        if self.upstream_destination in destinations:
            raise ValueError(
                f"{self.material} : {self.upstream_destination} figure en amont et "
                "dans le reste"
            )
        if len(set(destinations)) != len(destinations):
            raise ValueError(f"{self.material} : destination du reste en double")

    @property
    def destinations(self) -> tuple[Destination, ...]:
        return (self.upstream_destination,) + tuple(
            p.destination for p in self.remainder_shares
        )

    @property
    def rows(self) -> tuple[int, ...]:
        return (self.upstream_row,) + tuple(
            p.row for p in self.remainder_shares if p.row is not None
        )


def _mineral(
    material: WasteMaterial,
    label: str,
    recycling_row: int,
    landfill_row: int,
    export_row: int,
) -> WasteStream:
    """Mineraux et metaux : recyclage, puis enfouissement ou export."""
    return WasteStream(
        material=material,
        label=label,
        upstream_destination=Destination.RECYCLING,
        upstream_row=recycling_row,
        remainder_shares=(
            RemainderShare(Destination.LANDFILL, landfill_row),
            RemainderShare(Destination.EXPORT, export_row),
        ),
    )


def _fuel(
    material: WasteMaterial,
    label: str,
    recycling_row: int,
    incineration_row: int,
    landfill_row: int,
) -> WasteStream:
    """Combustibles : recyclage, puis incineration ou enfouissement."""
    return WasteStream(
        material=material,
        label=label,
        upstream_destination=Destination.RECYCLING,
        upstream_row=recycling_row,
        remainder_shares=(
            RemainderShare(Destination.INCINERATION, incineration_row),
            RemainderShare(Destination.LANDFILL, landfill_row),
        ),
    )


def _organic(
    material: WasteMaterial, label: str, composting_row: int
) -> WasteStream:
    """Organiques : compostage, puis incineration de tout le reste.

    Le classeur additionne l'alimentaire et les espaces verts dans un meme
    compost et une meme incineration : ces deux totaux ne se rattachent a
    aucune des deux matieres, et le test de non-regression compare la paire.
    """
    return WasteStream(
        material=material,
        label=label,
        upstream_destination=Destination.COMPOSTING,
        upstream_row=composting_row,
        remainder_shares=(
            RemainderShare(Destination.INCINERATION, None),
        ),
    )


# Les dix-sept filieres, dans l'ordre du classeur, puis les granulats.
STREAMS: tuple[WasteStream, ...] = (
    _mineral(WasteMaterial.LIMESTONE, "calcaire", 155, 196, 210),
    _mineral(WasteMaterial.CONCRETE, "beton", 156, 195, 209),
    _mineral(WasteMaterial.GRANITE, "granit", 158, 198, 212),
    _mineral(
        WasteMaterial.TERRACOTTA, "terre cuite", 157, 197, 211
    ),
    _mineral(WasteMaterial.IRON, "fer", 152, 193, 207),
    _mineral(WasteMaterial.STEEL, "acier", 153, 192, 206),
    _mineral(WasteMaterial.ZINC, "zinc", 154, 194, 208),
    _fuel(
        WasteMaterial.WOOD, "bois", 160, 184, 200
    ),
    _mineral(WasteMaterial.BITUMEN, "bitume", 159, 199, 213),
    _fuel(
        WasteMaterial.RUBBER, "caoutchouc", 163, 186, 203
    ),
    _fuel(
        WasteMaterial.ALUMINUM, "aluminium", 151, 183, 191
    ),
    _fuel(
        WasteMaterial.PLASTIC, "plastique", 150, 182, 190
    ),
    _fuel(
        WasteMaterial.PAPER, "papier", 149, 181, 189
    ),
    # Le verre n'a que l'enfouissement, a un taux de 100 % du reste.
    WasteStream(
        material=WasteMaterial.GLASS,
        label="verre",
        upstream_destination=Destination.RECYCLING,
        upstream_row=161,
        remainder_shares=(
            RemainderShare(Destination.LANDFILL, 201),
        ),
    ),
    _fuel(
        WasteMaterial.TEXTILE, "textile et habillement", 162, 185, 202,
    ),
    _organic(
        WasteMaterial.ORGANIC_FOOD, "dechet organique alimentaire", 177
    ),
    _organic(
        WasteMaterial.ORGANIC_GREEN_SPACES,
        "dechet organique des espaces verts",
        178,
    ),
    # Les granulats sous l'enrobe, profil V1 (S88). Decision V1 : ils
    # suivent les trois taux du beton (entrees n° 156, 195, 209), comme la
    # meuliere suit ceux du calcaire (S33), mais restent une filiere a part,
    # pour que le Sankey les montre. Absents du classeur.
    WasteStream(
        material=WasteMaterial.AGGREGATE,
        label="granulats",
        upstream_destination=Destination.RECYCLING,
        upstream_row=156,
        remainder_shares=(
            RemainderShare(Destination.LANDFILL, 195),
            RemainderShare(Destination.EXPORT, 209),
        ),
        new_in_v1=True,
    ),
)

AGGREGATE_RATES_REASON = (
    "taux du beton (entrees n° 156, 195, 209) appliques aux granulats sous "
    "l'enrobe, decision S88, 13 novembre 2026 : faute de taux "
    "propres sources, la grave de chaussee suit la filiere minerale du beton, "
    "comme la meuliere suit celle du calcaire (S33)"
)

BY_MATERIAL: Mapping[WasteMaterial, WasteStream] = {f.material: f for f in STREAMS}

ORGANIC_MATERIALS: tuple[WasteMaterial, ...] = tuple(
    f.material for f in STREAMS if f.upstream_destination is Destination.COMPOSTING
)

# Les quarante-six entrees effectivement lues par les filieres.
ACTIVE_ROWS: tuple[int, ...] = tuple(
    sorted({row for f in STREAMS for row in f.rows})
)


def _number(value: Value | None) -> float | None:
    if value is None or value.status is Status.UNKNOWN:
        return None
    return value.number


@dataclass(frozen=True, slots=True)
class ShareWithOwnRate:
    """Une part connue d'un flux, prelevee en amont a son propre taux (V1).

    Introduite par la decision S61 du 10 novembre 2026 pour l'acier
    d'emballage, recycle a 92 % selon Citeo quand le reste de l'acier l'est au
    taux du classeur. La part est **incluse** dans le flux de la matiere : elle
    n'y est pas ajoutee. Seul le prelevement amont change ; le reste suit la
    cascade ordinaire de la filiere.
    """

    label: str
    annual_flow_t: Value | None
    upstream_rate: Value | None


@dataclass(frozen=True, slots=True)
class WasteInput:
    """Les flux annuels sortants et les taux de traitement.

    `annual_flows_t` vient de la couche d'agregation, en tonnes par an.
    `rate` est repere par numero d'entree.
    """

    annual_flows_t: Mapping[WasteMaterial, Value | None] | None = None
    rate: Mapping[int, Value | None] | None = None
    shares_with_own_rate: Mapping[WasteMaterial, ShareWithOwnRate] | None = None

    def share_with_own_rate(self, material: WasteMaterial) -> ShareWithOwnRate | None:
        if self.shares_with_own_rate is None:
            return None
        return self.shares_with_own_rate.get(material)

    def flows(self, material: WasteMaterial) -> Value | None:
        if self.annual_flows_t is None:
            return None
        return self.annual_flows_t.get(material)

    def rate_of(self, row: int) -> Value | None:
        if self.rate is None:
            return None
        return self.rate.get(row)


@dataclass(frozen=True, slots=True)
class WasteStreamResult:
    stream: WasteStream
    annual_flow_t: float | None
    upstream_rate: float | None
    remainder_t: float | None
    by_destination_t: Mapping[Destination, float | None]
    remainder_rate_sum: float | None
    anomalies: tuple[WasteAnomaly, ...] = ()
    explanations: tuple[str, ...] = ()
    # La part a taux propre appliquee (S61), ou None s'il n'y en a pas.
    share_with_own_rate_t: float | None = None
    own_rate: float | None = None

    @property
    def material(self) -> WasteMaterial:
        return self.stream.material

    def to(self, destination: Destination) -> float | None:
        """La quantite orientee vers cette destination, ou None.

        `None` signifie « non calculable », et jamais « nul » : une matiere qui
        n'a pas cette destination leve une KeyError, ce qui est different.
        """
        return self.by_destination_t[destination]

    @property
    def total_directed_t(self) -> float | None:
        total = 0.0
        for quantity in self.by_destination_t.values():
            if quantity is None:
                return None
            total += quantity
        return total

    @property
    def closed_balance(self) -> bool | None:
        if self.annual_flow_t is None or self.total_directed_t is None:
            return None
        return abs(self.annual_flow_t - self.total_directed_t) < 1e-6


@dataclass(frozen=True, slots=True)
class WasteResult:
    profile: Profile
    streams: tuple[WasteStreamResult, ...]
    anomalies: tuple[WasteAnomaly, ...] = ()
    explanations: tuple[str, ...] = ()

    def stream(self, material: WasteMaterial) -> WasteStreamResult:
        for result in self.streams:
            if result.material is material:
                return result
        raise KeyError(f"matiere absente du resultat : {material}")

    @staticmethod
    def _sum(values) -> float | None:
        total = 0.0
        for value in values:
            if value is None:
                return None
            total += value
        return total

    def to(self, destination: Destination) -> float | None:
        """Le total oriente vers une destination, toutes matieres.

        Les matieres qui n'ont pas cette destination n'y contribuent pas : leur
        contribution est un zero de structure, pas une donnee manquante.
        """
        return self._sum(
            result.by_destination_t[destination]
            for result in self.streams
            if destination in result.by_destination_t
        )

    def by_destination_t(self) -> dict[Destination, float | None]:
        return {d: self.to(d) for d in Destination}

    @property
    def total_flow_t(self) -> float | None:
        return self._sum(r.annual_flow_t for r in self.streams)

    @property
    def total_directed_t(self) -> float | None:
        return self._sum(r.total_directed_t for r in self.streams)

    @property
    def closed_balance(self) -> bool | None:
        """Chaque tonne sortante doit avoir exactement une destination."""
        if self.total_flow_t is None or self.total_directed_t is None:
            return None
        return abs(self.total_flow_t - self.total_directed_t) < 1e-6

    def shares_by_destination(self) -> dict[Destination, float | None]:
        """La part de chaque destination dans le total oriente, comme le classeur."""
        total = self.total_directed_t
        if total is None or total == 0:
            return {d: None for d in Destination}
        return {
            d: (None if (q := self.to(d)) is None else q / total)
            for d in Destination
        }


def _rate(
    input_data: WasteInput,
    row: int,
    material: WasteMaterial,
    anomalies: list[WasteAnomaly],
    explanations: list[str],
) -> float | None:
    return _check_rate(
        input_data.rate_of(row), f"taux de l'entree n° {row}", material,
        anomalies, explanations,
    )


def _check_rate(
    input_value: Value | None,
    name: str,
    material: WasteMaterial,
    anomalies: list[WasteAnomaly],
    explanations: list[str],
) -> float | None:
    value = _number(input_value)
    if value is None:
        anomalies.append(WasteAnomaly.MISSING_RATE)
        explanations.append(
            f"{name} non renseigne ou inconnu : repartition de "
            f"{material.value} non calculable. Un taux absent n'est pas un taux nul."
        )
        return None
    if not (0.0 - TOLERANCE <= value <= 1.0 + TOLERANCE):
        anomalies.append(WasteAnomaly.RATE_OUTSIDE_INTERVAL)
        explanations.append(
            f"{name} de {value} hors de l'intervalle [0 ; 1] : "
            "valeur conservee et signalee, jamais plafonnee"
        )
    return value


def _compute_stream(stream: WasteStream, input_data: WasteInput) -> WasteStreamResult:
    anomalies: list[WasteAnomaly] = []
    explanations: list[str] = []

    flows = _number(input_data.flows(stream.material))
    if flows is None:
        anomalies.append(WasteAnomaly.MISSING_FLOW)
        explanations.append(
            f"flux annuel de {stream.label} non renseigne : repartition non "
            "calculable. Un flux absent n'est pas un flux nul."
        )
    elif flows < 0:
        anomalies.append(WasteAnomaly.NEGATIVE_FLOW)
        explanations.append(
            f"flux annuel de {stream.label} negatif : valeur conservee et "
            "signalee"
        )

    upstream_rate = _rate(
        input_data, stream.upstream_row, stream.material, anomalies, explanations
    )

    # --- la part a taux propre, profil V1 seulement (S61) ---
    share = input_data.share_with_own_rate(stream.material)
    share_flow: float | None = None
    share_rate: float | None = None
    computable_share = True
    if share is not None:
        share_flow = _number(share.annual_flow_t)
        if share_flow is None:
            computable_share = False
            anomalies.append(WasteAnomaly.MISSING_FLOW)
            explanations.append(
                f"flux de {share.label} non renseigne : prelevement amont de "
                f"{stream.label} non calculable. Un flux absent n'est pas "
                "un flux nul."
            )
        share_rate = _check_rate(
            share.upstream_rate, f"taux propre de {share.label}", stream.material,
            anomalies, explanations,
        )
        if share_rate is None:
            computable_share = False
        if share_flow is not None and flows is not None and not (
            -TOLERANCE <= share_flow <= flows + TOLERANCE
        ):
            anomalies.append(WasteAnomaly.SHARE_OUTSIDE_FLOW)
            explanations.append(
                f"{share.label} vaut {share_flow} t/an pour un flux de "
                f"{stream.label} de {flows} t/an : la part devrait y etre "
                "incluse. Valeur conservee et signalee."
            )

    by_destination: dict[Destination, float | None] = {}

    if flows is None or upstream_rate is None or not computable_share:
        remainder = None
        by_destination[stream.upstream_destination] = None
    elif share is None:
        by_destination[stream.upstream_destination] = upstream_rate * flows
        remainder = (1 - upstream_rate) * flows
    else:
        upstream = upstream_rate * (flows - share_flow) + share_rate * share_flow
        by_destination[stream.upstream_destination] = upstream
        remainder = flows - upstream
        explanations.append(
            f"{stream.label} : {share.label} ({share_flow:g} t/an) prelevee "
            f"a {share_rate:.0%}, le reste du flux a {upstream_rate:.0%} ; le "
            "non-preleve suit la cascade ordinaire de la filiere"
        )

    # --- le reste, partage entre les destinations restantes ---
    rate_sum: float | None = 0.0
    for share in stream.remainder_shares:
        if share.row is None:
            # L'incineration des organiques prend tout le reste, sans taux.
            rate = 1.0
        else:
            rate = _rate(
                input_data, share.row, stream.material, anomalies, explanations
            )
        if rate is None:
            rate_sum = None
        elif rate_sum is not None:
            rate_sum += rate
        by_destination[share.destination] = (
            None if (rate is None or remainder is None) else rate * remainder
        )

    if (
        rate_sum is not None
        and abs(rate_sum - 1.0) > RATE_SUM_TOLERANCE
    ):
        anomalies.append(WasteAnomaly.REMAINDER_DOES_NOT_SUM_TO_ONE)
        explanations.append(
            f"les taux appliques au reste non recycle de {stream.label} "
            f"somment a {rate_sum} et non a 1 : une part du flux n'a pas "
            "de destination, ou en a deux. Incoherence signalee, sans correction."
        )

    explanations.append(
        f"{stream.label} : le taux amont preleve vers "
        f"{french(stream.upstream_destination)}, et les taux suivants portent sur "
        "le reste, jamais sur le flux entrant"
    )

    return WasteStreamResult(
        stream=stream,
        annual_flow_t=flows,
        upstream_rate=upstream_rate,
        remainder_t=remainder,
        by_destination_t=by_destination,
        remainder_rate_sum=rate_sum,
        anomalies=tuple(anomalies),
        explanations=tuple(explanations),
        share_with_own_rate_t=share_flow,
        own_rate=share_rate,
    )


def compute_waste(input_data: WasteInput, profile: Profile) -> WasteResult:
    """Oriente les flux annuels sortants vers les cinq destinations.

    `profile` est obligatoire et sans valeur par defaut, comme dans tous les
    modules. Les cinquante-cinq taux sont des entrees utilisateur ; les parts a
    taux propre (S61) s'appliquent en plus.
    """
    if not isinstance(profile, Profile):
        raise ValueError(
            f"profil inconnu : {profile!r}. Le profil doit etre explicite."
        )

    streams = tuple(_compute_stream(f, input_data) for f in STREAMS)

    anomalies: list[WasteAnomaly] = []
    explanations: list[str] = []

    result = WasteResult(profile=profile, streams=streams)
    if result.closed_balance is False:
        anomalies.append(WasteAnomaly.NOT_CLOSED_BALANCE)
        explanations.append(
            f"le total oriente ({result.total_directed_t} t/an) differe du "
            f"total des flux sortants ({result.total_flow_t} t/an) : des "
            "tonnes disparaissent ou apparaissent. Incoherence signalee."
        )

    explanations.append(
        "les taux d'incineration, d'enfouissement et d'export portent sur le "
        "reste non recycle, et non sur le flux entrant : les lire comme des "
        "parts d'un total donnerait des totaux de 132 % a 195 %"
    )
    explanations.append(INDUSTRIAL_INACTIVITY_REASON)
    explanations.append(
        "ce module n'etablit aucune masse : il oriente des flux annuels "
        "calcules par les autres modules puis additionnes par la couche "
        "d'agregation"
    )
    explanations.append(
        f"profil {french(profile)} : les cinquante-cinq taux sont des entrees "
        "utilisateur ; seul le profil V1 applique les parts a taux propre"
    )

    return WasteResult(
        profile=profile,
        streams=streams,
        anomalies=tuple(anomalies),
        explanations=tuple(explanations),
    )
