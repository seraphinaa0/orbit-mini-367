# Project ORBIT — Milestone 1, Run B

Local, file-based core for a 30-day digital-services business experiment.
Requires Python 3.12. SQLite and the filesystem are the only runtime stores;
no services, credentials, or API calls are needed to initialize or test it.

## Setup and verification

From the repository root:

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m orbit.database.init_db
python -m orbit.database.init_db
python -m pytest
```

The initializer creates `orbit.db` and preserves existing data on repeated
runs. Database, logs, generated workspace artifacts, environment files, caches,
and the virtual environment are ignored by Git. `.env.example` contains no secrets.
No environment variables are required. Run commands from the repository root.

The tests also run without third-party dependencies when working offline:

```sh
python -m unittest discover -s tests -v
```

## Run A scope

- Seven SQLite tables, foreign keys, UTC timestamps, idempotent initialization.
- A transaction-protected task queue with create/claim/complete/fail operations,
  two retries after the initial attempt, and JSONL state transitions in
  `logs/tasks.jsonl`. Task payloads should never include credentials.
- Budget checks during task claims: daily hard API cap **$300 USD** (user cap,
  2026-12-10), two parallel Codex tasks, two retries, one product in development,
  and three active niches. Settings are in `config/settings.yaml`.
- The monthly **$30 USD** planning threshold is a report warning at and above
  $30; it does not block work. `budget.monthly_report()` exposes the warning.
- Exact action/payload approvals for external messages, public publishing,
  purchases, refunds, payment setting changes, and contracts.
- Pure weighted niche scoring and a separate winning-niche evidence gate.
- Codex CLI subprocess wrapper (explicit invocation only), manual Muse file
  handoff, and an LLM interface whose stub raises `NotImplementedError`.

Run B adds the local Streamlit dashboard, seven agent prompts, and isolated demo
seeding. Scheduler and business execution modules remain placeholders.

## Using the core

```python
from orbit.core.orchestrator import TaskQueue
from orbit.core.budget import record_cost, monthly_report
from orbit.core.approvals import request_approval, decide, execute

queue = TaskQueue()
task_id = queue.create("research", {"topic": "example"}, estimated_cost=0)
task = queue.claim(task_id)
record_cost(task_id, 0)
queue.complete(task_id, {"status": "local research complete"})
print(monthly_report())

payload = {"recipient": "example", "body": "draft"}
request_id = request_approval("send_external_message", payload)
# The human approval layer must explicitly invoke decide; no automatic approval.
decide(request_id, approved=True)
# A callback is invoked only after the exact payload passes the guard.
execute("send_external_message", payload, lambda approved: print(approved))
```

`TaskQueue.claim()` returns `None` when there is no matching pending task and
raises `BudgetRefusal` when its limits would be exceeded. Claims reserve the
estimated USD cost atomically with capacity checks (`BEGIN IMMEDIATE`).
`record_cost` accepts **incremental** actual costs, reduces the remaining
reservation, and updates task totals, the API_COST transaction ledger, and UTC
daily metrics together. Complete/fail release remaining reservations; each
retry reserves the original estimate again. Record failed-attempt costs too.
Costs already incurred are recorded even if they exceed an estimate/cap; new
claims are then blocked. The core cannot prevent an external tool from
overspending an estimate; callers must provide realistic estimates and enforce
limits at the execution boundary. Running reservations persist across midnight.

Use task kinds `codex`, `develop_product`, and `activate_niche` for the related
capacity checks. Products with status `IN_DEVELOPMENT` and distinct opportunity
niches with status `RESEARCHING`, `DEMO`, `SALES_TEST`, or `WINNER` also
count toward capacity. `DISCOVERED` and `REJECTED` do not count. A running start task
reserves capacity; complete it when persisting the resulting product/niche.
Direct SQL writes bypass application budget checks.

Approval payloads use sorted canonical JSON, reject non-finite numbers, and
must match exactly, including the action. Pending/rejected requests do not
allow execution; decisions are final. Approvals are reusable for the same
payload; single-use consumption is outside this brief. `execute` is the guarded
callback entry point. No external side-effect callback is implemented in Run A.

Validator criteria are each scored on a **0–100** scale and weighted by demand
evidence 25, willingness to pay 20, competition gap 15, production feasibility
15, customer accessibility 15, delivery simplicity 10. Bands are `<50` reject,
`50–<70` keep researching, `70–<80` build demo, `80+` eligible for sales test.
The separate gate requires counts of independently verified demand evidence
(10), fitting customers (5), interest signals (2), demo/quote agreements (1).
Callers are responsible for establishing independence before supplying counts.

`codex.run(prompt, workspace, timeout=120)` uses `codex exec --sandbox
workspace-write --json -`, supplies the prompt via stdin, and returns stdout,
exit code, optional token usage, and stderr. Timeout errors propagate. Run A
tests mock subprocess execution: they do not invoke Codex or network services.
`MuseAdapter` writes `<id>.brief.md` once and reads a human-created
`<id>.result.md`; absent results raise `FileNotFoundError`.

## Schema

All seven tables use the specification column names. Initialization also migrates
Run A databases atomically, preserving IDs, foreign keys, costs, and reservations.
Legacy statuses map as follows: opportunity `ACTIVE` → `RESEARCHING`, product
`PLANNED` → `DRAFT`, lead `NEW` → `DISCOVERED`. Unknown legacy pipeline statuses
fail the migration and roll back rather than silently discarding data.

| Table | Specification columns |
| --- | --- |
| opportunities | id, niche, title, description, source_url, evidence, validation_score, status, created_at |
| products | id, opportunity_id, name, version, price_usd, workspace_path, qa_status, status |
| leads | id, niche, business_name, public_source_url, need_description, consent_status, status, created_at |
| tasks | id, agent_name, task_type, input_json, output_json, status, retry_count, cost_usd, created_at |
| transactions | id, product_id, amount, currency, payment_status, received_amount_vnd, verified_at |
| approvals | id, action_type, payload_json, status, approved_at |
| daily_metrics | date (primary key), api_cost_usd, opportunities_found, qualified_leads, proposals_prepared, orders_paid, revenue_vnd |

Additional functional columns retain task estimates, reservations, errors, and
claim/completion timestamps; product descriptions; lead opportunity/product links
and contact data; transaction task links, kind, and descriptions; historical USD
revenue and creation timestamps. Every table also has a nullable `seed_marker` for explicit
demo ownership; approvals have `decided_at` for both decision outcomes. The transaction ledger records API costs with
`kind='API_COST'`, `amount` in USD, and `currency='USD'`. Payment verification and
VND revenue remain separate: no exchange rate is inferred. Cost recording updates
`tasks.cost_usd` and `daily_metrics.api_cost_usd` atomically, rounded to six decimals.

Opportunity statuses are `DISCOVERED` (default), `RESEARCHING`, `DEMO`, `SALES_TEST`,
`REJECTED`, `WINNER`. Product statuses are `DRAFT` (default), `IN_DEVELOPMENT`,
`QA_PENDING`, `READY`, `ARCHIVED`, with separate `qa_status` defaulting to `PENDING`.
Lead statuses are `DISCOVERED` (default), `QUALIFIED`, `CONTACT_APPROVED`,
`CONVERSATION`, `PROPOSAL`, `WON`, `LOST`, with `consent_status` defaulting to
`UNKNOWN`. All three pipelines have SQLite CHECK constraints. Task states are
`PENDING`, `RUNNING`, `COMPLETED`, `FAILED`; approval states are `PENDING`,
`APPROVED`, `REJECTED`. `approved_at` is populated only for approved decisions.
Task JSON uses `input_json`/`output_json`; approval JSON uses `payload_json`.
`TaskQueue.create(task_type, payload, agent_name=None, estimated_cost=0)` accepts
optional keyword arguments for agent name and estimate.

Settings use JSON syntax, a YAML subset, to keep runtime dependencies at zero;
preserve that syntax when editing. Never store card details, passwords, cookies,
or payment credentials in the database, task payloads, logs, or workspace files.

SQLite changes commit before JSONL appends. Filesystem logging errors propagate;
a process crash or disk failure between these operations can leave a committed
transition without a log entry. Durable cross-store recovery and stale running
task recovery are outside Run A.


## Dashboard and demo data (Run B)

Install the requirements (including Streamlit), initialize a database, and run the
local dashboard from the repository root:

```sh
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m orbit.database.init_db
.venv/bin/python -m streamlit run app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

`ORBIT_DB_PATH` selects the dashboard database; the default is root `orbit.db`.
Alternatively set `DATABASE_PATH` in `config/settings.yaml` (JSON syntax).
Environment configuration takes precedence. The app initializes/migrates the
selected database and makes no external API calls. Bind to localhost: approval
buttons are intended for a trusted local operator, with no application login.
The app records decisions only and never invokes gated side effects.

Use a **separate demo database** to keep synthetic metrics out of real KPIs:

```sh
.venv/bin/python -m orbit.database.seed --db orbit-demo.db
ORBIT_DB_PATH=./orbit-demo.db .venv/bin/python -m streamlit run app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
.venv/bin/python -m orbit.database.seed --db orbit-demo.db --wipe
```

The seed CLI defaults to `orbit.db` when `--db` is omitted. Insertion refuses any
database containing non-demo rows; repeating it on a demo database is a no-op.
Samples cover all seven tables, are visibly labelled SEED, use fictional
`example.invalid` sources and recipients, and carry `seed_marker='orbit-demo-v1'`.
They are not real evidence, revenue, consent, or approval to contact anyone.
Wipe removes only those marked rows in one transaction. Unrelated rows survive;
if a real row references a demo row, wipe fails and rolls back rather than
deleting real data. Do not add real data to a demo database or reuse its approvals.
Seeding does not append synthetic events to the real task JSONL log.

The dashboard shows all seven requested sections. Revenue and paid-order counts
come from verified `PAID` transactions with `kind='SALE'`; VND received is summed
without inferring exchange rates from USD prices. Qualified leads count the
current `QUALIFIED` state. API spending comes from UTC `daily_metrics`: monthly
spending is compared with the $30 soft warning, and today's spending with the
$300 daily hard cap. The 2,000,000 VND target and spending thresholds are planning
constants, never reported as actual money received or spent. Opportunity filters
are exact, parameterized queries. Agent Logs shows recent tasks and the latest
50 lines of `logs/tasks.jsonl`; absent logs show an empty-state message.
Approval `decided_at` timestamps cover Approve and Reject; `approved_at` remains
approval-only. Existing approval timestamps are preserved during migration;
historical rejection times absent from the database cannot be reconstructed.

Offline verification (Streamlit is not imported by query tests):

```sh
.venv/bin/python -m pytest -q
.venv/bin/python -m compileall -q app.py orbit tests
```

In the Run B build environment, Streamlit installation was blocked by network
restrictions. Compilation and data-layer checks passed; starting Streamlit and
verifying browser rendering and button interactions remain pending on a machine
with dependencies installed.
