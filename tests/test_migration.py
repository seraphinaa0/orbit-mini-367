"""Run A migration preserves linked data and rolls back unsupported statuses."""
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from orbit.database import connect
from orbit.database.init_db import init_db


class MigrationTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / 'legacy.db'
        with connect(self.path) as db:
            db.executescript((Path(__file__).parent / 'fixtures/run_a_schema.sql').read_text())
            db.execute("INSERT INTO opportunities(id,name,niche,status,score,evidence_json) VALUES (1,'Demo','example','ACTIVE',80,'{}')")
            db.execute("INSERT INTO products(id,name,opportunity_id,artifact_path) VALUES (1,'Demo',1,'workspace/products/demo')")
            db.execute("INSERT INTO leads(name,opportunity_id,product_id,notes) VALUES ('Shop',1,1,'Needs demo')")
            db.execute("INSERT INTO tasks(id,kind,payload_json,status,retries,cost,reserved_cost) VALUES (1,'codex','{}','RUNNING',1,12,8)")
            db.execute("INSERT INTO transactions(task_id,product_id,kind,amount_usd) VALUES (1,1,'API_COST',12)")
            db.execute("INSERT INTO approvals(action,payload_json,status,decided_at) VALUES ('make_purchase','{}','APPROVED','2026-12-10')")
            db.execute("INSERT INTO approvals(action,payload_json,status,decided_at) VALUES ('issue_refund','{}','REJECTED','2026-12-10')")
            db.execute("INSERT INTO daily_metrics(date,api_cost,paid_orders,revenue_usd) VALUES ('2026-12-10',12,2,50)")

    def test_migration_preserves_data_and_is_repeatable(self):
        init_db(self.path)
        init_db(self.path)
        with connect(self.path) as db:
            def row(sql):
                return tuple(db.execute(sql).fetchone())
            self.assertEqual(row('SELECT title,status,validation_score,evidence FROM opportunities'), ('Demo','RESEARCHING',80,'{}'))
            self.assertEqual(row('SELECT opportunity_id,status,workspace_path FROM products'), (1,'DRAFT','workspace/products/demo'))
            self.assertEqual(row('SELECT business_name,status,need_description,product_id FROM leads'), ('Shop','DISCOVERED','Needs demo',1))
            self.assertEqual(row('SELECT task_type,input_json,retry_count,cost_usd,reserved_cost FROM tasks'), ('codex','{}',1,12,8))
            self.assertEqual(row('SELECT task_id,product_id,amount,currency FROM transactions'), (1,1,12,'USD'))
            self.assertEqual(row('SELECT action_type,approved_at FROM approvals WHERE id=1'), ('make_purchase','2026-12-10'))
            self.assertEqual(row('SELECT approved_at FROM approvals WHERE id=2'), (None,))
            self.assertEqual(row('SELECT api_cost_usd,orders_paid,revenue_usd,revenue_vnd FROM daily_metrics'), (12,2,50,0))
            self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(), [])
            self.assertFalse(db.execute("SELECT name FROM sqlite_master WHERE name LIKE 'legacy_%'").fetchall())

    def test_unknown_status_rolls_back_all_changes(self):
        with connect(self.path) as db:
            db.execute("UPDATE leads SET status='UNRECOGNIZED'")
        with self.assertRaises(sqlite3.IntegrityError):
            init_db(self.path)
        with connect(self.path) as db:
            self.assertEqual(db.execute('SELECT name,status FROM leads').fetchone()['status'], 'UNRECOGNIZED')
            self.assertEqual(db.execute('SELECT cost FROM tasks').fetchone()[0], 12)
            self.assertFalse(db.execute("SELECT name FROM sqlite_master WHERE name LIKE 'legacy_%'").fetchall())
