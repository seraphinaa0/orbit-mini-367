"""Local dashboard queries; no Streamlit dependency or external calls."""
from collections import deque
from datetime import datetime, timezone
import os
from pathlib import Path
from orbit.core.budget import SETTINGS
from orbit.database import DEFAULT_DB, ROOT, connect


def database_path():
    return Path(os.environ.get('ORBIT_DB_PATH', str(SETTINGS.get('DATABASE_PATH', DEFAULT_DB)))).expanduser()


def rows(path, sql, params=()):
    with connect(path) as db:
        return [dict(row) for row in db.execute(sql, params)]


def overview(path, *, day=None):
    day = day or datetime.now(timezone.utc).date().isoformat()
    result = rows(path, """SELECT
        COALESCE(SUM(received_amount_vnd),0) AS revenue_vnd,
        COUNT(*) AS paid_orders FROM transactions
        WHERE payment_status='PAID' AND verified_at IS NOT NULL
        AND kind='SALE'""")[0]
    result.update(rows(path, """SELECT
        COALESCE(SUM(CASE WHEN substr(date,1,7)=? THEN api_cost_usd ELSE 0 END),0) AS month_cost_usd,
        COALESCE(SUM(CASE WHEN date=? THEN api_cost_usd ELSE 0 END),0) AS day_cost_usd
        FROM daily_metrics""", (day[:7], day))[0])
    result['qualified_leads'] = rows(path, "SELECT COUNT(*) AS count FROM leads WHERE status='QUALIFIED'")[0]['count']
    return result


def opportunities(path, *, niche=None, status=None):
    clauses, params = [], []
    for key, value in (('niche', niche), ('status', status)):
        if value is not None:
            clauses.append(f'{key}=?')
            params.append(value)
    where = ' WHERE ' + ' AND '.join(clauses) if clauses else ''
    return rows(path, 'SELECT id,niche,title,validation_score,status,source_url,seed_marker FROM opportunities' + where + ' ORDER BY id DESC', params)


def products(path):
    return rows(path, 'SELECT id,name,version,price_usd,qa_status,status,seed_marker FROM products ORDER BY id DESC')


def leads(path):
    return rows(path, 'SELECT id,business_name,niche,need_description,consent_status,status,seed_marker FROM leads ORDER BY id DESC')


def pending_approvals(path):
    return rows(path, "SELECT * FROM approvals WHERE status='PENDING' ORDER BY id")


def finance(path):
    return {
        'transactions': rows(path, 'SELECT * FROM transactions ORDER BY created_at DESC,id DESC'),
        'revenue_by_product': rows(path, """SELECT t.product_id,COALESCE(p.name,'Unassigned') AS product,
            SUM(t.received_amount_vnd) AS revenue_vnd FROM transactions t
            LEFT JOIN products p ON p.id=t.product_id
            WHERE t.kind='SALE' AND t.payment_status='PAID' AND t.verified_at IS NOT NULL
            GROUP BY t.product_id,p.name ORDER BY revenue_vnd DESC"""),
        'daily_costs': rows(path, 'SELECT date,api_cost_usd,seed_marker FROM daily_metrics ORDER BY date'),
    }


def recent_tasks(path, limit=50):
    return rows(path, 'SELECT id,agent_name,task_type,status,retry_count,cost_usd,seed_marker FROM tasks ORDER BY created_at DESC,id DESC LIMIT ?', (limit,))


def latest_log_lines(log_path=None, limit=50):
    path = Path(log_path) if log_path is not None else ROOT / 'logs/tasks.jsonl'
    if not path.exists():
        return []
    with path.open(encoding='utf-8', errors='replace') as stream:
        return [line.rstrip('\n') for line in deque(stream, maxlen=limit)]


def is_demo(path):
    return bool(rows(path, 'SELECT 1 FROM opportunities WHERE seed_marker IS NOT NULL LIMIT 1'))
