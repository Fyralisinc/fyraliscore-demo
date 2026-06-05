-- =====================================================================
-- 0001_demo_overlay_schema.sql — demo-owned tables (overlay schema)
-- =====================================================================
-- The demo overlay owns its own schema. This is a SEPARATE migration
-- sequence applied AFTER the full company-os core chain (core's
-- 0093_drop_demo_scaffolding.sql removes these tables from core).
--
-- Recreates exactly what core's old 0023 created and core no longer
-- carries: the tenants -> demo_configs link column, demo_configs,
-- demo_sessions, and the demo_session_costs ledger. The `tenants`
-- registry table and its `is_demo` flag remain owned by core.
--
-- Seed data is NOT in this migration: the Pelago config is upserted at
-- runtime by fyralis_demo.seed.ensure_demo_seed (gateway startup hook);
-- tests seed via the overlay's conftest.
--
-- Idempotent — every CREATE/ALTER guards with IF NOT EXISTS.
-- =====================================================================

BEGIN;

-- Re-add the tenants -> demo_configs link column (core dropped it in 0093).
ALTER TABLE tenants ADD COLUMN IF NOT EXISTS demo_config_id UUID;

-- ---------------------------------------------------------------------
-- demo_configs — per-company demo settings.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS demo_configs (
  id UUID PRIMARY KEY,
  company_id TEXT NOT NULL UNIQUE,         -- 'truss' | 'northwind' | 'meridian' | 'pelago'
  name TEXT NOT NULL,
  description TEXT NOT NULL,
  tagline TEXT NOT NULL DEFAULT '',
  snapshot_uri TEXT NOT NULL,
  model_routing JSONB NOT NULL DEFAULT '{}'::jsonb,
  cost_cap_usd_per_session NUMERIC(10, 4) NOT NULL DEFAULT 5.0000,
  notifications_suppressed BOOLEAN NOT NULL DEFAULT TRUE,
  determinism_seed INTEGER,
  reset_on_session_end BOOLEAN NOT NULL DEFAULT TRUE,
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- tenants.demo_config_id -> demo_configs(id)
DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint WHERE conname = 'tenants_demo_config_id_fkey'
  ) THEN
    ALTER TABLE tenants
      ADD CONSTRAINT tenants_demo_config_id_fkey
      FOREIGN KEY (demo_config_id) REFERENCES demo_configs(id);
  END IF;
END $$;

-- ---------------------------------------------------------------------
-- demo_sessions — one row per VC pitch session.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS demo_sessions (
  id UUID PRIMARY KEY,
  tenant_id UUID NOT NULL REFERENCES tenants(id),
  demo_config_id UUID NOT NULL REFERENCES demo_configs(id),
  ceo_actor_id UUID,
  started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  last_active_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  ended_at TIMESTAMPTZ,
  end_reason TEXT,                          -- 'user_ended' | 'inactivity' | 'cost_cap'
  total_cost_usd NUMERIC(10, 6) NOT NULL DEFAULT 0,
  signals_injected INTEGER NOT NULL DEFAULT 0,
  actions_taken INTEGER NOT NULL DEFAULT 0,
  cost_cap_breached_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS demo_sessions_tenant_idx
  ON demo_sessions (tenant_id);
CREATE INDEX IF NOT EXISTS demo_sessions_active_idx
  ON demo_sessions (started_at DESC)
  WHERE ended_at IS NULL;

-- ---------------------------------------------------------------------
-- demo_session_costs — append-only LLM cost ledger per session.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS demo_session_costs (
  id UUID PRIMARY KEY,
  demo_session_id UUID NOT NULL REFERENCES demo_sessions(id),
  call_kind TEXT NOT NULL,                  -- 'think' | 'render' | 'entity_resolver' | ...
  model_name TEXT NOT NULL,
  input_tokens INTEGER NOT NULL DEFAULT 0,
  output_tokens INTEGER NOT NULL DEFAULT 0,
  cost_usd NUMERIC(10, 6) NOT NULL DEFAULT 0,
  occurred_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS demo_session_costs_session_idx
  ON demo_session_costs (demo_session_id, occurred_at DESC);

COMMIT;
