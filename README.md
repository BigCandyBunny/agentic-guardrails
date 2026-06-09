# Agentic Guardrails Demonstrator

Interactive "control room" showing how to use **guardrails correctly for agentic AI** in a
Norwegian electricity-provider context: an autonomous grid-flexibility agent operates on
**replayed real Nordic grid data**, a deterministic guardrail layer intercepts its proposals
(clamp / block / escalate), a human operator can pull an emergency override, and incidents are
exported as (illustrative) **NVE/RME + REMIT** and **EU AI Act** reports.

See [`PLAN.md`](PLAN.md) for the full design and build phases.

## Stack

Python 3.13 · uv · FastAPI (REST) · vanilla HTML/JS dashboard · Docker (standalone, offline) · pytest.

## Using the dashboard

Open the root URL after launching. The control room shows live grid telemetry, the agent's
proposal vs. what the guardrails actually dispatched (clamped values highlighted), and the
overall disposition. Controls:

- **Play / Step / Reset** — advance the replayed scenario (Play auto-steps every ~1.4 s).
- **Emergency Override / Clear & Recover** — operator kill-switch and the monitored
  probationary ramp-up back to autonomy.
- **Guardrail editor** — change a threshold and *preview* its effect on the current tick
  (re-evaluated without writing to the audit ledger) — the core "learn guardrail design" loop.
- **NVE/REMIT report · EU AI Act report · Verify ledger** — render the illustrative incident
  reports and confirm the hash-chained audit trail's integrity.

> Note: the dashboard drives the demo by polling REST endpoints with a client-side interval
> rather than a server-pushed WebSocket — simpler and more robust for a single-user offline
> laptop demo (no server-side timer to wedge mid-meeting).

## Headless CLI walkthroughs (no browser)

```bash
uv run python -m agentic_guardrails.scenario             # agent → guardrails over the snapshot
uv run python -m agentic_guardrails.scenario_supervised  # + override / probation / audit ledger
uv run python -m agentic_guardrails.scenario_report      # + render both incident reports
```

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
