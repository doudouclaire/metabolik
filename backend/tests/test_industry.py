"""Le bilan matiere industriel : E = PF + D + AS, matiere par matiere.

Specification de l'utilisatrice du 7 novembre 2026. Les tests suivent ses
trois cas de solde, et verifient la precaution qu'elle a explicitement
demandee : pas de compensation entre matieres.
"""

from __future__ import annotations

import pytest

from backend.scientific.modules.industry import (
    IndustryAnomaly,
    IndustrialBalance,
    IndustrialMaterial,
    NOMENCLATURE,
    OtherOutputsOrigin,
    MaterialInput,
    compute_industrial_balance,
    compute_material_balance,
)
from backend.scientific.values import declared, unknown

SOURCE = "donnees d'entreprise communiquees a l'equipe de recherche"


def input_data(material, entries=None, finished_products=None, waste=None, others=None):
    """Raccourci de lecture : des valeurs declarees avec leur provenance."""

    def v(number):
        return None if number is None else declared(number, unit="t/an", source=SOURCE)

    return MaterialInput(
        material=material,
        entries=v(entries),
        finished_products=v(finished_products),
        waste=v(waste),
        other_outputs=v(others),
    )


class TestNomenclature:
    def test_ten_workbook_kept_materials(self):
        assert len(NOMENCLATURE) == 10
        assert IndustrialMaterial.PLANT in NOMENCLATURE
        assert IndustrialMaterial.OTHERS in NOMENCLATURE


class TestThreeDifferenceCase:
    """Les trois comportements du tableau de specification."""

    def test_positive_difference_becomes_outputs_others(self):
        r = compute_material_balance(
            input_data(IndustrialMaterial.STEEL, entries=100, finished_products=70, waste=20)
        )
        assert r.other_outputs == pytest.approx(10.0)
        assert r.other_outputs_origin is OtherOutputsOrigin.COMPUTED_BY_DIFFERENCE
        assert r.is_coherent

    def test_zero_difference_gives_no_output_other(self):
        r = compute_material_balance(
            input_data(IndustrialMaterial.GLASS, entries=82.9, finished_products=62.9, waste=20)
        )
        assert r.other_outputs == 0.0
        assert r.is_coherent

    def test_negative_difference_is_flags_and_corrected_never(self):
        """Les sorties depassent les entrees : on le dit, on ne repare pas."""
        r = compute_material_balance(
            input_data(IndustrialMaterial.WOOD, entries=50, finished_products=40, waste=25)
        )
        assert IndustryAnomaly.NEGATIVE_DIFFERENCE in r.anomalies
        assert r.other_outputs == pytest.approx(-15.0)  # conserve, pas ramene a zero
        assert "sans correction" in " ".join(r.explanations)


class TestOtherOutputsInputs:
    def test_closed_balance_triggers_nothing(self):
        r = compute_material_balance(
            input_data(IndustrialMaterial.PAPER, entries=882, finished_products=800, waste=50, others=32)
        )
        assert r.other_outputs_origin is OtherOutputsOrigin.INPUT
        assert r.gap == pytest.approx(0.0)
        assert r.is_coherent

    def test_closed_balance_not_keeps_residue(self):
        r = compute_material_balance(
            input_data(IndustrialMaterial.PLASTIC, entries=473, finished_products=400, waste=50, others=10)
        )
        assert IndustryAnomaly.UNCLOSED_BALANCE in r.anomalies
        assert r.gap == pytest.approx(13.0)
        # la valeur saisie n'est pas remplacee par le solde
        assert r.other_outputs == pytest.approx(10.0)

    def test_negative_outputs_inputs_others_are_flagged(self):
        r = compute_material_balance(
            input_data(IndustrialMaterial.IRON, entries=10, finished_products=5, waste=10, others=-5)
        )
        assert IndustryAnomaly.NEGATIVE_OTHER_OUTPUTS in r.anomalies


class TestMissingDataIsNotZero:
    def test_not_filled_inputs_return_not_computable_difference(self):
        r = compute_material_balance(
            input_data(IndustrialMaterial.ALUMINUM, finished_products=10, waste=2)
        )
        assert r.other_outputs_origin is OtherOutputsOrigin.NOT_COMPUTABLE
        assert r.other_outputs is None  # surtout pas 0.0
        assert IndustryAnomaly.MISSING_DATA in r.anomalies

    def test_unknown_declared_inputs_return_not_computable_difference(self):
        """Inconnue declaree et absence de saisie menent au meme refus."""
        s = MaterialInput(
            material=IndustrialMaterial.ALUMINUM,
            entries=unknown(number_in_workbook=0.0),
            finished_products=declared(10, source=SOURCE),
            waste=declared(2, source=SOURCE),
        )
        r = compute_material_balance(s)
        assert r.other_outputs_origin is OtherOutputsOrigin.NOT_COMPUTABLE
        assert r.other_outputs is None

    def test_balance_is_not_verifiable_if_missing_data(self):
        r = compute_material_balance(input_data(IndustrialMaterial.PLANT, entries=100, others=10))
        assert r.gap is None
        assert IndustryAnomaly.MISSING_DATA in r.anomalies


class TestNoCompensationBetweenMaterials:
    """La precaution explicitement demandee par l'utilisatrice."""

    def test_attic_wood_surplus_not_steel_deficit(self):
        balance = compute_industrial_balance([
            input_data(IndustrialMaterial.WOOD, entries=100, finished_products=40, waste=10),   # +50
            input_data(IndustrialMaterial.STEEL, entries=100, finished_products=120, waste=30),  # -50
        ])

        wood = balance.by_material(IndustrialMaterial.WOOD)
        steel = balance.by_material(IndustrialMaterial.STEEL)

        assert wood.other_outputs == pytest.approx(50.0)
        assert wood.is_coherent

        assert steel.other_outputs == pytest.approx(-50.0)
        assert IndustryAnomaly.NEGATIVE_DIFFERENCE in steel.anomalies

        # Les deux soldes s'annulent arithmetiquement : le bilan doit
        # neanmoins rester en anomalie.
        assert not balance.is_coherent
        assert IndustrialMaterial.STEEL in balance.materials_in_anomaly

    def test_no_global_difference_is_exposes(self):
        assert not hasattr(IndustrialBalance, "solde_global")


class TestSiteBalance:
    def test_ten_materials_appear_always_to_result(self):
        """Une matiere oubliee ne disparait pas : elle est non calculable."""
        balance = compute_industrial_balance([
            input_data(IndustrialMaterial.STEEL, entries=43.8, finished_products=40, waste=3.8)
        ])
        assert len(balance.results) == 10
        assert len(balance.not_computable_materials) == 9
        assert balance.by_material(IndustrialMaterial.STEEL).is_computable

    def test_total_partial_is_present_never_as_complete(self):
        balance = compute_industrial_balance([
            input_data(IndustrialMaterial.STEEL, entries=43.8, finished_products=40, waste=3.8)
        ])
        assert balance.total("entries") is None

    def test_total_complete_is_returned(self):
        balance = compute_industrial_balance([
            input_data(m, entries=10, finished_products=6, waste=2) for m in NOMENCLATURE
        ])
        assert balance.total("entries") == pytest.approx(100.0)
        assert balance.total("other_outputs") == pytest.approx(20.0)

    def test_input_material_two_times_is_refused(self):
        with pytest.raises(ValueError):
            compute_industrial_balance([
                input_data(IndustrialMaterial.STEEL, entries=10),
                input_data(IndustrialMaterial.STEEL, entries=20),
            ])


class TestExcludedScope:
    def test_no_stock_variation_in_balance(self):
        """Decision de perimetre : pas de suivi des stocks de matieres."""
        field_names = FieldsMaterialResult()
        assert not any("stock" in c for c in field_names)


def FieldsMaterialResult():
    from dataclasses import fields

    from backend.scientific.modules.industry import MaterialResult

    return [f.name for f in fields(MaterialResult)]
