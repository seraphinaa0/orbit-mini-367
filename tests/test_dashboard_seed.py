"""Data-layer acceptance checks without a Streamlit dependency."""
from datetime import datetime, timezone
import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from orbit.core import approvals
from orbit.dashboard import data
from orbit.database import connect, transaction
from orbit.database.init_db import init_db
from orbit.database.seed import MARKER, TABLES, seed, wipe
from orbit.database.models import SCHEMA


class DashboardSeedTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = Path(self.temp.name) / 'demo.db'
        init_db(self.db)

    def test_seed_all_tables_idempotent_and_wipe(self):
        self.assertTrue(seed(self.db))
        with connect(self.db) as db:
            counts = {table: db.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0] for table in TABLES}
            for table, count in counts.items():
                self.assertGreater(count, 0)
                self.assertEqual(db.execute(f'SELECT COUNT(*) FROM {table} WHERE seed_marker=?', (MARKER,)).fetchone()[0], count)
            self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(), [])
        self.assertFalse(seed(self.db))
        self.assertEqual(wipe(self.db), counts)
        self.assertEqual(sum(wipe(self.db).values()), 0)

    def test_seed_refuses_real_data_without_modification(self):
        with transaction(self.db) as db:
            db.execute("INSERT INTO products(name) VALUES ('real product')")
        with self.assertRaisesRegex(ValueError, 'empty or demo-only'):
            seed(self.db)
        self.assertEqual(data.products(self.db)[0]['name'], 'real product')
        self.assertEqual(data.opportunities(self.db), [])

    def test_wipe_preserves_unrelated_real_rows_even_seed_named(self):
        seed(self.db)
        with transaction(self.db) as db:
            db.execute("INSERT INTO products(name) VALUES ('[SEED] real product')")
            db.execute("INSERT INTO daily_metrics(date,api_cost_usd) VALUES ('2000-01-01',3)")
        wipe(self.db)
        self.assertEqual([r['name'] for r in data.products(self.db)], ['[SEED] real product'])
        self.assertEqual(data.finance(self.db)['daily_costs'][0]['api_cost_usd'], 3)

    def test_wipe_foreign_real_reference_rolls_back(self):
        seed(self.db)
        product = data.products(self.db)[0]['id']
        with transaction(self.db) as db:
            db.execute("INSERT INTO leads(business_name,product_id) VALUES ('real',?)", (product,))
        with self.assertRaises(sqlite3.IntegrityError):
            wipe(self.db)
        self.assertEqual(len(data.finance(self.db)['transactions']), 2)
        self.assertTrue(data.is_demo(self.db))

    def test_every_query_on_empty_database(self):
        self.assertEqual(data.overview(self.db), dict(revenue_vnd=0, paid_orders=0, month_cost_usd=0, day_cost_usd=0, qualified_leads=0))
        for query in (data.opportunities, data.products, data.leads, data.pending_approvals, data.recent_tasks):
            self.assertEqual(query(self.db), [])
        self.assertTrue(all(not value for value in data.finance(self.db).values()))
        self.assertFalse(data.is_demo(self.db))

    def test_every_query_on_seeded_database_and_filters(self):
        seed(self.db)
        self.assertEqual(data.overview(self.db)['revenue_vnd'], 500000)
        self.assertEqual(data.overview(self.db)['paid_orders'], 1)
        self.assertEqual(data.overview(self.db)['qualified_leads'], 1)
        self.assertEqual(data.overview(self.db)['day_cost_usd'], .75)
        self.assertEqual(len(data.products(self.db)), 1)
        self.assertEqual(len(data.leads(self.db)), 3)
        self.assertEqual(data.recent_tasks(self.db)[0]['retry_count'], 1)
        self.assertEqual(len(data.pending_approvals(self.db)), 1)
        self.assertEqual(len(data.opportunities(self.db, niche='[SEED] Studios', status='RESEARCHING')), 1)
        self.assertEqual(data.opportunities(self.db, niche="' OR 1=1 --"), [])
        self.assertEqual(data.opportunities(self.db, niche='[SEED] Studios', status='DEMO'), [])
        self.assertEqual(data.finance(self.db)['revenue_by_product'][0]['revenue_vnd'], 500000)
        self.assertEqual(len(data.finance(self.db)['daily_costs']), 2)

    def test_revenue_requires_verified_paid_sale_and_month_is_scoped(self):
        with transaction(self.db) as db:
            for kind, status, verified, received in [('SALE','PAID','2026-12-01',100), ('SALE','PENDING','2026-12-01',200), ('SALE','PAID',None,300), ('API_COST','PAID','2026-12-01',400)]:
                db.execute('INSERT INTO transactions(kind,payment_status,verified_at,received_amount_vnd) VALUES (?,?,?,?)', (kind,status,verified,received))
            db.executemany('INSERT INTO daily_metrics(date,api_cost_usd) VALUES (?,?)', [('2026-11-30',99), ('2026-12-01',4), ('2026-12-02',5)])
        values = data.overview(self.db, day='2026-12-02')
        self.assertEqual((values['revenue_vnd'], values['paid_orders'], values['month_cost_usd'], values['day_cost_usd']), (100,1,9,5))
        self.assertEqual(data.finance(self.db)['revenue_by_product'][0]['revenue_vnd'], 100)

    def test_approval_decisions_timestamped_and_guarded(self):
        for approved in (True, False):
            payload = {'seed': True, 'approved_case': approved}
            request = approvals.request_approval('send_external_message', payload, self.db)
            with self.assertRaises(approvals.ApprovalRequired):
                approvals.guard('send_external_message', payload, self.db)
            approvals.decide(request, approved=approved, path=self.db)
            with connect(self.db) as db:
                row = db.execute('SELECT * FROM approvals WHERE id=?', (request,)).fetchone()
                self.assertIsNotNone(datetime.fromisoformat(row['decided_at']).tzinfo)
                self.assertEqual(row['approved_at'] is not None, approved)
            if approved:
                approvals.guard('send_external_message', payload, self.db)
            else:
                with self.assertRaises(approvals.ApprovalRequired):
                    approvals.guard('send_external_message', payload, self.db)
        self.assertEqual(data.pending_approvals(self.db), [])

    def test_upgrade_run_a2_preserves_data_and_adds_columns(self):
        old_path = Path(self.temp.name) / 'run-a2.db'
        with connect(old_path) as db:
            db.executescript(SCHEMA.replace('seed_marker TEXT, ', '').replace('decided_at DATETIME, ', ''))
            db.execute("INSERT INTO products(name) VALUES ('Real product')")
            db.execute("INSERT INTO approvals(action_type,payload_json,status,approved_at) VALUES ('make_purchase','{}','APPROVED','2026-12-01T00:00:00+00:00')")
        init_db(old_path)
        init_db(old_path)
        with connect(old_path) as db:
            for table in TABLES:
                self.assertIn('seed_marker', {r['name'] for r in db.execute(f'PRAGMA table_info({table})')})
            row = db.execute('SELECT approved_at,decided_at FROM approvals').fetchone()
            self.assertEqual(row['approved_at'], row['decided_at'])
            self.assertEqual(db.execute('SELECT name,seed_marker FROM products').fetchone()['name'], 'Real product')
        self.assertEqual(sum(wipe(old_path).values()), 0)
        self.assertEqual(len(data.products(old_path)), 1)

    def test_latest_log_lines_and_environment_path(self):
        path = Path(self.temp.name) / 'tasks.jsonl'
        self.assertEqual(data.latest_log_lines(path), [])
        path.write_text('{"first":1}\ninvalid JSON is shown verbatim\n{"last":3}\n')
        self.assertEqual(data.latest_log_lines(path, limit=2), ['invalid JSON is shown verbatim', '{"last":3}'])
        with patch.dict(os.environ, {'ORBIT_DB_PATH': str(self.db)}):
            self.assertEqual(data.database_path(), self.db)
