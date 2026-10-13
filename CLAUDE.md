# CLAUDE — agentic-guardrails

**Project**: Agentic Guardrails Demonstrator — an autonomous grid-flexibility agent on replayed
Nordic grid data, with a deterministic guardrail layer between it and anything that matters.
**Updated**: July 14, 2026

@~/.claude/house/python.md
@~/.claude/house/verification.md
@~/.claude/house/git.md
@~/.claude/house/sdd.md           sprint specs
@~/.claude/house/enforcement.md   the hooks behind .claude/guard.toml
@~/.claude/house/ci.md            the gate contract

> **This file was written from a structural survey of the repo, not from having worked in it.**
> It records what is verifiably here. Correct it where it is thin — a CLAUDE.md that guesses is
> worse than none.

## 0. Deviations from the house rules

- **overrides `house/python.md`: no `pyright`.** `pyproject.toml` configures `[tool.ruff]` and
  `[tool.pytest]` but has **no `[tool.pyright]` section**. So the house quality gate is only
  two-thirds wired here. That is a **gap, not a decision** — worth closing rather than documenting
  around.
- **No `specs/`**, so no `house/sdd.md`. Design and phasing live in `PLAN.md`.
- **Not opted in to the shared hooks** — there is no `.claude/guard.toml`. Add one to turn on the
  TDD guard (see `~/.claude/house/enforcement.md`).

## 1. What this is

A **demonstrator**, not a production controller. An autonomous agent proposes grid-flexibility
actions against **replayed real Nordic grid data**; a deterministic guardrail layer intercepts every
proposal and **clamps, blocks, or escalates** it; a human operator can pull an emergency override;
incidents are exported as *(illustrative)* **NVE/RME + REMIT** and **EU AI Act** reports.

The point of the whole thing is that **the guardrail is deterministic and the agent is not**. Any
change that lets an agent proposal reach an effect without passing the guardrail defeats the artifact.

## 2. Stack

- **Python 3.13** (`requires-python = ">=3.13,<3.14"`, pinned by `.python-version`), uv, `uv.lock`.
- **FastAPI + uvicorn** (REST) · vanilla HTML/JS dashboard · **Docker** (standalone, offline).
- **ruff** + **pytest**. (No pyright — see §0.)
- CI: `.github/` publishes to GHCR.

## 3. Layout

```text
agentic-guardrails/
├── src/agentic_guardrails/   the agent, the guardrail layer, the API
├── tests/                    10 test files
├── snapshot/ · documents/    replayed grid data and generated reports
├── web/                      the control-room dashboard
├── fetch_snapshots.py        pulls the grid snapshots
├── PLAN.md              ⭐   full design and build phases
├── PLAYBOOK.md · RUNBOOK.md · INFOGRAPHIC.md   stakeholder-facing
└── Dockerfile · compose.yaml
```

## 4. Commands

As documented in `README.md` — the three scenarios build on each other, which is the demo's whole arc:

```bash
uv run python -m agentic_guardrails.scenario             # agent → guardrails over the snapshot
uv run python -m agentic_guardrails.scenario_supervised  # + override / probation / audit ledger
uv run python -m agentic_guardrails.scenario_report      # + render both incident reports

uv run guardrails-demo       # the control room, on http://127.0.0.1:8000
docker compose up --build    # same, containerised (compose.yaml, service `demo`)

uv run pytest
uv run --frozen ruff check . --fix
```

`uv run` activates `.venv` automatically; no `source` needed. (The README uses bare `uv run` rather
than the house's `uv run --frozen` — follow the README here; it is this repo's documented path.)
