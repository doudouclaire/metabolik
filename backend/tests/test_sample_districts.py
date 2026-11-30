"""La campagne des quartiers d'essai : le modele tient-il partout ?

Decisions S39 a S43 de l'utilisatrice, 9 novembre 2026. Son exigence, dans
ses mots : « je veux surtout verifier que le modele tienne quel que soit le
quartier analyse avec input = output pour le sankey ».

Huit profils, cinq plausibles et trois degeneres, et quatre invariantes
verifiees sur chacun :

    1. le bouclage         entrees = sorties, les postes residuels compris
    2. la conservation     flux annuel + stock restant = stock, paire par paire
    3. l'agregation        le total egale la somme de ses sources
    4. la discipline       inconnu n'est jamais zero, et zero n'est jamais
                           inconnu

La quatrieme est celle qui compte le plus, et c'est elle qui a fait tomber un
defaut reel : avant le 9 novembre 2026, un quartier entierement inconnu
faisait LEVER UNE EXCEPTION au moteur au lieu de lui faire repondre « non
calculable ».
"""

from __future__ import annotations

import pytest

from backend.scientific import balance
from backend.scientific.aggregation import (
    PAIRS,
    aggregate_annual_flows,
    aggregate_stocks,
    state_from_inputs,
)
from backend.scientific.profiles import Profile
from backend.scientific.values import Status
from backend.scientific.sample_districts import (
    RURAL_TOWN,
    CHARACTERISTICS_ROWS,
    PLAUSIBLE,
    ALL,
    ALL_UNKNOWN,
    ALL_EXPLICIT_ZERO,
    SINGLE_BUILDING,
    shared_parameters,
)

TOLERANCE = 1e-6


@pytest.fixture(scope="module")
def shared():
    return shared_parameters()


def _compute(district, shared):
    inputs = district.inputs(shared)
    state = state_from_inputs(
        inputs,
        Profile.V1,
        reference_ratios=True,
    )
    stocks = aggregate_stocks(state)
    flows = aggregate_annual_flows(state, inputs, stocks)
    return inputs, state, stocks, flows


@pytest.fixture(scope="module")
def calculations(shared):
    """Les huit quartiers calcules une fois pour toutes."""
    return {q.name: (q,) + _compute(q, shared) for q in ALL}


# ==========================================================================
# 0. Le moteur ne doit jamais planter
# ==========================================================================


class TestNoDistrictDoesPlantEngine:
    @pytest.mark.parametrize("district", ALL, ids=lambda q: q.name)
    def test_calculation_leads_always(self, district, shared):
        """Meme sur une saisie vide, meme sur un quartier impossible.

        Un refus de calculer est une reponse ; une exception n'en est pas une.
        """
        _compute(district, shared)


# ==========================================================================
# 1. Le bouclage : ce qui entre sort
# ==========================================================================


class TestClosedSankey:
    @pytest.mark.parametrize("district", PLAUSIBLE, ids=lambda q: q.name)
    def test_both_biological_balances_close(self, district, calculations):
        _, _, state, _, _ = calculations[district.name]
        for b in balance.state_balances(state):
            assert b.closed is True, b.process
            assert b.inputs_t == pytest.approx(
                b.outputs_t + b.residue_t, abs=TOLERANCE
            )

    @pytest.mark.parametrize("district", PLAUSIBLE, ids=lambda q: q.name)
    def test_residual_items_carry_names(self, district, calculations):
        _, _, state, _, _ = calculations[district.name]
        names = {b.residual_node for b in balance.state_balances(state)}
        assert names == {
            "processus-biologiques-cultures",
            "processus-biologiques-elevages",
        }

    def test_single_rural_town_with_not_zero_residues(self, calculations):
        """Les quatre autres declarent n'avoir aucune agriculture."""
        for district in PLAUSIBLE:
            _, _, state, _, _ = calculations[district.name]
            residues = [b.residue_t for b in balance.state_balances(state)]
            if district is RURAL_TOWN:
                assert all(r > 0 for r in residues)
            else:
                assert all(r == pytest.approx(0.0) for r in residues)

    def test_closed_rural_town_to_detail(self, calculations):
        """Le profil demande par l'utilisatrice, terme par terme."""
        _, _, state, _, _ = calculations[RURAL_TOWN.name]
        crops, livestock = balance.state_balances(state)

        assert crops.inputs_t == pytest.approx(15_228.80)
        assert crops.outputs_t == pytest.approx(1_501.20)
        assert crops.residue_t == pytest.approx(13_727.60)

        assert livestock.inputs_t == pytest.approx(5_568.72, abs=0.01)
        assert livestock.outputs_t == pytest.approx(107.25)
        assert livestock.residue_t == pytest.approx(5_461.47, abs=0.01)

        # la moitie de l'aliment vient des cultures du bourg
        agri = state.agriculture
        assert agri.local_feed_share == pytest.approx(0.5)
        assert agri.internal_flow_crops_to_livestock_t == pytest.approx(
            776.86, abs=0.01
        )


# ==========================================================================
# 2. La conservation : flux + restant = stock
# ==========================================================================


class TestConservationHoldsPairByPair:
    @pytest.mark.parametrize("district", PLAUSIBLE, ids=lambda q: q.name)
    def test_each_pair_keeps_mass(self, district, calculations):
        """L'invariante la plus simple, et la plus severe."""
        _, _, _, stocks, flows = calculations[district.name]
        verified = 0
        for aggregated in flows.flows:
            if not aggregated.selected:
                continue
            if aggregated.annual_flow_t is None or aggregated.remaining_stock_t is None:
                continue
            pair = next(
                (p for p in PAIRS if p.key == aggregated.key), None
            )
            if pair is None:
                continue
            try:
                stock = stocks.stock(pair.stock).value_t
            except KeyError:
                continue
            if stock is None:
                continue
            assert aggregated.annual_flow_t + aggregated.remaining_stock_t == (
                pytest.approx(stock, abs=TOLERANCE)
            ), f"{district.name} / {aggregated.key}"
            verified += 1
        assert verified >= 10, (
            f"{district.name} : seulement {verified} paires verifiees"
        )


# ==========================================================================
# 3. L'agregation : le total egale la somme de ses sources
# ==========================================================================


class TestTotalEqualsSourcesSum:
    @pytest.mark.parametrize("district", PLAUSIBLE, ids=lambda q: q.name)
    def test_total_stock(self, district, calculations):
        _, _, _, stocks, _ = calculations[district.name]
        subtotal = sum(
            aggregated.value_t
            for aggregated in stocks.stocks
            if aggregated.selected and aggregated.value_t is not None
        )
        assert stocks.total_t == pytest.approx(subtotal, abs=TOLERANCE)

    @pytest.mark.parametrize("district", PLAUSIBLE, ids=lambda q: q.name)
    def test_total_flow(self, district, calculations):
        _, _, _, _, flows = calculations[district.name]
        subtotal = sum(
            aggregated.annual_flow_t
            for aggregated in flows.flows
            if aggregated.selected and aggregated.annual_flow_t is not None
        )
        assert flows.total_t == pytest.approx(subtotal, abs=TOLERANCE)


# ==========================================================================
# 4. La discipline des statuts : la regle fondatrice du projet
# ==========================================================================


class TestUnknownNIsZeroNever:
    def test_unknown_entirely_district_refuses_compute(self, calculations):
        """Et ne rend surtout pas zero."""
        _, _, _, stocks, flows = calculations[ALL_UNKNOWN.name]
        assert stocks.total_t is None
        assert flows.total_t is None

    def test_engine_more_plant(self, calculations):
        """Defaut reel trouve par ce cas d'essai le 9 novembre 2026.

        `annualize` levait une ValueError quand aucun taux de transition
        n'etait constructible. Un urbaniste qui ouvre l'application sans rien
        remplir aurait lu une trace d'erreur.
        """
        _, _, state, _, _ = calculations[ALL_UNKNOWN.name]
        assert state is not None

    def test_inputs_are_unknown_good_and_not_missing(self, calculations):
        district, inputs, _, _, _ = calculations[ALL_UNKNOWN.name]
        for row in CHARACTERISTICS_ROWS:
            value = inputs.value(row)
            assert value is not None, f"ligne {row} absente du jeu"
            assert value.status is Status.UNKNOWN
            assert value.number is None


class TestExplicitZeroNIsUnknownNever:
    def test_computed_bare_plot_and_returns_zero(self, calculations):
        """L'inverse exact du cas precedent."""
        _, _, _, stocks, flows = calculations[ALL_EXPLICIT_ZERO.name]
        assert stocks.total_t == pytest.approx(0.0)
        assert flows.total_t == pytest.approx(0.0)

    def test_balances_close_with_zero(self, calculations):
        _, _, state, _, _ = calculations[ALL_EXPLICIT_ZERO.name]
        for b in balance.state_balances(state):
            assert b.residue_t == pytest.approx(0.0)
            assert b.closed is True
            assert b.residue_edge is None

    def test_inputs_are_explicit_zeros(self, calculations):
        _, inputs, _, _, _ = calculations[ALL_EXPLICIT_ZERO.name]
        zeros = [
            row
            for row in CHARACTERISTICS_ROWS
            if inputs.value(row).status is Status.EXPLICIT_ZERO
        ]
        # tout sauf les quatre etats d'entretien, qui valent 1
        assert len(zeros) == len(CHARACTERISTICS_ROWS) - 4


class TestSingleBuilding:
    def test_computed_without_division_by_zero(self, calculations):
        """120 m2 de pavillon en meuliere, et rien d'autre au monde."""
        _, _, _, stocks, flows = calculations[SINGLE_BUILDING.name]
        assert stocks.total_t is not None
        assert stocks.total_t > 0
        assert flows.total_t is not None

    def test_stock_is_house_in_millstone(self, calculations):
        """120 m2 : 157,1 t de pierre, 5,4 t de tuiles, 3,3 de bois (S89), 1,8 de verre."""
        _, _, _, stocks, _ = calculations[SINGLE_BUILDING.name]
        assert stocks.total_t == pytest.approx(167.59, abs=0.01)

    def test_biological_balances_close_with_zero(self, calculations):
        _, _, state, _, _ = calculations[SINGLE_BUILDING.name]
        for b in balance.state_balances(state):
            assert b.closed is True


# ==========================================================================
# 5. Les profils sont bien differents les uns des autres
# ==========================================================================


class TestProfilesAreContrasts:
    def test_each_with_neighbouring_first_different_material(
        self, calculations
    ):
        """Si deux profils donnaient la meme chose, l'un serait inutile."""
        first = {}
        for district in PLAUSIBLE:
            _, _, _, stocks, _ = calculations[district.name]
            by_material = {}
            for aggregated in stocks.stocks:
                if aggregated.selected and aggregated.value_t:
                    key = aggregated.source.material.value
                    by_material[key] = by_material.get(key, 0.0) + aggregated.value_t
            first[district.name] = max(by_material, key=by_material.get)
        assert first[SUBURB := "faubourg_ancien_brique"] == "terracotta"
        assert first["centre_haussmannien"] == "limestone"
        assert first["bourg_rural"] == "millstone"
        # au moins trois matieres dominantes differentes sur cinq profils
        assert len(set(first.values())) >= 3

    def test_intensities_go_in_good_direction(self, calculations):
        """L'industriel est plus lourd que le faubourg, l'haussmannien le plus leger."""
        intensities = {}
        for district in PLAUSIBLE:
            _, inputs, state, _, _ = calculations[district.name]
            floor = sum(
                inputs.value(row).number or 0.0
                for row in (300, 301, 302, 303)  # surfaces par usage (S74)
            )
            # la masse des seuls batiments saisis en surface de plancher : le
            # hangar agricole, saisi en surface au sol, n'y entre pas (S80)
            mass = state.buildings.floor_buildings_total_t
            if floor <= 0 or mass is None:
                continue
            intensities[district.name] = mass / floor
        assert intensities["zone_d_activite"] > intensities["faubourg_ancien_brique"]
        # depuis S78, la brique porte le beton RASMI de la maconnerie : le
        # centre haussmannien, sans beton, devient le plus leger au m2
        assert intensities["centre_haussmannien"] == min(intensities.values())
        for name, intensity in intensities.items():
            assert 0.5 < intensity < 2.0, f"{name} : {intensity:.2f} t/m2"
