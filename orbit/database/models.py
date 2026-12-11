"""Specification schema with task reservations and a USD API cost ledger."""
SCHEMA = """
CREATE TABLE IF NOT EXISTS opportunities (
 id INTEGER PRIMARY KEY, niche TEXT NOT NULL, title TEXT NOT NULL,
 description TEXT, source_url TEXT, evidence TEXT, validation_score INTEGER,
 status TEXT DEFAULT 'DISCOVERED' CHECK(status IN ('DISCOVERED','RESEARCHING','DEMO','SALES_TEST','REJECTED','WINNER')),
 seed_marker TEXT, created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS products (
 id INTEGER PRIMARY KEY, opportunity_id INTEGER REFERENCES opportunities(id),
 name TEXT NOT NULL, version TEXT, price_usd REAL CHECK(price_usd>=0),
 workspace_path TEXT, qa_status TEXT DEFAULT 'PENDING',
 status TEXT DEFAULT 'DRAFT' CHECK(status IN ('DRAFT','IN_DEVELOPMENT','QA_PENDING','READY','ARCHIVED')),
 description TEXT NOT NULL DEFAULT '', seed_marker TEXT, created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS leads (
 id INTEGER PRIMARY KEY, niche TEXT, business_name TEXT, public_source_url TEXT,
 need_description TEXT, consent_status TEXT DEFAULT 'UNKNOWN',
 status TEXT DEFAULT 'DISCOVERED' CHECK(status IN ('DISCOVERED','QUALIFIED','CONTACT_APPROVED','CONVERSATION','PROPOSAL','WON','LOST')),
 seed_marker TEXT, created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
 opportunity_id INTEGER REFERENCES opportunities(id), product_id INTEGER REFERENCES products(id), contact TEXT
);
CREATE TABLE IF NOT EXISTS tasks (
 id INTEGER PRIMARY KEY, agent_name TEXT, task_type TEXT, input_json TEXT, output_json TEXT,
 status TEXT DEFAULT 'PENDING' CHECK(status IN ('PENDING','RUNNING','COMPLETED','FAILED')),
 retry_count INTEGER DEFAULT 0 CHECK(retry_count>=0),
 cost_usd REAL DEFAULT 0 CHECK(cost_usd>=0), seed_marker TEXT, created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
 estimated_cost REAL NOT NULL DEFAULT 0 CHECK(estimated_cost>=0),
 reserved_cost REAL NOT NULL DEFAULT 0 CHECK(reserved_cost>=0),
 error TEXT, claimed_at TEXT, completed_at TEXT
);
CREATE TABLE IF NOT EXISTS transactions (
 id INTEGER PRIMARY KEY, product_id INTEGER REFERENCES products(id),
 amount REAL, currency TEXT, payment_status TEXT, received_amount_vnd REAL,
 verified_at DATETIME, task_id INTEGER REFERENCES tasks(id), kind TEXT,
 description TEXT NOT NULL DEFAULT '', seed_marker TEXT, created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS approvals (
 id INTEGER PRIMARY KEY, action_type TEXT, payload_json TEXT,
 status TEXT DEFAULT 'PENDING' CHECK(status IN ('PENDING','APPROVED','REJECTED')),
 approved_at DATETIME, decided_at DATETIME, seed_marker TEXT, created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS daily_metrics (
 date DATE PRIMARY KEY, api_cost_usd REAL DEFAULT 0 CHECK(api_cost_usd>=0),
 opportunities_found INTEGER DEFAULT 0, qualified_leads INTEGER DEFAULT 0,
 proposals_prepared INTEGER DEFAULT 0, orders_paid INTEGER DEFAULT 0,
 revenue_vnd REAL DEFAULT 0,
 revenue_usd REAL NOT NULL DEFAULT 0, seed_marker TEXT, created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
"""
