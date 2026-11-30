"""Le controle qualite du profil V1, sur les sept quartiers.

Demande de l'utilisatrice, 11 novembre 2026 : avant de dessiner les sept
diagrammes, une suite qui verifie qu'il n'y a pas de probleme, et d'abord que
ce qui entre egale ce qui sort. Douze controles, appliques a Noisy Champ, a
Republique et aux cinq quartiers d'essai plausibles :

     1. entrees = sorties pour le quartier (controle de bouclage du classeur, etendu)
     2. chaque noeud du Sankey est equilibre
     3. sources = puits = stock du quartier
     4. aucune masse negative ni inconnue dans le Sankey
     5. chaque stock annualise se conserve : flux + restant = stock
     6. les taux de renouvellement de chaque categorie font 100 %
     7. chaque tonne de dechet a exactement une destination
     8. le stock par origine redonne le stock total
     9. les dechets collectes et le stock restant du Sankey redonnent ceux
        du moteur
    10. aucune donnee manquante : le calcul est complet
    11. aucune anomalie de module, hors les flottes de bus et de trains que la
        V1 exclut volontairement (D7)
    12. les resultats ne bougent pas : cibles validees et totaux des quartiers
        d'essai
"""

from __future__ import annotations

import math

import pytest

from backend.scientific import catalogue as cat
from backend.scientific.aggregation import Origin, compute_metabolism
from backend.scientific.inputs import load_reference_sets
from backend.scientific.modules.buildings import MATERIALS_BY_USE
from backend.scientific.profiles import Profile
from backend.scientific.sankey import build_sankey
from backend.scientific.sample_districts import PLAUSIBLE, shared_parameters

TOLERANCE = 1e-6
V1 = Profile.V1

# Les totaux attendus : cibles validees pour les deux quartiers reels,
# instantane du 11 novembre 2026 pour les quartiers d'essai.
EXPECTED = {
    "noisy_champ": (558_677.168200, 17_446.829723),
    "republique": (646_723.470640, 8_581.311927),
    # Les cibles avant S87-S88 (13 novembre 2026) : Noisy Champ 464 877,201717 t
    # et 13 165,522821 t/an ; Republique 635 928,032667 t et 7 891,209838 t/an.
    # Apres S88, avant S89 : 590 078,977717 t et 17 802,625636 t/an ;
    # 658 183,440667 t et 8 715,484209 t/an.
    #
    # beton RASMI des variantes depuis S78 : 208 312,45 t et 4 474,07 t/an avant ;
    # acier RASMI des variantes depuis S86 : 255 527,05 t et 4 841,28 t/an avant ;
    # granulats S88 : 258 973,33 t et 4 867,70 t/an avant
    "faubourg_ancien_brique": (276_794.75, 6_021.30),  # S93 ; 276 800,17 t et 6 021,52 t/an avant ; S89 ; 296 179,73 t et 6 245,71 t/an avant
    "centre_haussmannien": (732_110.79, 12_888.15),  # S93 ; 732 117,73 t et 12 888,43 t/an avant ; S89 ; 743 601,20 t et 13 025,21 t/an avant
    "lotissement_pavillonnaire": (157_079.02, 3_801.20),  # S93 ; 157 094,94 t et 3 801,83 t/an avant ; S89 ; 167 244,29 t et 3 904,36 t/an avant
    "zone_d_activite": (312_608.18, 8_346.48),  # S93 ; 312 609,71 t et 8 346,54 t/an avant ; S89 ; 328 498,07 t et 8 533,72 t/an avant
    "bourg_rural": (116_977.78, 2_250.09),  # S93 ; 117 011,65 t et 2 251,44 t/an avant ; S89 ; 122 133,06 t et 2 309,94 t/an avant
}
NAMES = list(EXPECTED)

# Les anomalies de module que la V1 produit volontairement.
ALLOWED_ANOMALIES = {"outside_v1_profile"}  # bus et trains hors perimetre (D7)


@pytest.fixture(scope="module")
def districts():
    input_sets = load_reference_sets()
    shared = shared_parameters()
    all_items = {"noisy_champ": input_sets["noisy_champ"], "republique": input_sets["republique"]}
    all_items.update({q.name: q.inputs(shared) for q in PLAUSIBLE})
    result = {}
    for name, inputs in all_items.items():
        m = compute_metabolism(inputs, V1, reference_ratios=True)
        result[name] = (inputs, m, build_sankey(m))
    return result


@pytest.mark.parametrize("name", NAMES)
class TestV1QualityCheck:
    def test_01_inputs_equal_outputs(self, districts, name):
        _, m, _ = districts[name]
        assert m.balance.closed is True, m.balance.gap_t

    def test_02_each_node_is_balanced(self, districts, name):
        _, _, sankey = districts[name]
        assert sankey.imbalances() == {}

    def test_sinks_03_sources_and_stock(self, districts, name):
        _, m, sankey = districts[name]
        assert sankey.sources_total_t == pytest.approx(m.stock_total_t, abs=TOLERANCE)
        assert sankey.sinks_total_t == pytest.approx(m.stock_total_t, abs=TOLERANCE)

    def test_04_no_negative_mass_unknown_nor(self, districts, name):
        _, _, sankey = districts[name]
        for a in sankey.edges:
            assert a.mass_t is not None, a
            assert not math.isnan(a.mass_t), a
            assert a.mass_t >= -1e-9, a

    def test_05_each_annualized_stock_keeps(self, districts, name):
        _, m, _ = districts[name]
        for f in m.flows.flows:
            if f.transition is None or not f.selected:
                continue
            t = f.transition
            assert t.annual_flow_t >= 0, f.key
            assert t.annual_flow_t + t.remaining_stock_t == pytest.approx(
                t.stock_initial_t, abs=TOLERANCE
            ), f.key

    def test_font_06_rate_hundred_for_hundred(self, districts, name):
        _, m, _ = districts[name]
        for f in m.flows.flows:
            if f.transition is not None and f.selected and f.transition.rate:
                assert f.transition.rate.subtotal == pytest.approx(1.0, abs=1e-9), f.key

    def test_07_each_waste_tonne_with_destination(self, districts, name):
        _, m, _ = districts[name]
        assert m.fate.closed_balance is True
        assert m.fate.total_directed_t == pytest.approx(m.flows.total_t, abs=TOLERANCE)
        for stream in m.fate.streams:
            assert stream.closed_balance is True, stream.material
            assert stream.anomalies == (), stream.material

    def test_08_stock_by_origin_restores_total(self, districts, name):
        _, m, _ = districts[name]
        subtotal = sum(v for o in Origin if (v := m.stocks.by_origin(o)) is not None)
        assert subtotal == pytest.approx(m.stock_total_t, abs=TOLERANCE)

    def test_09_sankey_restores_engine(self, districts, name):
        _, m, sankey = districts[name]
        assert sankey.entry("collected waste") == pytest.approx(m.flows.total_t, abs=TOLERANCE)
        assert sankey.entry("stock") == pytest.approx(
            m.flows.total_remaining_stock_t, abs=TOLERANCE
        )

    def test_10_calculation_is_complete(self, districts, name):
        _, m, _ = districts[name]
        assert m.is_complete
        assert m.stocks.not_computable_sources == ()
        assert m.flows.not_computable_sources == ()

    def test_11_no_module_anomaly(self, districts, name):
        _, m, _ = districts[name]
        modules = ("buildings", "infrastructures", "vegetation", "consumption",
                   "transports", "production", "agriculture")
        for module in modules:
            result = getattr(m.state, module)
            if result is None:
                continue
            for anomaly in getattr(result, "anomalies", ()):
                assert anomaly.value in ALLOWED_ANOMALIES, (module, anomaly)
        if m.state.buildings is not None and m.state.buildings.agricultural:
            assert m.state.buildings.agricultural.anomalies == ()

    def test_12_results_move_not(self, districts, name):
        _, m, _ = districts[name]
        stock, flows = EXPECTED[name]
        precision = 1e-6 if name in ("noisy_champ", "republique") else 0.01
        assert m.stock_total_t == pytest.approx(stock, abs=precision)
        assert m.total_annual_flow_t == pytest.approx(flows, abs=precision)


@pytest.mark.parametrize("district", PLAUSIBLE, ids=lambda q: q.name)
def test_font_materials_shares_hundred_for_hundred(district):
    """Le catalogue de chaque quartier d'essai : des repartitions completes."""
    inputs = district.inputs(shared_parameters())
    for use, area_row in cat.AREA_ROW.items():
        materials = MATERIALS_BY_USE[use]
        if len(materials) == 1 or not inputs.value(area_row).number:
            continue
        subtotal = sum(
            inputs.value(cat.SHARE_ROW[(use, m)]).number for m in materials
        )
        assert subtotal == pytest.approx(1.0), use
