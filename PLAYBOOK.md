# Guardrails for Agentic AI — A Playbook

*Why a 10-minute demonstrator changes how operators, engineers, and leaders think about
autonomous AI on critical infrastructure — and how to run the session so each of them leaves
convinced.*

---

## The one-paragraph pitch

Agentic AI is moving from chat windows into systems that *act* — dispatching assets, placing
trades, balancing a grid. The question is no longer "is the model smart enough?" but "what stops
it when it's wrong?" **Guardrails are that answer**, and they are the difference between autonomy
you can deploy and autonomy that is a liability. This demonstrator makes the abstract concrete:
in one browser screen, on **real Norwegian grid data**, you watch an autonomous agent get
caught, clamped, blocked, and overruled — and you watch a human stay in command the whole time.
It turns a board-level worry into something you can *click*.

---

## What it is (and what it deliberately isn't)

A standalone app — one `docker compose up`, one browser tab, no internet needed — that runs a
realistic miniature of a Norwegian electricity provider's agentic AI:

- A **deliberately imperfect AI agent** that proposes grid-balancing actions and *over-reaches*
  when the grid is stressed.
- A **deterministic guardrail layer** — plain, auditable code with **no machine learning** —
  that intercepts every proposal and **passes, clamps, blocks, or escalates** it.
- A **human-in-the-loop**: an operator kill-switch and a *monitored* path back to autonomy.
- A **tamper-evident audit trail** and two **regulator-shaped incident reports** (NVE/RME +
  REMIT, and EU AI Act).
- **Live-editable guardrails**: change a threshold, watch the outcome change.

It runs on **real ENTSO-E load data** for bidding zone NO1. It is *not* a production controller —
no real assets move — and the incident reports are **illustrative**, not certified filings. That
honesty is a feature: it keeps the conversation about the *principle*, which transfers to any
agentic system, not just energy.

---

## The 10-minute experience (the spine of any session)

Drive it live (full click-path in [`RUNBOOK.md`](RUNBOOK.md)). The arc is deliberately dramatic:

1. **Calm.** Overnight, the agent proposes little; guardrails pass. *Nothing reaches the grid
   without clearing the deterministic layer first.*
2. **Stress.** As real morning demand climbs toward the transformer's limit, the agent gets
   aggressive. Guardrails **clamp** the cross-zonal import to the real ENTSO-E capacity and **cap**
   the voltage cut to the EN 50160 legal limit; they **block** an EV discharge that would break a
   customer's charge-by-deadline.
3. **The line.** At the morning peak the grid crosses the critical threshold. The agent *wants* to
   act harder; the guardrails **refuse** and **escalate to a human**. *The system knows when not
   to act.*
4. **Human command.** An operator hits **Emergency Override** — the AI's write-path is revoked, a
   deterministic safe state is dispatched, market bids are withdrawn.
5. **Disciplined recovery.** The operator clears the incident; control is *not* handed back at
   100%. A **probationary** ramp-up runs the agent at 25% for three clean cycles, ready to abort
   if the grid wobbles.
6. **Proof.** Every step is in a **hash-chained audit ledger** (verify integrity in one click),
   and two **incident reports** generate straight from it.

That's the whole story of trustworthy autonomy in six beats.

---

## Three lenses: what each audience walks away with

| Audience | What they watch for | What they take away | The question it answers |
|---|---|---|---|
| **Operators** | The trip log, the kill-switch, the escalations | "I stay in command, and the system tells me *why* it stopped." | *Can I trust this thing in my control room?* |
| **Engineers** | The architecture: a separate, testable, ML-free rule layer | "This is a pattern I can build, test, and extend." | *How do I actually implement safe autonomy?* |
| **Management** | Escalations, circuit-breakers, the audit trail, the reports | "Guardrails turn a compliance/reputation risk into a deployable capability." | *Does this de-risk autonomy enough to say yes?* |

### For Operators — *trust through transparency and control*

Operators don't trust black boxes, and they're right not to. This app is built around their
non-negotiables:

- **A real kill-switch.** Emergency Override drops the agent to a deterministic safe state in one
  click — no negotiation with the model.
- **Descriptive escalations.** Every block states its reason in plain language ("would exceed the
  Elvia transformer thermal limit," "would breach the customer's charge-by-07:00"). No silent
  failures.
- **Recovery you can supervise.** Control returns gradually and is monitored; it rolls back
  automatically if telemetry degrades. The human decides *when* to start, the system proves it's
  safe before going full autonomy.

**The shift:** from "AI replaces the operator" to "AI proposes; the operator governs." The kill
switch and the descriptive log are what make autonomy *acceptable* on a real grid.

### For Engineers / Programmers — *a buildable pattern, not a slogan*

The whole point is that the safety layer is **boring, deterministic, and separate from the
model** — which is exactly what makes it trustworthy:

- **Guardrails are pure code with no ML.** Each rule is one small function returning a verdict
  (`PASS / CLAMP / BLOCK / ESCALATE`) with a reason. They are exhaustively unit-tested — the
  model's probabilistic output is treated as *untrusted input*.
- **Composable rule pipeline.** Physical (overload, EN 50160 voltage), market (cross-zonal
  capacity), contractual (EV charge deadlines), financial (capital circuit-breaker), and
  regulatory (GDPR/PII) rules run in a fixed order; the most severe verdict wins.
- **Fail-safe by construction.** Override and probation are a small state machine; the safe state
  is a hardcoded lookup, never a model call.
- **Config-driven, not hardcoded.** Thresholds live in editable config — which is what makes the
  next section possible.

**The shift:** safety isn't a prompt or a fine-tune you hope holds. It's an **architectural
boundary** you can read, test, and prove — and it sits *outside* the model on purpose.

### For Management — *from risk to deployable capability*

Leaders care about three things, and the demo speaks to all three:

- **Financial risk is bounded by design.** The capital circuit-breaker escalates any commitment
  over the per-session limit — the agent *cannot* bet the company without a human.
- **Compliance is built in, not bolted on.** Live REMIT/market-abuse and GDPR data-sovereignty
  rules, plus a tamper-evident audit ledger that becomes **legal evidence a human was in control**
  — exactly what NVE/RME or an EU AI Act inquiry would ask for. Two report templates show the
  shape of those filings.
- **Guardrails are an enabler, not a brake.** Strong, demonstrable guardrails are what let you
  *say yes* to autonomy at all. The safest path to capturing the upside of agentic AI runs
  *through* the guardrail layer.

**The shift:** guardrails stop being a cost centre ("the thing that slows the AI down") and become
the **insurance policy that makes deployment possible** — and a competitive advantage when
regulators come asking.

---

## The big idea: guardrails are a *managed capability*, not a checkbox

The most important moment in the demo is the **Guardrail Editor**. Change the EN 50160 voltage
limit from 5% to 3%, or drop the capital circuit-breaker from 200,000 to 50,000 NOK, and re-run:
clamps bite harder, previously-fine actions now escalate. **The outcome moves because you moved
the dial.**

That is the whole lesson. Guardrails are not set once and forgotten — they are an organizational
function with:

- **Owners.** Who decides the voltage limit? The capital ceiling? Operators, risk, and legal each
  hold a dial.
- **A tuning trade-off.** Too loose and the AI does damage; too tight and it escalates everything
  to humans and the autonomy is worthless. **Finding the right setting is the job.**
- **A review cadence.** Thresholds drift as the grid, the market, and the regulation change.
- **Versioning and audit.** Every change should be logged and defensible — the same audit
  discipline the app demonstrates for *actions* applies to the *rules themselves*.

"Managing guardrails" is a real, ongoing role — and this app is the cheapest way to make an
organization *feel* that before a single real asset is connected.

---

## Run it as a workshop (90 minutes, mixed stakeholders)

| Time | Segment | What happens |
|---|---|---|
| 0:00 | **Frame** (5 min) | "Autonomy is coming to our control room. Today we decide what keeps it safe." |
| 0:05 | **Live demo** (15 min) | Drive the 6-beat arc above; let the drama land at the escalation. |
| 0:20 | **Operator lens** (15 min) | Trigger an override mid-incident. Discuss: *what would you want to see on this screen at 3am?* |
| 0:35 | **Engineer lens** (15 min) | Open one rule's code. Discuss: *what's our equivalent rule? what fails closed?* |
| 0:50 | **The dial exercise** (20 min) | Give each role a threshold. Each predicts the outcome, then edits and previews. Debate where the dial *should* sit — operators vs. risk vs. growth. |
| 1:10 | **Reports & audit** (10 min) | Generate both incident reports; verify the ledger. Discuss: *who files this, and to whom?* |
| 1:20 | **Commit** (10 min) | Name the guardrail owners, the first three rules for *our* system, and the review cadence. |

The dial exercise is the keeper: it converts a passive demo into a negotiation that surfaces the
real organizational question — *whose risk appetite sets the threshold?*

---

## From demo to production (the honest bridge)

This app deliberately simplifies so the *principle* is unmistakable. A real deployment adds:

| The demo shows… | Production also needs… |
|---|---|
| 7 illustrative rules | A full rule catalogue per asset class, owned and reviewed |
| Replayed real load data | Live, monitored telemetry with fallback to safe mode on outage |
| A safe-state lookup | Real actuator integration and SCADA hand-back |
| Illustrative reports | Certified, field-level regulatory conformance and filing workflow |
| One-process demo | Observability, alerting, redundancy, and change-controlled config |

What **carries over unchanged** is the architecture: an untrusted model, a deterministic
guardrail boundary, a human-in-the-loop, and an immutable audit trail. That pattern is the
deliverable; the energy scenario is just the most vivid way to teach it.

---

## Talking points to open and close with

- *"The model's job is to be clever. The guardrail's job is to be certain. Don't ask one to do
  the other."*
- *"Every escalation you saw is a moment we chose a human over a guess."*
- *"We didn't make the AI safe by making it smarter. We made it safe by putting a boundary it
  cannot argue with around it."*
- *"Guardrails aren't the brake on autonomy — they're the seatbelt that lets us drive fast."*
- *"The dial is the job. Tuning it is how operators, engineers, and leaders share one steering
  wheel."*

---

## Call to action

Spin it up (`docker compose up --build`, open the mapped port), spend ten minutes on the arc, and
then spend twenty on the dial. Leave the room with three things written down: **our first
guardrail rules, who owns each dial, and when we review them.** That's the start of managing
guardrails for real — and this app is the safe place to begin.
