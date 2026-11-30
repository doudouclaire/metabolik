"""La construction bois, decision S76 du 11 novembre 2026, revue par S87.

Meme strategie que la brique : la geometrie de la typologie est gardee
(verre, tuiles). Depuis S87 (13 novembre 2026), le bois vient du CNDB (tout
le bois du batiment, 2005 pour la maison, 2013 pour le collectif) et
remplace celui de la typologie. Duree de vie : 100 ans (CODIFAB).
"""

from __future__ import annotations

import pytest

from backend.scientific.aggregation import compute_metabolism
from backend.scientific.modules import buildings as b
from backend.scientific.modules.buildings import (
    BuildingMaterial as MB,
    EnvelopeMaterial as ME,
    BuildingsInput,
    Typology,
    BuildingUse as U,
)
from backend.scientific.profiles import Profile
from backend.scientific.values import declared, explicit_zero

V1 = Profile.V1


def _input(**areas):
    nothing = explicit_zero("essai", unit="m2")
    field_names = {field_name: nothing for field_name in b.PAIR_FIELD.values()}
    for field_name, m2 in areas.items():
        field_names[field_name] = declared(m2, unit="m2", source="essai")
    return BuildingsInput(**field_names)


class TestCoefficients:
    def test_rasmi_medians(self):
        """Les medianes RASMI, gardees pour memoire depuis S87."""
        assert b.RASMI_INDIVIDUAL_TIMBER_FRAME_PER_M2 == pytest.approx(0.11025)
        assert b.RASMI_COLLECTIVE_TIMBER_FRAME_PER_M2 == pytest.approx(0.149)
        assert b.RASMI_COMMERCIAL_TIMBER_FRAME_PER_M2 == pytest.approx(0.005)

    def test_cndb_volumes(self):
        """S87 : tout le bois du batiment, mesure par le CNDB, x 0,42 t/m3."""
        assert b.CNDB_COLLECTIVE_WOOD_DM3_PER_M2 == 144.0
        assert b.CNDB_INDIVIDUAL_WOOD_DM3_PER_M2 == 107.0
        assert b.COLLECTIVE_TIMBER_FRAME_PER_M2 == pytest.approx(0.06048)
        assert b.INDIVIDUAL_TIMBER_FRAME_PER_M2 == pytest.approx(0.04494)
        # S77 : le commercial prend la valeur du collectif en proxy
        assert b.COMMERCIAL_TIMBER_FRAME_PER_M2 == pytest.approx(0.06048)
        assert "proxy" in b.COMMERCIAL_TIMBER_FRAME_CAVEAT
        assert "CNDB" in b.CNDB_SOURCE and "2013" in b.CNDB_SOURCE
        assert "2005" in b.CNDB_INDIVIDUAL_SOURCE

    def test_lifetime(self):
        assert b.WOOD_LIFETIME_YEARS == 100.0
        assert b.V1_MATERIAL_LIFETIME[ME.WOOD] == 100.0
        assert "CODIFAB" in b.WOOD_LIFETIME_SOURCE

    def test_three_uses_allow_wood(self):
        for use in (U.COLLECTIVE_HOUSING, U.INDIVIDUAL_HOUSING,
                      U.COMMERCIAL_PUBLIC):
            assert ME.WOOD in b.MATERIALS_BY_USE[use]
        assert ME.WOOD not in b.MATERIALS_BY_USE[U.INDUSTRIAL]


class TestStock:
    def test_house_in_wood(self):
        """Bois CNDB total (S87), plus les tuiles et le verre de la maison."""
        r = b.compute_buildings(_input(wood_individual_housing_m2=1_000), V1)
        stocks = r.by_typology(Typology.RESIDENTIAL).stocks_t
        assert stocks[MB.TIMBER_FRAME] == pytest.approx(44.94)
        # le bois de la typologie n'est plus ajoute (S87)
        assert stocks[MB.WOOD] == pytest.approx(0.0)
        assert stocks[MB.TERRACOTTA] == pytest.approx(45.0)  # tuiles
        assert stocks[MB.GLASS] == pytest.approx(15.0)
        # ni beton ni acier, comme la brique (S32)
        assert stocks[MB.CONCRETE] == pytest.approx(0.0)
        assert stocks[MB.STEEL] == pytest.approx(0.0)

    def test_building_and_commercial(self):
        r = b.compute_buildings(
            _input(wood_collective_housing_m2=1_000, commercial_wood_m2=1_000), V1
        )
        res = r.by_typology(Typology.RESIDENTIAL).stocks_t
        com = r.by_typology(Typology.COMMERCIAL_PUBLIC).stocks_t
        # S87 : 144 dm3/m2 x 0,42 t/m3, sans le bois de la typologie
        assert res[MB.TIMBER_FRAME] == pytest.approx(60.48)
        assert res[MB.WOOD] == pytest.approx(0.0)
        assert com[MB.TIMBER_FRAME] == pytest.approx(60.48)
        assert com[MB.WOOD] == pytest.approx(0.0)


def test_reference_districts_move_not():
    from backend.scientific.inputs import load_reference_sets

    input_sets = load_reference_sets()
    nc = compute_metabolism(input_sets["noisy_champ"], V1, reference_ratios=True)
    rep = compute_metabolism(input_sets["republique"], V1, reference_ratios=True)
    assert nc.stock_total_t == pytest.approx(558_677.168200, abs=1e-6)
    assert rep.stock_total_t == pytest.approx(646_723.470640, abs=1e-6)
