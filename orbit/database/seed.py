"""Isolated, fictional demo data: python -m orbit.database.seed --db demo.db."""
import argparse
from datetime import datetime, timedelta, timezone
import json
import os
from orbit.database import DEFAULT_DB, transaction
from orbit.database.init_db import init_db, RENAMES

MARKER = 'orbit-demo-v1'
TABLES = tuple(RENAMES)
DELETE_ORDER = ('transactions', 'leads', 'products', 'opportunities', 'tasks', 'approvals', 'daily_metrics')


def seed(path=DEFAULT_DB):
    init_db(path)
    with transaction(path) as db:
        if any(db.execute(f'SELECT 1 FROM {table} WHERE seed_marker IS NULL OR seed_marker != ? LIMIT 1', (MARKER,)).fetchone() for table in TABLES):
            raise ValueError('Seed requires an empty or demo-only database; use --db orbit-demo.db')
        if any(db.execute(f'SELECT 1 FROM {table} LIMIT 1').fetchone() for table in TABLES):
            return False
        def insert(table, **values):
            values['seed_marker'] = MARKER
            return db.execute(f"INSERT INTO {table} ({','.join(values)}) VALUES ({','.join('?' for _ in values)})", tuple(values.values())).lastrowid
        now = datetime.now(timezone.utc)
        stamp = now.isoformat()
        opportunity = insert('opportunities', niche='[SEED] Local shops', title='[SEED] Inventory template',
                             description='Fictional demo, not validated research', source_url='https://example.invalid/seed',
                             evidence=json.dumps({'seed': True, 'collected_at': stamp, 'customer_group': 'fictional shops', 'problem': 'stock tracking', 'demand_evidence': 'synthetic demonstration only'}),
                             validation_score=75, status='DEMO')
        insert('opportunities', niche='[SEED] Studios', title='[SEED] Booking template', source_url='https://example.invalid/seed/studios', evidence='Synthetic demo only', validation_score=55, status='RESEARCHING')
        product = insert('products', opportunity_id=opportunity, name='[SEED] Stock workbook', version='0.1-demo', price_usd=20,
                         workspace_path='workspace/seed-demo', qa_status='PASSED', status='READY', description='Fictional sample product')
        for status in ('QUALIFIED', 'DISCOVERED', 'WON'):
            insert('leads', opportunity_id=opportunity, product_id=product, niche='[SEED] Local shops', business_name=f'[SEED] Fictional shop {status}',
                   public_source_url='https://example.invalid/seed', need_description='[SEED] Track stock', consent_status='UNKNOWN', status=status)
        task = insert('tasks', agent_name='scout', task_type='seed_demo', input_json=json.dumps({'seed': True}), output_json=json.dumps({'sample': True}),
                      status='COMPLETED', retry_count=1, cost_usd=1.25, completed_at=stamp)
        insert('transactions', product_id=product, amount=500000, currency='VND', payment_status='PAID', received_amount_vnd=500000,
               verified_at=stamp, kind='SALE', description='[SEED] Fictional verified payment')
        insert('transactions', task_id=task, amount=1.25, currency='USD', kind='API_COST', description='[SEED] Fictional API expense')
        insert('approvals', action_type='send_external_message', payload_json=json.dumps({'seed': True, 'recipient': 'nobody@example.invalid', 'body': '[SEED] Fictional draft'}))
        for days, cost in ((1, 0.5), (0, 0.75)):
            insert('daily_metrics', date=(now.date()-timedelta(days=days)).isoformat(), api_cost_usd=cost,
                   opportunities_found=1, qualified_leads=int(days == 0), orders_paid=int(days == 0), revenue_vnd=500000 if days == 0 else 0)
    return True


def wipe(path=DEFAULT_DB):
    init_db(path)
    with transaction(path) as db:
        counts = {}
        for table in DELETE_ORDER:
            counts[table] = db.execute(f'DELETE FROM {table} WHERE seed_marker=?', (MARKER,)).rowcount
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', default=os.environ.get('ORBIT_DB_PATH', str(DEFAULT_DB)))
    parser.add_argument('--wipe', action='store_true', help='Remove only rows owned by the demo seed, atomically')
    args = parser.parse_args()
    try:
        print(wipe(args.db) if args.wipe else ('Demo inserted' if seed(args.db) else 'Demo already present'))
    except ValueError as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
