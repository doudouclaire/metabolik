"""La couche amont : les matieres premieres dont chaque matiere est faite.

Onze des trente-deux aretes amont du Sankey sortent de cette couche. Les
autres remontent 1 pour 1 vers leur matiere premiere, ou viennent des modules
de consommation, de transport et de production.

Les compositions sont rangees par profil ; depuis la decision S47 du 9
novembre 2026, le caoutchouc suit en V1 la documentation et non le classeur.
"""

from __future__ import annotations


import pytest

from backend.scientific import compositions as c
from backend.scientific.aggregation import StockMaterial, compute_metabolism
from backend.scientific.inputs import load_reference_sets
from backend.scientific.profiles import Profile

MC = c.CompositeMaterial
MP = c.RawMaterial
V1 = Profile.V1
DISTRICTS = ("noisy_champ", "republique")
PRECISION = {"abs": 1e-6}


@pytest.fixture(scope="module")
def input_sets():
    return load_reference_sets()


@pytest.fixture(scope="module")
def upstream(input_sets):
    """Les masses amont recalculees par le moteur, a partir des stocks."""
    results = {}
    for district, inputs in input_sets.items():
        m = compute_metabolism(inputs, V1)
        concrete = m.stocks.by_material(StockMaterial.CONCRETE)
        glass = m.stocks.by_material(StockMaterial.GLASS)
        terracotta = m.stocks.by_material(StockMaterial.TERRACOTTA)
        paper = m.stocks.by_material(StockMaterial.PAPER)
        rubber = m.stocks.by_material(StockMaterial.RUBBER)
        cement = c.composition(V1, MC.CONCRETE).mass(MC.CEMENT, concrete)
        aggregate = c.composition(V1, MC.CONCRETE).mass(MC.AGGREGATE, concrete)

        def share(material, component, total):
            return c.composition(V1, material).mass(component, total)

        results[district] = {
            "cement:limestone": share(MC.CEMENT, MP.LIMESTONE, cement),
            "cement:clay": share(MC.CEMENT, MP.CLAY, cement),
            "aggregate:sand": share(MC.AGGREGATE, MP.SAND, aggregate),
            "aggregate:limestone": share(MC.AGGREGATE, MP.LIMESTONE, aggregate),
            "concrete:water": share(MC.CONCRETE, MP.WATER, concrete),
            "glass:sand": share(MC.GLASS, MP.SAND, glass),
            "glass:limestone": share(MC.GLASS, MP.LIMESTONE, glass),
            "glass:others": share(MC.GLASS, MP.OTHERS, glass),
            "terracotta:clay": share(MC.TERRACOTTA, MP.CLAY, terracotta),
            "paper:timber": share(MC.PAPER, MP.WOOD, paper),
            "rubber:plant": share(MC.RUBBER, MP.PLANT, rubber),
            "rubber:oil": share(MC.RUBBER, MP.OIL, rubber),
        }
    return results


class TestUpstreamEdgesNotRegression:

    def test_paper_wood_equals_cell(self, upstream):
        """Le bois du papier n'est pas une arete : il rejoint le bois d'oeuvre."""
        assert upstream["noisy_champ"]["paper:timber"] == pytest.approx(1_878.2, abs=1e-6)


class TestEachClosedComposition:
    @pytest.mark.parametrize("profile", list(Profile))
    @pytest.mark.parametrize("material", list(MC))
    def test_exactly_font_shares(self, profile, material):
        """Une composition qui ne boucle pas casserait le bilan du Sankey."""
        total = sum(p.share for p in c.composition(profile, material).shares.values())
        assert total == pytest.approx(1.0, abs=1e-12)

    def test_closed_composition_not_is_refused(self):
        with pytest.raises(ValueError, match="pas 1"):
            c.Composition(
                material=MC.GLASS,
                shares={MP.SAND: c.Share(0.5, "test")},
                source="test",
            )

    def test_share_outside_zero_is_refused(self):
        with pytest.raises(ValueError, match="hors de"):
            c.Share(1.5, "test")


class TestLayerIsKeyedByProfile:
    """Decision S47 du 9 novembre 2026."""

    def test_each_profile_carries_every_material(self):
        for profile in Profile:
            assert set(c.COMPOSITIONS[profile]) == set(MC)


    def test_profile_is_required(self):
        """Comme partout dans le moteur : pas de valeur par defaut."""
        import inspect

        signature = inspect.signature(c.composition)
        assert signature.parameters["profile"].default is inspect.Parameter.empty


class TestRubber:
    """Decision S14 : suivre la documentation en V1."""


    def test_v1_follows_workbook_documentation(self):
        """41 % naturel, 29 % petrole, 30 % autres, d'apres Continental."""
        shares = c.composition(V1, MC.RUBBER).shares
        assert shares[MP.PLANT].share == 0.41
        assert shares[MP.OIL].share == 0.29
        assert shares[MP.OTHERS].share == 0.30
        assert "Continental" in c.composition(V1, MC.RUBBER).source

    def test_third_created_edge_no_node(self):
        """`others` existe deja en amont du Sankey."""
        assert MP.OTHERS in MP


class TestPaper:
    """Decision S13 : on garde 1 partout, et on documente."""

    @pytest.mark.parametrize("profile", list(Profile))
    def test_paper_tonne_counts_for_wood_tonne(self, profile):
        shares = c.composition(profile, MC.PAPER).shares
        assert shares[MP.WOOD].share == 1.0

    def test_workbook_documentation_says_thing_other(self):
        """2,268 t de bois par tonne de papier, soit 2,27 fois plus."""
        assert c.DOCUMENTED_PAPER_WOOD_FACTOR == 2.268
        caveats = c.composition(V1, MC.PAPER).shares[MP.WOOD].caveats
        assert any("2,268" in r for r in caveats)
        assert any("volontaire" in r for r in caveats)

    def test_caveat_says_why_follows_not(self):
        """Sans sortie pour la difference, le Sankey ne bouclerait plus."""
        caveats = c.composition(V1, MC.PAPER).shares[MP.WOOD].caveats
        assert any("papeterie" in r for r in caveats)
        assert any("Sankey" in r for r in caveats)


class TestConcreteCumulatedShares:
    """Le classeur n'ecrit que le produit des deux niveaux."""

    @pytest.mark.parametrize("profile", list(Profile))
    def test_restore_workbook_cells(self, profile):
        assert c.concrete_share(profile, MP.CLAY) == pytest.approx(0.03)
        assert c.concrete_share(profile, MP.SAND) == pytest.approx(0.455)
        assert c.concrete_share(profile, MP.WATER) == pytest.approx(0.20)
        assert c.concrete_share(profile, MP.LIMESTONE) == pytest.approx(
            0.12 + 0.195
        )

    @pytest.mark.parametrize("profile", list(Profile))
    def test_concrete_is_distributed_entirely(self, profile):
        total = sum(c.concrete_share(profile, mp) for mp in MP)
        assert total == pytest.approx(1.0, abs=1e-12)


class TestTerracotta:
    """Decision S35 (a) du 9 novembre 2026."""

    @pytest.mark.parametrize("profile", list(Profile))
    def test_is_entirely_in_clay(self, profile):
        shares = c.composition(profile, MC.TERRACOTTA).shares
        assert shares[MP.CLAY].share == 1.0
        assert shares[MP.SAND].share == 0.0

    def test_sand_is_declared_and_not_omitted(self):
        """Un zero explicite, pas une absence : la question a ete tranchee."""
        assert MP.SAND in c.composition(V1, MC.TERRACOTTA).shares

    def test_both_caveats_are_recorded(self):
        clay = c.composition(V1, MC.TERRACOTTA).shares[MP.CLAY]
        assert any("composition chimique" in r for r in clay.caveats)
        assert any("1 000 briques" in r for r in clay.caveats)

    def test_cited_source_both_references(self):
        source = c.composition(V1, MC.TERRACOTTA).source
        assert "Clay Brick Association" in source
        assert "British Geological Survey" in source

    def test_n_with_not_water_unlike_to_concrete(self):
        """L'eau de faconnage part au sechage ; celle du beton reste."""
        assert MP.WATER not in c.composition(V1, MC.TERRACOTTA).shares
        assert MP.WATER in c.composition(V1, MC.CONCRETE).shares


class TestAllSharesAreSourced:
    @pytest.mark.parametrize("profile", list(Profile))
    @pytest.mark.parametrize("material", list(MC))
    def test_each_share_carries_source(self, profile, material):
        composition = c.composition(profile, material)
        for component, share in composition.shares.items():
            assert share.source, f"{material.value} / {component.value} sans source"
            assert len(share.source) > 30
