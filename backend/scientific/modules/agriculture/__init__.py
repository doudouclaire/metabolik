"""Module agricole : production vegetale et elevage.

Le sous-module vegetal est opérationnel. Le sous-module animal calcule les
flux a partir des effectifs presents, avec des parametres sources mais non
encore valides par l'utilisatrice.
"""

from .crops import *  # noqa: F401,F403
from .crops import (  # noqa: F401
    CropAnomaly,
    Crop,
    PRODUCTION_DESTINATION,
    IRRIGATION_T_PER_HA_IRRIGATED,
    DEFAULT_PARAMETERS,
    CropParameters,
    CropResult,
    CropsResult,
    CropsInput,
    HARVEST_WASTE_RATE,
    compute_crop_production,
)

from .livestock import (  # noqa: F401
    LivestockAnomaly,
    WaterFootprint,
    LivestockType,
    DEFAULT_PARAMETERS as DEFAULT_LIVESTOCK_PARAMETERS,
    LivestockTypeParameters,
    LivestockResult,
    LivestockTypeResult,
    LivestockInput,
    compute_livestock_production,
)

# --- la parcelle agricole, vue d'ensemble --------------------------------
#
# Elle marche comme l'industrie, suivant la specification de l'utilisatrice du
# 9 novembre 2026 : l'urbaniste indique s'il y a de l'agriculture sur la
# parcelle, et si oui il saisit ce qui est pertinent -- surface de cereales,
# nombre de bovins. Sinon c'est zero.
#
# Un ZERO DECLARE vaut « pas d'agriculture ici », et le bilan se calcule et
# rend zero. Une ABSENCE de declaration rend le bilan non calculable, et ne
# vaut pas zero. C'est la meme regle que partout ailleurs dans le moteur, et
# elle vaut culture par culture et filiere par filiere : une culture omise ne
# se devine pas.

from dataclasses import dataclass as _dataclass
from enum import Enum

from ...values import Status, Value, explicit_zero


class AgricultureAnomaly(str, Enum):
    """Ce qui cloche a l'echelle de la parcelle, cultures et elevage reunis."""

    MISSING_LOCAL_SHARE = "missing_local_share"
    LOCAL_SHARE_OUTSIDE_BOUNDS = "local_share_outside_bounds"
    LOCAL_SHARE_ABOVE_HARVEST = "local_share_above_harvest"


@_dataclass(frozen=True, slots=True)
class AgricultureInput:
    """Ce que l'urbaniste saisit pour la parcelle agricole.

    `feed_share_from_plot` est la part de l'aliment du
    betail qui vient des cultures du quartier, entre 0 et 1. Decision S46 (b)
    de l'utilisatrice, 9 novembre 2026 : dans un vrai bourg, les cereales du
    coin nourrissent souvent les betes du coin, et cette matiere ne franchit
    alors jamais la limite du quartier. La compter en sortie des cultures PUIS
    en entree de l'elevage gonflerait le bilan des deux cotes.

    Elle est OBLIGATOIRE des qu'il y a a la fois des cultures et de l'elevage
    sur la parcelle. Sans elle, on ne sait pas, et on ne suppose pas.
    """

    crops: CropsInput | None = None
    livestock: LivestockInput | None = None
    feed_share_from_plot: Value | None = None

    @property
    def filled(self) -> bool:
        """Y a-t-il quelque chose de saisi, fut-ce des zeros ?"""
        return self.crops is not None or self.livestock is not None

    @classmethod
    def none_declared(cls, justification: str) -> "AgricultureInput":
        """La reponse « non » a la question de l'interface.

        Ce n'est PAS la meme chose qu'une absence de saisie. Ici l'urbaniste a
        declare qu'il n'y a ni culture ni elevage sur la parcelle : chaque
        culture et chaque filiere porte un zero explicite, et le bilan se
        calcule et rend zero. Sans saisie du tout, il resterait non calculable.
        """

        return cls(
            crops=CropsInput(
                areas={
                    crop: explicit_zero(justification, unit="ha")
                    for crop in Crop
                },
                irrigated_area=explicit_zero(justification, unit="ha"),
            ),
            livestock=LivestockInput(
                headcounts={
                    stream: explicit_zero(justification, unit="tetes")
                    for stream in LivestockType
                }
            ),
        )


@_dataclass(frozen=True, slots=True)
class AgricultureResult:
    """Les deux volets de la parcelle, et ce qui circule entre eux."""

    crops: CropsResult | None = None
    livestock: LivestockResult | None = None
    local_feed_share: float | None = None
    anomalies: tuple[AgricultureAnomaly, ...] = ()

    @property
    def is_filled(self) -> bool:
        return self.crops is not None or self.livestock is not None

    @property
    def total_feed_raw_mass_t(self) -> float | None:
        """Tout l'aliment du betail, en masse brute, filieres reunies."""
        if self.livestock is None:
            return None
        total = 0.0
        for stream in self.livestock.streams:
            mass = stream.imported_feed_raw_mass_t
            if mass is None:
                return None
            total += mass
        return total

    @property
    def requested_internal_flow_t(self) -> float | None:
        """Ce que la part saisie demande, avant tout plafonnement."""
        if self.crops is None or self.livestock is None:
            return 0.0
        if self.local_feed_share is None:
            return None
        total = self.total_feed_raw_mass_t
        if total is None:
            return None
        return total * self.local_feed_share

    @property
    def internal_flow_crops_to_livestock_t(self) -> float | None:
        """L'aliment qui vient reellement des cultures du quartier.

        Vaut zero quand il manque l'un des deux volets : sans cultures il n'y
        a rien a transferer, sans elevage il n'y a personne a nourrir. Vaut
        None quand les deux sont la mais que la part n'est pas renseignee :
        on ne sait pas, et on ne suppose pas.

        Il est PLAFONNE par la recolte disponible : une parcelle ne peut pas
        ceder plus de cereales qu'elle n'en recolte. Quand le plafond mord,
        l'anomalie LOCAL_SHARE_ABOVE_HARVEST le signale, et le flux
        retenu est le plafond -- sans quoi le bilan cesserait de boucler.
        """
        requested = self.requested_internal_flow_t
        if requested is None:
            return None
        cap = self.available_harvest_t
        if cap is None:
            return requested
        return min(requested, cap)

    @property
    def imported_feed_t(self) -> float | None:
        """L'aliment qui vient reellement de l'exterieur du quartier."""
        total = self.total_feed_raw_mass_t
        internal = self.internal_flow_crops_to_livestock_t
        if total is None or internal is None:
            return None
        return total - internal

    @property
    def available_harvest_t(self) -> float | None:
        """La recolte qui peut nourrir du betail. Plafonne le flux interne.

        Seules les CEREALES sont comptees : les bovins ne mangent pas de
        fruits et legumes, et inclure le maraichage surestimerait la capacite
        de la parcelle a nourrir son troupeau.

        C'est la recolte NETTE, pertes deduites : ce qui est perdu au champ ne
        nourrit personne.

        Le plafond est volontairement conservateur : le modele n'a qu'un
        rendement cerealier, celui du grain, alors qu'un hectare de mais
        ensilage produit plusieurs fois cette masse. La capacite reelle d'une
        parcelle a nourrir son troupeau est donc sous-estimee ici.
        """
        if self.crops is None:
            return None
        total = 0.0
        for crop in self.crops.crops:
            if crop.crop is not Crop.CEREALS:
                continue
            if crop.production_t is None or crop.waste_t is None:
                return None
            total += crop.production_t - crop.waste_t
        return total

    @property
    def explanations(self) -> tuple[str, ...]:
        pieces: list[str] = []
        if self.crops is not None:
            pieces.extend(self.crops.explanations)
        if self.livestock is not None:
            pieces.extend(self.livestock.explanations)
        if not pieces:
            pieces.append(
                "aucune agriculture saisie sur la parcelle : ni les cultures "
                "ni l'elevage ne sont calcules. Une absence de saisie n'est "
                "pas une absence d'agriculture declaree"
            )
        return tuple(pieces)


def compute_agriculture(input_data: AgricultureInput) -> AgricultureResult:
    """Calcule les deux volets, en ne calculant que ce qui est saisi.

    Les batiments agricoles ne sont pas ici : depuis S80, ils font partie du
    module des batiments, comme les batiments industriels.
    """
    crops = (
        compute_crop_production(input_data.crops)
        if input_data.crops is not None
        else None
    )
    livestock = (
        compute_livestock_production(input_data.livestock)
        if input_data.livestock is not None
        else None
    )

    anomalies: list[AgricultureAnomaly] = []
    share: float | None = None
    share_value = input_data.feed_share_from_plot
    if share_value is not None and share_value.status is not Status.UNKNOWN:
        share = share_value.number
        if share is not None and not 0.0 <= share <= 1.0:
            anomalies.append(AgricultureAnomaly.LOCAL_SHARE_OUTSIDE_BOUNDS)
            share = None

    # La part n'est exigee que s'il y a reellement des cultures ET un elevage.
    # Une parcelle declaree vide (zeros explicites partout) n'a rien a
    # partager : l'exiger donnerait une fausse alerte. Une quantite inconnue,
    # elle, laisse la question ouverte, et l'alerte demeure.
    def _present(total):
        return total is None or total > 0

    headcounts = (
        None if livestock is None
        else (None if any(f.present_headcount is None for f in livestock.streams)
              else sum(f.present_headcount for f in livestock.streams))
    )
    both = (
        crops is not None and livestock is not None
        and _present(crops.total_production_t) and _present(headcounts)
    )
    if both and share is None:
        anomalies.append(AgricultureAnomaly.MISSING_LOCAL_SHARE)

    result = AgricultureResult(
        crops=crops,
        livestock=livestock,
        local_feed_share=share,
        anomalies=tuple(anomalies),
    )

    # La parcelle ne peut pas fournir plus d'aliment qu'elle ne recolte.
    #
    # Le controle est VOLONTAIREMENT conservateur : le modele n'a qu'un
    # rendement cerealier, celui du grain, alors qu'un hectare de mais
    # ensilage produit plusieurs fois cette masse. La borne sous-estime donc
    # la capacite reelle de la parcelle, et l'anomalie est un avertissement,
    # non une erreur bloquante.
    internal = result.requested_internal_flow_t
    harvest = result.available_harvest_t
    if internal is not None and harvest is not None and internal > harvest:
        anomalies.append(
            AgricultureAnomaly.LOCAL_SHARE_ABOVE_HARVEST
        )
        result = AgricultureResult(
            crops=crops,
            livestock=livestock,
            local_feed_share=share,
            anomalies=tuple(anomalies),
        )
    return result
