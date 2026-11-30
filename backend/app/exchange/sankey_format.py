"""Le format d'un Sankey : noeuds (nom, colonne) et aretes (source, cible, masse en t).

Une arete non calculable porte `null`, jamais 0.
"""

from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from backend.scientific.sankey import Sankey

Tonnes = Annotated[float, Field(allow_inf_nan=False)] | None


class NodeModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str
    column: int


class EdgeModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    source: str
    target: str
    mass_t: Tonnes


class SankeyModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    profile: str
    is_computable: bool
    nodes: list[NodeModel]
    edges: list[EdgeModel]
    sources_total_t: Tonnes
    sinks_total_t: Tonnes
    # Les noeuds intermediaires dont l'entree differe de la sortie : vide si juste.
    imbalances: dict[str, Tonnes]

    @classmethod
    def from_sankey(cls, sankey: Sankey) -> "SankeyModel":
        return cls(
            profile=sankey.profile.value,
            is_computable=sankey.is_computable,
            nodes=[NodeModel(name=n.name, column=n.column) for n in sankey.nodes],
            edges=[
                EdgeModel(source=a.source, target=a.target, mass_t=a.mass_t)
                for a in sankey.edges
            ],
            sources_total_t=sankey.sources_total_t,
            sinks_total_t=sankey.sinks_total_t,
            imbalances=sankey.imbalances(),
        )
