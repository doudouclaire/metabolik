"""Les codes des enumerations sont anglais et stables ; l'affichage reste francais.

Chantier 2 de la traduction (13 novembre 2026) : chaque code est le nom
anglais de son membre, en minuscules, sauf les noms de matieres du registre et
les unites. Ces codes seront ecrits dans la base de donnees : les changer
plus tard demanderait de reecrire les donnees enregistrees.
"""

from __future__ import annotations

import pytest

from backend.scientific.french_labels import FRENCH_CODE, french, from_french
from backend.scientific.modules.agriculture.crops import Crop
from backend.scientific.modules.buildings import BuildingUse
from backend.scientific.modules.transport import Fleet, Unit
from backend.scientific.modules.waste import Destination
from backend.scientific.profiles import Profile
from backend.scientific.stocks import Origin
from backend.scientific.values import Status

STORED = [Status, Profile, Origin, Destination, BuildingUse, Crop, Fleet]


@pytest.mark.parametrize("enum_type", STORED, ids=lambda e: e.__name__)
def test_stored_codes_are_lowercase_english_names(enum_type):
    for member in enum_type:
        assert member.value == member.name.lower(), member


def test_main_codes():
    assert Status.DECLARED.value == "declared"
    assert Status.EXPLICIT_ZERO.value == "explicit_zero"
    assert Profile.V1.value == "v1"
    assert Origin.BUILDINGS.value == "buildings"
    assert Destination.RECYCLING.value == "recycling"
    assert Unit.KILOGRAM_PER_VEHICLE.value == "kg/vehicle"


def test_display_keeps_the_former_french_word():
    assert french(Status.DECLARED) == "declaree"
    assert french(Profile.V1) == "scientifique_v1"
    assert french(BuildingUse.INDUSTRIAL) == "industriel"
    assert french(Crop.CEREALS) == "cereales"


def test_untranslated_codes_are_shown_as_they_are():
    from backend.scientific.materials import Material

    assert french(Material.TIMBER) == "timber"


def test_reading_former_french_codes():
    assert from_french(Status, "zero_explicite") is Status.EXPLICIT_ZERO
    with pytest.raises(ValueError, match="code francais inconnu"):
        from_french(Status, "declared")


def test_the_121_translated_codes_are_all_recorded():
    # 121, plus les deux composants de granulats de S88
    assert len(FRENCH_CODE) == 123
    for (enum_name, member_name), former in FRENCH_CODE.items():
        assert former != member_name.lower(), (enum_name, member_name)
