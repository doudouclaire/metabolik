"""L'annualisation : comment un stock de materiaux produit un flux chaque annee.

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
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Mapping

from .french_labels import french
from .profiles import Profile
from .values import Status, Value

TOLERANCE = 1e-9

# Tolerance du controle « les trois taux somment a 1 ». Le classeur ecrit
# 0,987 et 0,013 : la somme est exacte, mais pas au bit pres en flottants.
RATE_SUM_TOLERANCE = 1e-9

# Entree n° 140. Valeur du classeur, identique pour les deux quartiers et
# commune aux trois categories baties. Modifiable par categorie.
DEFAULT_REPURPOSING_WASTE_RATE = 0.2
REPURPOSING_WASTE_RATE_ROW = 140


class Category(str, Enum):
    RESIDENTIAL = "residential"
    COMMERCIAL_PUBLIC = "commercial_public"
    INDUSTRIAL = "industrial"
    INFRASTRUCTURE = "infrastructure"
    # Les batiments agricoles, propres a la V1 (S73) : leurs taux sont des
    # saisies du module agricole, et non des entrees du classeur.
    AGRICULTURAL = "agricultural"


# Les quatre categories dont les taux sont des entrees du classeur.
WORKBOOK_CATEGORIES: tuple[Category, ...] = (
    Category.RESIDENTIAL,
    Category.COMMERCIAL_PUBLIC,
    Category.INDUSTRIAL,
    Category.INFRASTRUCTURE,
)


class Condition(float, Enum):
    """Les trois valeurs du classeur (entrees n° 142 a 145).

    Les libelles du classeur sont « H=1 ; M=0,9 ; L=0,8 ». Aucune valeur par
    defaut : c'est l'urbaniste qui renseigne, au vu du terrain.
    """

    GOOD = 1.0
    FAIR = 0.9
    POOR = 0.8


class Regime(str, Enum):
    """Comment le stock est annualise."""

    FULL = "full"
    NO_TRANSITION = "no_transition"


class TransitionAnomaly(str, Enum):
    MISSING_STOCK = "missing_stock"
    NEGATIVE_STOCK = "negative_stock"
    MISSING_LIFETIME = "missing_lifetime"
    INVALID_LIFETIME = "invalid_lifetime"
    MISSING_RATE = "missing_rate"
    MISSING_RATES = "missing_rates"
    RATE_OUTSIDE_INTERVAL = "rate_outside_interval"
    RATES_DO_NOT_SUM_TO_ONE = "rates_do_not_sum_to_one"
    RENEWAL_ABOVE_STOCK = "renewal_above_stock"


@dataclass(frozen=True, slots=True)
class TransitionRows:
    """Le numero d'entree de chaque taux d'une categorie."""

    maintenance: int
    demolition: int
    state: int
    repurposing: int | None  # None : l'infrastructure n'a pas ce canal


ROWS_BY_CATEGORY: Mapping[Category, TransitionRows] = {
    Category.RESIDENTIAL: TransitionRows(
        maintenance=125, repurposing=126, demolition=127, state=142
    ),
    Category.COMMERCIAL_PUBLIC: TransitionRows(
        maintenance=129, repurposing=130, demolition=131, state=143
    ),
    Category.INDUSTRIAL: TransitionRows(
        maintenance=133, repurposing=134, demolition=135, state=144
    ),
    Category.INFRASTRUCTURE: TransitionRows(
        maintenance=137, repurposing=None, demolition=138, state=145
    ),
}


class UnknownCondition(ValueError):
    """La valeur lue ne correspond a aucun des trois etats du classeur."""


class MissingCondition(KeyError):
    """L'etat d'entretien d'une categorie n'est pas renseigne du tout.

    Une erreur a part (audit du 24 novembre 2026, point 7) : l'annualisation la traduit en
    « taux non calculable », alors qu'une autre `KeyError`, signe d'une faute de programmation,
    doit remonter au lieu d'etre prise pour une donnee manquante. Elle reste une `KeyError`
    pour les appelants qui attrapaient deja celle-ci.
    """


def condition_from_number(number: float) -> Condition:
    for state in Condition:
        if abs(state.value - number) < TOLERANCE:
            return state
    raise UnknownCondition(
        f"etat d'entretien de {number} : seules les trois valeurs du classeur "
        "sont admises, 1 (bon), 0,9 (moyen) ou 0,8 (mauvais)"
    )


@dataclass(frozen=True, slots=True)
class TransitionRate:
    """Les taux d'une categorie pour une annee, et son etat d'entretien.

    `repurposing` vaut None pour l'infrastructure, qui n'a pas ce canal dans
    le classeur. C'est different de 0 : le canal n'existe pas.
    """

    state: Condition
    maintenance: float | None
    demolition: float | None
    repurposing: float | None = None
    repurposing_waste_rate: float = DEFAULT_REPURPOSING_WASTE_RATE
    repurposing_channel: bool = True

    @classmethod
    def diagnostic(
        cls, state: Condition, *, with_repurposing: bool = True
    ) -> TransitionRate:
        """Les taux d'un diagnostic de l'existant, sans projet d'amenagement.

        Decision du 8 novembre 2026 : rien n'est demoli ni reconverti, le parc
        est integralement maintenu. Le flux annuel qui en resulte est le
        renouvellement courant du stock, et non l'effet d'un projet.
        """
        return cls(
            state=state,
            maintenance=1.0,
            demolition=0.0,
            repurposing=0.0 if with_repurposing else None,
            repurposing_channel=with_repurposing,
        )

    @property
    def missing_rate(self) -> tuple[str, ...]:
        """Les canaux dont le taux est inconnu. Vide si tout est renseigne."""
        missing = []
        if self.maintenance is None:
            missing.append("maintenance")
        if self.demolition is None:
            missing.append("demolition")
        if self.repurposing_channel and self.repurposing is None:
            missing.append("reconversion")
        return tuple(missing)

    @property
    def subtotal(self) -> float | None:
        """None si un taux est inconnu : un total partiel n'est pas un total."""
        if self.missing_rate:
            return None
        return self.maintenance + self.demolition + (self.repurposing or 0.0)

    @property
    def is_diagnostic(self) -> bool:
        if self.missing_rate:
            return False
        return (
            abs(self.maintenance - 1.0) < TOLERANCE
            and abs(self.demolition) < TOLERANCE
            and abs(self.repurposing or 0.0) < TOLERANCE
        )


def _number(value: Value | None) -> float | None:
    if value is None or value.status is Status.UNKNOWN:
        return None
    return value.number


def rate_from_inputs(
    inputs,
    category: Category,
    profile: Profile,
    *,
    repurposing_waste_rate: float | None = None,
) -> TransitionRate:
    """Lit les taux d'une categorie dans un jeu d'entrees.

    `profile` est obligatoire. Une donnee inconnue rend le taux `None`, et
    l'annualisation refusera de calculer.

    Leve `UnknownCondition` si l'etat d'entretien n'est pas l'une des trois valeurs
    admises, et `MissingCondition` (une `KeyError`) s'il n'est pas renseigne du tout : c'est l'urbaniste
    qui le renseigne, et il n'a pas de valeur par defaut.
    """
    if not isinstance(profile, Profile):
        raise ValueError(
            f"profil inconnu : {profile!r}. Le profil doit etre explicite."
        )
    rows = ROWS_BY_CATEGORY[category]

    def read(row: int) -> float | None:
        value = inputs.value(row)
        if value is None:
            return None
        return _number(value)

    raw_state = read(rows.state)
    if raw_state is None:
        raise MissingCondition(
            f"etat d'entretien non renseigne pour {french(category)} "
            f"(entree n° {rows.state}) : c'est l'urbaniste qui le renseigne, "
            "il n'a pas de valeur par defaut"
        )

    if repurposing_waste_rate is None:
        lu = read(REPURPOSING_WASTE_RATE_ROW)
        repurposing_waste_rate = (
            DEFAULT_REPURPOSING_WASTE_RATE if lu is None else lu
        )

    return TransitionRate(
        state=condition_from_number(raw_state),
        maintenance=read(rows.maintenance),
        demolition=read(rows.demolition),
        repurposing=(
            None if rows.repurposing is None else read(rows.repurposing)
        ),
        repurposing_waste_rate=repurposing_waste_rate,
        repurposing_channel=rows.repurposing is not None,
    )



@dataclass(frozen=True, slots=True)
class TransitionResult:
    stock_initial_t: float | None
    lifetime_years: float | None
    regime: Regime
    rate: TransitionRate | None
    annual_flow_t: float | None
    remaining_stock_t: float | None
    maintenance_share_t: float | None
    repurposing_share_t: float | None
    demolition_share_t: float | None
    anomalies: tuple[TransitionAnomaly, ...] = ()
    explanations: tuple[str, ...] = ()

    @property
    def closed_balance(self) -> bool | None:
        """Flux + restant doit redonner le stock initial."""
        if (
            self.stock_initial_t is None
            or self.annual_flow_t is None
            or self.remaining_stock_t is None
        ):
            return None
        gap = self.stock_initial_t - (self.annual_flow_t + self.remaining_stock_t)
        return abs(gap) < 1e-6

    @property
    def renewal_rate(self) -> float | None:
        """La fraction du stock qui sort dans l'annee."""
        if self.annual_flow_t is None or not self.stock_initial_t:
            return None
        return self.annual_flow_t / self.stock_initial_t


def annualize(
    stock_t: float | None,
    lifetime_years: float | None,
    rate: TransitionRate | None,
    regime: Regime,
) -> TransitionResult:
    """Transforme un stock en flux annuel sortant et en stock restant.

    `regime` et `rate` sont obligatoires et sans valeur par defaut. En regime
    `NO_TRANSITION`, `rate` peut etre None : seule la duree de vie compte,
    et c'est ainsi que le classeur traite les rails.
    """
    anomalies: list[TransitionAnomaly] = []
    explanations: list[str] = []

    if stock_t is None:
        anomalies.append(TransitionAnomaly.MISSING_STOCK)
        explanations.append(
            "stock non renseigne : flux annuel non calculable. Un stock absent "
            "n'est pas un stock nul."
        )
    elif stock_t < 0:
        anomalies.append(TransitionAnomaly.NEGATIVE_STOCK)
        explanations.append("stock negatif : valeur conservee et signalee")

    if lifetime_years is None:
        anomalies.append(TransitionAnomaly.MISSING_LIFETIME)
        explanations.append(
            "duree de vie non renseignee : annualisation non calculable"
        )
    elif lifetime_years <= 0:
        anomalies.append(TransitionAnomaly.INVALID_LIFETIME)
        explanations.append(
            f"duree de vie de {lifetime_years} ans : l'annualisation serait "
            "une division par zero ou par un nombre negatif. Resultat non "
            "calculable, et surtout pas zero."
        )

    # --- regime sans transition : le classeur pour les rails ---
    if regime is Regime.NO_TRANSITION:
        explanations.append(
            "regime sans transition : annualisation par 1/duree de vie, sans "
            "taux de maintenance, sans etat d'entretien et sans canal de "
            "demolition. C'est le traitement des rails dans le classeur."
        )
        computable = (
            stock_t is not None
            and lifetime_years is not None
            and lifetime_years > 0
        )
        flows = stock_t / lifetime_years if computable else None
        remaining = stock_t * (1 - 1 / lifetime_years) if computable else None
        return TransitionResult(
            stock_initial_t=stock_t,
            lifetime_years=lifetime_years,
            regime=regime,
            rate=rate,
            annual_flow_t=flows,
            remaining_stock_t=remaining,
            maintenance_share_t=flows,
            repurposing_share_t=None,
            demolition_share_t=None,
            anomalies=tuple(anomalies),
            explanations=tuple(explanations),
        )

    # --- regime complet ---
    #
    # Aucun taux du tout, ce qui n'est pas la meme chose que des taux dont
    # certains sont inconnus. Cela arrive quand les entrees ne permettent meme
    # pas de CONSTRUIRE le jeu de taux : etat d'entretien absent, lignes de
    # transition non renseignees. C'etait une exception jusqu'au 9 novembre
    # 2026, et le cas d'essai « tout inconnu » a montre ce que cela donnait --
    # un plantage. Un urbaniste qui ouvre l'application sans rien remplir doit
    # lire « non calculable », pas une trace d'erreur.
    if rate is None:
        anomalies.append(TransitionAnomaly.MISSING_RATES)
        explanations.append(
            "aucun taux de transition n'a pu etre construit : les entrees ne "
            "renseignent ni l'etat d'entretien ni les parts de maintenance, de "
            "reconversion et de demolition. L'annualisation est non "
            "calculable, et surtout pas nulle."
        )
        return TransitionResult(
            stock_initial_t=stock_t,
            lifetime_years=lifetime_years,
            regime=regime,
            rate=None,
            annual_flow_t=None,
            remaining_stock_t=None,
            maintenance_share_t=None,
            repurposing_share_t=None,
            demolition_share_t=None,
            anomalies=tuple(anomalies),
            explanations=tuple(explanations),
        )

    if rate.missing_rate:
        anomalies.append(TransitionAnomaly.MISSING_RATE)
        explanations.append(
            "taux inconnus pour les canaux suivants : "
            + ", ".join(rate.missing_rate)
            + ". Un taux inconnu n'est pas un taux nul : l'annualisation est "
            "non calculable. Dans le classeur ces cellules portent un zero, "
            "mais rien ne documente ce zero."
        )
        return TransitionResult(
            stock_initial_t=stock_t,
            lifetime_years=lifetime_years,
            regime=regime,
            rate=rate,
            annual_flow_t=None,
            remaining_stock_t=None,
            maintenance_share_t=None,
            repurposing_share_t=None,
            demolition_share_t=None,
            anomalies=tuple(anomalies),
            explanations=tuple(explanations),
        )

    for name, value in (
        ("maintenance", rate.maintenance),
        ("demolition", rate.demolition),
        ("reconversion", rate.repurposing),
        ("dechet de reconversion", rate.repurposing_waste_rate),
    ):
        if value is None:
            continue
        if not (0.0 - TOLERANCE <= value <= 1.0 + TOLERANCE):
            anomalies.append(TransitionAnomaly.RATE_OUTSIDE_INTERVAL)
            explanations.append(
                f"taux de {name} de {value} hors de l'intervalle [0 ; 1] : "
                "valeur conservee et signalee, jamais plafonnee"
            )

    if (
        rate.subtotal is not None
        and abs(rate.subtotal - 1.0) > RATE_SUM_TOLERANCE
    ):
        anomalies.append(TransitionAnomaly.RATES_DO_NOT_SUM_TO_ONE)
        explanations.append(
            f"maintenance, reconversion et demolition somment a {rate.subtotal} "
            "et non a 1 : une part du parc n'a pas de devenir, ou en a deux. "
            "Incoherence signalee, sans correction."
        )

    computable = (
        stock_t is not None
        and lifetime_years is not None
        and lifetime_years > 0
    )

    if not computable:
        return TransitionResult(
            stock_initial_t=stock_t,
            lifetime_years=lifetime_years,
            regime=regime,
            rate=rate,
            annual_flow_t=None,
            remaining_stock_t=None,
            maintenance_share_t=None,
            repurposing_share_t=None,
            demolition_share_t=None,
            anomalies=tuple(anomalies),
            explanations=tuple(explanations),
        )

    renewal = 1 / (lifetime_years * rate.state.value)
    if renewal > 1 + TOLERANCE:
        anomalies.append(TransitionAnomaly.RENEWAL_ABOVE_STOCK)
        explanations.append(
            f"le renouvellement annuel vaut {renewal:.3f} du stock : "
            "la duree de vie corrigee par l'etat d'entretien est inferieure a "
            "un an, et le stock restant devient negatif. Signale sans correction."
        )

    repurposing = rate.repurposing or 0.0

    maintenance_share = rate.maintenance * renewal * stock_t
    repurposing_share = (
        repurposing * rate.repurposing_waste_rate * stock_t
    )
    demolition_share = rate.demolition * stock_t

    flows = maintenance_share + repurposing_share + demolition_share
    remaining = rate.maintenance * (1 - renewal) * stock_t + repurposing * (
        1 - rate.repurposing_waste_rate
    ) * stock_t

    explanations.append(
        f"etat d'entretien {rate.state.name.lower()} ({rate.state.value}) : la "
        f"duree de vie effective vaut {lifetime_years * rate.state.value:g} ans "
        f"au lieu de {lifetime_years:g}"
    )
    if rate.is_diagnostic:
        explanations.append(
            "taux de diagnostic : parc integralement maintenu, rien de "
            "reconverti ni de demoli. Le flux annuel est le renouvellement "
            "courant du stock, et non l'effet d'un projet d'amenagement."
        )
    if rate.demolition and rate.demolition > TOLERANCE:
        explanations.append(
            f"{rate.demolition:.1%} du parc est demoli : cette part quitte "
            "entierement le quartier dans l'annee et ne laisse aucun stock"
        )

    return TransitionResult(
        stock_initial_t=stock_t,
        lifetime_years=lifetime_years,
        regime=regime,
        rate=rate,
        annual_flow_t=flows,
        remaining_stock_t=remaining,
        maintenance_share_t=maintenance_share,
        repurposing_share_t=repurposing_share,
        demolition_share_t=demolition_share,
        anomalies=tuple(anomalies),
        explanations=tuple(explanations),
    )
