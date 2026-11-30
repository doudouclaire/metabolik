"""Les dechets de la production industrielle, actives le 8 novembre 2026.

Le classeur portait neuf taux qu'aucune de ses formules ne lisait, et sa
documentation decrivait les formules qu'ils devaient alimenter. Ces
tests verifient que l'implementation suit cette documentation, et qu'elle
signale les deux decalages qu'elle a mis au jour.
"""

from __future__ import annotations

import pytest

from backend.scientific.inputs import load_reference_sets
from backend.scientific.modules.industry import IndustrialMaterial, NOMENCLATURE
from backend.scientific.modules.industry.production import (
    IndustrialProductionAnomaly,
    PRODUCTION_ROW,
    WASTE_RATE_ROW,
    MATERIALS_WITHOUT_RATE,
    EXPORTED_WITHOUT_WASTE_REASON,
    TENTH_ITEM_LABEL_REASON,
    ProductionInput,
    compute_production_waste,
)
from backend.scientific.profiles import Profile
from backend.scientific.values import declared, unknown, explicit_zero

V1 = Profile.V1
DISTRICTS = ["noisy_champ", "republique"]

# Les cinq productions enregistrees comme inconnues a Noisy Champ.
UNKNOWN_PRODUCTIONS_AT_NOISY = (50, 51, 52, 53, 55)


@pytest.fixture(scope="module")
def input_sets():
    return load_reference_sets()


def section_rows() -> set[int]:
    return (
        set(PRODUCTION_ROW.values())
        | set(WASTE_RATE_ROW.values())
    )


def input_from(inputs) -> ProductionInput:
    return ProductionInput(
        {row: inputs.value(row) for row in sorted(section_rows())}
    )


def result(inputs, profile=V1):
    return compute_production_waste(input_from(inputs), profile)


# --------------------------------------------------------------------------


class TestRowsTable:
    def test_ten_section_productions(self):
        assert len(PRODUCTION_ROW) == 10
        assert set(PRODUCTION_ROW) == set(NOMENCLATURE)
        assert sorted(PRODUCTION_ROW.values()) == list(range(50, 60))

    def test_nine_rate_cover_ten_materials(self):
        """Le taux organique en couvre deux : vegetal et animal."""
        assert WASTE_RATE_ROW[IndustrialMaterial.PLANT] == 166
        assert WASTE_RATE_ROW[IndustrialMaterial.ANIMAL] == 166
        assert len(WASTE_RATE_ROW) == 10
        assert len(set(WASTE_RATE_ROW.values())) == 9

    def test_all_produced_materials_have_rate(self):
        """Correction du 9 novembre 2026.

        J'avais cru a un decalage entre le taux de l'entree n° 174, libelle
        « rubber », et la dixieme production, libellee « other ». C'etait
        faux : la documentation du classeur nomme cette production « Produced
        ruber », et le commentaire de la donnee precise que ses 1 579 t sont des
        produits petrochimiques. Un seul poste, dont le libelle a derive.
        """
        assert MATERIALS_WITHOUT_RATE == ()
        assert WASTE_RATE_ROW[IndustrialMaterial.OTHERS] == 174

    def test_nine_workbook_rate_are_all_used(self):
        assert set(WASTE_RATE_ROW.values()) == set(range(166, 175))
        assert len(WASTE_RATE_ROW) == 10  # l'organique en couvre deux

    def test_iron_and_organic_required_no_arbitrage(self):
        """Les deux taux dont la documentation ne decrivait pas la formule.

        Tous deux ont une ligne de production, et la formule est la meme pour
        toutes les matieres : il n'y avait rien a trancher.
        """
        assert PRODUCTION_ROW[IndustrialMaterial.IRON] == 53
        assert WASTE_RATE_ROW[IndustrialMaterial.IRON] == 168
        assert PRODUCTION_ROW[IndustrialMaterial.PLANT] == 50
        assert PRODUCTION_ROW[IndustrialMaterial.ANIMAL] == 51


class TestDocumentedFormula:
    """dechet = taux x production, reste = (1 - taux) x production."""

    def test_on_simple_case(self):
        input_data = ProductionInput(
            {
                PRODUCTION_ROW[IndustrialMaterial.PAPER]: declared(
                    1_000, unit="t/an", source="cas de test"
                ),
                WASTE_RATE_ROW[IndustrialMaterial.PAPER]: declared(
                    0.34, source="cas de test"
                ),
            }
        )
        paper = compute_production_waste(input_data, V1).by_material(
            IndustrialMaterial.PAPER
        )
        assert paper.collected_waste_t == pytest.approx(340.0)
        assert paper.remainder_t == pytest.approx(660.0)
        assert paper.closed_balance is True

    def test_four_produced_materials_with_noisy_champ(self, input_sets):
        r = result(input_sets["noisy_champ"])
        expected = {
            IndustrialMaterial.STEEL: (43.8, 0.27),
            IndustrialMaterial.PAPER: (882.0, 0.34),
            IndustrialMaterial.PLASTIC: (473.0, 0.13),
            IndustrialMaterial.GLASS: (82.9, 0.13),
        }
        for material, (production, rate) in expected.items():
            item = r.by_material(material)
            assert item.production_t == pytest.approx(production), material
            assert item.rate == pytest.approx(rate), material
            assert item.collected_waste_t == pytest.approx(
                rate * production
            ), material
            assert item.remainder_t == pytest.approx(
                (1 - rate) * production
            ), material
            assert item.closed_balance is True

    def test_total_four_computable_materials(self, input_sets):
        r = result(input_sets["noisy_champ"])
        subtotal = sum(
            r.by_material(m).collected_waste_t
            for m in (
                IndustrialMaterial.STEEL,
                IndustrialMaterial.PAPER,
                IndustrialMaterial.PLASTIC,
                IndustrialMaterial.GLASS,
            )
        )
        assert subtotal == pytest.approx(383.973, abs=1e-3)

    def test_closed_balance_material_by_material(self, input_sets):
        r = result(input_sets["republique"])
        assert r.closed_balance is True


class TestTenthItemIsGoodHandles:
    def test_others_material_is_exported_without_waste(self, input_sets):
        """S65, 10 novembre 2026 : 1 579 t produites a Noisy Champ, toutes
        exportees. Le taux de l'entree n° 174 reste documente mais n'est pas
        applique."""
        others = result(input_sets["noisy_champ"]).by_material(IndustrialMaterial.OTHERS)
        assert others.production_t == pytest.approx(1_579.0)
        assert others.rate is None
        assert others.rate_row == 174
        assert others.collected_waste_t == 0.0
        assert others.remainder_t == pytest.approx(1_579.0)
        assert others.selected is True
        assert others.closed_balance is True
        assert EXPORTED_WITHOUT_WASTE_REASON in others.explanations

    def test_unknown_others_unknown_remainder_production(self):
        """Pas de dechet nul fabrique sur une production inconnue."""
        r = compute_production_waste(ProductionInput(), V1)
        others = r.by_material(IndustrialMaterial.OTHERS)
        assert others.production_t is None
        assert others.collected_waste_t is None
        assert others.remainder_t is None

    def test_more_no_missing_rate_anomaly(self, input_sets):
        r = result(input_sets["noisy_champ"])
        assert (
            IndustrialProductionAnomaly.NO_RATE_FOR_MATERIAL
            not in r.anomalies
        )

    @pytest.mark.parametrize("district", DISTRICTS)
    def test_label_with_derived_is_explains(self, input_sets, district):
        r = result(input_sets[district])
        assert TENTH_ITEM_LABEL_REASON in r.explanations
        assert any("oil based products" in e for e in r.explanations)


class TestFiveNoisyChampZerosHaveBeenConfirmed:
    """Valide par l'utilisatrice le 9 novembre 2026.

    Le site ne produit aucune de ces cinq matieres, et un quartier sans
    industrie ni agriculture est un cas normal, pas une donnee manquante.
    """

    @pytest.mark.parametrize("row", UNKNOWN_PRODUCTIONS_AT_NOISY)
    def test_production_is_explicit_zero(self, input_sets, row):
        from backend.scientific.values import Status

        value = input_sets["noisy_champ"].value(row)
        assert value.status is Status.EXPLICIT_ZERO
        assert value.number == 0.0
        assert "9 novembre 2026" in value.source

    def test_republique_with_all_documented(self, input_sets):
        from backend.scientific.values import Status

        for row in PRODUCTION_ROW.values():
            assert input_sets["republique"].value(row).status is Status.EXPLICIT_ZERO

    def test_computed_noisy_champ_now_total(self, input_sets):
        """Une fois les cinq zeros confirmes, plus rien ne bloque."""
        r = result(input_sets["noisy_champ"])
        assert r.total_production_t == pytest.approx(3_060.7)
        # 462,923 t avant S65, dont 78,95 t pour la production « autres »
        assert r.total_collected_waste_t == pytest.approx(383.973, abs=1e-3)
        assert (
            IndustrialProductionAnomaly.MISSING_PRODUCTION
            not in r.anomalies
        )
        assert r.closed_balance is True

    def test_computed_republique_entirely(self, input_sets):
        r = result(input_sets["republique"])
        assert r.total_production_t == pytest.approx(0.0)
        assert r.total_collected_waste_t == pytest.approx(0.0)
        assert (
            IndustrialProductionAnomaly.MISSING_PRODUCTION
            not in r.anomalies
        )

    def test_district_without_no_computed_industry(self, input_sets):
        """Cas normal, signale par l'utilisatrice le 9 novembre 2026.

        Un quartier sans industrie ni agriculture n'est pas un quartier dont
        les donnees manquent : c'est un quartier a zero explicite partout.
        C'est exactement le cas de Republique.
        """
        inputs = input_sets["noisy_champ"]
        entries = {l: inputs.value(l) for l in section_rows()}
        for row in PRODUCTION_ROW.values():
            entries[row] = explicit_zero(
                "aucune industrie sur le site", unit="t/an"
            )
        r = compute_production_waste(ProductionInput(entries), V1)
        assert r.total_production_t == pytest.approx(0.0)
        assert r.total_collected_waste_t == pytest.approx(0.0)
        assert r.closed_balance is True
        assert (
            IndustrialProductionAnomaly.MISSING_PRODUCTION
            not in r.anomalies
        )



class TestClosureConvention:
    def test_remainder_is_not_physical_stock(self, input_sets):
        r = result(input_sets["noisy_champ"])
        paper = r.by_material(IndustrialMaterial.PAPER)
        assert any("produits finis" in e for e in paper.explanations)
        assert any("Sankey" in e for e in paper.explanations)

    def test_workbook_documentation_is_cited(self, input_sets):
        r = result(input_sets["noisy_champ"])
        assert any("documentation du classeur" in e for e in r.explanations)
        assert any("jamais portees" in e for e in r.explanations)


class TestRefusalCompute:
    def test_unknown_production_gives_not_zero(self):
        input_data = ProductionInput(
            {
                PRODUCTION_ROW[IndustrialMaterial.STEEL]: unknown(
                    number_in_workbook=43.8
                ),
                WASTE_RATE_ROW[IndustrialMaterial.STEEL]: declared(
                    0.27, source="cas de test"
                ),
            }
        )
        steel = compute_production_waste(input_data, V1).by_material(
            IndustrialMaterial.STEEL
        )
        assert steel.collected_waste_t is None
        assert (
            IndustrialProductionAnomaly.MISSING_PRODUCTION
            in steel.anomalies
        )

    def test_missing_rate_gives_not_zero(self):
        input_data = ProductionInput(
            {
                PRODUCTION_ROW[IndustrialMaterial.STEEL]: declared(
                    100, unit="t/an", source="cas de test"
                )
            }
        )
        steel = compute_production_waste(input_data, V1).by_material(
            IndustrialMaterial.STEEL
        )
        assert steel.collected_waste_t is None
        assert IndustrialProductionAnomaly.MISSING_RATE in steel.anomalies

    def test_rate_outside_interval_is_flags_without_capping(self):
        input_data = ProductionInput(
            {
                PRODUCTION_ROW[IndustrialMaterial.STEEL]: declared(
                    100, unit="t/an", source="cas de test"
                ),
                WASTE_RATE_ROW[IndustrialMaterial.STEEL]: declared(
                    1.4, source="cas de test"
                ),
            }
        )
        steel = compute_production_waste(input_data, V1).by_material(
            IndustrialMaterial.STEEL
        )
        assert (
            IndustrialProductionAnomaly.RATE_OUTSIDE_INTERVAL
            in steel.anomalies
        )
        assert steel.collected_waste_t == pytest.approx(140.0)
        assert steel.remainder_t < 0  # conserve et visible

    def test_negative_production_is_flagged(self):
        input_data = ProductionInput(
            {
                PRODUCTION_ROW[IndustrialMaterial.STEEL]: declared(
                    -10, unit="t/an", source="cas de test"
                ),
                WASTE_RATE_ROW[IndustrialMaterial.STEEL]: declared(
                    0.27, source="cas de test"
                ),
            }
        )
        steel = compute_production_waste(input_data, V1).by_material(
            IndustrialMaterial.STEEL
        )
        assert (
            IndustrialProductionAnomaly.PRODUCTION_NEGATIVE
            in steel.anomalies
        )

    def test_computed_empty_input_nothing(self):
        r = compute_production_waste(ProductionInput(), V1)
        assert r.total_production_t is None
        assert r.total_collected_waste_t is None

    def test_missing_material_raises_error(self, input_sets):
        with pytest.raises(KeyError):
            result(input_sets["noisy_champ"]).by_material("inexistante")  # type: ignore[arg-type]


class TestProfileIsRequired:
    def test_calculation_without_profile_is_refuses(self, input_sets):
        with pytest.raises(TypeError):
            compute_production_waste(  # type: ignore[call-arg]
                input_from(input_sets["noisy_champ"])
            )

    def test_chain_is_not_profile(self, input_sets):
        with pytest.raises(ValueError):
            compute_production_waste(
                input_from(input_sets["noisy_champ"]), "v1"  # type: ignore[arg-type]
            )


class TestFeedsAggregation:
    def test_waste_by_material_are_exposed(self, input_sets):
        """La couche d'agregation ajoutera ces flux aux flux annuels."""
        r = result(input_sets["noisy_champ"])
        waste = r.waste_by_material_t()
        assert IndustrialMaterial.PAPER in waste
        assert waste[IndustrialMaterial.PAPER] == pytest.approx(299.88)
        # la matiere « autres » y figure, a zero par decision (S65)
        assert waste[IndustrialMaterial.OTHERS] == 0.0
        # le vegetal et l'animal sont supprimes en V1 (S74)
        assert len(waste) == 8
        assert IndustrialMaterial.PLANT not in waste

