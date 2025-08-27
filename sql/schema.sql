PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS vendors (
    vendor_id       INTEGER PRIMARY KEY,
    vendor_name     TEXT NOT NULL,
    tier            INTEGER NOT NULL CHECK(tier IN (1,2,3)),
    region          TEXT,
    services        TEXT,
    historical_incidents INTEGER DEFAULT 0,
    fin_health_score REAL,
    concentration_index REAL
);

CREATE TABLE IF NOT EXISTS assets (
    asset_id        INTEGER PRIMARY KEY,
    system_name     TEXT NOT NULL,
    owner           TEXT,
    environment     TEXT CHECK(environment IN ('prod','dev','test','stage')),
    tech_stack      TEXT,
    criticality     INTEGER CHECK(criticality BETWEEN 1 AND 5),
    patch_latency_days INTEGER,
    exposure_score  REAL,
    internet_facing INTEGER CHECK(internet_facing IN (0,1)),
    vendor_id       INTEGER,
    FOREIGN KEY (vendor_id) REFERENCES vendors(vendor_id)
);

CREATE TABLE IF NOT EXISTS incidents (
    incident_id     INTEGER PRIMARY KEY,
    asset_id        INTEGER,
    vendor_id       INTEGER,
    date            TEXT,
    type            TEXT,
    severity        INTEGER CHECK(severity BETWEEN 1 AND 5),
    dwell_days      INTEGER,
    cost_usd        REAL,
    resolved        INTEGER CHECK(resolved IN (0,1)),
    FOREIGN KEY (asset_id) REFERENCES assets(asset_id),
    FOREIGN KEY (vendor_id) REFERENCES vendors(vendor_id)
);

CREATE TABLE IF NOT EXISTS advisories (
    adv_id          INTEGER PRIMARY KEY,
    date            TEXT,
    source          TEXT,
    headline        TEXT,
    body            TEXT
);

-- Convenience views
CREATE VIEW IF NOT EXISTS v_vendor_concentration AS
SELECT
  vendor_id,
  COUNT(*) AS asset_count,
  AVG(criticality) AS avg_criticality
FROM assets
GROUP BY vendor_id;

CREATE INDEX IF NOT EXISTS idx_incidents_date ON incidents(date);
CREATE INDEX IF NOT EXISTS idx_assets_vendor ON assets(vendor_id);

CREATE TABLE IF NOT EXISTS risk_scores (
    asset_id        INTEGER,
    score           REAL,      -- 0..100
    p_event         REAL,      -- calibrated probability 0..1
    window_label    TEXT,      -- 'test' (or 'val','train' artifacts)
    updated_at      TEXT,
    PRIMARY KEY(asset_id, window_label),
    FOREIGN KEY (asset_id) REFERENCES assets(asset_id)
);
CREATE INDEX IF NOT EXISTS idx_risk_scores_asset ON risk_scores(asset_id);

CREATE TABLE IF NOT EXISTS advisories_scored (
    adv_id              INTEGER,
    date                TEXT,
    source              TEXT,
    headline            TEXT,
    body                TEXT,
    category            TEXT,
    category_score      REAL,
    relevance_score     REAL,
    impacted_vendors    TEXT,  -- comma-separated vendor names
    impacted_tech       TEXT,  -- comma-separated tech tokens
    PRIMARY KEY (adv_id),
    FOREIGN KEY (adv_id) REFERENCES advisories(adv_id)
);
CREATE INDEX IF NOT EXISTS idx_advisories_scored_date ON advisories_scored(date);
CREATE INDEX IF NOT EXISTS idx_advisories_scored_category ON advisories_scored(category);
