"""Budget checks share the caller's transaction to prevent capacity races."""
from datetime import datetime, timezone
import json
import math
from orbit.database import DEFAULT_DB, ROOT, connect, transaction

# JSON is a YAML subset, so settings need no extra runtime dependency.
SETTINGS = json.loads((ROOT / "config/settings.yaml").read_text())

class BudgetRefusal(RuntimeError):
    pass

def amount(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise ValueError("Cost must be a finite nonnegative number")
    return round(value, 6)

def today():
    return datetime.now(timezone.utc).date().isoformat()

def check_task(db, *, task_type, estimated_cost=0, retry_count=0, settings=None):
    limits = SETTINGS if settings is None else settings
    estimate = amount(estimated_cost)
    if retry_count < 0 or retry_count > limits["MAX_RETRIES_PER_TASK"]:
        raise BudgetRefusal("Task retry cap exceeded")
    day = today()
    spent = db.execute("SELECT COALESCE(SUM(api_cost_usd),0) FROM daily_metrics WHERE date=?", (day,)).fetchone()[0]
    # Reserve all running estimates, including work claimed before midnight.
    reserved = db.execute("SELECT COALESCE(SUM(reserved_cost),0) FROM tasks WHERE status='RUNNING'").fetchone()[0]
    if spent + reserved >= limits["MAX_DAILY_API_COST"] or round(spent + reserved + estimate, 6) > limits["MAX_DAILY_API_COST"]:
        raise BudgetRefusal("Daily API cost cap reached or would be exceeded")
    if task_type == "codex" and db.execute("SELECT COUNT(*) FROM tasks WHERE task_type='codex' AND status='RUNNING'").fetchone()[0] >= limits["MAX_PARALLEL_CODEX_TASKS"]:
        raise BudgetRefusal("Parallel Codex task cap reached")
    if task_type == "develop_product":
        count = db.execute("SELECT COUNT(*) FROM products WHERE status='IN_DEVELOPMENT'").fetchone()[0]
        count += db.execute("SELECT COUNT(*) FROM tasks WHERE task_type='develop_product' AND status='RUNNING'").fetchone()[0]
        if count >= limits["MAX_PRODUCTS_IN_DEVELOPMENT"]:
            raise BudgetRefusal("Product-in-development cap reached")
    if task_type == "activate_niche":
        count = db.execute("SELECT COUNT(DISTINCT niche) FROM opportunities WHERE status IN ('RESEARCHING','DEMO','SALES_TEST','WINNER')").fetchone()[0]
        count += db.execute("SELECT COUNT(*) FROM tasks WHERE task_type='activate_niche' AND status='RUNNING'").fetchone()[0]
        if count >= limits["MAX_ACTIVE_NICHES"]:
            raise BudgetRefusal("Active niche cap reached")

def monthly_report(path=DEFAULT_DB, *, month=None):
    month = month or today()[:7]
    with connect(path) as db:
        spend = db.execute("SELECT COALESCE(SUM(api_cost_usd),0) FROM daily_metrics WHERE substr(date,1,7)=?", (month,)).fetchone()[0]
    warning = spend >= SETTINGS["MONTHLY_API_COST_WARNING"]
    return {"month": month, "api_cost_usd": round(spend, 6), "warning": warning,
            "warnings": ["Monthly API planning budget reached ($30 USD); daily cap still applies."] if warning else []}

def record_cost(task_id, cost, path=DEFAULT_DB):
    """Record incremental incurred cost, even if an adapter overran its estimate."""
    cost = amount(cost)
    with transaction(path) as db:
        if db.execute("SELECT id FROM tasks WHERE id=?", (task_id,)).fetchone() is None:
            raise ValueError("Unknown task")
        db.execute("UPDATE tasks SET cost_usd=round(cost_usd+?,6),reserved_cost=max(0,round(reserved_cost-?,6)) WHERE id=?", (cost, cost, task_id))
        db.execute("INSERT INTO transactions(task_id,kind,amount,currency) VALUES (?,'API_COST',?,'USD')", (task_id,cost))
        db.execute("INSERT INTO daily_metrics(date,api_cost_usd) VALUES (?,?) ON CONFLICT(date) DO UPDATE SET api_cost_usd=round(api_cost_usd+excluded.api_cost_usd,6)", (today(),cost))
