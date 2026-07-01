-- deploy/scripts/init_db.sql
-- ============================
-- Runs once on first PostgreSQL container start.

CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Basic graph run tracking
CREATE TABLE IF NOT EXISTS pipeline_runs (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    started_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at TIMESTAMPTZ,
    stage       INTEGER,
    status      TEXT NOT NULL DEFAULT 'running',
    bbox        TEXT,
    error       TEXT
);
