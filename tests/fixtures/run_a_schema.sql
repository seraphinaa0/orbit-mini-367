-- Historical Run A schema, solely for migration regression tests.

CREATE TABLE IF NOT EXISTS opportunities (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, description TEXT NOT NULL DEFAULT '',
 niche TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'RESEARCHING',
 score REAL, evidence_json TEXT NOT NULL DEFAULT '{}',
 created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE TABLE IF NOT EXISTS products (
 id INTEGER PRIMARY KEY, opportunity_id INTEGER REFERENCES opportunities(id),
 name TEXT NOT NULL, description TEXT NOT NULL DEFAULT '',
 status TEXT NOT NULL DEFAULT 'PLANNED', price_usd REAL NOT NULL DEFAULT 0 CHECK(price_usd>=0),
 artifact_path TEXT, created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE TABLE IF NOT EXISTS leads (
 id INTEGER PRIMARY KEY, opportunity_id INTEGER REFERENCES opportunities(id),
 product_id INTEGER REFERENCES products(id), name TEXT NOT NULL, contact TEXT,
 status TEXT NOT NULL DEFAULT 'NEW', notes TEXT NOT NULL DEFAULT '',
 created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE TABLE IF NOT EXISTS tasks (
 id INTEGER PRIMARY KEY, kind TEXT NOT NULL, payload_json TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'PENDING' CHECK(status IN ('PENDING','RUNNING','COMPLETED','FAILED')),
 retries INTEGER NOT NULL DEFAULT 0 CHECK(retries>=0),
 estimated_cost REAL NOT NULL DEFAULT 0 CHECK(estimated_cost>=0),
 reserved_cost REAL NOT NULL DEFAULT 0 CHECK(reserved_cost>=0),
 cost REAL NOT NULL DEFAULT 0 CHECK(cost>=0), error TEXT, result_json TEXT,
 claimed_at TEXT, completed_at TEXT,
 created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE TABLE IF NOT EXISTS transactions (
 id INTEGER PRIMARY KEY, task_id INTEGER REFERENCES tasks(id),
 product_id INTEGER REFERENCES products(id), kind TEXT NOT NULL,
 amount_usd REAL NOT NULL CHECK(amount_usd>=0), description TEXT NOT NULL DEFAULT '',
 created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE TABLE IF NOT EXISTS approvals (
 id INTEGER PRIMARY KEY, action TEXT NOT NULL, payload_json TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'PENDING' CHECK(status IN ('PENDING','APPROVED','REJECTED')),
 decided_at TEXT, created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE TABLE IF NOT EXISTS daily_metrics (
 date TEXT PRIMARY KEY, api_cost REAL NOT NULL DEFAULT 0 CHECK(api_cost>=0),
 revenue_usd REAL NOT NULL DEFAULT 0, qualified_leads INTEGER NOT NULL DEFAULT 0,
 paid_orders INTEGER NOT NULL DEFAULT 0,
 created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
