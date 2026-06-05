# fyralis-demo

The **demo overlay** for Fyralis. It layers VC-pitch demo functionality on top of
the pure **core** runtime (`company-os`, the `fyraliscore` repo) **without core
depending on it**. Core exposes extension seams; this repo plugs into them.

## What's here

| Path | What it is |
|---|---|
| `fyralis_demo/` | The demo overlay package. Runtime demo surface (`router.py`, `sessions.py`, `budget.py`, `notifications.py`, `model_routing.py`, `simulator.py`, `sse.py`, `snapshot.py`, `repo.py`) + the glue that registers into core (`gateway.py`, `events.py`, `reasoning.py`, `sim_mount.py`, `seed.py`). |
| `demo/` | The one-shot LLM snapshot **generator** + `demo/snapshots/` (Truss / Northwind / Meridian / Pelago `.sql.zst`). |
| `simulation/` | The dogfood **authoring harness** — write narrative signals as personas and inject them via core's synthetic path. |
| `mocks/` | Static design artifacts (e.g. `starscape.html`). |
| `tests/` | Demo integration tests. |
| `scripts/` | Demo/dogfood scripts (e.g. `seed_dogfood_tenant.py`). |

## How it plugs into core (extension seams)

Core discovers installed overlays via Python entry points — declared in
`pyproject.toml`:

| Entry-point group | Target | Effect |
|---|---|---|
| `company_os.gateway_extensions` | `fyralis_demo.gateway:extension` | Mounts `/v1/demo/*`, seeds Pelago, mounts the simulation panel, contributes public path prefixes. |
| `company_os.event_subscribers` | `fyralis_demo.events:register` | Subscribes `recommendation.event` → demo SSE action-list streams. |
| `company_os.reasoning_augmentors` | `fyralis_demo.reasoning:augment_full_ledger` | Extends the think context with the full active ledger for curated snapshots. |

With this package **not** installed, core runs as a clean, demo-free deployment.

## Local development

Co-develop against a live core checkout (sibling `../fyraliscore`):

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ../fyraliscore        # core (company-os), editable
pip install -e . --no-deps           # this overlay; registers entry points
```

Run the gateway from core; the demo routes appear automatically because the
entry points are now discoverable. For a reproducible/stable demo, pin a core
tag in `pyproject.toml` (`company-os @ git+...@<tag>`) instead of the editable
install.

## Database

The demo's tables (`demo_configs`, `demo_sessions`, `demo_session_costs`) are
defined by core migrations (kept there to avoid a risky mid-chain edit; they are
empty in a bare core deployment). Demo **seed data** is applied at runtime by the
overlay's startup hook (`fyralis_demo/seed.py`, Pelago) — not by core. Future
demo-only schema changes live in this repo's `db/` and run after the core chain.
