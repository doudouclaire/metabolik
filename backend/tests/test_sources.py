"""Le registre des sources doit rester synchrone avec le moteur.

Ce fichier existe pour une seule raison : empecher `docs/SOURCES.md` de
mentir. Il est engendre depuis le code, et ce test echoue des qu'un
coefficient change sans que le document soit reecrit.

Depuis le chantier R2 (27 novembre 2026), le registre se lit dans les donnees du
moteur (`backend/scientific/data/`) et non plus dans le classeur. Ces tests n'ont besoin que de
`docs/SOURCES.md`, le fichier qu'ils verifient, qui part dans le depot public.
"""

from __future__ import annotations

import re

import pytest

from backend.scientific import sources
from backend.scientific.inputs import load_reference_sets
from backend.scientific.reference_data import load_workbook_rows

DATE_ROW = re.compile(r"^Engendré le \d{4}-\d{2}-\d{2}\.$")


def without_date(text: str) -> list[str]:
    """La date d'engendrement change chaque jour : elle ne compte pas."""
    return [l for l in text.splitlines() if not DATE_ROW.match(l)]


@pytest.fixture(scope="module")
def document() -> str:
    return sources.generate()


class TestDepositFileIsWithDay:
    def test_file_exists(self):
        assert sources.SOURCES_FILE.is_file(), (
            "docs/SOURCES.md est absent : lancer "
            "`python -m backend.scientific.sources`"
        )

    def test_matches_to_engine(self, document):
        """Le test qui garantit que le document ne peut pas se desynchroniser."""
        present = sources.SOURCES_FILE.read_text(encoding="utf-8")
        assert without_date(present) == without_date(document), (
            "docs/SOURCES.md ne correspond plus au code. Relancer "
            "`python -m backend.scientific.sources` et commiter le resultat."
        )

    def test_announces_is_generates(self, document):
        assert "Fichier engendré" in document
        assert "ne doit pas être modifié à la main" in document


class TestFiveSections:
    @pytest.mark.parametrize(
        "title",
        [
            "## 1. Comment lire ce document",
            "## 2. Les entrées saisies pour un quartier",
            "## 3. Les coefficients internes au moteur",
            "## 4. Les valeurs que j'ai calculées moi-même",
            "## 5. Les modes de calcul, module par module",
        ],
    )
    def test_section_is_present(self, document, title):
        assert title in document

    @pytest.mark.parametrize("name,start,end", sources.SECTIONS)
    def test_each_interface_section_with_table(
        self, document, name, start, end
    ):
        assert f"### {name}" in document

    @pytest.mark.parametrize("title,path", sources.MODULES)
    def test_each_module_with_calculation_mode(self, document, title, path):
        assert f"### {title}" in document
        assert f"*`{path}`*" in document


class TestInputsAreAll:
    def test_151_inputs_appear(self, document, ):
        # les 151 entrees du classeur : celles du moteur hors formulaire V1
        # (entrees 300 et suivantes), plus les entrees 9 a 18 (S83)
        rows = [row for row in load_reference_sets()["noisy_champ"].values if row < 300]
        rows += list(load_workbook_rows()["noisy_champ"].values)
        assert len(rows) == 151
        missing = [row for row in rows if f"\n| {row} | " not in document]
        assert missing == []

    def test_counts_sources_is_announces(self, document):
        """Le document doit dire lui-meme sa couverture."""
        assert re.search(
            r"\*\*Couverture d'ensemble : \d+ entrées sourcées sur \d+\.\*\*",
            document,
        )

    def test_unknown_statuses_are_put_in_evidence(self, document):
        """Une donnee inconnue ne doit pas passer pour une donnee ordinaire.

        Il n'en reste qu'une au 9 novembre 2026, le nombre de trains de
        Republique. Le document doit continuer de la distinguer.
        """
        assert "declaree / **inconnue**" in document
        assert "\n| 117 | " in document  # le nombre de trains de Republique

    def test_workbook_calculation_mode_is_taken_over(self, document):
        """Un echantillon : le calcul du plastique d'emballage."""
        assert "0,45*70Kg" in document
        assert "1600kg of furniture" in document


class TestCoefficientsAreAll:
    @pytest.mark.parametrize(
        "coefficient",
        [
            "haussmannian_limestone",
            "individual_steel_per_m2",
            "individual_millstone",
            "biomass_by_tree_t",
            "roadway_asphalt_t_per_m2",
            "rails_steel_t_per_m",
        ],
    )
    def test_coefficient_appears(self, document, coefficient):
        assert f"`{coefficient}`" in document


    def test_animals_parameters_are_not_validated_flagged_more(
        self, document
    ):
        """Valides le 9 novembre 2026 : l'avertissement doit disparaitre."""
        assert "non validé par l'utilisatrice" not in document

    def test_consumption_25_ratios_appear(self, document):
        from backend.scientific.modules.household_consumption import (
            WORKBOOK_RATIOS,
        )

        for row in WORKBOOK_RATIOS:
            assert f"\n| {row} | " in document, row

    def test_added_items_in_v1_appear(self, document):
        from backend.scientific.modules.household_consumption import (
            NEW_ITEMS_IN_V1,
        )

        for key in NEW_ITEMS_IN_V1:
            assert f"`{key}`" in document, key


class TestDerivedValuesAreAllDeclared:
    def test_y_in_with_twelve(self):
        """Sept au 8 novembre, plus les cinq de la brique le 9 novembre."""
        # 3 du bati agricole, 4 du bois (CNDB, S87), 3 des granulats (S88)
        assert len(sources.derived_values()) == 26  # + 4 bois des typologies (S89)

    @pytest.mark.parametrize(
        "derived", sources.derived_values(), ids=lambda d: d.label
    )
    def test_each_carries_derivation_and_caveat(self, derived):
        assert derived.derivation.strip()
        assert derived.caveat.strip()
        assert derived.value.strip()

    @pytest.mark.parametrize(
        "derived", sources.derived_values(), ids=lambda d: d.label
    )
    def test_each_appears_in_document(self, document, derived):
        assert f"### {derived.label} — {derived.value}" in document
        assert "**Dérivation.**" in document

    def test_document_says_which_are_not_published(self, document):
        assert "n'est publiée en l'état" in document
        assert "ne se fait pas passer pour une donnée publiée" in document

    def test_derived_wastage_rate_is_declared(self):
        labels = [d.label for d in sources.derived_values()]
        assert "Taux de gaspillage alimentaire, profil V1" in labels

    def test_derived_aluminum_share_is_declared(self):
        derived = next(
            d
            for d in sources.derived_values()
            if "aluminium" in d.label
        )
        assert "moins" in derived.derivation
        assert "Citeo" in derived.derivation
        assert "soustraction" in derived.caveat
        assert "publie nulle part" in derived.caveat


class TestPutInForm:
    def test_no_vertical_bar_breaks_table(self, document):
        """Les sources du classeur contiennent des URL et des separateurs."""
        for num, row in enumerate(document.splitlines(), start=1):
            if not row.startswith("|"):
                continue
            # une ligne de tableau doit avoir le meme nombre de colonnes que
            # son en-tete : on verifie au moins qu'elle est bien fermee
            assert row.rstrip().endswith("|"), (num, row[:80])

    def test_empty_values_are_returned_by_dash(self, document):
        assert "| — |" in document

    def test_writing_is_idempotent(self, tmp_path):
        """Engendrer deux fois donne le meme texte."""
        a = sources.write(tmp_path / "a.md").read_text(encoding="utf-8")
        b = sources.write(tmp_path / "b.md").read_text(encoding="utf-8")
        assert a == b

    def test_document_is_consistent(self, document):
        """Un garde-fou grossier contre une generation tronquee."""
        assert len(document.splitlines()) > 900
