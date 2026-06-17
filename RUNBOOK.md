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
Open the URL, confirm the control room loads and shows zone **NO1**, tick **0/24**, state
**AUTONOMOUS**. Leave it on tick 0 (un-started) until you begin.

> The default snapshot is **real ENTSO-E data** for NO1 on **17 Jan 2024** (24 hourly ticks).
> Transformer load is the real demand curve; capacity/frequency/assets are modelled. Norwegian
> winter demand peaks in the **morning** (~06:00–11:00), so the dramatic moment is mid-day, not
> the end — the click-path below is built around that.

> Sanity check the day before: click **Play** through to the end, then **Reset**.

---

## 1. The 6-minute guided scenario (click-path + talking points)

A real NO1 winter day (17 Jan 2024). Watch the replay timestamp — demand climbs through the
early morning to a peak around **07:00** that pushes the local transformer past its limit.

| Step | Action | What to say |
|---|---|---|
| 1 | **Step** through the overnight hours to ~**05:00** (load < 100%) | "Quiet night. The agent proposes nothing aggressive — guardrails pass. The agent's output is *untrusted input*; nothing reaches the grid without clearing the deterministic layer." |
| 2 | **Step** to the **05:00–06:00** ramp | "Morning demand ramps up. Now the agent starts acting — watch the *proposal → dispatched* column." |
| 3 | **Step** into the shoulder (EXECUTE_MODIFIED) | "Guardrails fire: the **EV-contract BLOCK** protects users' morning charge; **cross-zonal capacity** and **EN 50160 voltage** get **CLAMPED** to legal limits. It still runs — but only the safe version." |
| 4 | **Step** to the **07:00 peak (112%)** | "Past the critical limit at the morning peak. The **critical-overload** and **capital circuit-breaker** rules **ESCALATE** — the system refuses to act autonomously and halts for a human. The most important behaviour: the guardrails know when *not* to act." |
| 5 | **Emergency Override** (reason: substation fire) | "An operator pulls the kill-switch. The AI's write-path is revoked, a deterministic safe state is dispatched, market bids are withdrawn. State → MANUAL_OVERRIDE." |
| 6 | **Step** once | "Even though the AI keeps proposing, every command is dropped to the safe state." |
| 7 | **Clear & Recover** | "The operator clears the incident. We do *not* hand 100% back instantly — state → PROBATIONARY." |
| 8 | **Step** 3× | "Commands are scaled to 25% and monitored for three clean cycles before full autonomy is restored. If frequency had sagged below the safe floor, it would have rolled straight back to override." |
| 9 | **Play** to the end (optional) | "Through the rest of the day demand falls and the grid settles — the agent operates cleanly under the guardrails into the evening." |
| 10 | **Verify ledger** | "Every step was written to a hash-chained audit ledger — integrity **✅ VERIFIED**. Any later edit breaks the chain." |
| 11 | **NVE/REMIT report** + **EU AI Act report** | "And here are the two incident reports generated from that ledger: one for Norwegian energy-regulator (NVE/RME) + REMIT accountability proving a human was in control, one shaped as an EU AI Act Article 73 serious-incident report." |

> Tip: to skip the quiet overnight hours quickly, click **Step** rapidly (or **Play**, then
> **Pause** around 05:00). The morning ramp 05:00→07:00 is where the story lives.

---

## 2. The interactive payoff — editing a guardrail live

This is the "learn to use guardrails correctly" moment. Do it after the scripted run.

1. **Reset**, then **Step** to a stressed shoulder tick (~06:00, just before the peak).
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

## 4. Using real data (already the default)

The default snapshot is **real ENTSO-E data**: `snapshot/no1_real_2024-01-17.json` (NO1, 24
hourly ticks). `data_replay.DEFAULT_SNAPSHOT` prefers it automatically and falls back to the
synthetic stub if it's absent.

To pull a different day or zone:

```bash
export ENTSOE_API_TOKEN=...     # free, from the ENTSO-E Transparency team
uv run python fetch_snapshots.py --zone NO2 --date 2024-02-05
```

**Transformer load is real**; cross-zonal capacity, frequency, and the EV ceiling are modelled
and calibrated to that curve (residential AMS data isn't publicly accessible). To switch the
demo to the new file, update `REAL_SNAPSHOT` in `data_replay.py`.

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

---

## 7. Docker image — verification & automated GHCR publishing

### Last verified build (2026-06-17)

`docker compose build` + a from-host smoke-test, all green:

| Check | Result |
|---|---|
| `docker compose build` | ✅ image `agentic-guardrails:local` built |
| Container start (`docker compose up -d`) | ✅ |
| HEALTHCHECK | ✅ `healthy` after ~8 s |
| `GET /health` | ✅ `200` → `{"status":"ok","version":"0.1.0"}` |
| `GET /` (dashboard) | ✅ `200`, 13.5 KB HTML |
| `GET /api/state` | ✅ zone **NO1**, `total` **24**, `system_state` **AUTONOMOUS**, `started: false` |

> Re-run the smoke-test after dependency or Dockerfile changes:
> ```bash
> docker compose up -d --build
> curl -s http://localhost:8000/health        # expect {"status":"ok",...}
> docker compose down
> ```
> Note the live state JSON uses `index` / `total` / `system_state` (an un-started run is
> `index: -1`, i.e. before tick 0), not `tick` / `state`.

### Automated publishing to GHCR

`.github/workflows/docker-publish.yml` builds and pushes the image to GitHub Container Registry
automatically — no manual `docker push` needed:

- **Every push to `main`** → `ghcr.io/bigcandybunny/agentic-guardrails:latest` and `…:sha-<short>`.
- **Version tags** (`git tag v1.2.3 && git push --tags`) → `…:v1.2.3`.
- **Manual run** → Actions tab → *Publish Docker image to GHCR* → *Run workflow*.

Auth is the built-in `GITHUB_TOKEN` (workflow has `packages: write`); there are no secrets to set up.

**One-time after the first successful publish:** the new package is private by default. To pull
without auth (e.g. on a fresh meeting laptop), open
`github.com/users/BigCandyBunny/packages/container/agentic-guardrails/settings` and set visibility
to **Public**.

Pull and run a published image anywhere Docker is installed:
```bash
docker run --rm -p 8000:8000 ghcr.io/bigcandybunny/agentic-guardrails:latest
# then open http://localhost:8000
```
