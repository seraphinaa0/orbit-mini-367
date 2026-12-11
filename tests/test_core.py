"""Pytest-compatible tests; also runnable with stdlib unittest offline."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sqlite3
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from orbit.database import connect, transaction
from orbit.database.init_db import init_db
from orbit.core import approvals, budget
from orbit.core.orchestrator import TaskQueue
from orbit.agents.validator import WEIGHTS, band, score, winning_niche_gate
from orbit.adapters import codex
from orbit.adapters.llm import StubLLM
from orbit.adapters.muse import MuseAdapter


class DatabaseCase(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.db = self.root / 'test.db'
        init_db(self.db)
        self.queue = TaskQueue(self.db, self.root / 'logs')

    def fetch(self, sql, args=()):
        with connect(self.db) as db:
            return db.execute(sql, args).fetchone()

    def spend(self, value):
        task = self.queue.create('research', {})
        budget.record_cost(task, value, self.db)
        return task


class DatabaseTests(DatabaseCase):
    def test_all_specification_columns_exist(self):
        expected = {
            'opportunities': 'id niche title description source_url evidence validation_score status created_at',
            'products': 'id opportunity_id name version price_usd workspace_path qa_status status',
            'leads': 'id niche business_name public_source_url need_description consent_status status created_at',
            'tasks': 'id agent_name task_type input_json output_json status retry_count cost_usd created_at',
            'transactions': 'id product_id amount currency payment_status received_amount_vnd verified_at',
            'approvals': 'id action_type payload_json status approved_at',
            'daily_metrics': 'date api_cost_usd opportunities_found qualified_leads proposals_prepared orders_paid revenue_vnd',
        }
        with connect(self.db) as db:
            for table, columns in expected.items():
                actual = {r['name'] for r in db.execute(f'PRAGMA table_info({table})')}
                for column in columns.split():
                    with self.subTest(table=table, column=column):
                        self.assertIn(column, actual)

    def test_pipeline_defaults_and_status_constraints(self):
        with transaction(self.db) as db:
            db.execute("INSERT INTO opportunities(niche,title) VALUES ('example','Demo')")
            db.execute("INSERT INTO products(name) VALUES ('Demo')")
            db.execute('INSERT INTO leads DEFAULT VALUES')
        self.assertEqual(self.fetch('SELECT status FROM opportunities')[0], 'DISCOVERED')
        self.assertEqual(tuple(self.fetch('SELECT status,qa_status FROM products')), ('DRAFT','PENDING'))
        self.assertEqual(tuple(self.fetch('SELECT status,consent_status FROM leads')), ('DISCOVERED','UNKNOWN'))
        pipelines = {
            'opportunities': 'DISCOVERED RESEARCHING DEMO SALES_TEST REJECTED WINNER',
            'products': 'DRAFT IN_DEVELOPMENT QA_PENDING READY ARCHIVED',
            'leads': 'DISCOVERED QUALIFIED CONTACT_APPROVED CONVERSATION PROPOSAL WON LOST',
        }
        for table, statuses in pipelines.items():
            for status in statuses.split():
                with self.subTest(table=table, status=status), transaction(self.db) as db:
                    db.execute(f'UPDATE {table} SET status=?', (status,))
            with self.assertRaises(sqlite3.IntegrityError), transaction(self.db) as db:
                db.execute(f"UPDATE {table} SET status='INVALID'")

    def test_agent_and_input_output_columns(self):
        task = self.queue.create('research', {'topic':'demo'}, agent_name='scout')
        row = self.queue.claim(task)
        self.assertEqual((row['agent_name'],row['task_type']), ('scout','research'))
        self.assertEqual(json.loads(row['input_json']), {'topic':'demo'})
        self.queue.complete(task, {'ok':True})
        self.assertEqual(json.loads(self.fetch('SELECT output_json FROM tasks')[0]), {'ok':True})

    def test_initialization_idempotent_and_preserves_data(self):
        task = self.queue.create('research', {})
        init_db(self.db)
        self.assertEqual(self.fetch('SELECT id FROM tasks')[0], task)
        with connect(self.db) as db:
            tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            self.assertEqual(tables, {'opportunities','products','leads','tasks','transactions','approvals','daily_metrics'})
            for table in tables:
                self.assertIn('created_at', {r[1] for r in db.execute(f'PRAGMA table_info({table})')})

    def test_foreign_keys(self):
        with self.assertRaises(sqlite3.IntegrityError), transaction(self.db) as db:
            db.execute("INSERT INTO products(name,opportunity_id) VALUES ('demo',999)")


class BudgetTests(DatabaseCase):
    def test_daily_cap_refuses_at_cap(self):
        self.spend(300)
        task = self.queue.create('codex', {})
        with self.assertRaisesRegex(budget.BudgetRefusal, 'Daily'):
            self.queue.claim(task)
        self.assertEqual(self.fetch('SELECT status FROM tasks WHERE id=?',(task,))[0], 'PENDING')

    def test_estimate_can_reach_but_not_exceed_cap(self):
        self.spend(299)
        over = self.queue.create('codex', {}, estimated_cost=1.01)
        with self.assertRaises(budget.BudgetRefusal):
            self.queue.claim(over)
        exact = self.queue.create('codex', {}, estimated_cost=1)
        self.assertEqual(self.queue.claim(exact)['status'], 'RUNNING')
        with self.assertRaises(budget.BudgetRefusal):
            self.queue.claim(self.queue.create('research', {}))

    def test_monthly_soft_warning_does_not_block(self):
        self.spend(29.99)
        self.assertFalse(budget.monthly_report(self.db)['warning'])
        self.spend(.01)
        report = budget.monthly_report(self.db)
        self.assertEqual(report['api_cost_usd'],30)
        self.assertTrue(report['warning'])
        self.assertTrue(report['warnings'])
        self.assertIsNotNone(self.queue.claim(self.queue.create('codex', {}, estimated_cost=1)))
        self.spend(1)
        self.assertTrue(budget.monthly_report(self.db)['warning'])

    def test_monthly_cumulative_and_month_scoped(self):
        with transaction(self.db) as db:
            db.executemany('INSERT INTO daily_metrics(date,api_cost_usd) VALUES (?,?)',
                           [('2026-11-30',200),('2026-12-01',15),('2026-12-02',15)])
        self.assertEqual(budget.monthly_report(self.db,month='2026-12')['api_cost_usd'],30)
        self.assertEqual(budget.monthly_report(self.db,month='2027-01')['api_cost_usd'],0)

    def test_cost_rollup_and_reservation_release(self):
        task = self.queue.create('codex', {}, estimated_cost=300)
        self.queue.claim(task)
        budget.record_cost(task,20,self.db)
        budget.record_cost(task,10,self.db)
        self.assertEqual(tuple(self.fetch('SELECT cost_usd,reserved_cost FROM tasks WHERE id=?',(task,))), (30,270))
        self.assertEqual(self.fetch('SELECT api_cost_usd FROM daily_metrics')[0],30)
        self.assertEqual(self.fetch('SELECT SUM(amount) FROM transactions')[0],30)
        self.queue.complete(task)
        self.assertIsNotNone(self.queue.claim(self.queue.create('codex', {}, estimated_cost=270)))

    def test_actual_overrun_recorded_and_blocks_next_task(self):
        task = self.queue.create('codex', {}, estimated_cost=1)
        self.queue.claim(task)
        budget.record_cost(task,301,self.db)
        self.queue.complete(task)
        with self.assertRaises(budget.BudgetRefusal):
            self.queue.claim(self.queue.create('research', {}))
        self.assertEqual(self.fetch('SELECT cost_usd FROM tasks WHERE id=?',(task,))[0],301)

    def test_parallel_codex_cap_and_release(self):
        tasks = [self.queue.create('codex', {}) for _ in range(3)]
        self.queue.claim(tasks[0])
        self.queue.claim(tasks[1])
        with self.assertRaisesRegex(budget.BudgetRefusal, 'Parallel'):
            self.queue.claim(tasks[2])
        self.assertIsNotNone(self.queue.claim(self.queue.create('research', {})))
        self.queue.complete(tasks[0])
        self.assertIsNotNone(self.queue.claim(tasks[2]))

    def test_product_cap_from_product(self):
        with transaction(self.db) as db:
            db.execute("INSERT INTO products(name,status) VALUES ('first','IN_DEVELOPMENT')")
        with self.assertRaisesRegex(budget.BudgetRefusal,'Product'):
            self.queue.claim(self.queue.create('develop_product', {}))

    def test_product_cap_from_task(self):
        first = self.queue.create('develop_product', {})
        self.queue.claim(first)
        second = self.queue.create('develop_product', {})
        with self.assertRaises(budget.BudgetRefusal):
            self.queue.claim(second)
        self.queue.complete(first)
        self.assertIsNotNone(self.queue.claim(second))

    def test_active_niche_cap(self):
        with transaction(self.db) as db:
            for name in ('a','b','c'):
                db.execute("INSERT INTO opportunities(title,niche,status) VALUES (?,?,'RESEARCHING')",(name,name))
        with self.assertRaisesRegex(budget.BudgetRefusal,'niche'):
            self.queue.claim(self.queue.create('activate_niche', {}))

    def test_direct_retry_cap(self):
        with connect(self.db) as db:
            budget.check_task(db,task_type='research',retry_count=2)
            with self.assertRaisesRegex(budget.BudgetRefusal,'retry'):
                budget.check_task(db,task_type='research',retry_count=3)

    def test_invalid_costs_and_unknown_task_leave_metrics_unchanged(self):
        for value in (-1,float('nan'),float('inf'),True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.spend(value)
        with self.assertRaises(ValueError):
            budget.record_cost(9999,1,self.db)
        self.assertEqual(self.fetch('SELECT COUNT(*) FROM daily_metrics')[0],0)

    def test_parallel_claims_cannot_overreserve_budget(self):
        tasks = [self.queue.create('research', {}, estimated_cost=200) for _ in range(2)]
        def claim(task):
            try:
                return self.queue.claim(task) is not None
            except budget.BudgetRefusal:
                return False
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sum(pool.map(claim,tasks)),1)


class ApprovalTests(DatabaseCase):
    def test_all_gated_actions_need_exact_approved_payload(self):
        for action in approvals.GATED_ACTIONS:
            with self.subTest(action=action):
                payload = {'recipient':'local-example','body':'draft'}
                called = []
                def callback(value):
                    called.append(value)
                    return 'executed'
                with self.assertRaises(approvals.ApprovalRequired):
                    approvals.execute(action,payload,callback,self.db)
                request = approvals.request_approval(action,payload,self.db)
                with self.assertRaises(approvals.ApprovalRequired):
                    approvals.guard(action,payload,self.db)
                approvals.decide(request,approved=True,path=self.db)
                reordered = dict(reversed(list(payload.items())))
                self.assertEqual(approvals.execute(action,reordered,callback,self.db),'executed')
                self.assertEqual(len(called),1)
                with self.assertRaises(approvals.ApprovalRequired):
                    approvals.guard(action,{**payload,'body':'changed'},self.db)

    def test_rejected_and_wrong_action_refuse(self):
        request = approvals.request_approval('make_purchase',{'amount':1},self.db)
        approvals.decide(request,approved=False,path=self.db)
        with self.assertRaises(approvals.ApprovalRequired):
            approvals.guard('make_purchase',{'amount':1},self.db)
        approved = approvals.request_approval('issue_refund',{'amount':1},self.db)
        approvals.decide(approved,approved=True,path=self.db)
        with self.assertRaises(approvals.ApprovalRequired):
            approvals.guard('make_purchase',{'amount':1},self.db)
        with self.assertRaises(ValueError):
            approvals.decide(request,approved=True,path=self.db)

    def test_local_action_not_gated(self):
        self.assertEqual(approvals.execute('local_report',{},lambda _: 'ok',self.db),'ok')


class QueueTests(DatabaseCase):
    def test_two_retries_then_terminal_failure_and_jsonl(self):
        task = self.queue.create('codex', {})
        for attempt,expected in enumerate(('PENDING','PENDING','FAILED')):
            self.assertEqual(self.queue.claim(task)['retry_count'],attempt)
            self.assertEqual(self.queue.fail(task,'test failure'),expected)
        self.assertIsNone(self.queue.claim(task))
        self.assertEqual(self.fetch('SELECT retry_count FROM tasks WHERE id=?',(task,))[0],2)
        events = [json.loads(line) for line in (self.root/'logs/tasks.jsonl').read_text().splitlines()]
        self.assertEqual([e['status'] for e in events],['PENDING','RUNNING','PENDING','RUNNING','PENDING','RUNNING','FAILED'])
        self.assertTrue(all(e['task_id']==task and e['timestamp'] for e in events))

    def test_complete_once_and_empty_queue(self):
        self.assertIsNone(self.queue.claim())
        task = self.queue.create('research',{'topic':'demo'})
        with self.assertRaises(ValueError):
            self.queue.complete(task)
        self.assertEqual(self.queue.claim()['id'],task)
        self.queue.complete(task,{'done':True})
        self.assertEqual(json.loads(self.fetch('SELECT output_json FROM tasks')[0]),{'done':True})
        with self.assertRaises(ValueError):
            self.queue.complete(task)
        with self.assertRaises(ValueError):
            self.queue.fail(task,'late')
        statuses = [json.loads(line)['status'] for line in (self.root/'logs/tasks.jsonl').read_text().splitlines()]
        self.assertEqual(statuses,['PENDING','RUNNING','COMPLETED'])

    def test_only_one_worker_claims_same_task(self):
        task = self.queue.create('research', {})
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(self.queue.claim,[task,task]))
        self.assertEqual(sum(r is not None for r in results),1)


class ValidatorTests(unittest.TestCase):
    def test_band_boundaries(self):
        for value,expected in [(0,'reject'),(49,'reject'),(50,'keep_researching'),(69,'keep_researching'),(70,'build_demo'),(79,'build_demo'),(80,'eligible_for_sales_test'),(100,'eligible_for_sales_test')]:
            with self.subTest(value=value):
                self.assertEqual(band(value),expected)
                self.assertEqual(score(dict.fromkeys(WEIGHTS,value)),{'score':value,'band':expected})

    def test_individual_weights(self):
        for key,weight in WEIGHTS.items():
            criteria = dict.fromkeys(WEIGHTS,0)
            criteria[key] = 100
            self.assertEqual(score(criteria)['score'],weight)

    def test_invalid_criteria(self):
        for value in (-1,101,float('nan'),True):
            with self.assertRaises(ValueError):
                score(dict.fromkeys(WEIGHTS,value))
        with self.assertRaises(ValueError):
            score({})

    def test_gate_minimums_and_each_failure(self):
        counts = dict(demand_evidences=10,fitting_customers=5,interest_signals=2,demo_or_quote_agreements=1)
        self.assertTrue(winning_niche_gate(**counts))
        self.assertTrue(winning_niche_gate(**{k:v+1 for k,v in counts.items()}))
        for key in counts:
            with self.subTest(key=key):
                self.assertFalse(winning_niche_gate(**{**counts,key:counts[key]-1}))
        with self.assertRaises(ValueError):
            winning_niche_gate(**{**counts,'demand_evidences':-1})


class AdapterTests(unittest.TestCase):
    def test_codex_sandbox_timeout_usage(self):
        completed = subprocess.CompletedProcess([],7,'text\n{"type":"turn.completed","usage":{"input_tokens":20,"output_tokens":5}}\n','error')
        with patch('orbit.adapters.codex.subprocess.run',return_value=completed) as run:
            result = codex.run('test brief','.',timeout=17)
        args,kwargs = run.call_args
        self.assertEqual(args[0],['codex','exec','--sandbox','workspace-write','--json','-'])
        self.assertEqual(kwargs['timeout'],17)
        self.assertEqual(kwargs['input'],'test brief')
        self.assertEqual((result.exit_code,result.token_usage,result.stderr),(7,{'input_tokens':20,'output_tokens':5},'error'))

    def test_codex_timeout_and_optional_usage(self):
        with patch('orbit.adapters.codex.subprocess.run',side_effect=subprocess.TimeoutExpired('codex',1)):
            with self.assertRaises(subprocess.TimeoutExpired):
                codex.run('test','.',timeout=1)
        with patch('orbit.adapters.codex.subprocess.run',return_value=subprocess.CompletedProcess([],0,'plain output','')):
            self.assertIsNone(codex.run('test','.').token_usage)

    def test_manual_muse_and_safe_paths(self):
        with TemporaryDirectory() as tmp:
            adapter = MuseAdapter(tmp)
            self.assertEqual(adapter.write_brief('task-1','Local brief').read_text(),'Local brief')
            with self.assertRaises(FileNotFoundError):
                adapter.read_result('task-1')
            (Path(tmp)/'task-1.result.md').write_text('Manual result')
            self.assertEqual(adapter.read_result('task-1'),'Manual result')
            with self.assertRaises(ValueError):
                adapter.write_brief('../escape','blocked')
            with self.assertRaises(FileExistsError):
                adapter.write_brief('task-1','overwrite')

    def test_llm_stub(self):
        with self.assertRaises(NotImplementedError):
            StubLLM().generate('test')
