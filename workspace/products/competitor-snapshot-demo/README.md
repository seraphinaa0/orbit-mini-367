# Competitor Snapshot — demo for ORBIT opportunity #7

One-off niche starter intelligence report: 5–10 named competitors with dated,
sourced pricing; positioning map; 90-day changes; "so what" implications;
monthly watchlist. Price test for the paid version: $49–99 one-off.

## Files

- `build_snapshot.py` — data-driven builder. Edit the COMPETITORS / CHANGES /
  SO_WHAT / WATCHLIST blocks, re-run, get fresh MD + PDF. The builder refuses
  rows without a source URL.
- `sample-snapshot-competitor-monitoring.md` / `.pdf` — the demo sample: the
  competitor-monitoring niche itself, prices checked 2026-12-11.
- `test_snapshot.py` — acceptance tests from the demo brief.

## Run

```bash
../../../.venv/bin/python build_snapshot.py
../../../.venv/bin/python -m pytest test_snapshot.py -q
```

## Honesty rules baked in

- Every price carries source URL + verification kind (vendor page read
  directly / secondary tracker / vendor-claimed).
- Pre-launch or unverifiable vendors are labelled or excluded, never guessed.
- "No change found" is stated with its search window instead of silence.
- The sample uses a real niche with public data — no invented client,
  no fabricated testimonials or metrics.

## Paid-version delta (not in demo)

Buyer-specific niche, their own product added to the table, competitor set
confirmed with the buyer, delivery as PDF + markdown. Selling needs the
payment route decision (Dodo recommended; category confirmation for
personalized reports still open — see goal payment-route-research.md).
