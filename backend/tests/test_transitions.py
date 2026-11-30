"""L'annualisation des stocks batis : taux de transition, regimes et refus.

La comparaison aux quarante-deux cellules du classeur d'origine (vingt et une
paires « flux annuel / stock restant ») se fait dans des tests a part,
non publies. Les stocks utilises ici sont ceux du moteur.
"""

from __future__ import annotations

import pytest

from backend.scientific.aggregation import compute_metabolism
from backend.scientific.inputs import load_reference_sets
from backend.scientific.profiles import Profile
from backend.scientific.transitions import (
    TransitionAnomaly,
    WORKBOOK_CATEGORIES,
    Category,
    Condition,
    UnknownCondition,
    REPURPOSING_WASTE_RATE_ROW,
    ROWS_BY_CATEGORY,
    Regime,
    DEFAULT_REPURPOSING_WASTE_RATE,
    TransitionRate,
    annualize,
    condition_from_number,
    rate_from_inputs,
)

PRECISION = dict(rel=1e-9)
DISTRICTS = ["noisy_champ", "republique"]


@pytest.fixture(scope="module")
def input_sets():
    return load_reference_sets()


@pytest.fixture(scope="module")
def engine_stocks(input_sets):
    """Les stocks agreges de chaque quartier, calcules par le moteur."""
    return {
        district: compute_metabolism(
            input_sets[district], Profile.V1, reference_ratios=True
        ).stocks
        for district in DISTRICTS
    }


def stock_of(engine_stocks, key: str, district: str) -> float:
    return engine_stocks[district].stock(key).value_t


# --------------------------------------------------------------------------


class TestRateTwoDistricts:
    @pytest.mark.parametrize("district", DISTRICTS)
    @pytest.mark.parametrize(
        "category", WORKBOOK_CATEGORIES, ids=lambda c: c.value
    )
    def test_rate_sum_with(self, input_sets, district, category):
        """La propriete qui fait que rien ne se perd ni ne se duplique.

        Les cinq zeros de Noisy Champ confirmes le 8 novembre 2026 comptent
        comme des zeros.
        """
        rate = rate_from_inputs(
            input_sets[district], category, Profile.V1
        )
        assert rate.subtotal == pytest.approx(1.0, abs=1e-9)

    @pytest.mark.parametrize("district", DISTRICTS)
    def test_repurposing_channel_infrastructure_na_no(self, input_sets, district):
        """None, et non zero : le canal n'existe pas dans le classeur."""
        rate = rate_from_inputs(
            input_sets[district], Category.INFRASTRUCTURE, Profile.V1
        )
        assert rate.repurposing is None
        assert rate.repurposing_channel is False
        assert rate.missing_rate == ()  # le canal absent n'est pas un manque
        assert ROWS_BY_CATEGORY[Category.INFRASTRUCTURE].repurposing is None

    def test_read_states_in_both_districts(self, input_sets):
        noisy, rep = input_sets["noisy_champ"], input_sets["republique"]
        P = Profile.V1
        assert (
            rate_from_inputs(noisy, Category.RESIDENTIAL, P).state
            is Condition.FAIR
        )
        assert (
            rate_from_inputs(rep, Category.RESIDENTIAL, P).state
            is Condition.GOOD
        )
        assert (
            rate_from_inputs(noisy, Category.INFRASTRUCTURE, P).state
            is Condition.FAIR
        )

    def test_republique_demolishes_industrial_whole(self, input_sets):
        """Un cas limite present dans les donnees de reference."""
        rate = rate_from_inputs(
            input_sets["republique"], Category.INDUSTRIAL, Profile.V1
        )
        assert rate.demolition == pytest.approx(1.0)
        assert rate.maintenance == pytest.approx(0.0)
        assert rate.subtotal == pytest.approx(1.0)

    @pytest.mark.parametrize("district", DISTRICTS)
    def test_repurposing_waste_rate_comes_workbook(
        self, input_sets, district
    ):
        rate = rate_from_inputs(
            input_sets[district], Category.RESIDENTIAL, Profile.V1
        )
        assert rate.repurposing_waste_rate == pytest.approx(0.2)
        assert input_sets[district].value(
            REPURPOSING_WASTE_RATE_ROW
        ).number == pytest.approx(DEFAULT_REPURPOSING_WASTE_RATE)


class TestConditionIsRequiredAndWithThreeValues:
    """Decision du 8 novembre : c'est l'urbaniste qui le renseigne."""

    def test_three_workbook_values(self):
        assert Condition.GOOD.value == 1.0
        assert Condition.FAIR.value == 0.9
        assert Condition.POOR.value == 0.8
        assert len(Condition) == 3

    @pytest.mark.parametrize(
        "number,expected_state",
        [(1.0, Condition.GOOD), (0.9, Condition.FAIR), (0.8, Condition.POOR)],
    )
    def test_reading_from_number(self, number, expected_state):
        assert condition_from_number(number) is expected_state

    def test_intermediate_value_is_refused(self):
        """0,85 n'est pas un etat : l'interface propose trois branches."""
        with pytest.raises(UnknownCondition):
            condition_from_number(0.85)

    def test_missing_state_raises_explicit_error(self, input_sets):
        """Pas de valeur par defaut : l'absence doit se voir."""
        inputs = input_sets["noisy_champ"]

        class InputsWithoutState:
            def value(self, row):
                if row == ROWS_BY_CATEGORY[Category.RESIDENTIAL].state:
                    return None
                return inputs.value(row)

        with pytest.raises(KeyError, match="urbaniste"):
            rate_from_inputs(
                InputsWithoutState(), Category.RESIDENTIAL, Profile.V1
            )

    def test_25_poor_accelerated_state_renewal_for_hundred(self):
        """1/(100 x 0,8) contre 1/(100 x 1) : le sens attendu."""
        good = annualize(
            10_000.0, 100.0, TransitionRate.diagnostic(Condition.GOOD),
            Regime.FULL,
        )
        poor = annualize(
            10_000.0, 100.0, TransitionRate.diagnostic(Condition.POOR),
            Regime.FULL,
        )
        assert good.annual_flow_t == pytest.approx(100.0)
        assert poor.annual_flow_t == pytest.approx(125.0)
        assert poor.annual_flow_t / good.annual_flow_t == pytest.approx(1.25)


class TestDiagnosticRate:
    """Decision du 8 novembre : rien de demoli ni de reconverti par defaut."""

    def test_fleet_is_maintained_fully(self):
        rate = TransitionRate.diagnostic(Condition.GOOD)
        assert rate.maintenance == 1.0
        assert rate.repurposing == 0.0
        assert rate.demolition == 0.0
        assert rate.subtotal == pytest.approx(1.0)
        assert rate.is_diagnostic is True

    def test_flow_is_single_current_renewal(self):
        r = annualize(
            10_000.0, 50.0, TransitionRate.diagnostic(Condition.GOOD),
            Regime.FULL,
        )
        assert r.annual_flow_t == pytest.approx(200.0)       # 10 000 / 50
        assert r.maintenance_share_t == pytest.approx(200.0)
        assert r.repurposing_share_t == pytest.approx(0.0)
        assert r.demolition_share_t == pytest.approx(0.0)
        assert r.remaining_stock_t == pytest.approx(9_800.0)
        assert any("renouvellement courant" in e for e in r.explanations)

    def test_for_missing_remainder_repurposing_channel_infrastructure(self):
        rate = TransitionRate.diagnostic(
            Condition.FAIR, with_repurposing=False
        )
        assert rate.repurposing is None
        assert rate.subtotal == pytest.approx(1.0)

    def test_noisy_champ_diagnostic_differs_real_rate(self, input_sets):
        """A Noisy Champ le commercial est reconverti a 1,3 % : non nul."""
        real = rate_from_inputs(
            input_sets["noisy_champ"],
            Category.COMMERCIAL_PUBLIC,
            Profile.V1,
        )
        assert real.is_diagnostic is False
        assert real.repurposing == pytest.approx(0.013)


class TestRepurposingWasteRateIsModifiable:
    """Decision du 8 novembre : 0,2 en V1, mais modifiable par categorie."""

    def test_default_value_is_workbook(self):
        assert DEFAULT_REPURPOSING_WASTE_RATE == 0.2
        assert (
            TransitionRate(
                state=Condition.GOOD, maintenance=1.0, demolition=0.0,
                repurposing=0.0,
            ).repurposing_waste_rate
            == 0.2
        )

    def test_own_rate_with_category_is_taken_in_counts(self):
        rate = TransitionRate(
            state=Condition.GOOD,
            maintenance=0.5,
            repurposing=0.5,
            demolition=0.0,
            repurposing_waste_rate=0.35,
        )
        r = annualize(10_000.0, 100.0, rate, Regime.FULL)
        # 0,5 x 1/100 x 10 000 + 0,5 x 0,35 x 10 000
        assert r.maintenance_share_t == pytest.approx(50.0)
        assert r.repurposing_share_t == pytest.approx(1_750.0)
        assert r.annual_flow_t == pytest.approx(1_800.0)
        assert r.closed_balance is True

    def test_substitution_from_input_set(self, input_sets):
        rate = rate_from_inputs(
            input_sets["noisy_champ"],
            Category.INDUSTRIAL,
            Profile.V1,
            repurposing_waste_rate=0.4,
        )
        assert rate.repurposing_waste_rate == pytest.approx(0.4)


class TestRails:
    """Decision du 8 novembre : alignes sur la formule complete en V1."""


    def test_figure_gap_with_noisy_champ(self, input_sets, engine_stocks):
        """7,236 t/an dans le classeur, 8,040 t/an aligne."""
        inputs = input_sets["noisy_champ"]
        stock = stock_of(engine_stocks, "rails", "noisy_champ")
        duration = inputs.value(38).number

        excel = annualize(stock, duration, None, Regime.NO_TRANSITION)
        v1 = annualize(
            stock,
            duration,
            rate_from_inputs(
                inputs, Category.INFRASTRUCTURE, Profile.V1
            ),
            Regime.FULL,
        )
        assert excel.annual_flow_t == pytest.approx(7.236, abs=1e-6)
        assert v1.annual_flow_t == pytest.approx(8.04, abs=1e-6)

    def test_without_demolition_na_transition_no_effect(self, input_sets, engine_stocks):
        """Le motif de l'alignement : un scenario laisserait les rails en place."""
        inputs = input_sets["noisy_champ"]
        stock = stock_of(engine_stocks, "rails", "noisy_champ")
        duration = inputs.value(38).number
        all_demolished = TransitionRate(
            state=Condition.FAIR,
            maintenance=0.0,
            repurposing=0.0,
            demolition=1.0,
        )

        exception = annualize(stock, duration, all_demolished, Regime.NO_TRANSITION)
        aligned = annualize(stock, duration, all_demolished, Regime.FULL)

        assert exception.annual_flow_t == pytest.approx(7.236, abs=1e-6)
        assert exception.remaining_stock_t == pytest.approx(354.564, abs=1e-6)
        # aligne : tout part, rien ne reste
        assert aligned.annual_flow_t == pytest.approx(stock)
        assert aligned.remaining_stock_t == pytest.approx(0.0)

    def test_regime_without_transition_na_not_rate_need(self):
        r = annualize(1_000.0, 50.0, None, Regime.NO_TRANSITION)
        assert r.annual_flow_t == pytest.approx(20.0)
        assert r.repurposing_share_t is None
        assert r.demolition_share_t is None
        assert any("sans transition" in e for e in r.explanations)


class TestDemolition:
    def test_demolished_entirely_fleet_leaves_no_stock(self):
        rate = TransitionRate(
            state=Condition.GOOD, maintenance=0.0, repurposing=0.0,
            demolition=1.0,
        )
        r = annualize(10_000.0, 100.0, rate, Regime.FULL)
        assert r.annual_flow_t == pytest.approx(10_000.0)
        assert r.remaining_stock_t == pytest.approx(0.0)
        assert r.demolition_share_t == pytest.approx(10_000.0)
        assert any("demoli" in e for e in r.explanations)

    def test_republique_real_case(self, input_sets, engine_stocks):
        """Tout l'industriel de Republique est demoli dans l'annee."""
        inputs = input_sets["republique"]
        r = annualize(
            stock_of(engine_stocks, "industrial:concrete", "republique"),
            inputs.value(26).number,
            rate_from_inputs(
                inputs, Category.INDUSTRIAL, Profile.V1
            ),
            Regime.FULL,
        )
        stock = stock_of(engine_stocks, "industrial:concrete", "republique")
        assert r.annual_flow_t == pytest.approx(stock, **PRECISION)
        assert r.remaining_stock_t == pytest.approx(0.0, abs=1e-9)


class TestRefusalCompute:
    def test_missing_stock_is_not_zero_stock(self):
        r = annualize(
            None, 100.0, TransitionRate.diagnostic(Condition.GOOD),
            Regime.FULL,
        )
        assert r.annual_flow_t is None  # surtout pas 0.0
        assert r.remaining_stock_t is None
        assert TransitionAnomaly.MISSING_STOCK in r.anomalies
        assert r.closed_balance is None

    def test_zero_lifetime_gives_not_zero(self):
        r = annualize(
            10_000.0, 0.0, TransitionRate.diagnostic(Condition.GOOD),
            Regime.FULL,
        )
        assert TransitionAnomaly.INVALID_LIFETIME in r.anomalies
        assert r.annual_flow_t is None

    def test_negative_lifetime_is_refused(self):
        r = annualize(
            10_000.0, -10.0, TransitionRate.diagnostic(Condition.GOOD),
            Regime.FULL,
        )
        assert TransitionAnomaly.INVALID_LIFETIME in r.anomalies
        assert r.annual_flow_t is None

    def test_rate_sum_not_with_are_flagged(self):
        rate = TransitionRate(
            state=Condition.GOOD, maintenance=0.8, repurposing=0.1,
            demolition=0.0,
        )
        r = annualize(10_000.0, 100.0, rate, Regime.FULL)
        assert TransitionAnomaly.RATES_DO_NOT_SUM_TO_ONE in r.anomalies
        # le calcul est conduit malgre tout, sans correction
        assert r.annual_flow_t is not None
        assert r.closed_balance is False

    def test_rate_outside_interval_is_flags_without_capping(self):
        rate = TransitionRate(
            state=Condition.GOOD, maintenance=1.3, repurposing=0.0,
            demolition=-0.3,
        )
        r = annualize(10_000.0, 100.0, rate, Regime.FULL)
        assert TransitionAnomaly.RATE_OUTSIDE_INTERVAL in r.anomalies
        assert rate.subtotal == pytest.approx(1.0)  # somment a 1, mais hors bornes

    def test_lifetime_below_year_is_flagged(self):
        """Le stock restant deviendrait negatif."""
        rate = TransitionRate.diagnostic(Condition.POOR)
        r = annualize(1_000.0, 0.5, rate, Regime.FULL)
        assert TransitionAnomaly.RENEWAL_ABOVE_STOCK in r.anomalies
        assert r.remaining_stock_t < 0  # conserve et visible
        assert r.closed_balance is True  # le bilan reste coherent

    def test_without_no_computed_complete_regime_rate_not(self):
        """Non calculable, et non une exception.

        C'etait une exception jusqu'au 9 novembre 2026. Le quartier d'essai
        « tout inconnu » a montre ce que cela donnait : un plantage du moteur
        sur une saisie vide. Un urbaniste qui ouvre l'application sans rien
        remplir doit lire « non calculable », pas une trace d'erreur.
        """
        r = annualize(10_000.0, 100.0, None, Regime.FULL)
        assert r.annual_flow_t is None
        assert r.remaining_stock_t is None
        assert TransitionAnomaly.MISSING_RATES in r.anomalies
        assert any("aucun taux" in e for e in r.explanations)
        # et surtout : pas zero
        assert r.annual_flow_t != 0.0

    def test_no_rate_and_partial_rate_are_two_situations(self):
        """Ne pas pouvoir construire les taux n'est pas en avoir d'inconnus."""
        excluding = annualize(10_000.0, 100.0, None, Regime.FULL)
        assert TransitionAnomaly.MISSING_RATES in excluding.anomalies
        assert TransitionAnomaly.MISSING_RATE not in excluding.anomalies

    def test_missing_rate_in_inputs_raises_error(self, input_sets):
        inputs = input_sets["noisy_champ"]
        rows = ROWS_BY_CATEGORY[Category.RESIDENTIAL]

        class InputsWithoutMaintenance:
            def value(self, row):
                return None if row == rows.maintenance else inputs.value(row)

        rate = rate_from_inputs(
            InputsWithoutMaintenance(), Category.RESIDENTIAL, Profile.V1
        )
        # a Noisy Champ la demolition residentielle est elle aussi inconnue
        assert "maintenance" in rate.missing_rate
        assert rate.subtotal is None
        r = annualize(10_000.0, 100.0, rate, Regime.FULL)
        assert TransitionAnomaly.MISSING_RATE in r.anomalies
        assert r.annual_flow_t is None  # surtout pas 0.0

    def test_regime_is_required(self):
        with pytest.raises(TypeError):
            annualize(  # type: ignore[call-arg]
                10_000.0, 100.0, TransitionRate.diagnostic(Condition.GOOD)
            )


class TestFiveNoisyChampZerosHaveBeenConfirmed:
    """Constat du 8 novembre, arbitre le meme jour.

    Cinq taux de transition portaient un zero dans le classeur mais etaient
    enregistres comme inconnus, faute de documentation. L'utilisatrice a
    confirme que rien n'etait demoli ni reconverti a Noisy Champ en annee de
    reference : ils sont desormais des zeros explicites justifies, et le
    quartier se calcule.
    """

    CONFIRMED_ROWS = (127, 131, 134, 135, 138)

    def test_five_rows_are_explicit_zeros(self, input_sets):
        from backend.scientific.values import Status

        inputs = input_sets["noisy_champ"]
        for row in self.CONFIRMED_ROWS:
            value = inputs.value(row)
            assert value.status is Status.EXPLICIT_ZERO, row
            assert value.number == 0.0, row
            assert "8 novembre 2026" in value.source, row

    def test_republique_with_all_documented(self, input_sets):
        from backend.scientific.values import Status

        inputs = input_sets["republique"]
        for row in self.CONFIRMED_ROWS:
            assert inputs.value(row).status is not Status.UNKNOWN, row

    @pytest.mark.parametrize(
        "category",
        [
            Category.RESIDENTIAL,
            Category.COMMERCIAL_PUBLIC,
            Category.INDUSTRIAL,
            Category.INFRASTRUCTURE,
        ],
        ids=lambda c: c.value,
    )
    def test_confirmed_zeros_give_a_full_sum(self, input_sets, category):
        rate = rate_from_inputs(
            input_sets["noisy_champ"], category, Profile.V1
        )
        assert rate.missing_rate == ()
        assert rate.subtotal == pytest.approx(1.0, abs=1e-9)

    @pytest.mark.parametrize(
        "category",
        [
            Category.RESIDENTIAL,
            Category.COMMERCIAL_PUBLIC,
            Category.INDUSTRIAL,
            Category.INFRASTRUCTURE,
        ],
        ids=lambda c: c.value,
    )
    def test_computed_v1_profile_now(self, input_sets, category):
        """Une fois les zeros confirmes, plus rien ne bloque."""
        rate = rate_from_inputs(
            input_sets["noisy_champ"], category, Profile.V1
        )
        assert rate.missing_rate == ()
        assert rate.subtotal == pytest.approx(1.0, abs=1e-9)
        r = annualize(10_000.0, 100.0, rate, Regime.FULL)
        assert TransitionAnomaly.MISSING_RATE not in r.anomalies
        assert r.annual_flow_t is not None


    def test_republique_is_computed_for_every_category(self, input_sets):
        for profile in Profile:
            for category in WORKBOOK_CATEGORIES:
                rate = rate_from_inputs(input_sets["republique"], category, profile)
                assert rate.missing_rate == (), (profile, category)
                assert rate.subtotal == pytest.approx(1.0, abs=1e-9)

    def test_profile_is_required(self, input_sets):
        with pytest.raises(TypeError):
            rate_from_inputs(  # type: ignore[call-arg]
                input_sets["noisy_champ"], Category.RESIDENTIAL
            )

    def test_chain_is_not_profile(self, input_sets):
        with pytest.raises(ValueError):
            rate_from_inputs(
                input_sets["noisy_champ"], Category.RESIDENTIAL, "v1"
            )


class TestRenewalRate:
    def test_relative_flow_to_stock(self):
        r = annualize(
            10_000.0, 50.0, TransitionRate.diagnostic(Condition.GOOD),
            Regime.FULL,
        )
        assert r.renewal_rate == pytest.approx(0.02)

    def test_zero_stock_gives_not_division_by_zero(self):
        r = annualize(
            0.0, 50.0, TransitionRate.diagnostic(Condition.GOOD),
            Regime.FULL,
        )
        assert r.annual_flow_t == pytest.approx(0.0)
        assert r.renewal_rate is None


def test_interface_row_agricultural_category_na_no():
    """S73 : ses taux sont des saisies du module agricole."""
    assert Category.AGRICULTURAL not in WORKBOOK_CATEGORIES
    assert Category.AGRICULTURAL not in ROWS_BY_CATEGORY


class TestMissingConditionIsNotAnyKeyError:
    """Audit du 24 novembre 2026, point 7 : seule l'absence d'etat d'entretien devient
    « non calculable » ; une autre KeyError (faute de programmation) remonte."""

    def test_missing_condition_is_a_key_error(self):
        from backend.scientific.transitions import MissingCondition

        assert issubclass(MissingCondition, KeyError)

    def test_other_key_error_is_not_swallowed(self, monkeypatch):
        from backend.scientific import transitions
        from backend.scientific.aggregation import compute_metabolism
        from backend.scientific.inputs import load_reference_sets

        def broken(*args, **kwargs):
            raise KeyError("faute de programmation")

        monkeypatch.setattr(transitions, "rate_from_inputs", broken)
        with pytest.raises(KeyError, match="faute de programmation"):
            compute_metabolism(
                load_reference_sets()["noisy_champ"], Profile.V1, reference_ratios=True
            )
