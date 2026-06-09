# Agentic Guardrails Demonstrator

Interactive "control room" showing how to use **guardrails correctly for agentic AI** in a
Norwegian electricity-provider context: an autonomous grid-flexibility agent operates on
**replayed real Nordic grid data**, a deterministic guardrail layer intercepts its proposals
(clamp / block / escalate), a human operator can pull an emergency override, and incidents are
exported as (illustrative) **NVE/RME + REMIT** and **EU AI Act** reports.

See [`PLAN.md`](PLAN.md) for the full design and build phases.

## Stack

Python 3.13 · uv · FastAPI + WebSockets · Docker (standalone, offline) · pytest.

## Local development (uv + .venv)

```bash
uv sync                       # create .venv and install deps (incl. dev)
uv run guardrails-demo        # launch on http://127.0.0.1:8000
uv run pytest                 # run the test suite
```

`uv run` activates `.venv` automatically; no manual `source` needed.

## Standalone (Docker) — for meetings on a laptop

```bash
docker compose up --build     # build + run, then open http://localhost:8000
# or:
docker build -t agentic-guardrails:local .
docker run --rm -p 8000:8000 agentic-guardrails:local
```

The container runs **fully offline** against committed snapshots — no network needed during a
presentation.

## Real data

`fetch_snapshots.py` (added in Phase 1) performs a one-time pull from ENTSO-E (free token),
Statnett, eSett, and MET Norway into `snapshot/`. Set your token in `.env`:

```
ENTSOE_API_TOKEN=...
```

> Household-level AMS (Elhub) data is not publicly accessible; the asset fleet is
> calibrated-synthetic. Incident reports are structurally faithful but **illustrative** —
> not certified legal conformance. See `PLAN.md` §3 and §7.
