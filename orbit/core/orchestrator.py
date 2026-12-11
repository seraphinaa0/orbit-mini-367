"""SQLite task queue; all successful state transitions emit local JSONL events."""
from datetime import datetime, timezone
from pathlib import Path
import json
from orbit.database import DEFAULT_DB, ROOT, transaction
from orbit.core.budget import SETTINGS, amount, check_task

class TaskQueue:
    def __init__(self, path=DEFAULT_DB, log_dir=None):
        self.path = path
        self.log_dir = Path(log_dir) if log_dir is not None else ROOT / "logs"

    def _log(self, task_id, previous, status, **extra):
        self.log_dir.mkdir(parents=True, exist_ok=True)
        event = {"timestamp": datetime.now(timezone.utc).isoformat(), "task_id": task_id,
                 "previous_status": previous, "status": status, **extra}
        with (self.log_dir / "tasks.jsonl").open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(event, allow_nan=False) + "\n")

    def create(self, task_type, payload, *, agent_name=None, estimated_cost=0):
        estimate = amount(estimated_cost)
        encoded = json.dumps(payload, allow_nan=False)
        with transaction(self.path) as db:
            task_id = db.execute("INSERT INTO tasks(agent_name,task_type,input_json,estimated_cost) VALUES (?,?,?,?)", (agent_name,task_type,encoded,estimate)).lastrowid
        self._log(task_id, None, "PENDING")
        return task_id

    def claim(self, task_id=None):
        with transaction(self.path) as db:
            if task_id is None:
                row = db.execute("SELECT * FROM tasks WHERE status='PENDING' ORDER BY id LIMIT 1").fetchone()
            else:
                row = db.execute("SELECT * FROM tasks WHERE id=? AND status='PENDING'", (task_id,)).fetchone()
            if row is None:
                return None
            check_task(db, task_type=row['task_type'], estimated_cost=row['estimated_cost'], retry_count=row['retry_count'])
            db.execute("UPDATE tasks SET status='RUNNING',reserved_cost=estimated_cost,claimed_at=?,error=NULL WHERE id=?", (datetime.now(timezone.utc).isoformat(),row['id']))
            result = dict(db.execute("SELECT * FROM tasks WHERE id=?", (row['id'],)).fetchone())
        self._log(row['id'], "PENDING", "RUNNING")
        return result

    def complete(self, task_id, result=None):
        encoded = json.dumps(result, allow_nan=False)
        with transaction(self.path) as db:
            changed = db.execute("UPDATE tasks SET status='COMPLETED',reserved_cost=0,output_json=?,completed_at=? WHERE id=? AND status='RUNNING'", (encoded,datetime.now(timezone.utc).isoformat(),task_id))
            if changed.rowcount != 1:
                raise ValueError("Only running tasks can complete")
        self._log(task_id, "RUNNING", "COMPLETED")

    def fail(self, task_id, error):
        with transaction(self.path) as db:
            row = db.execute("SELECT * FROM tasks WHERE id=? AND status='RUNNING'", (task_id,)).fetchone()
            if row is None:
                raise ValueError("Only running tasks can fail")
            retry = row['retry_count'] < SETTINGS['MAX_RETRIES_PER_TASK']
            status = "PENDING" if retry else "FAILED"
            retry_count = row['retry_count'] + int(retry)
            db.execute("UPDATE tasks SET status=?,reserved_cost=0,retry_count=?,error=?,completed_at=? WHERE id=?", (status,retry_count,str(error),None if retry else datetime.now(timezone.utc).isoformat(),task_id))
        self._log(task_id, "RUNNING", status, retry_count=retry_count)
        return status
