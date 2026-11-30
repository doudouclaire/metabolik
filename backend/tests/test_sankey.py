"""Le graphe du Sankey : chaque noeud boucle.

Exigences : sur tous les quartiers calculables, chaque noeud intermediaire est
equilibre, et les matieres premieres totalisent le stock du quartier, comme les
puits. Le releve des 207 aretes du classeur d'origine est verifie dans
des tests a part, non publies (la comparaison au millionieme se
faisait avec le profil Excel, supprime le 12 novembre 2026, etiquette
`classeur-excel-reproduit`).
"""

from __future__ import annotations


import pytest

from backend.scientific.aggregation import (
    StockMaterial,
    FlowMaterial,
    compute_metabolism,
)
from backend.scientific.inputs import load_reference_sets
from backend.scientific.profiles import Profile
from backend.scientific.sankey import (
    CATEGORIES,
    WORKBOOK_NAME,
    build_sankey,
)
from backend.scientific import balance
from backend.scientific.sample_districts import (
    RURAL_TOWN,
    PLAUSIBLE,
    ALL,
    ALL_UNKNOWN,
    shared_parameters,
)

DISTRICTS = ["noisy_champ", "republique"]
V1 = Profile.V1
TOLERANCE = 1e-6


@pytest.fixture(scope="module")
def input_sets():
    return load_reference_sets()


@pytest.fixture(scope="module")
def calculations(input_sets):
    result = {}
    for q in DISTRICTS:
        for p in Profile:
            m = compute_metabolism(input_sets[q], p, reference_ratios=(p is V1))
            result[(q, p)] = (m, build_sankey(m))
    return result


@pytest.fixture(scope="module")
def samples():
    shared = shared_parameters()
    result = {}
    for q in ALL:
        m = compute_metabolism(
            q.inputs(shared),
            V1,
            reference_ratios=True,
        )
        result[q.name] = (m, build_sankey(m))
    return result


# ==========================================================================
# Le releve des aretes du classeur
# ==========================================================================


# ==========================================================================
# Chaque noeud boucle
# ==========================================================================


class TestEachClosedNode:
    @pytest.mark.parametrize("profile", list(Profile), ids=lambda p: p.value)
    @pytest.mark.parametrize("district", DISTRICTS)
    def test_reference_districts(self, calculations, district, profile):
        m, sankey = calculations[(district, profile)]
        assert sankey.is_computable
        assert sankey.imbalances() == {}
        assert sankey.sources_total_t == pytest.approx(
            m.stock_total_t, abs=TOLERANCE
        )
        assert sankey.sinks_total_t == pytest.approx(
            m.stock_total_t, abs=TOLERANCE
        )

    @pytest.mark.parametrize(
        "district",
        [q for q in ALL if q is not ALL_UNKNOWN],
        ids=lambda q: q.name,
    )
    def test_sample_districts_in_v1(self, samples, district):
        m, sankey = samples[district.name]
        assert sankey.is_computable
        assert sankey.imbalances() == {}
        # S72 : les intrants agricoles sont dans le stock du quartier
        assert sankey.sources_total_t == pytest.approx(
            m.stock_total_t, abs=TOLERANCE
        )
        assert sankey.sinks_total_t == pytest.approx(
            sankey.sources_total_t, abs=TOLERANCE  # gitleaks:allow (un total en tonnes, pas un secret)
        )

    def test_unknown_unknown_remainder(self, samples):
        _, sankey = samples[ALL_UNKNOWN.name]
        assert sankey.is_computable is False
        assert sankey.sources_total_t is None
        assert None in sankey.imbalances().values()

    @pytest.mark.parametrize("district", DISTRICTS)
    def test_sources_are_raw_materials(self, calculations, district):
        _, sankey = calculations[(district, V1)]
        assert all(sankey.column(n) == 0 for n in sankey.sources)

    @pytest.mark.parametrize("profile", list(Profile), ids=lambda p: p.value)
    def test_diagram_reads_left_with_right(self, calculations, profile):
        _, sankey = calculations[("noisy_champ", profile)]
        for a in sankey.edges:
            assert sankey.column(a.source) < sankey.column(a.target), a


# ==========================================================================
# Les decisions du profil V1
# ==========================================================================


class TestClearNames:
    """S55 : pas de fusion, des noms clairs."""

    @pytest.mark.parametrize("district", DISTRICTS)
    def test_no_name_with_final_space(self, calculations, district):
        _, sankey = calculations[(district, V1)]
        for n in sankey.nodes:
            assert n.name == n.name.strip()

    def test_single_industrial_category(self, calculations):
        """S66 : industrial-building et industrial-production vont vers
        « industrial », comme dans les diagrammes du classeur."""
        _, sankey = calculations[("noisy_champ", V1)]
        edges = {(a.source, a.target) for a in sankey.edges}
        assert ("industrial-building", "industrial") in edges
        assert ("industrial-production", "industrial") in edges
        assert ("industrial", "exported goods") in edges
        assert ("industrial", "maintenance") in edges
        names = {n.name for n in sankey.nodes}
        assert not names & {"industrial buildings", "industrial production"}
        assert "industrial" not in WORKBOOK_NAME


class TestBuildingFate:
    """S58 : en V1, la part exacte de chaque devenir ; S56 : le stock restant
    au prorata de maintenance et reconversion."""

    def _expected(self, m, category, fate):
        total = 0.0
        for f in m.flows.flows:
            if f.transition is None or not f.selected:
                continue
            if f.category.value != category:
                continue
            t = f.transition
            mt = t.rate.maintenance
            rt = t.rate.repurposing or 0.0
            flows = {
                "maintenance": t.maintenance_share_t,
                "repurpose": t.repurposing_share_t or 0.0,
            }[fate]
            share = {"maintenance": mt, "repurpose": rt}[fate]
            stock = f.remaining_stock_t * share / (mt + rt) if mt + rt else 0.0
            total += flows + stock
        return total

    @pytest.mark.parametrize("fate", ["maintenance", "repurpose"])
    def test_noisy_champ_commercial(self, calculations, fate):
        """Le seul cas des quartiers de reference ou S15 se voit."""
        m, sankey = calculations[("noisy_champ", V1)]
        edge = next(
            a for a in sankey.edges
            if a.source == "commercial-public" and a.target == fate
        )
        assert edge.mass_t == pytest.approx(
            self._expected(m, "commercial_public", fate)
        )


class TestMetalPackaging:
    """S57 : metal, acier ou aluminium, emballages, dechets."""

    @pytest.mark.parametrize("district", DISTRICTS)
    def test_chain(self, calculations, district):
        m, sankey = calculations[(district, V1)]
        edges = {(a.source, a.target): a.mass_t for a in sankey.edges}
        for material, key in (
            ("steel", "emballages_acier"),
            ("aluminum", "emballages_aluminium"),
        ):
            item = m.state.consumption.item(key)
            assert edges[(material, "packages")] == pytest.approx(item.mass_t)
            assert ("metal", material) in edges


class TestIndustrialProduction:
    def test_waste_and_exported_goods(self, calculations):
        m, sankey = calculations[("noisy_champ", V1)]
        edges = {(a.source, a.target): a.mass_t for a in sankey.edges}
        assert edges[("industrial", "collected waste")] == (
            pytest.approx(383.973)
        )
        assert edges[("industrial", "exported goods")] == (
            pytest.approx(3_060.7 - 383.973)
        )


@pytest.mark.parametrize("district", PLAUSIBLE, ids=lambda q: q.name)
def test_each_present_category_with_output(samples, district):
    """Pas de noeud qui absorbe de la matiere sans la rendre."""
    _, sankey = samples[district.name]
    for category in CATEGORIES:
        if sankey.entry(category):
            assert sankey.output(category) == pytest.approx(
                sankey.entry(category)
            )


class TestAgriculture:
    """S72 : l'agriculture est une categorie comme l'industrie."""

    def test_rural_town_path(self, samples):
        m, sankey = samples[RURAL_TOWN.name]
        edges = {(a.source, a.target): a.mass_t for a in sankey.edges}
        t = balance.agricultural_terms(m.state)
        # les intrants partent des matieres premieres communes (S68)
        assert edges[("water", "crops")] == pytest.approx(15_200.0)
        assert edges[("fertiliser", "crops")] == pytest.approx(28.8)
        assert edges[("nitrogen", "fertiliser")] == pytest.approx(28.8)
        assert edges[("plant", "livestock")] == pytest.approx(t.imported_feed_t)
        assert edges[("water", "livestock")] == pytest.approx(t.watering_t)
        # les composants rejoignent la categorie, comme l'industrie
        assert edges[("crops", "agriculture")] == pytest.approx(15_228.8)
        assert edges[("livestock", "agriculture")] == pytest.approx(
            t.imported_feed_t + t.watering_t
        )
        # les sorties de la categorie
        assert edges[("agriculture", "exported food")] == pytest.approx(816.58, abs=0.01)
        assert edges[("agriculture", "bio-processes")] == pytest.approx(
            t.bio_process_t
        )
        assert edges[("agriculture", "collected waste")] == pytest.approx(15.012)
        assert sankey.entry("agriculture") == pytest.approx(
            sankey.output("agriculture")
        )

    def test_internal_flow_remainder_in_category(self, samples):
        _, sankey = samples[RURAL_TOWN.name]
        assert ("crops", "livestock") not in {
            (a.source, a.target) for a in sankey.edges
        }

    def test_single_plant_node(self, samples):
        _, sankey = samples[RURAL_TOWN.name]
        names = {n.name for n in sankey.nodes}
        assert not any(n.startswith("plant (") for n in names)

    @pytest.mark.parametrize("district", DISTRICTS)
    def test_not_agriculture_in_reference_districts(
        self, calculations, district
    ):
        _, sankey = calculations[(district, V1)]
        names = {n.name for n in sankey.nodes}
        assert not names & {"crops", "livestock", "agriculture"}

    def test_unknown_term_passes_not_in_silence(self):
        with pytest.raises(KeyError):
            balance.agricultural_term_nature("methane enterique")


class TestMillstone:
    """S69 : millstone_s et millstone_w, sans toucher au calcul (S33)."""

    def _millstone(self, m):
        return [
            f for f in m.flows.flows
            if f.selected and f.stock_material is StockMaterial.MILLSTONE
        ]

    def test_detail(self, samples):
        m, sankey = samples[RURAL_TOWN.name]
        edges = {(a.source, a.target): a.mass_t for a in sankey.edges}
        millstone = self._millstone(m)
        flows = sum(f.annual_flow_t for f in millstone)
        remaining = sum(f.remaining_stock_t for f in millstone)
        assert flows > 0
        assert edges[("collected waste", "millstone_w")] == pytest.approx(flows)
        assert edges[("stock", "millstone_s")] == pytest.approx(remaining)
        # limestone_w + millstone_w redonnent le flux de calcaire du moteur
        assert edges[("collected waste", "limestone_w")] + flows == (
            pytest.approx(m.flows.by_material(FlowMaterial.LIMESTONE))
        )

    def test_treatment_follows_limestone_rate(self, samples):
        m, sankey = samples[RURAL_TOWN.name]
        edges = {(a.source, a.target): a.mass_t for a in sankey.edges}
        assert sankey.output("millstone_w") == pytest.approx(
            sankey.entry("millstone_w")
        )
        recycled = edges[("millstone_w", "recycled")] / sankey.entry("millstone_w")
        recycled_limestone = edges[("limestone_w", "recycled")] / sankey.entry(
            "limestone_w"
        )
        assert recycled == pytest.approx(recycled_limestone)

    def test_zero_in_districts_without_millstone(self, calculations):
        """Une arete a 0 t, que le dessin ne trace pas."""
        _, sankey = calculations[("noisy_champ", V1)]
        assert sankey.entry("millstone_w") == 0.0
        assert sankey.entry("millstone_s") == 0.0


class TestHarvestLosses:
    """S70 et S72 : elles passent par les dechets collectes, et le module
    dechets les traite aux taux des dechets alimentaires."""

    def test_join_food_organic_waste(self, samples):
        m, sankey = samples[RURAL_TOWN.name]
        losses = next(
            f for f in m.flows.flows if f.key == "pertes_de_recolte"
        )
        assert losses.annual_flow_t == pytest.approx(15.012)
        assert losses.material is FlowMaterial.ORGANIC_FOOD
        assert "harvest residues" not in {n.name for n in sankey.nodes}
        assert sankey.entry("collected waste") == pytest.approx(m.flows.total_t)


class TestDistrictOutputs:
    """S71 : exported goods, exported food et bio-processes au niveau du
    detail par matiere (millstone_s, food_c, drink_c)."""

    def test_detail_same_column(self, samples):
        _, sankey = samples[RURAL_TOWN.name]
        column = sankey.column("millstone_s")
        for name in ("food_c", "drink_c", "exported goods", "exported food",
                    "bio-processes"):
            assert sankey.column(name) == column, name

    def test_food_exported_replaces_agricultural_exports(self, samples):
        _, sankey = samples[RURAL_TOWN.name]
        names = {n.name for n in sankey.nodes}
        assert "exported food" in names
        assert "agricultural exports" not in names
        assert sankey.entry("exported food") == pytest.approx(709.33 + 107.25, abs=0.01)
