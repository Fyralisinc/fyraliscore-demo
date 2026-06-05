"""fyralis_demo/gateway.py — the demo gateway extension.

Resolved by core via the ``company_os.gateway_extensions`` entry-point group
(see services.app.gateway.extensions). Contributes:

* the ``/v1/demo/*`` router;
* startup hooks that seed the Pelago demo config and mount the simulation panel;
* the public (unauthenticated) path prefixes the demo UI calls before it holds a
  session token, plus the simulation surface.

Core imports nothing from here — it only loads this entry point if the demo
package is installed.
"""
from __future__ import annotations

import asyncpg
from fastapi import FastAPI

from services.app.gateway.extensions import GatewayExtension

from fyralis_demo.router import demo_router


async def _seed_demo_config(app_: FastAPI, pool: asyncpg.Pool) -> None:
    from fyralis_demo.seed import ensure_demo_seed

    await ensure_demo_seed(pool)


async def _mount_simulation(app_: FastAPI, pool: asyncpg.Pool) -> None:
    from fyralis_demo.sim_mount import mount_simulation

    await mount_simulation(app_, pool)


extension = GatewayExtension(
    name="demo",
    routers=[demo_router],
    startup_hooks=[_seed_demo_config, _mount_simulation],
    public_path_prefixes=(
        # Demo picker page calls these from an unauthenticated browser; the
        # /sessions/start endpoint mints the auth token for everything else.
        "/v1/demo/companies",
        "/v1/demo/sessions/start",
        # Simulation authoring panel (dev/demo only; refused in prod).
        "/simulation/",
        "/simulation-ui/",
    ),
)
