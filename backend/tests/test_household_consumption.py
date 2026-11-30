"""Module consommation des habitants : postes, ratios de reference et refus.

La comparaison cellule par cellule au classeur d'origine (dix-huit postes, six
totaux de groupe, dix-huit flux annuels et douze stocks restants) se fait dans
des tests a part, non publies.

Les tests verifient aussi les deux points signales dans l'en-tete du module :
l'electromenager compte par menage et non par habitant, et le total « secteur
residentiel » du classeur, qui melange consommation et stock des batiments.
"""

from __future__ import annotations


import pytest

from backend.scientific.inputs import load_reference_sets
from backend.scientific.modules.household_consumption import (
    ANIMAL_FOOD_KG_PER_RESIDENT,
    PLANT_FOOD_KG_PER_RESIDENT,
    DRINK_KG_PER_RESIDENT,
    WORKBOOK_DRINK_WATER_KG_PER_RESIDENT,
    PACKAGING_KG_PER_RESIDENT,
    HOUSEHOLDS_WASTAGE_KG_PER_RESIDENT,
    STEEL_SHARE_IN_PACKAGING,
    ALUMINUM_SHARE_IN_PACKAGING,
    PACKAGING_MATERIALS_SHARE,
    NEW_V1_RATIOS,
    STEEL_PACKAGING_SOURCE,
    V1_WASTAGE_RATE,
    WINE_KG_PER_RESIDENT,
    ConsumptionAnomaly,
    Base,
    FOOD_CONSUMPTION,
    Group,
    RESIDENTS_ROW,
    HOUSEHOLDS_ROW,
    WASTAGE_RATE_ROW,
    LIFETIME_ROWS_WITHOUT_SOURCE,
    ConsumptionMaterial,
    NEW_ITEMS_IN_V1,
    FoodOrigin,
    ITEMS,
    REFERENCE_RATIOS,
    WORKBOOK_RATIOS,
    RATIOS_WITHOUT_SOURCE_IN_WORKBOOK,
    ReferenceRatio,
    ConsumptionRegime,
    ConsumptionInput,
    compute_consumption,
    reference_ratios_from_inputs,
    input_from_reference_ratios,
    ratio_source,
)
from backend.scientific.profiles import Profile
from backend.scientific.values import Status, declared, unknown

DISTRICTS = ["noisy_champ", "republique"]

# Les postes transcrits du classeur, seuls comparables a ses valeurs. Les
# deux postes d'emballage metallique, nouveaux en V1, n'y figurent pas.
WORKBOOK_ITEMS = tuple(p for p in ITEMS if not p.new_in_v1)


@pytest.fixture(scope="module")
def input_sets():
    return load_reference_sets()


def input_from(inputs) -> ConsumptionInput:
    """Les vingt-cinq entrees de la section, plus les deux de population."""
    rows = {p.ratio_row for p in WORKBOOK_ITEMS}
    rows |= {p.lifetime_row for p in ITEMS if p.lifetime_row is not None}
    rows.add(WASTAGE_RATE_ROW)
    return ConsumptionInput(
        number_of_residents=inputs.value(RESIDENTS_ROW),
        number_of_households=inputs.value(HOUSEHOLDS_ROW),
        ratios={row: inputs.value(row) for row in sorted(rows)},
    )


def result(inputs, profile=Profile.V1):
    return compute_consumption(input_from(inputs), profile)


class TestItemsTable:
    """La table declarative doit couvrir exactement la section du classeur."""

    def test_ten_eight_workbook_items_and_two_new(self):
        assert len(WORKBOOK_ITEMS) == 18
        assert len(ITEMS) == 20
        assert tuple(p.key for p in ITEMS if p.new_in_v1) == (
            NEW_ITEMS_IN_V1
        )

    def test_keys_are_unique(self):
        keys = [p.key for p in ITEMS]
        assert len(set(keys)) == len(keys)

    def test_twenty_five_inputs_are_all_used(self):
        """151 entrees au total, dont 25 pour cette section."""
        used = {p.ratio_row for p in WORKBOOK_ITEMS}
        used |= {
            p.lifetime_row for p in ITEMS if p.lifetime_row is not None
        }
        used.add(WASTAGE_RATE_ROW)
        assert len(used) == 25
        assert used == set(WORKBOOK_RATIOS)

    def test_six_groups_are_represented(self):
        assert {p.group for p in ITEMS} == set(Group)

    def test_single_appliances_counts_per_household(self):
        per_household = {p.group for p in ITEMS if p.base is Base.HOUSEHOLD}
        assert per_household == {Group.APPLIANCES}

    def test_food_and_packaging_are_single_annual_items(self):
        annual = {p.group for p in ITEMS if p.regime is ConsumptionRegime.ANNUAL}
        assert annual == {Group.FOOD, Group.PACKAGING}


class TestBalancesClose:
    @pytest.mark.parametrize("district", DISTRICTS)
    def test_remaining_more_flow_restores_mass(self, input_sets, district):
        assert result(input_sets[district]).coherent_amortized_items_balance is True

    @pytest.mark.parametrize("district", DISTRICTS)
    def test_not_wasted_more_waste_restores_food(self, input_sets, district):
        assert result(input_sets[district]).coherent_food_balance is True


class TestModuleTotalIsNotResidentialSector:
    """Le total « secteur residentiel » du classeur ajoute le stock des
    batiments residentiels, pas nous."""


    @pytest.mark.parametrize("district", DISTRICTS)
    def test_unknown_buildings_stock_gives_not_total_partial(
        self, input_sets, district
    ):
        r = result(input_sets[district])
        assert r.residential_sector_t(None) is None
        assert r.consumption_share(None) is None


class TestAppliancesIsCountsPorHousehold:
    """Le premier des deux points signales : la base n'est pas la population."""


    def test_ratio_is_in_kg_per_household_and_not_per_resident(self, input_sets):
        """140 kg d'acier par menage : 2 637 menages, pas 7 325 habitants."""
        r = result(input_sets["noisy_champ"]).item("electromenager_acier")
        assert r.headcount == pytest.approx(2637)
        assert r.mass_t == pytest.approx(140 / 1000 * 2637)
        assert r.mass_t != pytest.approx(140 / 1000 * 7325)


class TestRefusalCompute:
    def test_missing_population_is_not_zero_population(self):
        r = compute_consumption(
            ConsumptionInput(ratios={63: declared(182.5, source="releve")}),
            Profile.V1,
        )
        item = r.item("alimentation_vegetale")
        assert item.mass_t is None  # surtout pas 0.0
        assert ConsumptionAnomaly.MISSING_POPULATION in item.anomalies

    def test_missing_ratio_is_not_zero_ratio(self, input_sets):
        input_data = input_from(input_sets["noisy_champ"])
        ratios = dict(input_data.ratios)
        del ratios[75]  # bois du mobilier
        r = compute_consumption(
            ConsumptionInput(
                number_of_residents=input_data.number_of_residents,
                number_of_households=input_data.number_of_households,
                ratios=ratios,
            ),
            Profile.V1,
        )
        item = r.item("mobilier_bois")
        assert item.mass_t is None
        assert item.annual_flow_t is None
        assert ConsumptionAnomaly.MISSING_RATIO in item.anomalies
        assert r.group_mass_t(Group.FURNITURE) is None

    def test_unknown_declared_ratio_gives_not_zero(self, input_sets):
        input_data = input_from(input_sets["noisy_champ"])
        ratios = dict(input_data.ratios)
        ratios[81] = unknown(number_in_workbook=50.0)
        r = compute_consumption(
            ConsumptionInput(
                number_of_residents=input_data.number_of_residents,
                number_of_households=input_data.number_of_households,
                ratios=ratios,
            ),
            Profile.V1,
        )
        assert r.item("produits_courants_verre").mass_t is None

    def test_zero_lifetime_gives_not_zero(self, input_sets):
        input_data = input_from(input_sets["noisy_champ"])
        ratios = dict(input_data.ratios)
        ratios[97] = declared(0, unit="an", source="saisie utilisateur")
        r = compute_consumption(
            ConsumptionInput(
                number_of_residents=input_data.number_of_residents,
                number_of_households=input_data.number_of_households,
                ratios=ratios,
            ),
            Profile.V1,
        )
        item = r.item("electromenager_acier")
        assert ConsumptionAnomaly.ZERO_LIFETIME in item.anomalies
        assert item.annual_flow_t is None  # surtout pas 0.0
        assert item.remaining_stock_t is None
        # la masse, elle, reste calculable
        assert item.mass_t == pytest.approx(369.18)

    def test_missing_wastage_rate_gives_not_waste_zero(self, input_sets):
        input_data = input_from(input_sets["noisy_champ"])
        ratios = dict(input_data.ratios)
        del ratios[WASTAGE_RATE_ROW]
        r = compute_consumption(
            ConsumptionInput(
                number_of_residents=input_data.number_of_residents,
                number_of_households=input_data.number_of_households,
                ratios=ratios,
            ),
            Profile.V1,
        )
        assert r.organic_waste_t is None  # surtout pas 0.0
        assert (
            ConsumptionAnomaly.MISSING_WASTAGE_RATE in r.anomalies
        )

    def test_wastage_rate_above_is_flags(self, input_sets):
        input_data = input_from(input_sets["noisy_champ"])
        ratios = dict(input_data.ratios)
        ratios[WASTAGE_RATE_ROW] = declared(1.4, source="saisie utilisateur")
        r = compute_consumption(
            ConsumptionInput(
                number_of_residents=input_data.number_of_residents,
                number_of_households=input_data.number_of_households,
                ratios=ratios,
            ),
            Profile.V1,
        )
        assert (
            ConsumptionAnomaly.WASTAGE_RATE_OUTSIDE_INTERVAL in r.anomalies
        )
        # valeur conservee, pas plafonnee
        assert r.food_wastage_rate == pytest.approx(1.4)
        assert r.not_wasted_feed_t < 0

    def test_negative_ratio_is_flags_without_correction(self, input_sets):
        input_data = input_from(input_sets["noisy_champ"])
        ratios = dict(input_data.ratios)
        ratios[70] = declared(-69.4, source="saisie utilisateur")
        r = compute_consumption(
            ConsumptionInput(
                number_of_residents=input_data.number_of_residents,
                number_of_households=input_data.number_of_households,
                ratios=ratios,
            ),
            Profile.V1,
        )
        item = r.item("emballages_papier")
        assert ConsumptionAnomaly.NEGATIVE_RATIO in item.anomalies
        assert item.mass_t == pytest.approx(-508.355)


class TestProfileIsRequired:
    def test_calculation_without_profile_is_refuses(self, input_sets):
        with pytest.raises(TypeError):
            compute_consumption(input_from(input_sets["noisy_champ"]))  # type: ignore[call-arg]

    def test_chain_is_not_profile(self, input_sets):
        with pytest.raises(ValueError):
            compute_consumption(
                input_from(input_sets["noisy_champ"]), "v1"  # type: ignore[arg-type]
            )


    @pytest.mark.parametrize("district", DISTRICTS)
    def test_without_v1_total_metal_ratio_is_not_computable(
        self, input_sets, district
    ):
        """Consequence voulue de l'ajout : le metal est une donnee requise.

        Un flux reel dont on ignore la valeur rend le total inconnu. Il n'est
        surtout pas pris pour nul.
        """
        input_data = input_from(input_sets[district])
        v1 = compute_consumption(input_data, Profile.V1)
        assert v1.group_mass_t(Group.PACKAGING) is None
        assert v1.total_mass_t is None
        for key in NEW_ITEMS_IN_V1:
            assert v1.item(key).selected is True
            assert v1.item(key).mass_t is None
            assert ConsumptionAnomaly.MISSING_RATIO in v1.item(key).anomalies


class TestReferenceRatiosApplyNeverInSilence:
    def test_engine_substitutes_same_nothing(self):
        """Sans ratio saisi, la masse reste non calculable."""
        r = compute_consumption(
            ConsumptionInput(
                number_of_residents=declared(1000, unit="hab", source="INSEE"),
                number_of_households=declared(400, unit="menages", source="INSEE"),
            ),
            Profile.V1,
        )
        assert r.total_mass_t is None
        for item in r.items:
            assert item.mass_t is None

    @pytest.mark.parametrize("profile", list(Profile), ids=lambda p: p.value)
    def test_estimated_values_explicit_substitution_product(self, profile):
        """Elles ne viennent pas d'un releve : elles ne sont pas declarees."""
        input_data = input_from_reference_ratios(
            number_of_residents=declared(1000, unit="hab", source="INSEE"),
            number_of_households=declared(400, unit="menages", source="INSEE"),
            profile=profile,
        )
        assert input_data.ratios is not None
        for value in input_data.ratios.values():
            assert value.status is Status.ESTIMATED
            assert value.source
            assert value.estimation_method

        r = compute_consumption(input_data, profile)
        assert r.total_mass_t is not None
        # 140 kg par menage sur 400 menages
        assert r.item("electromenager_acier").mass_t == pytest.approx(56.0)


    def test_each_reference_ratio_carries_source_and_year(self):
        for inputs in REFERENCE_RATIOS.values():
            for row, ratio in inputs.items():
                assert ratio.source, row
                assert ratio.year, row

    def test_ratio_without_source_is_refuses(self):
        with pytest.raises(ValueError):
            ReferenceRatio(value=1.0, unit="kg", source="", year="2024")

    def test_ratio_without_year_is_refuses(self):
        with pytest.raises(ValueError):
            ReferenceRatio(value=1.0, unit="kg", source="Agreste", year="")


class TestRevisedWastageRate:
    """Source fournie par l'utilisatrice : ADEME, 60 kg/habitant/an."""

    def test_published_quantity(self):
        assert HOUSEHOLDS_WASTAGE_KG_PER_RESIDENT == 60.0

    def test_rate_is_quantity_derived(self):
        """60 kg rapportes aux 489 kg d'alimentation solide du profil V1."""
        assert V1_WASTAGE_RATE == pytest.approx(60.0 / 523.9)
        assert V1_WASTAGE_RATE == pytest.approx(0.11452, abs=1e-4)


    def test_derived_rate_falls_back_on_published_quantity(self):
        """Le controle qui justifie le quotient."""
        solid = (
            PLANT_FOOD_KG_PER_RESIDENT
            + ANIMAL_FOOD_KG_PER_RESIDENT
        )
        assert V1_WASTAGE_RATE * solid == pytest.approx(
            HOUSEHOLDS_WASTAGE_KG_PER_RESIDENT
        )

    def test_caveat_on_calculation_is_carried(self):
        v1 = REFERENCE_RATIOS[Profile.V1]
        assert any("calcule et non publie" in r for r in v1[66].caveats)


class TestRevisedPackaging:
    """France Strategie et Citeo : 79 kg/habitant/an mis en marche."""

    def test_total_published(self):
        assert PACKAGING_KG_PER_RESIDENT == 79.0

    def test_shares_by_material(self):
        shares = PACKAGING_MATERIALS_SHARE
        assert shares["verre"] == 0.494
        assert shares["papier_carton"] == 0.218
        assert shares["plastique"] == 0.218
        assert shares["metal"] == 0.065
        # la note totalise 99,5 %, et l'ecart n'est pas redistribue
        assert sum(shares.values()) == pytest.approx(0.995)

    def test_three_derived_ratios(self):
        v1 = REFERENCE_RATIOS[Profile.V1]
        assert v1[69].value == pytest.approx(79.0 * 0.218)   # plastique
        assert v1[70].value == pytest.approx(79.0 * 0.218)   # papier-carton
        assert v1[71].value == pytest.approx(79.0 * 0.494)   # verre


    def test_metal_is_modelled_now_in_v1(self):
        """Decision du 8 novembre : deux postes ajoutes, acier et aluminium."""
        metal = PACKAGING_KG_PER_RESIDENT * PACKAGING_MATERIALS_SHARE["metal"]
        assert metal == pytest.approx(5.135)

        materials = {p.material for p in ITEMS if p.group is Group.PACKAGING}
        assert ConsumptionMaterial.STEEL in materials
        assert ConsumptionMaterial.ALUMINUM in materials

        steel = NEW_V1_RATIOS["emballages_acier"].value
        aluminum = NEW_V1_RATIOS["emballages_aluminium"].value
        assert steel == pytest.approx(79.0 * 0.045)       # 3,555 kg, Citeo
        assert aluminum == pytest.approx(79.0 * 0.020)   # 1,580 kg, deduit
        assert steel + aluminum == pytest.approx(metal)

    def test_steel_share_comes_citeo(self):
        assert STEEL_SHARE_IN_PACKAGING == 0.045
        assert "citeo" in STEEL_PACKAGING_SOURCE.lower()
        assert "241 000" in STEEL_PACKAGING_SOURCE

    def test_aluminum_share_is_derived_and_flagged(self):
        assert ALUMINUM_SHARE_IN_PACKAGING == pytest.approx(0.020)
        caveats = NEW_V1_RATIOS["emballages_aluminium"].caveats
        assert any("soustraction" in r for r in caveats)

    def test_consequence_on_waste_chain_is_recorded(self):
        """Le point que l'utilisatrice a demande de surveiller.

        L'acier d'emballage rejoint l'acier du bati et des vehicules, et subit
        donc le meme taux de recyclage de 62 %, alors que Citeo en annonce
        92 % pour le seul acier d'emballage.
        """
        for key in NEW_ITEMS_IN_V1:
            caveats = NEW_V1_RATIOS[key].caveats
            assert any("chaine des dechets" in r for r in caveats), key
            assert any("92 %" in r for r in caveats), key

    def test_metal_items_are_annual_and_per_resident(self):
        """Comme les trois autres emballages : aucun stock residuel."""
        for key in NEW_ITEMS_IN_V1:
            item = next(p for p in ITEMS if p.key == key)
            assert item.regime is ConsumptionRegime.ANNUAL
            assert item.base is Base.RESIDENT
            assert item.lifetime_row is None

    def test_join_steel_aggregates_and_aluminum(self):
        """Acier et aluminium : les memes que le bati, les vehicules et l'electromenager."""
        steel = next(p for p in ITEMS if p.key == "emballages_acier")
        aluminum = next(p for p in ITEMS if p.key == "emballages_aluminium")
        assert steel.material_aggregate == "steel"
        assert aluminum.material_aggregate == "aluminum"


class TestV1ProfileFoodRatios:
    """Source retenue le 8 novembre 2026 : agriculture.gouv.fr, 2023-2024."""

    def test_plant_recomposition(self):
        """112 cereales + 48 pommes de terre + 28 sucre + 24 pommes
        + 24 tomates + 21 oranges + 11 huiles + 1,6 legumes secs."""
        assert PLANT_FOOD_KG_PER_RESIDENT == pytest.approx(269.6)

    def test_animal_recomposition(self):
        """119 produits laitiers + 88 viandes + 14 oeufs."""
        assert ANIMAL_FOOD_KG_PER_RESIDENT == pytest.approx(254.3)

    def test_thirteen_categories_are_all_classified(self):
        """Onze de l'infographie, plus le poisson et les legumes secs."""
        assert len(FOOD_CONSUMPTION) == 13
        assert {c.origin for c in FOOD_CONSUMPTION} == set(FoodOrigin)

    def test_9_november_both_additions_come_infographic_no(
        self,
    ):
        """Le ministere ne publie ni l'un ni l'autre en quantite."""
        additions = {
            c.label: c
            for c in FOOD_CONSUMPTION
            if c.label in ("poissons et produits de la mer", "legumes secs")
        }
        assert len(additions) == 2
        assert additions["poissons et produits de la mer"].quantity == 33.3
        assert "FranceAgriMer" in additions["poissons et produits de la mer"].note
        assert additions["legumes secs"].quantity == 1.6
        assert "Nutrimetrie" in additions["legumes secs"].note

    def test_wine_joins_water_in_drink(self):
        """Decision du 8 novembre : trois origines, donc le vin est compte."""
        wine = next(c for c in FOOD_CONSUMPTION if c.label == "vins")
        assert wine.origin is FoodOrigin.DRINK
        assert WINE_KG_PER_RESIDENT == pytest.approx(35.0)
        assert DRINK_KG_PER_RESIDENT == pytest.approx(
            WORKBOOK_DRINK_WATER_KG_PER_RESIDENT + WINE_KG_PER_RESIDENT
        )
        assert DRINK_KG_PER_RESIDENT == pytest.approx(582.5)

    def test_published_nothing_is_leaves_side(self):
        """Les onze categories se repartissent sans reste sur trois origines."""
        published = sum(c.quantity for c in FOOD_CONSUMPTION)
        distributed = (
            PLANT_FOOD_KG_PER_RESIDENT
            + ANIMAL_FOOD_KG_PER_RESIDENT
            + WINE_KG_PER_RESIDENT
        )
        assert distributed == pytest.approx(published)

    def test_mix_drink_two_provenances(self):
        """L'eau vient du classeur et n'a pas de source : c'est consigne."""
        v1 = REFERENCE_RATIOS[Profile.V1]
        assert any("provenance" in r or "a sourcer" in r for r in v1[65].caveats)


    def test_five_durations_without_source_are_marked(self):
        """S54 : hypothese sur la base d'observations des chercheurs."""
        v1 = REFERENCE_RATIOS[Profile.V1]
        for row in LIFETIME_ROWS_WITHOUT_SOURCE:
            assert any(
                "observations des chercheurs" in r for r in v1[row].caveats
            ), f"ligne {row} non marquee"
        assert LIFETIME_ROWS_WITHOUT_SOURCE == (76, 82, 83, 84, 91)

    def test_each_cited_revised_row_public_source(self):
        v1 = REFERENCE_RATIOS[Profile.V1]
        for row in (63, 64, 65):
            assert "agriculture.gouv.fr" in v1[row].source, row
            assert "2023-2024" in v1[row].year, row
        assert "ademe.fr" in v1[66].source
        for row in (69, 70, 71):
            assert "strategie-plan.gouv.fr" in v1[row].source, row
            assert "Citeo" in v1[row].source, row

    def test_twenty_four_twenty_five_ratios_are_sources(self, input_sets):
        """Correction du 8 novembre 2026.

        J'avais affirme que les ratios de consommation n'avaient aucune
        source, en ne regardant que la documentation des formules. Les sources
        sont en fait documentees entree par entree, et elles etaient deja
        dans le fichier de reference des statuts. Vingt-quatre des
        vingt-cinq entrees en portent une.
        """
        inputs = input_sets["noisy_champ"]
        rows = set(WORKBOOK_RATIOS)
        sources = {l: ratio_source(inputs, l) for l in rows}
        excluding = tuple(sorted(l for l, s in sources.items() if not s))
        assert excluding == RATIOS_WITHOUT_SOURCE_IN_WORKBOOK == (66,)
        assert len(rows) - len(excluding) == 24

    @pytest.mark.parametrize("district", DISTRICTS)
    def test_wastage_single_rate_is_not_source(self, input_sets, district):
        """Dans les deux quartiers, et c'est la seule dette qui reste."""
        assert ratio_source(input_sets[district], 66) == ""
        assert ratio_source(input_sets[district], 63) != ""

    def test_real_sources_replace_generic_text(self, input_sets):
        table = reference_ratios_from_inputs(
            input_sets["noisy_champ"], Profile.V1
        )
        # ADEME pour l'habillement, INSEE pour l'electromenager
        assert "ademe" in table[87].source.lower()
        assert "insee" in table[94].source.lower()
        # et le calcul du classeur est conserve avec la source
        assert "25% of all fibers" in table[87].source


    def test_caveats_accompany_both_ratios(self):
        v1 = REFERENCE_RATIOS[Profile.V1]
        assert any("perimetre incomplet" in r for r in v1[63].caveats)
        assert any("equivalent carcasse" in r for r in v1[64].caveats)


class TestCaveatsAreRecorded:
    @pytest.mark.parametrize("district", DISTRICTS)
    def test_base_per_household_is_explained(self, input_sets, district):
        r = result(input_sets[district])
        assert any("par menage" in e for e in r.explanations)

    @pytest.mark.parametrize("district", DISTRICTS)
    def test_buildings_exclusion_is_explained(self, input_sets, district):
        r = result(input_sets[district])
        assert any("secteur residentiel" in e for e in r.explanations)

    @pytest.mark.parametrize("district", DISTRICTS)
    def test_sankey_closure_convention_is_recorded(self, input_sets, district):
        r = result(input_sets[district])
        assert any("nourriture mangee" in e for e in r.explanations)
        assert any("Sankey" in e for e in r.explanations)

    @pytest.mark.parametrize("district", DISTRICTS)
    def test_single_residents_scope_is_records(self, input_sets, district):
        r = result(input_sets[district])
        assert any("personnes de passage" in e for e in r.explanations)
