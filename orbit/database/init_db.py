"""Run from the repository root: python -m orbit.database.init_db."""
from orbit.database import DEFAULT_DB, connect
from orbit.database.models import SCHEMA

# Columns inferred in Run A, now mapped to specification names.
RENAMES = {
    'opportunities': {'title': 'name', 'validation_score': 'score', 'evidence': 'evidence_json'},
    'products': {'workspace_path': 'artifact_path'},
    'leads': {'business_name': 'name', 'need_description': 'notes'},
    'tasks': {'task_type': 'kind', 'input_json': 'payload_json', 'output_json': 'result_json',
              'retry_count': 'retries', 'cost_usd': 'cost'},
    'transactions': {'amount': 'amount_usd'},
    'approvals': {'action_type': 'action', 'approved_at': 'decided_at'},
    'daily_metrics': {'api_cost_usd': 'api_cost', 'orders_paid': 'paid_orders'},
}
STATUS_MAP = {
    'opportunities': {'ACTIVE': 'RESEARCHING'},
    'products': {'PLANNED': 'DRAFT'},
    'leads': {'NEW': 'DISCOVERED'},
}


def init_db(path=DEFAULT_DB):
    with connect(path) as db:
        # Rebuild the known Run A schema atomically, keeping IDs and references.
        # Foreign keys are checked before committing and restored on every exit.
        db.execute('PRAGMA foreign_keys = OFF')
        db.execute('BEGIN IMMEDIATE')
        try:
            legacy = 'kind' in {r['name'] for r in db.execute('PRAGMA table_info(tasks)')}
            if legacy:
                for table in RENAMES:
                    db.execute(f'ALTER TABLE {table} RENAME TO legacy_{table}')
            for statement in SCHEMA.split(';'):
                if statement.strip():
                    db.execute(statement)
            if legacy:
                for table, renames in RENAMES.items():
                    old = {r['name'] for r in db.execute(f'PRAGMA table_info(legacy_{table})')}
                    columns, expressions = [], []
                    for row in db.execute(f'PRAGMA table_info({table})'):
                        column = row['name']
                        source = renames.get(column, column)
                        if source not in old:
                            continue
                        expr = source
                        if column == 'status' and table in STATUS_MAP:
                            cases = ' '.join(f"WHEN '{a}' THEN '{b}'" for a, b in STATUS_MAP[table].items())
                            expr = f'CASE status {cases} ELSE status END'
                        if table == 'approvals' and column == 'approved_at':
                            expr = "CASE WHEN status='APPROVED' THEN decided_at END"
                        columns.append(column)
                        expressions.append(expr)
                    if table == 'transactions':
                        columns.append('currency')
                        expressions.append("'USD'")
                    db.execute(f"INSERT INTO {table} ({','.join(columns)}) SELECT {','.join(expressions)} FROM legacy_{table}")
                for table in reversed(RENAMES):
                    db.execute(f'DROP TABLE legacy_{table}')
            # Explicit provenance keeps demo rows removable without text matching.
            for table in RENAMES:
                columns = {r['name'] for r in db.execute(f'PRAGMA table_info({table})')}
                if 'seed_marker' not in columns:
                    db.execute(f'ALTER TABLE {table} ADD COLUMN seed_marker TEXT')
            if 'decided_at' not in {r['name'] for r in db.execute('PRAGMA table_info(approvals)')}:
                db.execute('ALTER TABLE approvals ADD COLUMN decided_at DATETIME')
            db.execute("UPDATE approvals SET decided_at=approved_at WHERE decided_at IS NULL AND approved_at IS NOT NULL")
            if db.execute('PRAGMA foreign_key_check').fetchone() is not None:
                raise ValueError('Database contains invalid foreign key references')
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.execute('PRAGMA foreign_keys = ON')


if __name__ == '__main__':
    init_db()
    print(f'Database ready: {DEFAULT_DB}')
