"""Le dessin du Sankey : un graphe deja equilibre, mis en page en SVG.

Ce module ne calcule rien. Il prend un `Sankey` (voir `sankey.py`) et le
dessine en colonnes, sur le modele des diagrammes tires du classeur
d'origine : matieres premieres a gauche,
traitement des dechets a droite, une echelle commune a tout le diagramme.

Aucune dependance : le SVG est ecrit a la main, et s'ouvre dans n'importe quel
navigateur.

    python -m backend.scientific.sankey_drawing bourg_rural zone_d_activite
"""

from __future__ import annotations

import html
from dataclasses import dataclass
from typing import Callable

from .sankey import (
    CATEGORIES,
    COMPONENTS,
    COMPOSITES,
    DESTINATIONS,
    FATES,
    RAW_MATERIALS,
    DISPLAY_LABEL,
    RESIDUES,
    DISTRICT_OUTPUTS,
    TREATMENTS,
    Sankey,
)

WIDTH = 2000
HEIGHT = 1400
TOP_MARGIN = 210
BOTTOM_MARGIN = 40
LEFT_MARGIN = 230
RIGHT_MARGIN = 230
NODE_WIDTH = 8
GAP = 9
MIN_HEIGHT = 0.8
# La place minimale reservee a un noeud : une ligne d'etiquette.
MIN_SLOT = 13

# Les couleurs des colonnes, proches de celles des diagrammes du classeur.
COLUMN_COLOR = {
    0: "#2a7f86",
    1: "#4f9d7f",
    2: "#c3b743",
    3: "#c4622d",
    4: "#f09a52",
    5: "#c9b74f",
    6: "#7cbf9d",
    7: "#3d8f5f",
    8: "#5b8db8",
}

# L'ordre des noeuds dans chaque colonne, de haut en bas.
MATERIALS_ORDER = (
    "aggregate", "cement", "terracotta", "glass", "steel", "aluminum",
    "iron", "iron (production)", "zinc", "wood", "paper", "plastic", "rubber",
    "asphalt", "pavings", "fertiliser",
)
DETAIL_PREFIXES_ORDER = ("_s", "_c", "_w")
DETAIL_MATERIALS_ORDER = (
    "limestone", "millstone", "concrete", "terracotta", "granite", "iron", "steel",
    "aluminum", "zinc", "wood", "asphalt", "rubber", "plastic", "paper",
    "glass", "clothing", "organic product", "organic waste", "food", "drink",
)


def _rank(name: str, column: int) -> tuple:
    lists = {
        0: RAW_MATERIALS + RESIDUES,
        1: MATERIALS_ORDER,
        2: COMPOSITES,
        3: COMPONENTS,
        4: CATEGORIES,
        5: FATES,
        6: ("stock", "consumed", "collected waste"),
        8: ("recycled", "composted", "incinerated", "landfill", "exported waste"),
    }
    if column == 7:
        if name in DISTRICT_OUTPUTS:
            # entre le consomme et les dechets
            return (1.5, DISTRICT_OUTPUTS.index(name))
        suffix = name[-2:]
        base = name[:-2]
        return (
            DETAIL_PREFIXES_ORDER.index(suffix),
            DETAIL_MATERIALS_ORDER.index(base)
            if base in DETAIL_MATERIALS_ORDER else 99,
        )
    col_list = lists.get(column, ())
    return (col_list.index(name) if name in col_list else 99, name)


def _size(value: float) -> str:
    # 11.0 s'ecrit 11 : le dessin valide (text_scale = 1) reste identique, octet pour octet.
    return f"{value:g}"


def _tonnes(value: float) -> str:
    return f"{value:,.0f}".replace(",", " ")


@dataclass
class _Box:
    name: str
    column: int
    mass: float
    x: float = 0.0
    y: float = 0.0
    h: float = 0.0


def draw(
    sankey: Sankey,
    title: str,
    subtitles: tuple[str, ...] = (),
    label: Callable[[str], str] | None = None,
    text_scale: float = 1.0,
    footnote: str = "",
) -> str:
    """Le SVG du diagramme. Les noeuds et aretes nuls ne sont pas dessines.

    `label` : le nom affiche d'un noeud (par exemple `sankey_french.french_node`) ; par defaut,
    le nom anglais du graphe, celui des dessins valides.

    `text_scale` : agrandit les etiquettes des noeuds (1 : le dessin valide). La place reservee a
    chaque noeud grandit d'autant, pour que les etiquettes ne se chevauchent pas.
    `footnote` : une note en bas du dessin (par exemple, la cle des abreviations).
    """
    min_slot = MIN_SLOT * text_scale
    shown = label or (lambda name: DISPLAY_LABEL.get(name, name))
    if not sankey.is_computable:
        raise ValueError(
            "diagramme non calculable : une masse au moins est inconnue, et "
            "un dessin la ferait passer pour nulle"
        )

    edges = [a for a in sankey.edges if a.mass_t and a.mass_t > 1e-9]
    masses: dict[str, float] = {}
    for a in edges:
        for name in (a.source, a.target):
            masses[name] = max(
                sankey.entry(name) or 0.0, sankey.output(name) or 0.0
            )

    boxes = {
        name: _Box(name, sankey.column(name), mass)
        for name, mass in masses.items()
    }
    columns: dict[int, list[_Box]] = {}
    for b in boxes.values():
        columns.setdefault(b.column, []).append(b)
    for col_list in columns.values():
        col_list.sort(key=lambda b: _rank(b.name, b.column))

    # --- une echelle commune, fixee par la colonne la plus chargee ---
    # Chaque noeud occupe au moins une ligne d'etiquette : on reduit
    # l'echelle jusqu'a ce que toutes les colonnes tiennent.
    available = HEIGHT - TOP_MARGIN - BOTTOM_MARGIN
    scale = min(
        (available - GAP * (len(col_list) - 1)) / sum(b.mass for b in col_list)
        for col_list in columns.values()
    )
    for _ in range(50):
        need = max(
            sum(max(b.mass * scale, min_slot) for b in col_list)
            + GAP * (len(col_list) - 1)
            for col_list in columns.values()
        )
        if need <= available:
            break
        scale *= 0.97

    step = (WIDTH - LEFT_MARGIN - RIGHT_MARGIN - NODE_WIDTH) / 8
    for column in sorted(columns):
        col_list = columns[column]
        y = TOP_MARGIN
        if column == 8:
            # le traitement en face des dechets, comme dans le classeur
            waste = [b for b in columns.get(7, []) if b.name.endswith("_w")]
            if waste:
                y = min(b.y for b in waste)
        for b in col_list:
            b.x = LEFT_MARGIN + column * step
            b.h = max(b.mass * scale, MIN_HEIGHT)
            b.y = y
            y += max(b.h, min_slot) + GAP

    total = sankey.sources_total_t or 0.0

    # --- les rubans, empiles dans l'ordre des noeuds qu'ils relient ---
    start = {name: 0.0 for name in boxes}
    arrival = {name: 0.0 for name in boxes}
    ribbons: list[str] = []
    centre = lambda b: b.y + b.h / 2
    for a in sorted(
        edges,
        key=lambda a: (centre(boxes[a.source]), centre(boxes[a.target])),
    ):
        s, c = boxes[a.source], boxes[a.target]
        e = max(a.mass_t * scale, 0.3)
        y0 = s.y + start[a.source]
        y1 = c.y + arrival[a.target]
        start[a.source] += a.mass_t * scale
        arrival[a.target] += a.mass_t * scale
        x0, x1 = s.x + NODE_WIDTH, c.x
        xm = (x0 + x1) / 2
        ribbons.append(
            f'<path d="M{x0:.1f},{y0:.2f} C{xm:.1f},{y0:.2f} {xm:.1f},{y1:.2f} '
            f'{x1:.1f},{y1:.2f} L{x1:.1f},{y1 + e:.2f} C{xm:.1f},{y1 + e:.2f} '
            f'{xm:.1f},{y0 + e:.2f} {x0:.1f},{y0 + e:.2f} Z" '
            f'fill="{COLUMN_COLOR[s.column]}" fill-opacity="0.38">'
            f"<title>{html.escape(shown(a.source))} → {html.escape(shown(a.target))} : "
            f"{_tonnes(a.mass_t)} t</title></path>"
        )

    # --- les noeuds et leurs etiquettes ---
    # S82 : les noeuds n'affichent que leur valeur absolue, sans pourcentage.
    nodes: list[str] = []
    for b in boxes.values():
        nodes.append(
            f'<rect x="{b.x:.1f}" y="{b.y:.2f}" width="{NODE_WIDTH}" '
            f'height="{b.h:.2f}" fill="{COLUMN_COLOR[b.column]}"/>'
        )
        on_left = b.column == 0
        tx = b.x - 6 if on_left else b.x + NODE_WIDTH + 6
        anchor = "end" if on_left else "start"
        ty = b.y + max(b.h, min_slot) / 2 + 4 * text_scale
        value = _tonnes(b.mass)
        nodes.append(
            f'<text x="{tx:.1f}" y="{ty:.1f}" text-anchor="{anchor}" class="nom">'
            f'{html.escape(shown(b.name))} '
            f'<tspan class="val">{value}</tspan></text>'
        )

    # --- titre et echelle ---
    reference = 10 ** max(0, len(str(int(total))) - 2) if total else 1000
    rows = [
        f'<text x="80" y="90" class="titre">{html.escape(title)}</text>',
    ]
    for i, under in enumerate(subtitles):
        rows.append(
            f'<text x="80" y="{125 + 32 * i}" class="sous">{html.escape(under)}</text>'
        )
    rows.append(
        f'<rect x="1700" y="70" width="{NODE_WIDTH}" '
        f'height="{reference * scale:.2f}" fill="#222"/>'
        f'<text x="1720" y="{78 + reference * scale / 2:.1f}" class="sous">'
        f"{_tonnes(reference)} t</text>"
    )

    if footnote:
        rows.append(
            f'<text x="80" y="{HEIGHT - 12}" class="note">{html.escape(footnote)}</text>'
        )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" '
        f'width="{WIDTH}" height="{HEIGHT}" font-family="Helvetica, Arial, sans-serif">'
        "<style>"
        ".titre{font-size:30px;font-weight:700;fill:#111}"
        ".sous{font-size:24px;fill:#222}"
        f".nom{{font-size:{_size(11 * text_scale)}px;fill:#222}}"
        f".val{{font-size:{_size(10 * text_scale)}px;fill:#666}}"
        + (".note{font-size:16px;fill:#444}" if footnote else "")
        + "</style>"
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="#fff"/>'
        + "".join(rows)
        + "".join(ribbons)
        + "".join(nodes)
        + "</svg>"
    )


LABELS = {
    "noisy_champ": "Noisy-Champs",
    "republique": "République",
    "faubourg_ancien_brique": "Faubourg ancien en brique (essai)",
    "centre_haussmannien": "Centre haussmannien (essai)",
    "lotissement_pavillonnaire": "Lotissement pavillonnaire (essai)",
    "zone_d_activite": "Zone d'activité (essai)",
    "bourg_rural": "Bourg rural (essai)",
}


def _principal(names: list[str]) -> None:  # pragma: no cover
    from pathlib import Path

    from .aggregation import compute_metabolism
    from .inputs import PROJECT_ROOT, load_reference_sets
    from .profiles import Profile
    from .sankey import build_sankey

    folder = PROJECT_ROOT / "docs" / "sankey-v1"
    folder.mkdir(parents=True, exist_ok=True)
    input_sets = load_reference_sets()

    for name in names:
        if name in input_sets:
            inputs, label = input_sets[name], name
        else:
            from .sample_districts import ALL, shared_parameters

            district = next(q for q in ALL if q.name == name)
            inputs = district.inputs(shared_parameters())
            label = name
        label = LABELS.get(name, label)
        m = compute_metabolism(
            inputs, Profile.V1, reference_ratios=True
        )
        sankey = build_sankey(m)
        residents = inputs.value(3)
        population = (
            f"Population : {_tonnes(residents.number)} habitants"
            if residents is not None and residents.number is not None
            else "Population : non renseignee"
        )
        svg = draw(
            sankey,
            label.upper(),
            (
                population,
                f"Total : {_tonnes(sankey.sources_total_t)} t — profil V1",
            ),
        )
        path = Path(folder) / f"{name}.svg"
        path.write_text(svg, encoding="utf-8")
        print(path)


if __name__ == "__main__":  # pragma: no cover
    import sys

    _principal(sys.argv[1:])
