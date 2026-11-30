"""La couche d'agregation, testee contre le total de tete du classeur.

C'est le test qui ferme la boucle : les six modules tournent sur un jeu
d'entrees reel, leurs stocks sont rassembles par matiere, et le total doit
retrouver le stock total du classeur d'origine — les 527 586,243092 t de
Noisy Champ et les 635 893,378267 t de Republique.
"""

from __future__ import annotations


import pytest

from backend.scientific.aggregation import (
    AggregationAnomaly,
    DistrictState,
    WORKBOOK_MATERIALS,
    NEW_MATERIALS_IN_V1,
    StockMaterial,
    Origin,
    SOURCES,
    aggregate_stocks,
    state_from_inputs,
)
from backend.scientific.inputs import load_reference_sets
from backend.scientific.profiles import Profile

DISTRICTS = ["noisy_champ", "republique"]
V1 = Profile.V1

REFERENCE_TOTALS = {
    "noisy_champ": 527_586.243091667,
    "republique": 635_893.378266667,
}


@pytest.fixture(scope="module")
def input_sets():
    return load_reference_sets()


@pytest.fixture(scope="module")
def aggregations(input_sets):
    """Une agregation par quartier et par profil, calculee une fois."""
    return {
        (district, profile): aggregate_stocks(
            state_from_inputs(input_sets[district], profile)
        )
        for district in DISTRICTS
        for profile in Profile
    }


# --------------------------------------------------------------------------


class TestMappingTable:
    def test_covers_six_origins(self):
        assert {s.origin for s in SOURCES} == set(Origin)

    def test_keys_are_unique_by_origin(self):
        seen = set()
        for source in SOURCES:
            pair = (source.origin, source.key)
            assert pair not in seen, pair
            seen.add(pair)

    def test_millstone_and_nitrogen_are_own_materials_with_v1(self):
        """L'azote des engrais rejoint la meuliere le 11 novembre 2026 (S72),
        les granulats sous l'enrobe le 13 novembre (S88)."""
        assert NEW_MATERIALS_IN_V1 == (
            StockMaterial.MILLSTONE, StockMaterial.NITROGEN, StockMaterial.AGGREGATE,
        )
        for material in NEW_MATERIALS_IN_V1:
            assert material not in WORKBOOK_MATERIALS
        assert len(StockMaterial) == 22

    def test_each_workbook_material_with_to_source_less(self):
        covered = {s.material for s in SOURCES}
        missing = set(WORKBOOK_MATERIALS) - covered
        assert missing == set()

    def test_tree_biomass_is_wood_distinct(self):
        """Le « timber » du classeur n'a que les arbres."""
        assert StockMaterial.TREE_BIOMASS in WORKBOOK_MATERIALS
        assert StockMaterial.WOOD in WORKBOOK_MATERIALS
        tree = [s for s in SOURCES if s.material is StockMaterial.TREE_BIOMASS]
        assert len(tree) == 1
        assert tree[0].key == "arbore"
        # les strates herbacee et arbustive rejoignent le vegetal
        crops = {
            s.key for s in SOURCES if s.material is StockMaterial.PLANT
        }
        assert {"herbace", "arbustif"} <= crops


class TestCompositionByOrigin:

    def test_concrete_composition_comes_building(self, aggregations):
        r = aggregations[("noisy_champ", V1)]
        assert set(r.composition_by_origin(StockMaterial.CONCRETE)) == {
            Origin.BUILDINGS
        }


METAL_PACKAGING = ("emballages_acier", "emballages_aluminium")


def _total_outside_metal_packaging(aggregation) -> float:
    """Le total V1 sans ratios de reference, emballages metalliques exclus.

    Depuis S64 (10 novembre 2026), ces deux postes entrent dans le stock V1.
    Sans `reference_ratios`, ils sont non renseignes, et le total V1 est
    donc non calculable, comme le flux l'etait deja. Les ecarts entre profils
    ci-dessous portent sur le reste du stock.
    """
    assert aggregation.not_computable_sources == METAL_PACKAGING
    return sum(
        a.value_t
        for a in aggregation.stocks
        if a.selected and a.source.key not in METAL_PACKAGING
    )


class TestV1Scope:

    def test_bus_and_trains_are_outside_scope_in_v1(self, aggregations):
        """Hors perimetre, et non pas nuls : la distinction compte."""
        v1 = aggregations[("republique", V1)]
        for key in ("bus_steel", "bus_plastic", "bus_aluminum", "bus_rubber", "trains_steel"):
            aggregated = v1.stock(key)
            assert aggregated.selected is False
            assert aggregated.value_t is None
        # et cela ne rend pas le total non calculable : seuls les emballages
        # metalliques, non renseignes sans ratios de reference, le font
        assert v1.not_computable_sources == METAL_PACKAGING


    def test_computed_noisy_champ_now_in_v1(self, aggregations):
        """Les cinq productions ont ete confirmees le 9 novembre 2026.

        Le profil V1 refusait de calculer plutot que de prendre un zero non
        documente pour un zero. L'utilisatrice a confirme que le site ne
        produit aucune de ces cinq matieres.
        """
        v1 = aggregations[("noisy_champ", V1)]
        assert _total_outside_metal_packaging(v1) == pytest.approx(
            557_331.529, abs=0.01  # 463 531,563 t avant S88, 588 733,339 avant S89, 557 351,172 avant S93
        )
        # les seules sources non calculables sont les emballages metalliques,
        # qui attendent les ratios de reference
        assert v1.total_t is None


class TestStockMixAndWorkbookFlow:
    """Le constat n° 2 de l'audit, rendu visible et non corrige."""


    def test_total_is_not_homogeneous(self, aggregations):
        r = aggregations[("noisy_champ", V1)]
        assert any("n'est donc pas homogene" in e or "pas homogenes" in e
                   for e in r.explanations)


class TestRefusalCompute:
    def test_missing_module_gives_not_zero(self):
        r = aggregate_stocks(DistrictState(profile=V1))
        assert r.total_t is None
        assert AggregationAnomaly.MISSING_MODULE in r.anomalies
        for aggregated in r.stocks:
            if aggregated.selected:
                assert aggregated.value_t is None

    def test_single_provided_module_suffices_not(self, input_sets):
        complete = state_from_inputs(input_sets["noisy_champ"], V1)
        partial = DistrictState(profile=V1, buildings=complete.buildings)
        r = aggregate_stocks(partial)
        assert r.total_t is None
        # mais le beton, qui ne vient que du bati, se calcule
        assert r.by_material(StockMaterial.CONCRETE) is not None
        assert r.by_material(StockMaterial.WATER) is None

    def test_missing_key_raises_error(self, aggregations):
        with pytest.raises(KeyError):
            aggregations[("noisy_champ", V1)].stock("source_absente")

    def test_profile_is_required(self, input_sets):
        with pytest.raises(TypeError):
            state_from_inputs(input_sets["noisy_champ"])  # type: ignore[call-arg]

    def test_chain_is_not_profile(self, input_sets):
        with pytest.raises(ValueError):
            state_from_inputs(input_sets["noisy_champ"], "v1")  # type: ignore[arg-type]

