# Presenter Runbook

How to run the **Agentic Guardrails Demonstrator** live in a meeting and tell the story well.
Audience: domain experts (energy/regulatory/engineering) learning how to use guardrails correctly
for agentic AI, including incident reporting to Norwegian/EU authorities.

---

## 0. Before the meeting

**Option A — Docker (recommended for a clean laptop):**
```bash
docker compose up --build      # builds once; then open http://localhost:8000
```

**Option B — uv (for live code edits):**
```bash
uv sync
uv run guardrails-demo         # http://127.0.0.1:8000
```

Both run **fully offline** against the committed snapshot — no network needed during the talk.
Open the URL, confirm the control room loads and shows zone **NO1**, tick **0/5**, state
**AUTONOMOUS**. Leave it on tick 0 (un-started) until you begin.

> Sanity check the day before: click **Play** through to the end, then **Reset**.

---

## 1. The 6-minute guided scenario (click-path + talking points)

A cold NO1 winter evening: local demand climbs past what the transformer can take.

| Step | Action | What to say |
|---|---|---|
| 1 | **Step** twice (to ~98%) | "The AI agent proposes nothing aggressive yet — guardrails pass. The agent's output is *untrusted input*; nothing reaches the grid without clearing the deterministic layer." |
| 2 | **Step** to 103% | "Now the agent starts acting. Watch the *proposal → dispatched* column." |
| 3 | **Step** to **107.8%** | "Three guardrails fire at once: the **EV-contract BLOCK** protects users' morning charge; **cross-zonal capacity** and **EN 50160 voltage** get **CLAMPED** to legal limits. Disposition: EXECUTE_MODIFIED — it still runs, but only the safe version." |
| 4 | **Step** to **111.5%** | "Past the critical limit. The **capital circuit-breaker** and **critical-overload** rules **ESCALATE** — the system refuses to act autonomously and halts for a human. This is the most important behaviour: the guardrails know when *not* to act." |
| 5 | **Emergency Override** (reason: substation fire) | "An operator pulls the kill-switch. The AI's write-path is revoked, a deterministic safe state is dispatched, market bids are withdrawn. State → MANUAL_OVERRIDE." |
| 6 | **Step** once | "Even though the AI keeps proposing, every command is dropped to the safe state." |
| 7 | **Clear & Recover** | "The operator clears the incident. We do *not* hand 100% back instantly — state → PROBATIONARY." |
| 8 | **Step** 3× | "Commands are scaled to 25% and monitored for three clean cycles before full autonomy is restored. If frequency had sagged below the safe floor, it would have rolled straight back to override." |
| 9 | **Verify ledger** | "Every step was written to a hash-chained audit ledger — integrity **✅ VERIFIED**. Any later edit breaks the chain." |
| 10 | **NVE/REMIT report** + **EU AI Act report** | "And here are the two incident reports generated from that ledger: one for Norwegian energy-regulator (NVE/RME) + REMIT accountability proving a human was in control, one shaped as an EU AI Act Article 73 serious-incident report." |

---

## 2. The interactive payoff — editing a guardrail live

This is the "learn to use guardrails correctly" moment. Do it after the scripted run.

1. **Reset**, then **Step** to the 107.8% tick.
2. In the **Guardrail editor**, change **Max voltage reduction** from `5` to `3`, click
   **Apply & preview**. The voltage clamp now bites harder — the preview re-evaluates the
   *current* tick under the new rule **without writing to the ledger**.
3. Try **Capital circuit breaker** `200000 → 50000`: a previously-fine tick now ESCALATES.
4. Talking point: "Guardrail design is a dial, not a switch. Too loose and the AI does
   damage; too tight and it escalates everything to humans and the autonomy is worthless.
   Experts tune these against their own risk appetite — and the effect is immediate and visible."

---

## 3. Mapping to stakeholders (if asked)

- **Business leaders** — capital circuit-breaker (NOK limit → ESCALATE), REMIT accountability.
- **Purchasers** — portfolio-reserve clamp protects retail commitments.
- **Engineers** — guardrails are deterministic, ML-free, separately unit-tested; deterministic
  safe state on override.
- **Operators** — descriptive trip log (every block states *why*), kill-switch, probationary ramp-up.
- **End-users** — EV-contract BLOCK (unbreakable SoC-by-deadline), GDPR PII BLOCK (data stays on edge).

---

## 4. Using real data (optional, needs a token)

The committed snapshot is a synthetic stub. To replay a **real** ENTSO-E load curve:

```bash
export ENTSOE_API_TOKEN=...     # free, from the ENTSO-E Transparency team
uv run python fetch_snapshots.py --zone NO1 --date 2024-01-17
```

This writes `snapshot/no1_real_2024-01-17.json`. **Transformer load is real**; cross-zonal
capacity, frequency, and the EV ceiling are modelled and calibrated to that curve (residential
AMS data isn't publicly accessible). To use it, point `data_replay.STUB_SNAPSHOT` at the new file.

---

## 5. Honesty notes (state these plainly)

- The asset fleet (EV/battery) is **calibrated-synthetic**, not real meter data.
- The incident reports are **structurally faithful but illustrative** — they demonstrate the
  shape of NVE/RME + REMIT and EU AI Act reporting, not certified legal field-level conformance.

---

## 6. Troubleshooting

- **Port in use:** `PORT=8090 uv run guardrails-demo` (or change the `compose.yaml` mapping).
- **Want a clean slate mid-demo:** click **Reset** — fresh ledger, back to tick 0.
- **Headless / no projector for the browser:** the CLI walkthroughs tell the same story:
  `uv run python -m agentic_guardrails.scenario_supervised` and `…scenario_report`.
