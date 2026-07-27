-- X-traordinary LeadGen — Supabase (Postgres) schema.
-- Run once in the Supabase SQL editor, or let db.init_schema() apply it.

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    name TEXT NOT NULL DEFAULT '',
    company TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS leads (
    id SERIAL PRIMARY KEY,
    user_id INTEGER,
    dedupe_hash TEXT NOT NULL UNIQUE,
    niche TEXT NOT NULL,
    city TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT '',
    name TEXT NOT NULL,
    address TEXT,
    phone TEXT,
    website TEXT,
    rating DOUBLE PRECISION,
    review_count INTEGER,
    maps_url TEXT,
    audit_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    score INTEGER,
    reasons_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    pitch_angle TEXT,
    outreach_email TEXT,
    status TEXT NOT NULL DEFAULT 'new',
    contact_email TEXT NOT NULL DEFAULT '',
    emailed_at TEXT,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_leads_user ON leads(user_id);
CREATE INDEX IF NOT EXISTS idx_leads_score ON leads(score);

-- Chunked search jobs: discovery fills "pending" with raw businesses; each
-- /step call pops a few, processes them into leads, and bumps "current".
CREATE TABLE IF NOT EXISTS search_jobs (
    id TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL,
    niche TEXT NOT NULL,
    city TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT '',
    phase TEXT NOT NULL DEFAULT 'discovering',
    current INTEGER NOT NULL DEFAULT 0,
    total INTEGER NOT NULL DEFAULT 0,
    error TEXT,
    pending JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_jobs_user ON search_jobs(user_id);

-- Spend guardrail counters. Every billable Google Places request is reserved
-- here BEFORE it is sent, so a runaway loop or a leaked key can never bill
-- more than the configured daily cap. Rows are (UTC day, metric, scope):
--   ('2026-07-27', 'places_requests', '')   -- account-wide request count
--   ('2026-07-27', 'user_searches',   '42') -- searches started by user 42
CREATE TABLE IF NOT EXISTS api_usage (
    day TEXT NOT NULL,
    metric TEXT NOT NULL,
    scope TEXT NOT NULL DEFAULT '',
    count INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (day, metric, scope)
);
