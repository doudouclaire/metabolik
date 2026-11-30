"""Le format d'un resultat de calcul : stocks, flux annuels, devenir des dechets, bilan.

Format de sortie seulement : on ne le relit jamais pour calculer. Une valeur
non calculable vaut `null`, jamais 0 ; un nombre infini ou NaN fait echouer la
conversion plutot que de s'afficher.
"""

from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from backend.scientific import ENGINE_VERSION
from backend.scientific.aggregation import Metabolism

Tonnes = Annotated[float, Field(allow_inf_nan=False)] | None


class _Output(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class StockLine(_Output):
    key: str
    label: str
    material: str
    origin: str
    selected: bool
    value_t: Tonnes


class FlowLine(_Output):
    key: str
    material: str
    origin: str
    selected: bool
    annual_flow_t: Tonnes
    remaining_stock_t: Tonnes


class WasteStreamLine(_Output):
    material: str
    label: str
    annual_flow_t: Tonnes
    upstream_rate: Tonnes
    remainder_t: Tonnes
    by_destination_t: dict[str, Tonnes]
    anomalies: list[str]
    explanations: list[str]


class BalanceModel(_Output):
    """Entrees = sorties (controle de bouclage du classeur). `closed` vaut null si non calculable."""

    inputs_t: Tonnes
    annual_flows_t: Tonnes
    remaining_stock_t: Tonnes
    consumed_t: Tonnes
    exported_t: Tonnes
    exported_agricultural_t: Tonnes
    bio_process_t: Tonnes
    outputs_t: Tonnes
    gap_t: Tonnes
    closed: bool | None


class MetabolismResult(_Output):
    engine_version: str
    profile: str
    reference_ratios: bool
    is_complete: bool
    stock_total_t: Tonnes
    annual_flow_total_t: Tonnes
    stocks: list[StockLine]
    stocks_by_material: dict[str, Tonnes]
    stocks_by_origin: dict[str, Tonnes]
    flows: list[FlowLine]
    flows_by_material: dict[str, Tonnes]
    flows_by_origin: dict[str, Tonnes]
    waste: list[WasteStreamLine]
    waste_by_destination_t: dict[str, Tonnes]
    balance: BalanceModel
    not_computable_sources: list[str]
    anomalies: list[str]
    explanations: list[str]

    @classmethod
    def from_metabolism(
        cls, m: Metabolism, *, reference_ratios: bool
    ) -> "MetabolismResult":
        from backend.scientific.modules.waste import Destination
        from backend.scientific.stocks import Origin

        balance = m.balance
        return cls(
            engine_version=ENGINE_VERSION,
            profile=m.profile.value,
            reference_ratios=reference_ratios,
            is_complete=m.is_complete,
            stock_total_t=m.stock_total_t,
            annual_flow_total_t=m.total_annual_flow_t,
            stocks=[
                StockLine(
                    key=a.source.key,
                    label=a.source.label,
                    material=a.source.material.value,
                    origin=a.source.origin.value,
                    selected=a.selected,
                    value_t=a.value_t,
                )
                for a in m.stocks.stocks
            ],
            stocks_by_material={
                material.value: value
                for material, value in m.stocks.all_materials().items()
            },
            stocks_by_origin={
                origin.value: m.stocks.by_origin(origin) for origin in Origin
            },
            flows=[
                FlowLine(
                    key=f.key,
                    material=f.material.value,
                    origin=f.origin.value,
                    selected=f.selected,
                    annual_flow_t=f.annual_flow_t,
                    remaining_stock_t=f.remaining_stock_t,
                )
                for f in m.flows.flows
            ],
            flows_by_material={
                material.value: value
                for material, value in m.flows.all_materials().items()
            },
            flows_by_origin={
                origin.value: m.flows.by_origin(origin) for origin in Origin
            },
            waste=[
                WasteStreamLine(
                    material=s.stream.material.value,
                    label=s.stream.label,
                    annual_flow_t=s.annual_flow_t,
                    upstream_rate=s.upstream_rate,
                    remainder_t=s.remainder_t,
                    by_destination_t={
                        d.value: v for d, v in s.by_destination_t.items()
                    },
                    anomalies=[a.value for a in s.anomalies],
                    explanations=list(s.explanations),
                )
                for s in m.fate.streams
            ],
            waste_by_destination_t={
                d.value: m.fate.to(d) for d in Destination
            },
            balance=BalanceModel(
                inputs_t=balance.inputs_t,
                annual_flows_t=balance.annual_flows_t,
                remaining_stock_t=balance.remaining_stock_t,
                consumed_t=balance.consumed_t,
                exported_t=balance.exported_t,
                exported_agricultural_t=balance.exported_agricultural_t,
                bio_process_t=balance.bio_process_t,
                outputs_t=balance.outputs_t,
                gap_t=balance.gap_t,
                closed=balance.closed,
            ),
            not_computable_sources=[
                *m.stocks.not_computable_sources,
                *m.flows.not_computable_sources,
            ],
            anomalies=[
                *(a.value for a in m.stocks.anomalies),
                *(a.value for a in m.flows.anomalies),
                *(a.value for a in m.fate.anomalies),
            ],
            explanations=[
                *m.stocks.explanations,
                *m.flows.explanations,
                *m.fate.explanations,
            ],
        )
