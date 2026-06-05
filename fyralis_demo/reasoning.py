"""fyralis_demo/reasoning.py — demo full active-ledger context augmentor.

Registered into core's think pipeline via the ``company_os.reasoning_augmentors``
entry-point group (see services.reasoning.think.hooks). Strict retrieval only
surfaces commitments/decisions connected to retrieved Models, and Pathway A
frequently drops entities whose snapshot state is outside the canonical literal
(e.g. ``at_risk``) because ``CommitmentRow`` validation rejects them. For a
curated demo snapshot we want the LLM to see the full active ledger, so this
augmentor pulls active commitments and decisions directly and attaches
lightweight stubs (only the fields the prompt renderer reads), bypassing
``CommitmentRow`` validation to stay tolerant of snapshot drift.

It also extends ``allowed_region`` so the validator does not reject act_ops the
LLM emits against the augmented entities (otherwise every transition on a
freshly-augmented entity raises ``out_of_region`` and the worker burns its retry
budget).

Core wraps the call in its existing poisoned-transaction handling, so this
function simply does the work and lets exceptions propagate.
"""
from __future__ import annotations

from types import SimpleNamespace
from typing import Any


async def augment_full_ledger(
    *, conn: Any, trigger: Any, bundle: Any, allowed_region: list[Any]
) -> list[Any]:
    """Attach the full active commitment/decision ledger to ``bundle``.

    Returns the (extended) ``allowed_region``.
    """
    existing_ids = {
        getattr(c, "id", None)
        for c in bundle.acts_summary.get("commitments", [])
    }
    rows = await conn.fetch(
        """
        SELECT id, tenant_id, title, state, owner_id, due_date,
               last_state_change_at, created_at
        FROM commitments
        WHERE tenant_id = $1
          AND terminal_at IS NULL
          AND state != 'closed'
        ORDER BY last_state_change_at DESC NULLS LAST,
                 created_at DESC
        LIMIT 25
        """,
        trigger.tenant_id,
    )
    for r in rows:
        if r["id"] in existing_ids:
            continue
        stub = SimpleNamespace(
            id=r["id"],
            tenant_id=r["tenant_id"],
            title=r["title"],
            state=r["state"],
            owner_id=r["owner_id"],
            due_date=r["due_date"],
            last_state_change_at=r["last_state_change_at"],
            created_at=r["created_at"],
        )
        bundle.acts_summary.setdefault("commitments", []).append(stub)
        existing_ids.add(r["id"])
        allowed_region = sorted(
            set(allowed_region) | {("commitment", str(r["id"]))}
        )

    existing_decision_ids = {
        getattr(d, "id", None)
        for d in bundle.acts_summary.get("decisions", [])
    }
    decision_rows = await conn.fetch(
        """
        SELECT id, tenant_id, title, state, created_at,
               last_state_change_at
        FROM decisions
        WHERE tenant_id = $1
          AND archived_at IS NULL
          AND state != 'archived'
        ORDER BY last_state_change_at DESC NULLS LAST,
                 created_at DESC
        LIMIT 25
        """,
        trigger.tenant_id,
    )
    for r in decision_rows:
        if r["id"] in existing_decision_ids:
            continue
        stub = SimpleNamespace(
            id=r["id"],
            tenant_id=r["tenant_id"],
            title=r["title"],
            state=r["state"],
            created_at=r["created_at"],
            last_state_change_at=r["last_state_change_at"],
        )
        bundle.acts_summary.setdefault("decisions", []).append(stub)
        existing_decision_ids.add(r["id"])
        allowed_region = sorted(
            set(allowed_region) | {("decision", str(r["id"]))}
        )

    return allowed_region
