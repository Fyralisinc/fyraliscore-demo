"""fyralis_demo/sim_mount.py — mount the simulation authoring panel.

Lifted verbatim (behaviour-preserving) from the gateway's former
``ceo_view_wiring`` inline block. Run as a demo gateway startup hook; mounts the
``/simulation`` router + ``/simulation/slack_ui`` static panel. Refused in
production — ``/simulation/*`` is an unauthenticated injection surface.
"""
from __future__ import annotations

import pathlib

import asyncpg
import structlog
from fastapi import FastAPI

log = structlog.get_logger("fyralis_demo.sim")


async def mount_simulation(app_: FastAPI, pool: asyncpg.Pool) -> None:
    from lib.shared.env import is_prod

    prod = is_prod()
    settings = getattr(app_.state, "gateway_settings", None)
    mount_sim = getattr(settings, "mount_sim", None) if settings is not None else None
    sim_requested = mount_sim if mount_sim is not None else not prod

    if prod and sim_requested:
        log.error(
            "sim_mount_refused_in_prod",
            reason=(
                "GATEWAY_MOUNT_SIM=1 ignored in production; "
                "/simulation/* is an unauthenticated injection surface"
            ),
        )
        return
    if not (sim_requested and not prod):
        return

    try:
        from fastapi.staticfiles import StaticFiles

        import simulation
        from simulation.server import SimDeps, build_sim_router
        from simulation.workers._common import (
            _resolve_run_id,
            _resolve_tenant_id,
            ensure_personas_seeded,
        )

        from services.domain.actors.repo import ActorRepo
        from services.domain.entity_aliases.repo import EntityAliasRepo

        sim_tenant = _resolve_tenant_id(None)
        sim_run = _resolve_run_id(None)
        try:
            await ensure_personas_seeded(pool, sim_tenant)
        except Exception as seed_exc:  # noqa: BLE001
            log.warning("sim_persona_seed_failed", error=str(seed_exc))

        deps_obj = getattr(app_.state, "deps", None)
        sim_deps = SimDeps(
            pool=pool,
            tenant_id=sim_tenant,
            run_id=sim_run,
            embedder=(deps_obj.embedder if deps_obj is not None else None),
            actor_repo=ActorRepo(pool),
            alias_repo=EntityAliasRepo(pool),
        )
        app_.include_router(build_sim_router(sim_deps))
        app_.state.sim_deps = sim_deps

        try:
            static_dir = (
                pathlib.Path(simulation.__file__).resolve().parent / "slack_ui"
            )
            if static_dir.is_dir() and not any(
                getattr(r, "name", None) == "slack_ui_static"
                for r in app_.routes
            ):
                app_.mount(
                    "/simulation/slack_ui",
                    StaticFiles(directory=str(static_dir), html=True),
                    name="slack_ui_static",
                )
        except Exception as exc:  # noqa: BLE001
            log.warning("sim_static_mount_failed", error=str(exc))
    except Exception as exc:  # noqa: BLE001
        log.warning("sim_mount_failed", error=str(exc))
