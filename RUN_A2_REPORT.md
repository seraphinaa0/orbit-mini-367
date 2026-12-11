# Run A2 report

## Files moved and changed

Moved every entry from `ORBIT/` to the repository root, including `app.py`,
`config/`, `orbit/`, `workspace/`, `tests/`, `logs/`, `requirements.txt`,
`pytest.ini`, `README.md`, `.env.example`, `.gitignore`, historical
`RUN_A_REPORT.md`, and ignored local database, caches, and `.venv`.
There is no remaining nested `ORBIT/` directory. Updated the relocated virtual
environment's script and activation paths; it remains ignored by Git.

Changed `orbit/database/models.py` to include every specification column and
pipeline CHECK constraints. Changed `orbit/database/init_db.py` to migrate the
Run A schema atomically and remain repeatable. Updated
`orbit/core/{orchestrator,budget,approvals}.py` to use specification names,
including task costs, daily API cost metrics, and approval timestamps.
Updated `tests/test_core.py`, added `tests/test_migration.py` and the historical
`tests/fixtures/run_a_schema.sql` migration fixture, and updated README setup,
schema, pipeline, and budget documentation. Added this report and removed
`.orbit-brief-a2.md` as requested. No git commits were attempted.

## Verification

From the repository root with the existing relocated Python 3.12.3 environment:

- `.venv/bin/python -m orbit.database.init_db` twice consecutively: both
  succeeded, database path `/home/hatch/workspace/orbit-repo/orbit.db`.
- `.venv/bin/python -m pytest`: **34 passed in 0.26s**.
- Original 29 tests passed after specification-name updates; added coverage for
  every specification column, valid/default/invalid pipeline statuses, task agent
  and input/output persistence, migration data/foreign-key preservation,
  repeatability, and rollback on an unsupported legacy status.

## Decisions and differences

No acceptance requirements were omitted or changed. Implementation decisions
where the brief allowed discretion or did not specify behavior:

- Retained functional Run A extras: cost reservations, estimates and task timing,
  the API cost ledger, linked lead records, descriptions, creation timestamps,
  and historical USD revenue. New VND revenue defaults to zero; no exchange rate
  or payment verification is invented. API cost transactions use specification
  `amount` plus explicit `currency='USD'`.
- Count distinct opportunity niches in RESEARCHING, DEMO, SALES_TEST, or WINNER
  toward the active niche cap; DISCOVERED and REJECTED do not count. Run A's
  ACTIVE is migrated to RESEARCHING. PLANNED products become DRAFT and NEW leads
  become DISCOVERED. Unknown legacy statuses abort and roll back the migration.
- Added migration support although only repeated initialization was required.
  The supplied local Run A database was empty. Regression fixtures verify that
  populated databases retain IDs, links, costs, reservations, and metrics.
- `approved_at` is set only for approved decisions; rejection leaves it NULL.

Budget semantics remain: daily hard cap $300, cumulative monthly warning $30,
parallel Codex cap 2, retry cap 2, one product IN_DEVELOPMENT, active niche cap 3.
No external services were called and no business actions were executed.
