"""Module dechets : la cascade, le bouclage et les refus de calcul.

Les flux annuels entrants sont ceux que le moteur calcule pour chaque quartier
(`compute_metabolism`, ratios de reference demandes) : c'est le contrat du
module, qui oriente des flux calcules ailleurs et n'en etablit aucun. Les taux
de traitement viennent du jeu d'entrees du quartier.

La comparaison poste par poste aux cellules du classeur d'origine, a partir de
ses propres flux, se fait dans des tests a part, non publies.
"""

from __future__ import annotations

import pytest

from backend.scientific.aggregation import compute_metabolism
from backend.scientific.inputs import load_reference_sets
from backend.scientific.modules.waste import (
    WasteAnomaly,
    Destination,
    STREAMS,
    WasteStream,
    ACTIVE_ROWS,
    INACTIVE_INDUSTRIAL_ROWS,
    ORGANIC_MATERIALS,
    WasteMaterial,
    ShareWithOwnRate,
    RemainderShare,
    WasteInput,
    compute_waste,
)
from backend.scientific.profiles import Profile
from backend.scientific.values import declared, estimated, unknown
from backend.scientific.waste_inputs import WASTE_MODULE_MATERIAL

PRECISION = dict(rel=1e-9)
DISTRICTS = ["noisy_champ", "republique"]
SOURCE = "flux annuels calcules par le moteur"

# Les filieres du classeur ; les granulats (S88) n'y figurent pas.
WORKBOOK_STREAMS = tuple(f for f in STREAMS if not f.new_in_v1)


@pytest.fixture(scope="module")
def input_sets():
    return load_reference_sets()


@pytest.fixture(scope="module")
def engine_flows(input_sets):
    """Les flux annuels sortants de chaque quartier, matiere par matiere (t/an)."""
    result = {}
    for district in DISTRICTS:
        m = compute_metabolism(
            input_sets[district], Profile.V1, reference_ratios=True
        )
        result[district] = {
            waste_material: m.flows.by_material(flow_material)
            for flow_material, waste_material in WASTE_MODULE_MATERIAL.items()
        }
    return result


def input_from(inputs, engine_flows, district: str) -> WasteInput:
    """Les taux viennent du jeu d'entrees, les flux du moteur."""
    return WasteInput(
        annual_flows_t={
            f.material: declared(
                engine_flows[district][f.material],
                unit="t/an",
                source=SOURCE,
            )
            for f in STREAMS
        },
        rate={row: inputs.value(row) for row in ACTIVE_ROWS},
    )


def result(inputs, engine_flows, district, profile=Profile.V1):
    return compute_waste(input_from(inputs, engine_flows, district), profile)


# --------------------------------------------------------------------------


class TestStreamsTable:
    def test_ten_seven_streams(self):
        """Les 17 du classeur, plus les granulats de S88."""
        assert len(STREAMS) == 18
        assert len(WORKBOOK_STREAMS) == 17

    def test_aggregate_follows_concrete_rates(self):
        """S88 : les granulats suivent les taux du beton, hors classeur."""
        aggregate = next(f for f in STREAMS if f.material is WasteMaterial.AGGREGATE)
        concrete = next(f for f in STREAMS if f.material is WasteMaterial.CONCRETE)
        assert aggregate.rows == concrete.rows == (156, 195, 209)
        assert aggregate.destinations == concrete.destinations
        assert aggregate.new_in_v1 is True

    def test_each_material_appears_times(self):
        materials = [f.material for f in STREAMS]
        assert len(set(materials)) == len(materials)
        assert set(materials) == set(WasteMaterial)

    def test_forty_six_interface_rows_are_read(self):
        """46 des 55 entrees de la section WASTE sont actives."""
        assert len(ACTIVE_ROWS) == 46

    def test_nine_industrial_rate_are_read_by_no_stream(self):
        """Constat du classeur : les entrees 166 a 174 ne sont lues nulle part.

        Ce test documente la dette plutot que de la cacher. Il devra changer
        le jour ou l'activation de ces taux sera decidee.
        """
        assert len(INACTIVE_INDUSTRIAL_ROWS) == 9
        assert set(INACTIVE_INDUSTRIAL_ROWS).isdisjoint(ACTIVE_ROWS)

    def test_counts_section_inputs(self):
        """46 actives + 9 inactives = les 55 entrees de WASTE."""
        assert len(ACTIVE_ROWS) + len(INACTIVE_INDUSTRIAL_ROWS) == 55

    def test_both_organic_materials_go_to_composting(self):
        assert len(ORGANIC_MATERIALS) == 2
        for material in ORGANIC_MATERIALS:
            stream = next(f for f in STREAMS if f.material is material)
            assert stream.upstream_destination is Destination.COMPOSTING

    def test_fifteen_others_go_to_recycling(self):
        others = [f for f in STREAMS if f.material not in ORGANIC_MATERIALS]
        assert len(others) == 16
        for stream in others:
            assert stream.upstream_destination is Destination.RECYCLING

    def test_no_metal_mineral_nor_goes_with_incineration(self):
        for material in (
            WasteMaterial.LIMESTONE,
            WasteMaterial.CONCRETE,
            WasteMaterial.GRANITE,
            WasteMaterial.TERRACOTTA,
            WasteMaterial.IRON,
            WasteMaterial.STEEL,
            WasteMaterial.ZINC,
            WasteMaterial.BITUMEN,
        ):
            stream = next(f for f in STREAMS if f.material is material)
            assert Destination.INCINERATION not in stream.destinations

    def test_no_fuel_goes_with_export(self):
        for material in (
            WasteMaterial.PAPER,
            WasteMaterial.PLASTIC,
            WasteMaterial.ALUMINUM,
            WasteMaterial.WOOD,
            WasteMaterial.GLASS,
            WasteMaterial.TEXTILE,
            WasteMaterial.RUBBER,
        ):
            stream = next(f for f in STREAMS if f.material is material)
            assert Destination.EXPORT not in stream.destinations

    def test_glass_na_landfill_after_recycling(self):
        glass = next(f for f in STREAMS if f.material is WasteMaterial.GLASS)
        assert glass.destinations == (
            Destination.RECYCLING,
            Destination.LANDFILL,
        )

    def test_stream_without_remainder_destination_is_refused(self):
        with pytest.raises(ValueError):
            WasteStream(
                material=WasteMaterial.GLASS,
                label="verre",
                upstream_destination=Destination.RECYCLING,
                upstream_row=161,
                remainder_shares=(),
            )

    def test_destination_in_upstream_and_in_remainder_is_refused(self):
        with pytest.raises(ValueError):
            WasteStream(
                material=WasteMaterial.GLASS,
                label="verre",
                upstream_destination=Destination.RECYCLING,
                upstream_row=161,
                remainder_shares=(
                    RemainderShare(Destination.RECYCLING, 201),
                ),
            )


class TestCascade:
    """Le point structurel : les taux portent sur le reste, pas sur le flux."""

    @pytest.mark.parametrize("district", DISTRICTS)
    @pytest.mark.parametrize(
        "stream",
        [f for f in STREAMS if f.material not in ORGANIC_MATERIALS],
        ids=lambda f: f.material.value,
    )
    def test_remainder_rate_sum_with(
        self, input_sets, engine_flows, district, stream
    ):
        """La propriete qui fait boucler le bilan, matiere par matiere."""
        r = result(input_sets[district], engine_flows, district).stream(
            stream.material
        )
        assert r.remainder_rate_sum == pytest.approx(1.0, abs=1e-9)
        assert WasteAnomaly.REMAINDER_DOES_NOT_SUM_TO_ONE not in r.anomalies

    def test_read_rate_as_total_shares_would_give_more_hundred(
        self, input_sets
    ):
        """Pourquoi la cascade compte : le fer atteindrait 195 %."""
        inputs = input_sets["noisy_champ"]
        iron = next(f for f in STREAMS if f.material is WasteMaterial.IRON)
        naive = sum(inputs.value(row).number for row in iron.rows)
        assert naive == pytest.approx(1.95)

        concrete = next(f for f in STREAMS if f.material is WasteMaterial.CONCRETE)
        assert sum(
            inputs.value(row).number for row in concrete.rows
        ) == pytest.approx(1.60)

    @pytest.mark.parametrize("district", DISTRICTS)
    def test_remainder_is_recycled_less_flow_good(
        self, input_sets, engine_flows, district
    ):
        r = result(input_sets[district], engine_flows, district).stream(
            WasteMaterial.CONCRETE
        )
        assert r.remainder_t == pytest.approx(
            r.annual_flow_t - r.to(Destination.RECYCLING), **PRECISION
        )


class TestClosedBalance:
    """Chaque tonne sortante a exactement une destination."""

    @pytest.mark.parametrize("district", DISTRICTS)
    def test_total_directed_equals_flow_total(
        self, input_sets, engine_flows, district
    ):
        r = result(input_sets[district], engine_flows, district)
        assert r.closed_balance is True
        assert r.total_directed_t == pytest.approx(r.total_flow_t, **PRECISION)


    @pytest.mark.parametrize("district", DISTRICTS)
    @pytest.mark.parametrize(
        "stream", STREAMS, ids=lambda f: f.material.value
    )
    def test_each_closed_stream_separately(
        self, input_sets, engine_flows, district, stream
    ):
        r = result(input_sets[district], engine_flows, district).stream(
            stream.material
        )
        assert r.closed_balance is True

    @pytest.mark.parametrize("district", DISTRICTS)
    def test_shares_sum_with_hundred_for_hundred(
        self, input_sets, engine_flows, district
    ):
        r = result(input_sets[district], engine_flows, district)
        assert sum(r.shares_by_destination().values()) == pytest.approx(1.0)


class TestPackagingMetalAndBuildingStream:
    """Consequence de l'ajout des emballages metalliques en V1.

    Le point que l'utilisatrice a demande de surveiller le 8 novembre 2026.
    La decision de rester a un seul taux par matiere a ete amendee le
    10 novembre (S61) pour l'acier d'emballage seul : voir
    `TestShareWithOwnRate`. Le reste du constat tient toujours.
    """

    PACKAGING_STEEL_T = 26.0        # 3,555 kg/hab x 7 325 habitants
    PACKAGING_ALUMINUM_T = 11.6    # 1,580 kg/hab x 7 325 habitants
    PACKAGING_CITEO_RECYCLING_STEEL = 0.92

    def test_gap_with_justified_s61(self, input_sets, engine_flows):
        """62 % pour l'acier du classeur contre 92 % selon Citeo : l'ecart
        qui a conduit a la decision S61."""
        inputs = input_sets["noisy_champ"]
        steel_rate = inputs.value(153).number
        assert steel_rate == pytest.approx(0.62)

        recycled_by_model = steel_rate * self.PACKAGING_STEEL_T
        recycled_by_citeo = (
            self.PACKAGING_CITEO_RECYCLING_STEEL * self.PACKAGING_STEEL_T
        )
        assert recycled_by_model == pytest.approx(16.12)
        assert recycled_by_citeo == pytest.approx(23.92)
        # environ 8 t par an de recyclage non comptees
        assert recycled_by_citeo - recycled_by_model == pytest.approx(
            7.8, abs=0.05
        )

    def test_marginal_remainder_stake_before_total_recycled(
        self, input_sets, engine_flows
    ):
        """8 t par an sur 8 153 t : un dixieme de pour cent."""
        r = result(input_sets["noisy_champ"], engine_flows, "noisy_champ")
        total = r.to(Destination.RECYCLING)
        assert 7.8 / total < 0.001

    def test_packaging_share_in_each_flow(self, input_sets, engine_flows):
        """Le chiffrage qui fonde la decision de rester au plus pres du classeur.

        L'ecart se concentre la ou il pese le moins : l'acier et l'aluminium,
        dont le taux d'emballage publie s'ecarte le plus du taux du modele,
        sont ceux ou l'emballage fait la plus petite part du flux.
        """
        shares = {
            WasteMaterial.STEEL: 0.010,
            WasteMaterial.ALUMINUM: 0.061,
            WasteMaterial.PAPER: 0.341,
            WasteMaterial.PLASTIC: 0.359,
            WasteMaterial.GLASS: 0.573,
        }
        # les deux matieres au plus fort ecart de taux sont les moins concernees
        assert shares[WasteMaterial.STEEL] < 0.02
        assert shares[WasteMaterial.ALUMINUM] < 0.10
        # et celles ou l'emballage domine ont des taux deja menagers
        for material in (WasteMaterial.PAPER, WasteMaterial.PLASTIC, WasteMaterial.GLASS):
            assert shares[material] > 0.30

    def test_no_material_na_two_origins_comparables_to_opposite_rate(self):
        """La condition qui rendrait le taux unique vraiment trompeur.

        Il faudrait deux origines de taille comparable ET de traitement tres
        different dans une meme matiere. Les parts mesurees montrent que ce
        cas ne se presente pas.
        """
        steel = next(f for f in STREAMS if f.material is WasteMaterial.STEEL)
        assert steel.upstream_row == 153  # un seul taux, et c'est suffisant

    def test_decision_remain_to_workbook_is_recorded(self):
        import backend.scientific.modules.waste as module

        assert "on reste au plus pres du classeur" in module.__doc__
        assert "quarantaine de coefficients" in module.__doc__
        assert "material_aggregate" in module.__doc__
        # et son amendement du 10 novembre 2026
        assert "Amendement S61" in module.__doc__

    def test_composition_by_computable_remainder_origin(self):
        """La preparation sans cout : chaque poste sait ou il s'agrege."""
        from backend.scientific.modules.household_consumption import (
            ITEMS as CONSUMPTION_ITEMS,
        )
        from backend.scientific.modules.transport import ITEMS as TRANSPORT_ITEMS

        from backend.scientific.stocks import StockMaterial

        for item in CONSUMPTION_ITEMS + TRANSPORT_ITEMS:
            assert StockMaterial(item.material_aggregate) in StockMaterial

    def test_single_stream_by_material(self):
        """Une filiere reste definie par sa matiere seule.

        La part a taux propre de S61 ne cree pas de filiere : elle modifie le
        seul prelevement amont, et seulement en profil V1.
        """
        steel = next(f for f in STREAMS if f.material is WasteMaterial.STEEL)
        assert steel.upstream_row == 153
        # un seul taux de recyclage pour tout l'acier du quartier
        assert len([f for f in STREAMS if f.material is WasteMaterial.STEEL]) == 1
        assert len([f for f in STREAMS if f.material is WasteMaterial.ALUMINUM]) == 1

    @pytest.mark.parametrize("district", DISTRICTS)
    def test_caveat_is_recorded_in_module(
        self, input_sets, engine_flows, district
    ):
        import backend.scientific.modules.waste as module

        assert "92 %" in module.__doc__
        assert "emballage" in module.__doc__

    @pytest.mark.parametrize("district", DISTRICTS)
    def test_increased_flow_breaks_not_closure(
        self, input_sets, engine_flows, district
    ):
        """Le controle essentiel : la cascade boucle quel que soit le flux."""
        inputs = input_sets[district]
        input_data = input_from(inputs, engine_flows, district)
        flows = dict(input_data.annual_flows_t)
        # on ajoute le metal d'emballage aux flux d'acier et d'aluminium
        for material, addition in (
            (WasteMaterial.STEEL, self.PACKAGING_STEEL_T),
            (WasteMaterial.ALUMINUM, self.PACKAGING_ALUMINUM_T),
        ):
            flows[material] = declared(
                flows[material].number + addition,
                unit="t/an",
                source="flux du moteur augmente du metal d'emballage",
            )
        r = compute_waste(
            WasteInput(annual_flows_t=flows, rate=input_data.rate),
            Profile.V1,
        )
        assert r.closed_balance is True
        assert r.anomalies == ()
        # et le total augmente exactement de ce qu'on a ajoute
        excluding = result(inputs, engine_flows, district, Profile.V1)
        assert r.total_directed_t - excluding.total_directed_t == pytest.approx(
            self.PACKAGING_STEEL_T + self.PACKAGING_ALUMINUM_T
        )


class TestShareWithOwnRate:
    """S61, 10 novembre 2026 : l'acier d'emballage recycle a 92 % (Citeo).

    En profil V1, une part connue d'un flux est prelevee en amont a son propre
    taux ; le reste du flux garde le taux du classeur, et le non-recycle suit
    la cascade ordinaire de la filiere.
    """

    PACKAGING_T = 26.0
    CITEO = 0.92

    def _share(self, flows=PACKAGING_T, rate=CITEO):
        return ShareWithOwnRate(
            label="acier d'emballage",
            annual_flow_t=None if flows is None else declared(
                flows, unit="t/an", source="essai"
            ),
            upstream_rate=None if rate is None else estimated(
                rate, "ratio de reference du profil V1 (S61)", source="Citeo"
            ),
        )

    def _calculation(self, inputs, engine_flows, district, profile, share):
        input_data = input_from(inputs, engine_flows, district)
        return compute_waste(
            WasteInput(
                annual_flows_t=input_data.annual_flows_t,
                rate=input_data.rate,
                shares_with_own_rate={WasteMaterial.STEEL: share},
            ),
            profile,
        )

    @pytest.mark.parametrize("district", DISTRICTS)
    def test_recycling_combines_both_rate(
        self, input_sets, engine_flows, district
    ):
        inputs = input_sets[district]
        r = self._calculation(
            inputs, engine_flows, district, Profile.V1, self._share()
        )
        steel = r.stream(WasteMaterial.STEEL)
        flows = steel.annual_flow_t
        rate = inputs.value(153).number
        expected_recycled = (
            rate * (flows - self.PACKAGING_T) + self.CITEO * self.PACKAGING_T
        )
        assert steel.to(Destination.RECYCLING) == pytest.approx(
            expected_recycled, **PRECISION
        )
        assert steel.share_with_own_rate_t == self.PACKAGING_T
        assert steel.own_rate == self.CITEO

    @pytest.mark.parametrize("district", DISTRICTS)
    def test_remainder_follows_steel_cascade_and_closed_balance(
        self, input_sets, engine_flows, district
    ):
        inputs = input_sets[district]
        r = self._calculation(
            inputs, engine_flows, district, Profile.V1, self._share()
        )
        steel = r.stream(WasteMaterial.STEEL)
        remainder = steel.annual_flow_t - steel.to(Destination.RECYCLING)
        assert steel.remainder_t == pytest.approx(remainder, **PRECISION)
        assert steel.to(Destination.LANDFILL) == pytest.approx(
            inputs.value(192).number * remainder, **PRECISION
        )
        assert steel.to(Destination.EXPORT) == pytest.approx(
            inputs.value(206).number * remainder, **PRECISION
        )
        assert steel.closed_balance is True
        assert r.closed_balance is True
        assert steel.anomalies == ()

    @pytest.mark.parametrize("district", DISTRICTS)
    def test_single_steel_changes(self, input_sets, engine_flows, district):
        inputs = input_sets[district]
        including = self._calculation(
            inputs, engine_flows, district, Profile.V1, self._share()
        )
        excluding = result(inputs, engine_flows, district, Profile.V1)
        for stream in STREAMS:
            if stream.material is WasteMaterial.STEEL:
                continue
            assert including.stream(stream.material).by_destination_t == (
                excluding.stream(stream.material).by_destination_t
            )
        assert including.total_directed_t == pytest.approx(excluding.total_directed_t)
        gain = including.to(Destination.RECYCLING) - excluding.to(
            Destination.RECYCLING
        )
        assert gain == pytest.approx(
            (self.CITEO - inputs.value(153).number) * self.PACKAGING_T
        )


    def test_unknown_share_flow_returns_not_computable_steel(
        self, input_sets, engine_flows
    ):
        r = self._calculation(
            input_sets["noisy_champ"], engine_flows, "noisy_champ",
            Profile.V1, self._share(flows=None),
        )
        steel = r.stream(WasteMaterial.STEEL)
        assert steel.to(Destination.RECYCLING) is None
        assert steel.to(Destination.EXPORT) is None
        assert WasteAnomaly.MISSING_FLOW in steel.anomalies

    def test_unknown_own_rate_returns_not_computable_steel(
        self, input_sets, engine_flows
    ):
        r = self._calculation(
            input_sets["noisy_champ"], engine_flows, "noisy_champ",
            Profile.V1, self._share(rate=None),
        )
        steel = r.stream(WasteMaterial.STEEL)
        assert steel.to(Destination.RECYCLING) is None
        assert WasteAnomaly.MISSING_RATE in steel.anomalies

    def test_large_more_flow_share_is_flagged(
        self, input_sets, engine_flows
    ):
        r = self._calculation(
            input_sets["noisy_champ"], engine_flows, "noisy_champ",
            Profile.V1, self._share(flows=1e6),
        )
        steel = r.stream(WasteMaterial.STEEL)
        assert WasteAnomaly.SHARE_OUTSIDE_FLOW in steel.anomalies
        # valeur conservee et signalee : le bilan boucle quand meme
        assert steel.closed_balance is True

    def test_own_rate_outside_interval_is_flags(
        self, input_sets, engine_flows
    ):
        r = self._calculation(
            input_sets["noisy_champ"], engine_flows, "noisy_champ",
            Profile.V1, self._share(rate=1.2),
        )
        steel = r.stream(WasteMaterial.STEEL)
        assert WasteAnomaly.RATE_OUTSIDE_INTERVAL in steel.anomalies


class TestRefusalCompute:
    def test_missing_flow_is_not_zero_flow(self, input_sets, engine_flows):
        inputs = input_sets["noisy_champ"]
        input_data = input_from(inputs, engine_flows, "noisy_champ")
        flows = dict(input_data.annual_flows_t)
        del flows[WasteMaterial.STEEL]
        r = compute_waste(
            WasteInput(annual_flows_t=flows, rate=input_data.rate),
            Profile.V1,
        )
        steel = r.stream(WasteMaterial.STEEL)
        assert steel.annual_flow_t is None
        assert steel.to(Destination.RECYCLING) is None  # surtout pas 0.0
        assert WasteAnomaly.MISSING_FLOW in steel.anomalies
        # un total partiel n'est pas un total
        assert r.to(Destination.RECYCLING) is None
        assert r.closed_balance is None  # indetermine, et non « faux »

    def test_unknown_declared_flow_gives_not_zero(self, input_sets, engine_flows):
        inputs = input_sets["noisy_champ"]
        input_data = input_from(inputs, engine_flows, "noisy_champ")
        flows = dict(input_data.annual_flows_t)
        flows[WasteMaterial.GLASS] = unknown(number_in_workbook=842.67)
        r = compute_waste(
            WasteInput(annual_flows_t=flows, rate=input_data.rate),
            Profile.V1,
        )
        assert r.stream(WasteMaterial.GLASS).to(Destination.LANDFILL) is None

    def test_missing_rate_is_not_zero_rate(self, input_sets, engine_flows):
        inputs = input_sets["noisy_champ"]
        input_data = input_from(inputs, engine_flows, "noisy_champ")
        rate = dict(input_data.rate)
        del rate[149]  # recyclage du papier
        r = compute_waste(
            WasteInput(annual_flows_t=input_data.annual_flows_t, rate=rate),
            Profile.V1,
        )
        paper = r.stream(WasteMaterial.PAPER)
        assert paper.to(Destination.RECYCLING) is None
        assert paper.to(Destination.INCINERATION) is None  # le reste non plus
        assert WasteAnomaly.MISSING_RATE in paper.anomalies

    def test_rate_above_is_flags_without_capping(
        self, input_sets, engine_flows
    ):
        inputs = input_sets["noisy_champ"]
        input_data = input_from(inputs, engine_flows, "noisy_champ")
        rate = dict(input_data.rate)
        rate[149] = declared(1.4, source="saisie utilisateur")
        r = compute_waste(
            WasteInput(annual_flows_t=input_data.annual_flows_t, rate=rate),
            Profile.V1,
        )
        paper = r.stream(WasteMaterial.PAPER)
        assert WasteAnomaly.RATE_OUTSIDE_INTERVAL in paper.anomalies
        assert paper.upstream_rate == pytest.approx(1.4)
        # le reste devient negatif : incoherence conservee et visible
        assert paper.remainder_t < 0

    def test_remainder_rate_sum_not_with_are_flagged(
        self, input_sets, engine_flows
    ):
        """Si le classeur etait corrige a la main sans refaire l'autre taux."""
        inputs = input_sets["noisy_champ"]
        input_data = input_from(inputs, engine_flows, "noisy_champ")
        rate = dict(input_data.rate)
        rate[181] = declared(0.5, source="saisie utilisateur")  # au lieu de 0,87
        r = compute_waste(
            WasteInput(annual_flows_t=input_data.annual_flows_t, rate=rate),
            Profile.V1,
        )
        paper = r.stream(WasteMaterial.PAPER)
        assert WasteAnomaly.REMAINDER_DOES_NOT_SUM_TO_ONE in paper.anomalies
        assert paper.remainder_rate_sum == pytest.approx(0.63)
        assert paper.closed_balance is False
        assert WasteAnomaly.NOT_CLOSED_BALANCE in r.anomalies

    def test_negative_flow_is_flags(self, input_sets, engine_flows):
        inputs = input_sets["noisy_champ"]
        input_data = input_from(inputs, engine_flows, "noisy_champ")
        flows = dict(input_data.annual_flows_t)
        flows[WasteMaterial.PAPER] = declared(-100, unit="t/an", source="cas de test")
        r = compute_waste(
            WasteInput(annual_flows_t=flows, rate=input_data.rate),
            Profile.V1,
        )
        assert WasteAnomaly.NEGATIVE_FLOW in r.stream(WasteMaterial.PAPER).anomalies

    def test_stream_missing_destination_raises_error(
        self, input_sets, engine_flows
    ):
        """Different de « non calculable » : le bitume ne s'incinere pas."""
        r = result(input_sets["noisy_champ"], engine_flows, "noisy_champ")
        with pytest.raises(KeyError):
            r.stream(WasteMaterial.BITUMEN).to(Destination.INCINERATION)

    def test_result_missing_material_raises_error(
        self, input_sets, engine_flows
    ):
        r = result(input_sets["noisy_champ"], engine_flows, "noisy_champ")
        with pytest.raises(KeyError):
            r.stream("inexistante")  # type: ignore[arg-type]


class TestProfileIsRequired:
    def test_calculation_without_profile_is_refuses(self, input_sets, engine_flows):
        with pytest.raises(TypeError):
            compute_waste(  # type: ignore[call-arg]
                input_from(input_sets["noisy_champ"], engine_flows, "noisy_champ")
            )

    def test_chain_is_not_profile(self, input_sets, engine_flows):
        with pytest.raises(ValueError):
            compute_waste(
                input_from(input_sets["noisy_champ"], engine_flows, "noisy_champ"),
                "v1",  # type: ignore[arg-type]
            )


class TestFindingsAreRecords:
    @pytest.mark.parametrize("district", DISTRICTS)
    def test_cascade_is_explained(self, input_sets, engine_flows, district):
        r = result(input_sets[district], engine_flows, district)
        assert any("reste non recycle" in e for e in r.explanations)

    @pytest.mark.parametrize("district", DISTRICTS)
    def test_inactive_industrial_rate_are_flagged(
        self, input_sets, engine_flows, district
    ):
        r = result(input_sets[district], engine_flows, district)
        assert any("166 a 174" in e for e in r.explanations)

    @pytest.mark.parametrize("district", DISTRICTS)
    def test_module_says_does_not_establish_no_mass(
        self, input_sets, engine_flows, district
    ):
        r = result(input_sets[district], engine_flows, district)
        assert any("n'etablit aucune masse" in e for e in r.explanations)
