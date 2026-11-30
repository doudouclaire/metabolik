"""L'aliment produit sur la parcelle, decision S46 (b) du 9 novembre 2026.

Dans un vrai bourg, les cereales du coin nourrissent souvent les betes du
coin. Cette matiere ne franchit alors jamais la limite du quartier, et la
compter en sortie des cultures PUIS en entree de l'elevage gonflerait le
bilan des deux cotes.
"""

from __future__ import annotations

import pytest

from backend.scientific import balance
from backend.scientific.aggregation import DistrictState
from backend.scientific.modules.agriculture import (
    AgricultureAnomaly,
    AgricultureInput,
    compute_agriculture,
)
from backend.scientific.modules.agriculture.livestock import LivestockType, LivestockInput
from backend.scientific.modules.agriculture.crops import Crop, CropsInput
from backend.scientific.profiles import Profile
from backend.scientific.values import declared, unknown


def v(x, unit):
    return declared(x, unit=unit, source="quartier d'essai fictif")


def plot(share=None, cereals=180, fruit_vegetables=12, cattle=220, irrigated=8):
    """Le bourg rural, avec une part d'aliment local reglable."""
    return AgricultureInput(
        crops=CropsInput(
            areas={
                Crop.CEREALS: v(cereals, "ha"),
                Crop.FRUIT_VEGETABLES: v(fruit_vegetables, "ha"),
            },
            irrigated_area=v(irrigated, "ha"),
        ),
        livestock=LivestockInput(
            headcounts={
                stream: v(cattle if stream is LivestockType.BEEF_CATTLE else 0, "tetes")
                for stream in LivestockType
            }
        ),
        feed_share_from_plot=(
            None if share is None else v(share, "share")
        ),
    )


def balances(input_data):
    agri = compute_agriculture(input_data)
    state = DistrictState(profile=Profile.V1, agriculture=agri)
    return agri, balance.state_balances(state)


class TestShareIsRequiredWhenBothAre:
    def test_without_internal_flow_share_is_unknown(self):
        """On ne sait pas, et on ne suppose pas."""
        agri = compute_agriculture(plot(share=None))
        assert agri.internal_flow_crops_to_livestock_t is None
        assert AgricultureAnomaly.MISSING_LOCAL_SHARE in agri.anomalies

    def test_without_share_livestock_is_useless(self):
        """Rien a nourrir : le flux est nul, pas inconnu."""
        input_data = AgricultureInput(
            crops=plot().crops, livestock=None
        )
        agri = compute_agriculture(input_data)
        assert agri.internal_flow_crops_to_livestock_t == 0.0
        assert AgricultureAnomaly.MISSING_LOCAL_SHARE not in agri.anomalies

    def test_without_share_crops_is_useless(self):
        """Rien a ceder : le flux est nul, pas inconnu."""
        input_data = AgricultureInput(crops=None, livestock=plot().livestock)
        agri = compute_agriculture(input_data)
        assert agri.internal_flow_crops_to_livestock_t == 0.0

    def test_share_outside_zero_is_refused(self):
        agri = compute_agriculture(plot(share=1.4))
        assert AgricultureAnomaly.LOCAL_SHARE_OUTSIDE_BOUNDS in agri.anomalies
        assert agri.internal_flow_crops_to_livestock_t is None

    def test_unknown_share_equals_not_zero(self):
        input_data = AgricultureInput(
            crops=plot().crops,
            livestock=plot().livestock,
            feed_share_from_plot=unknown(unit="share"),
        )
        agri = compute_agriculture(input_data)
        assert agri.internal_flow_crops_to_livestock_t is None
        assert AgricultureAnomaly.MISSING_LOCAL_SHARE in agri.anomalies


class TestInternalFlowRelabelsWithoutNothingCreate:
    """L'invariante centrale : les totaux ne doivent pas bouger."""

    @pytest.mark.parametrize("share", [0.0, 0.25, 0.5, 0.81, 1.0])
    def test_totals_are_invariants(self, share):
        _, (crops, livestock) = balances(plot(share=share))
        assert crops.inputs_t == pytest.approx(15_228.80)
        assert crops.outputs_t == pytest.approx(1_501.20)
        assert crops.residue_t == pytest.approx(13_727.60)
        assert livestock.inputs_t == pytest.approx(5_568.72, abs=0.01)
        assert livestock.outputs_t == pytest.approx(107.25)

    @pytest.mark.parametrize("share", [0.0, 0.25, 0.5, 0.81, 1.0])
    def test_both_balances_close_always(self, share):
        _, (crops, livestock) = balances(plot(share=share))
        assert crops.closed is True
        assert livestock.closed is True

    def test_composition_but_changes(self):
        """C'est le but : savoir ce qui franchit la limite du quartier."""
        _, (excluding, _) = balances(plot(share=0.0))
        _, (including, _) = balances(plot(share=0.5))

        def exported(b):
            return sum(
                t.mass_t for t in b.outputs if "recolte exportee" in t.label
            )

        assert exported(excluding) == pytest.approx(1_486.188)
        assert exported(including) == pytest.approx(1_486.188 - 776.86, abs=0.01)
        assert any("cede a l'elevage" in t.label for t in including.outputs)
        assert not any("cede a l'elevage" in t.label for t in excluding.outputs)

    def test_imported_feed_decreases_as_much(self):
        _, (_, excluding) = balances(plot(share=0.0))
        _, (_, including) = balances(plot(share=0.5))

        def imported(b):
            return sum(
                t.mass_t for t in b.entries if "aliment importe" in t.label
            )

        assert imported(excluding) == pytest.approx(1_553.72, abs=0.01)
        assert imported(including) == pytest.approx(1_553.72 / 2, abs=0.01)
        assert any("recu des cultures" in t.label for t in including.entries)


class TestPlotCanYieldHarvestMore:
    def test_flow_is_capped_by_net_harvest(self):
        """180 ha a 7 t/ha moins 1 % de pertes = 1 247,4 t cedables."""
        agri = compute_agriculture(plot(share=1.0))
        assert agri.requested_internal_flow_t == pytest.approx(1_553.72, abs=0.01)
        assert agri.internal_flow_crops_to_livestock_t == pytest.approx(1_247.4)
        assert agri.available_harvest_t == pytest.approx(1_247.4)

    def test_cap_raises_anomaly(self):
        agri = compute_agriculture(plot(share=1.0))
        assert (
            AgricultureAnomaly.LOCAL_SHARE_ABOVE_HARVEST
            in agri.anomalies
        )

    def test_market_gardening_counts_not_in_cap(self):
        """Les bovins ne mangent pas de fruits et legumes."""
        much = compute_agriculture(plot(share=1.0, fruit_vegetables=500))
        assert much.available_harvest_t == pytest.approx(1_247.4)

    def test_closed_balance_same_when_under_cap(self):
        """C'est la raison du plafond : sans lui, le bouclage cassait."""
        _, (crops, livestock) = balances(plot(share=1.0))
        assert crops.closed is True
        assert livestock.closed is True
        assert crops.outputs_t == pytest.approx(1_501.20)

    def test_large_plot_can_all_provide(self):
        agri = compute_agriculture(plot(share=1.0, cereals=400))
        assert agri.internal_flow_crops_to_livestock_t == pytest.approx(
            agri.requested_internal_flow_t
        )
        assert (
            AgricultureAnomaly.LOCAL_SHARE_ABOVE_HARVEST
            not in agri.anomalies
        )


class TestDistrictWithoutAgriculture:
    def test_not_declared_closed_with_zero(self):
        agri = compute_agriculture(
            AgricultureInput.none_declared("quartier urbain, aucune parcelle agricole")
        )
        state = DistrictState(profile=Profile.V1, agriculture=agri)
        for b in balance.state_balances(state):
            assert b.residue_t == pytest.approx(0.0)
            assert b.closed is True
            assert b.residue_edge is None

    def test_not_computable_remainder_input_absence(self):
        """Ne pas repondre n'est pas repondre non."""
        state = DistrictState(profile=Profile.V1)
        for b in balance.state_balances(state):
            assert b.is_computable is False
