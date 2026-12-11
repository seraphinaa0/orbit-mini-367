"""Approval records authorize an exact action and canonical JSON payload."""
from datetime import datetime, timezone
import json
from orbit.database import DEFAULT_DB, connect, transaction

GATED_ACTIONS = frozenset({"send_external_message", "publish_public_content", "make_purchase",
                         "issue_refund", "change_payment_settings", "sign_contract"})

class ApprovalRequired(PermissionError):
    pass

def canonical(payload):
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)

def request_approval(action, payload, path=DEFAULT_DB):
    if action not in GATED_ACTIONS:
        raise ValueError("Action does not require approval")
    with transaction(path) as db:
        return db.execute("INSERT INTO approvals(action_type,payload_json) VALUES (?,?)", (action,canonical(payload))).lastrowid

def decide(approval_id, *, approved, path=DEFAULT_DB):
    if not isinstance(approved, bool):
        raise ValueError("approved must be a boolean")
    timestamp = datetime.now(timezone.utc).isoformat()
    with transaction(path) as db:
        row = db.execute("UPDATE approvals SET status=?,approved_at=?,decided_at=? WHERE id=? AND status='PENDING'",
                         ("APPROVED" if approved else "REJECTED",timestamp if approved else None,timestamp,approval_id))
        if row.rowcount != 1:
            raise ValueError("Approval does not exist or has already been decided")

def guard(action, payload, path=DEFAULT_DB):
    if action not in GATED_ACTIONS:
        return
    with connect(path) as db:
        match = db.execute("SELECT id FROM approvals WHERE action_type=? AND payload_json=? AND status='APPROVED'", (action,canonical(payload))).fetchone()
    if match is None:
        raise ApprovalRequired(f"Approved record required for {action} and this exact payload")

def execute(action, payload, callback, path=DEFAULT_DB):
    guard(action, payload, path)
    return callback(payload)
