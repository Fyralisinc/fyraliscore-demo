"""fyralis_demo/types.py — Pydantic models for the demo overlay's tables.

Relocated from core's lib/shared/types.py when the demo was extracted: these
mirror the demo-owned schema (tenants demo flag + demo_config link, demo_configs,
demo_sessions, demo_session_costs) which the overlay recreates via its own
migrations. Core no longer carries these tables or models.
"""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class _Strict(BaseModel):
    model_config = ConfigDict(
        strict=False,       # coerce str->UUID, int->float — DB driver returns real types
        extra="forbid",     # reject unknown fields to catch drift at load time
        frozen=False,
        validate_assignment=True,
        str_strip_whitespace=False,
    )


DemoCompanyId = Literal["truss", "northwind", "meridian", "pelago"]
DemoSessionEndReason = Literal["user_ended", "inactivity", "cost_cap"]


class TenantRow(_Strict):
    id: UUID
    name: str = "unnamed"
    is_demo: bool = False
    demo_config_id: UUID | None = None
    created_at: datetime
    archived_at: datetime | None = None


class DemoConfigRow(_Strict):
    id: UUID
    company_id: DemoCompanyId
    name: str
    description: str
    tagline: str = ""
    snapshot_uri: str
    model_routing: dict[str, Any] = Field(default_factory=dict)
    cost_cap_usd_per_session: Decimal
    notifications_suppressed: bool = True
    determinism_seed: int | None = None
    reset_on_session_end: bool = True
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class DemoSessionRow(_Strict):
    id: UUID
    tenant_id: UUID
    demo_config_id: UUID
    ceo_actor_id: UUID | None = None
    started_at: datetime
    last_active_at: datetime
    ended_at: datetime | None = None
    end_reason: DemoSessionEndReason | None = None
    total_cost_usd: Decimal
    signals_injected: int = 0
    actions_taken: int = 0
    cost_cap_breached_at: datetime | None = None


class DemoSessionCostRow(_Strict):
    id: UUID
    demo_session_id: UUID
    call_kind: str
    model_name: str
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: Decimal
    occurred_at: datetime


__all__ = [
    "DemoCompanyId",
    "DemoSessionEndReason",
    "TenantRow",
    "DemoConfigRow",
    "DemoSessionRow",
    "DemoSessionCostRow",
]
