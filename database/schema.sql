-- PhishGuard AI database schema (SQLite)
-- Owner: Member 2 (Backend Developer)

CREATE TABLE IF NOT EXISTS analyses (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at     TEXT    NOT NULL DEFAULT (datetime('now')),      -- stored in UTC
    preview        TEXT    NOT NULL,                                -- first ~120 characters
    verdict        TEXT    NOT NULL CHECK (verdict IN ('phishing', 'legitimate')),
    risk_score     INTEGER NOT NULL CHECK (risk_score BETWEEN 0 AND 100),
    risk_level     TEXT    NOT NULL CHECK (risk_level IN ('low', 'moderate', 'high', 'critical')),
    ml_probability REAL    NOT NULL,
    rule_score     REAL    NOT NULL,
    model_name     TEXT    NOT NULL,
    result_json    TEXT    NOT NULL                                 -- full analysis result
);

CREATE INDEX IF NOT EXISTS idx_analyses_created ON analyses (created_at);
CREATE INDEX IF NOT EXISTS idx_analyses_verdict ON analyses (verdict);
