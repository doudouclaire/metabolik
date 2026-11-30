"""Le bouclage du Sankey, et les deux postes residuels biologiques.

Decision S43 de l'utilisatrice, 9 novembre 2026.
"""

from __future__ import annotations

import dataclasses

import pytest

from backend.scientific import balance
from backend.scientific.balance import (
    RESIDUAL_NODE,
    ProcessBalance,
    Process,
    Direction,
    Term,
    livestock_balance,
    crops_balance,
)
from backend.scientific.modules.agriculture import livestock, crops
from backend.scientific.modules.agriculture.livestock import LivestockType, LivestockInput
from backend.scientific.modules.agriculture.crops import Crop, CropsInput
from backend.scientific.values import declared, unknown


def v(x, unit):
    return declared(x, unit=unit, source="quartier d'essai fictif")


def all_crops(**areas):
    """Le moteur exige que chaque culture soit declaree, zero compris.

    Absent n'est pas nul : une culture omise rend le bilan non calculable, et
    c'est voulu. Les quartiers d'essai doivent donc tout declarer.
    """
    return {
        crop: v(areas.get(crop.name.lower(), 0), "ha") for crop in Crop
    }


def all_streams(**headcounts):
    """Meme regle pour l'elevage."""
    return {
        stream: v(headcounts.get(stream.name.lower(), 0), "tetes")
        for stream in LivestockType
    }


class TestBothResidualItems:
    def test_carry_chosen_names_by_user(self):
        assert RESIDUAL_NODE[Process.CROPS] == (
            "processus-biologiques-cultures"
        )
        assert RESIDUAL_NODE[Process.LIVESTOCK] == (
            "processus-biologiques-elevages"
        )

    def test_each_says_what_is_does(self):
        for process in Process:
            nature = balance.RESIDUE_NATURE[process]
            assert len(nature) > 40
        assert "evapotranspiration" in balance.RESIDUE_NATURE[Process.CROPS]
        assert "effluents" in balance.RESIDUE_NATURE[Process.LIVESTOCK]


class TestResidueIsSign:
    """Un meme quartier peut voir ses deux postes pointer en sens opposes."""

    def test_irrigated_crops_lose_material(self):
        b = crops_balance(
            crops.compute_crop_production(
                CropsInput(
                    areas=all_crops(cereals=180, fruit_vegetables=12),
                    irrigated_area=v(8, "ha"),
                )
            )
        )
        assert b.inputs_t == pytest.approx(15_228.80)
        assert b.outputs_t == pytest.approx(1_501.20)
        assert b.residue_t == pytest.approx(13_727.60)
        assert b.direction is Direction.TO_RESIDUE
        edge = b.residue_edge
        assert edge.source == "crops"
        assert edge.target == "processus-biologiques-cultures"
        assert edge.mass_t == pytest.approx(13_727.60)

    def test_not_irrigated_crops_in_gain(self):
        """La biomasse se construit a partir de CO2, d'eau et du sol."""
        b = crops_balance(
            crops.compute_crop_production(
                CropsInput(
                    areas=all_crops(cereals=180, fruit_vegetables=12),
                    irrigated_area=v(0, "ha"),
                )
            )
        )
        assert b.residue_t == pytest.approx(-1_472.40)
        assert b.direction is Direction.FROM_RESIDUE
        edge = b.residue_edge
        assert edge.source == "processus-biologiques-cultures"
        assert edge.target == "crops"
        assert edge.mass_t == pytest.approx(1_472.40)

    def test_livestock_loses_material(self):
        b = livestock_balance(
            livestock.compute_livestock_production(
                LivestockInput(headcounts=all_streams(beef_cattle=220))
            )
        )
        # 1 553,7 t d'aliment brut + 4 015 t d'eau, contre 107,25 t d'animaux
        assert b.inputs_t == pytest.approx(5_568.72, abs=0.01)
        assert b.outputs_t == pytest.approx(107.25)
        assert b.residue_t == pytest.approx(5_461.47, abs=0.01)
        assert b.direction is Direction.TO_RESIDUE

    def test_balanced_balance_trace_no_edge(self):
        b = ProcessBalance(
            Process.CROPS, (Term("entree", 10.0),), (Term("sortie", 10.0),)
        )
        assert b.direction is Direction.BALANCED
        assert b.residue_edge is None
        assert b.closed is True


class TestClosureIsExact:
    @pytest.mark.parametrize("irrigation", [0, 8, 192])
    def test_irrigation_which(self, irrigation):
        b = crops_balance(
            crops.compute_crop_production(
                CropsInput(
                    areas=all_crops(cereals=180),
                    irrigated_area=v(irrigation, "ha"),
                )
            )
        )
        assert b.closed is True
        assert b.inputs_t == pytest.approx(b.outputs_t + b.residue_t)

    @pytest.mark.parametrize("stream", list(LivestockType))
    def test_for_each_stream(self, stream):
        b = livestock_balance(
            livestock.compute_livestock_production(
                LivestockInput(headcounts=all_streams(**{stream.name.lower(): 100}))
            )
        )
        assert b.closed is True


class TestClosedUnknownTermNot:
    """Le residu ne doit jamais absorber une inconnue en silence."""

    def test_unknown_headcount_returns_not_computable_balance(self):
        b = livestock_balance(
            livestock.compute_livestock_production(
                LivestockInput(
                    headcounts={
                        **all_streams(),
                        LivestockType.FATTENING_PIG: unknown(unit="tetes"),
                    }
                )
            )
        )
        assert b.is_computable is False
        assert b.closed is False
        assert b.residue_t is None
        assert b.missing_terms

    def test_slaughterhouse_in_scope_returns_not_computable_balance(self):
        """Les coproduits d'abattage n'ont aucun ratio publie."""
        b = livestock_balance(
            livestock.compute_livestock_production(
                LivestockInput(
                    headcounts=all_streams(fattening_pig=100),
                    slaughterhouse_in_scope=True,
                )
            )
        )
        assert b.is_computable is False
        assert any("coproduits" in t for t in b.missing_terms)

    def test_slaughterhouse_outside_closed_scope(self):
        b = livestock_balance(
            livestock.compute_livestock_production(
                LivestockInput(
                    headcounts=all_streams(fattening_pig=100),
                    slaughterhouse_in_scope=False,
                )
            )
        )
        assert b.is_computable is True
        assert b.closed is True

    def test_empty_process_n_is_not_balanced_not_computable_but(self):
        """Absent n'est pas nul, ici comme partout."""
        b = ProcessBalance(Process.CROPS, (), ())
        assert b.inputs_t is None
        assert b.residue_t is None
        assert b.closed is False
        assert b.direction is None


class TestNoMassNIsForgotten:
    """Le garde-fou : ajouter une masse sans la verser au bilan doit casser.

    Sans ce test, un champ de masse ajoute a un module laisserait le bouclage
    faux en silence, ce qui est exactement ce que la decision S43 cherche a
    empecher.
    """

    @staticmethod
    def mass_fields(type_) -> set[str]:
        return {
            f.name
            for f in dataclasses.fields(type_)
            if f.name.endswith("_t") or f.name.endswith("_detail_t")
        }

    def test_all_crops_mass_fields_are_treated(self):
        present = self.mass_fields(crops.CropResult)
        present |= {
            f
            for f in self.mass_fields(crops.CropsResult)
            if "eau" in f
        }
        consumed = balance.CONSUMED_MASS_FIELDS[Process.CROPS]
        forgotten = present - consumed
        assert forgotten == set(), (
            f"champs de masse non verses au bilan des cultures : {forgotten}"
        )

    def test_all_livestock_mass_fields_are_treated(self):
        present = self.mass_fields(livestock.LivestockTypeResult)
        consumed = balance.CONSUMED_MASS_FIELDS[Process.LIVESTOCK]
        forgotten = present - consumed
        assert forgotten == set(), (
            f"champs de masse non verses au bilan de l'elevage : {forgotten}"
        )

    def test_remainder_water_footprint_outside_balance(self):
        """Elle n'est pas un champ de masse, et ne doit pas en devenir un."""
        assert "water_footprint" not in balance.CONSUMED_MASS_FIELDS[
            Process.LIVESTOCK
        ]


class TestExplanationsSayChoice:
    def test_losses_with_harvest_are_not_counted_two_times(self):
        """Deux sorties distinctes, dont la somme redonne la production brute."""
        b = crops_balance(
            crops.compute_crop_production(
                CropsInput(
                    areas=all_crops(cereals=100),
                    irrigated_area=v(0, "ha"),
                )
            )
        )
        assert any("redonne la production brute" in e for e in b.explanations)
        # 100 ha x 7 t = 700 t brut, soit 693 t exportees + 7 t de dechets
        exported = next(t for t in b.outputs if "exportee, cereales" in t.label)
        waste = next(t for t in b.outputs if "dechets de recolte, cereales" in t.label)
        assert exported.mass_t == pytest.approx(693.0)
        assert waste.mass_t == pytest.approx(7.0)
        assert b.outputs_t == pytest.approx(700.0)

    def test_three_crops_outputs_are_requested(self):
        """Recolte, dechets, poste residuel : la specification du 9 novembre."""
        b = crops_balance(
            crops.compute_crop_production(
                CropsInput(
                    areas=all_crops(cereals=180, fruit_vegetables=12),
                    irrigated_area=v(8, "ha"),
                )
            )
        )
        labels = [t.label for t in b.outputs]
        assert any("recolte exportee" in l for l in labels)
        assert any("dechets de recolte" in l for l in labels)
        assert b.residue_edge is not None
        # et les deux entrees demandees : l'eau et l'engrais
        entries = [t.label for t in b.entries]
        assert any("eau d'irrigation" in e for e in entries)
        assert any("engrais azote" in e for e in entries)

    def test_livestock_explains_why_n_with_waste_item_no(self):
        """La mortalite est connue, mais pas la masse qui en resulte."""
        b = livestock_balance(
            livestock.compute_livestock_production(
                LivestockInput(headcounts=all_streams(broiler=1000))
            )
        )
        assert any("mortalite" in e for e in b.explanations)
        assert any("serait une invention" in e for e in b.explanations)

    def test_feed_is_taken_in_raw_mass(self):
        b = livestock_balance(
            livestock.compute_livestock_production(
                LivestockInput(headcounts=all_streams(beef_cattle=220))
            )
        )
        assert any("masse brute" in e for e in b.explanations)
