-- Workstream F: connector sync history + agent invoke audit (demo schemas).
CREATE TABLE IF NOT EXISTS data360_connectors.sync_run (
    run_id UUID PRIMARY KEY,
    connector_id TEXT NOT NULL,
    status TEXT NOT NULL,
    records INT NOT NULL DEFAULT 0,
    started_at TIMESTAMPTZ,
    finished_at TIMESTAMPTZ,
    detail JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE TABLE IF NOT EXISTS data360_agents.invoke_audit (
    audit_id UUID PRIMARY KEY,
    agent_id TEXT NOT NULL,
    status TEXT NOT NULL,
    input_preview TEXT,
    summary TEXT,
    handoffs JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
