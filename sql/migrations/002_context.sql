-- Workstream D: context metadata schema (optional Postgres).
-- Demo default uses YAML + embedded graph under data/contexts/; this migration
-- is for environments that enable the core Postgres profile.

CREATE SCHEMA IF NOT EXISTS data360_context;

CREATE TABLE IF NOT EXISTS data360_context.contexts (
    id              TEXT PRIMARY KEY,
    name            TEXT NOT NULL,
    business_unit   TEXT NOT NULL,
    domain          TEXT NOT NULL,
    status          TEXT NOT NULL,
    version         TEXT NOT NULL,
    owner           TEXT,
    steward         TEXT,
    payload_json    JSONB NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS data360_context.context_versions (
    context_id      TEXT NOT NULL REFERENCES data360_context.contexts(id),
    version         TEXT NOT NULL,
    payload_json    JSONB NOT NULL,
    published_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (context_id, version)
);

CREATE TABLE IF NOT EXISTS data360_context.graph_edges (
    source          TEXT NOT NULL,
    target          TEXT NOT NULL,
    relation        TEXT NOT NULL,
    context_id      TEXT,
    PRIMARY KEY (source, target, relation)
);

CREATE TABLE IF NOT EXISTS data360_context.chat_audit (
    audit_id        TEXT PRIMARY KEY,
    context_id      TEXT,
    intent_id       TEXT,
    persona         TEXT,
    question        TEXT,
    decision        TEXT,
    payload_json    JSONB NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
