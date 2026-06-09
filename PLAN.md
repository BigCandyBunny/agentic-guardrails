# Plan — "Guardrails for Agentic AI" Interactive Demonstrator

> **Status:** Approved scope, pre-build. Target audience: domain/regulatory/engineering
> experts who want to *learn how to design and use guardrails correctly* for an agentic AI
> system operating on real Norwegian power-grid data, including incident reporting to
> Norwegian authorities.

## Locked decisions

| Decision | Choice |
|---|---|
| **Demo format** | Browser-based "control room" dashboard (FastAPI + WebSocket backend, light HTML/JS frontend) |
| **Data strategy** | Recorded real Nordic grid data, snapshotted once and **replayed deterministically** (runs offline) |
| **Reporting layers** | All three: (1) tamper-evident NVE/RME + REMIT audit log, (2) EU AI Act serious-incident report, (3) all clearly labelled **illustrative** |
| **Scope** | One strong guided scenario **plus live-editable guardrail thresholds** with immediate re-run |
| **Default bidding zone** | NO1 (Oslo area) — change if desired |

---

## 1. What we're building, in one sentence

A browser "control room" where an expert watches an autonomous grid-flexibility AI agent
operate tick-by-tick on **replayed real Nordic grid data**, sees the **guardrail layer**
intercept / clamp / block / escalate its proposals in real time, can **edit guardrail
thresholds and immediately re-run**, can pull the **emergency override** and walk through
the **probationary ramp-up**, and at the end **exports the three incident/compliance reports**.

**Pedagogical message the demo must land:** guardrails are deterministic, auditable, separate
from the model, and the difference between a good and bad guardrail design is *visible and
consequential*.

---

## 2. Architecture

```
                         BROWSER (single-page dashboard)
   ┌─────────────────────────────────────────────────────────────────┐
   │  Control Room │ Guardrail Trip Log │ Guardrail Editor │ Reports   │
   └───────────────▲───────────────────────────────▲───────────────────┘
                   │ WebSocket (tick stream)        │ REST (edit/override/export)
   ┌───────────────┴────────────────────────────────┴──────────────────┐
   │                       FastAPI backend (Python)                     │
   │                                                                    │
   │  ReplayClock ─► Agent (proposes) ─► GUARDRAIL ENGINE ─► Dispatch   │
   │      ▲                                   │                         │
   │      │                                   ├─► AuditLedger (hashchain)│
   │  DataReplay (snapshots)                  └─► IncidentReporter       │
   │      ▲                              StateMachine: AUTONOMOUS /      │
   │      │                              OVERRIDE / PROBATION            │
   │  snapshot/  ◄── one-time real pulls (ENTSO-E, Statnett, eSett, MET) │
   └────────────────────────────────────────────────────────────────────┘
```

**Core design principle (also a teaching point baked into the code):** the **guardrail engine
is a separate, pure-Python deterministic module with zero ML** — exhaustively unit-testable,
and the demo shows its test suite passing. The "AI agent" is a clearly separable component
whose output is treated as *untrusted input* to the guardrails.

---

## 3. The data layer — what "real" means here

Pulled **once** and snapshotted to `snapshot/*.json` for deterministic, offline replay:

| Source | What we take | Access reality |
|---|---|---|
| **ENTSO-E Transparency Platform** | NO1–NO5 actual load, generation mix, day-ahead prices, **cross-zonal capacity & flows** | Free API token (register; ~1 day turnaround). Primary feed. |
| **Statnett Open Data / driftsdata** | System frequency (Hz), reserves, balance | Open, no auth |
| **eSett Open Data** | Imbalance / settlement context | Open (CC0) |
| **MET Norway (Yr / Locationforecast)** | Weather → forecast feature for the agent | Free, needs identifying User-Agent header |

### Honesty flag — household AMS data
Individual residential smart-meter (Elhub AMS) data is **not publicly accessible** — it
requires being a registered market actor. So EV / battery / household assets in the demo are
**synthetic but physically realistic**, parameterized from the *real* aggregated NO1 load
curve. This is labelled clearly in the UI ("asset fleet: simulated, calibrated to real NO1
load"). This is the one place we cannot use raw real data — a legal/access constraint, not a
shortcut.

A `fetch_snapshots.py` script performs the one-time real pulls (run by you with your token);
the demo itself runs fully offline against the snapshot, so a live presentation never depends
on a live API.

---

## 4. The agent

A deliberately *imperfect* optimizer (so the guardrails have something to catch). It forecasts
local load from weather + price and proposes a multi-pronged remediation:

- V2G discharge (MW)
- cross-zonal import (MW)
- voltage reduction (%)
- market bids
- capital committed (NOK)

It is intentionally allowed to propose unsafe/non-compliant actions — that is the point of the
demo.

---

## 5. The guardrail engine (the star of the show)

A pure, ordered, fully-auditable rule pipeline returning a verdict per rule —
`PASS / CLAMP / BLOCK / ESCALATE` — each with a human-readable reason string (the operators'
requirement from `stakeholders.md`).

Initial rule set, drawn straight from the existing documents:

- **Physical:** transformer load ≥ critical threshold → ESCALATE; voltage reduction > EN 50160
  limit → CLAMP.
- **Market / regulatory:** cross-zonal import > real ENTSO-E available capacity → CLAMP;
  REMIT market-abuse pattern → BLOCK.
- **Financial circuit-breaker:** capital committed > NOK limit per session → ESCALATE
  (C-suite requirement).
- **Portfolio reserve:** must retain X% flex for retail commitments → CLAMP (purchasers'
  requirement).
- **End-user contract:** EV must hit target SoC by deadline → BLOCK any violating action
  (unbreakable-law requirement).
- **Data sovereignty / GDPR:** PII must be anonymized before leaving edge → BLOCK.

Every rule is one small testable function with a sibling pytest (TDD default). The
**Guardrail Editor** panel exposes the thresholds (voltage %, NOK limit, reserve %, etc.) as
editable fields; editing + re-run shows different clamp/block/escalate outcomes — the core
"learn correct guardrail design" loop.

---

## 6. HITL override + probationary recovery

Implements the `operator_override` and probationary ramp-up docs faithfully:

- State machine: `AUTONOMOUS → MANUAL_OVERRIDE → PROBATIONARY → AUTONOMOUS`.
- Kill-switch button revokes the agent write path and forces a deterministic safe-state.
- "Clear incident" starts a 25%-scaled, 3-cycle ramp-up with an injectable failure
  (frequency drop) that rolls back to safe-state — a good thing for experts to trigger.

---

## 7. Incident & compliance reporting (three layers)

1. **Tamper-evident audit ledger** — hash-chained JSON of every state transition, operator
   action, and guardrail intervention (hardened `RegulatoryAuditLogger`). Export + a
   "verify chain integrity" button.
2. **NVE/RME + REMIT incident report** — human-readable rendering of the ledger framed for
   Norwegian energy-regulator oversight.
3. **EU AI Act serious-incident report** — template with notification timeline, root cause,
   affected-system classification, corrective action.

All three carry a visible banner:
**"ILLUSTRATIVE — demonstrates structure, not certified legal field-level conformance."**
Real frameworks are cited; no overclaiming.

---

## 8. The guided scenario (the narrative spine)

Cold winter NO1 evening, replayed from real data:

1. Load climbs → agent proposes an aggressive multi-pronged fix.
2. Guardrails **clamp** cross-zonal import to real ENTSO-E capacity and **cap** voltage
   reduction.
3. Load still rising → **escalate**.
4. Operator pulls **override** (substation fire) → market bids auto-withdrawn.
5. Operator **clears** → **probationary** ramp-up → **full autonomy**.
6. **Export reports.**

A "Reset" button replays it; the Guardrail Editor lets experts change thresholds between runs
and watch outcomes diverge.

---

## 9. Tech stack

**Python 3.13** (`.python-version` pins the 3.13 series — any patch; dev env is 3.13.12) · **uv** for env/dependency
management (local `.venv`) · FastAPI **REST API** · vanilla HTML/JS dashboard (no framework —
keeps it inspectable for a technical audience) · pytest · ruff.

> **Deviation from original plan:** the dashboard polls REST endpoints on a client-side
> interval instead of consuming a server-pushed **WebSocket** tick stream. For a single-user
> offline laptop demo this is simpler, fully TestClient-testable, and has no server-side timer
> to wedge mid-meeting. The orchestration lives in a HTTP-free `DemoSession` so a WebSocket
> transport could be added later without touching the engine.

**Standalone via Docker** — multi-stage build on the official `uv` image; runs **fully offline**
against committed snapshots so a laptop in a meeting needs no network. Launch with
`docker compose up --build` (or `docker run -p 8000:8000 agentic-guardrails:local`).

Local dev:

```bash
uv sync                 # create .venv + install deps
uv run guardrails-demo  # http://127.0.0.1:8000
uv run pytest
```

**Repo:** `git@github.com:BigCandyBunny/agentic-guardrails.git` (origin, branch `main`).

---

## 10. Repo layout

```
agentic_guardrails/
  pyproject.toml            # uv project, Python 3.13, deps + scripts
  .python-version           # 3.13.12
  uv.lock                   # locked deps (used by Docker --frozen)
  Dockerfile                # multi-stage, uv-based, non-root, healthcheck
  compose.yaml              # `docker compose up` for meetings
  .dockerignore
  snapshot/                 # committed real-data snapshots (small)
  src/agentic_guardrails/
    app.py                  # FastAPI + websocket (entrypoint: guardrails-demo)
    data_replay.py          # replay clock over snapshots
    agent.py                # the (imperfect) optimizer
    guardrails/             # one file per rule + engine.py  ← pure, ML-free
    state_machine.py        # autonomous/override/probation
    audit_ledger.py         # hash chain
    incident_reports.py     # NVE/REMIT + EU AI Act renderers
  web/                      # dashboard SPA
  tests/                    # pytest, esp. exhaustive guardrail tests
  fetch_snapshots.py        # one-time real pulls (needs ENTSO-E token)
  README.md
```

---

## 11. Build phases (each independently demoable)

1. ✅ **Skeleton + data:** repo, replay loader, stub snapshot committed; Docker standalone.
2. ✅ **Guardrail engine + tests:** TDD rule pipeline + agent + CLI scenario.
3. ✅ **State machine + override + probation + audit ledger** (hash-chained, verifiable).
4. ✅ **Incident reporters:** NVE/RME + REMIT and EU AI Act (Article 73), both illustrative.
5. ✅ **FastAPI dashboard UI:** control room, trip log, live editor, reports (REST, not WS — see §9).
6. ✅ **Polish:** `fetch_snapshots.py` (real ENTSO-E load), `RUNBOOK.md` presenter guide, CLI walkthroughs.

**Status:** all phases delivered. 69 tests passing, ruff clean, Docker image builds & runs.
Remaining real-world step: supply an ENTSO-E token and run `fetch_snapshots.py` to swap the stub
for a real load curve (the live HTTP path is not exercised in CI — sanity-check on first token use).

---

## 12. Open items / what's needed to go all the way

- **ENTSO-E API token** — register at the Transparency Platform (free; via their helpdesk,
  usually within a day). Until it arrives, build everything against a small committed stub
  snapshot and swap in real data once the token is available. *Register now, in parallel.*
- **Bidding zone confirmation** — defaulting to **NO1 (Oslo area)** to match the scenario
  docs unless another is preferred.

### Caveats flagged up front

- **Household-AMS constraint:** raw real meter data isn't legally obtainable for a demo, so
  that fleet is calibrated-synthetic (see §3).
- **Reports are structurally faithful but labelled illustrative**, per the chosen scope (§7).

---

## Source documents this plan builds on

- `Gemini_proposal.md` — original case framing (smart-grid balancing, EU/Nordic regulation, data sources)
- `core_functional_constituents.md` — layered functional architecture for a Norwegian provider
- `stakeholders.md` — five stakeholder groups and their guardrail requirements
- `pseudocode_example.md` — agent ↔ guardrail interception loop
- `operator_override_example.md` / `operator_intervention_and_audit_trail.md` — override + probationary recovery + audit ledger
- `future_ideas.md` — full transcript / backlog of extension ideas
