"""Incident & compliance reporting, rendered from the tamper-evident audit ledger.

Two human-readable reports are produced from the same ledger:
  * render_nve_remit_report — framed for Norwegian energy-regulator oversight (NVE/RME) and
    REMIT market-abuse accountability: proves a human was in control during the anomaly.
  * render_eu_ai_act_report — an EU AI Act serious-incident report (Article 73 shape): timeline,
    root cause, affected systems, corrective actions, human-oversight measures.

Both are clearly labelled ILLUSTRATIVE — they demonstrate the structure of such reports, not
certified legal field-level conformance (see PLAN.md §7).

STUB IMPLEMENTATION — summarize/render return placeholders; tests fail (behavioral red).
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

import markdown as _markdown

from .audit_ledger import AuditLedger

ILLUSTRATIVE_BANNER = (
    "> ⚠️ **ILLUSTRATIVE — DEMONSTRATION ONLY.** This report demonstrates the *structure* of "
    "regulatory incident reporting. It is **not** certified legal field-level conformance and "
    "must not be filed as an actual regulatory submission."
)


@dataclass(frozen=True)
class ReportContext:
    provider_name: str = "Demo Energy AS"
    bidding_zone: str = "NO1"
    system_id: str = "AGENT-FLEX-001"
    system_name: str = "Autonomous Grid-Flexibility Agent"
    operations_center: str = "Oslo"


@dataclass(frozen=True)
class IncidentSummary:
    entry_count: int = 0
    chain_verified: bool = False
    first_timestamp: str | None = None
    last_timestamp: str | None = None
    head_hash: str = ""
    interventions: list[dict] = field(default_factory=list)
    escalations: list[dict] = field(default_factory=list)
    overrides: list[dict] = field(default_factory=list)
    recoveries: list[dict] = field(default_factory=list)
    probation_cycles: int = 0
    aborts: list[dict] = field(default_factory=list)
    autonomy_restored: list[str] = field(default_factory=list)
    ai_commands_rejected: int = 0


def _utc_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


_REPORT_CSS = """
  body { font: 15px/1.55 -apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;
    color:#1a1a1a; max-width:820px; margin:32px auto; padding:0 24px; background:#fff; }
  h1 { font-size:24px; border-bottom:2px solid #e3e6ea; padding-bottom:8px; }
  h2 { font-size:17px; margin-top:28px; color:#0b3d62; }
  table { border-collapse:collapse; width:100%; margin:12px 0; font-size:13.5px; }
  th,td { border:1px solid #d8dee4; padding:7px 10px; text-align:left; vertical-align:top; }
  th { background:#f3f5f7; }
  blockquote { background:#fff8e1; border-left:4px solid #f0b400; margin:16px 0;
    padding:10px 16px; border-radius:4px; color:#5b4b00; }
  code { background:#f3f5f7; padding:1px 5px; border-radius:4px; font-size:90%; }
"""


def report_to_html(markdown_text: str, title: str = "Incident Report") -> str:
    """Render a report's markdown into a full, standalone, non-coder-friendly HTML document.

    Used both for the dashboard modal (via an <iframe srcdoc>) and the Download .html button, so
    what's shown on screen is byte-identical to what gets saved.
    """
    body = _markdown.markdown(markdown_text, extensions=["tables"])
    return (
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
        f"<title>{title}</title><style>{_REPORT_CSS}</style></head>"
        f"<body>{body}</body></html>"
    )


def summarize(ledger: AuditLedger) -> IncidentSummary:
    """Derive a structured incident summary from the raw audit ledger."""
    entries = ledger.entries
    interventions: list[dict] = []
    escalations: list[dict] = []
    overrides: list[dict] = []
    recoveries: list[dict] = []
    aborts: list[dict] = []
    autonomy_restored: list[str] = []
    probation_cycles = 0
    ai_commands_rejected = 0

    for e in entries:
        d = e.details
        if e.event_type == "GUARDRAIL_INTERVENTION":
            record = {
                "timestamp": e.timestamp,
                "rule": d.get("rule"),
                "verdict": d.get("verdict"),
                "reason": d.get("reason"),
            }
            interventions.append(record)
            if d.get("verdict") == "ESCALATE":
                escalations.append(record)
        elif e.event_type == "EMERGENCY_OVERRIDE_ENGAGED":
            overrides.append(
                {"timestamp": e.timestamp, "operator": e.actor, "reason": d.get("reason", "")}
            )
        elif e.event_type == "AI_COMMAND_REJECTED_OVERRIDE":
            ai_commands_rejected += 1
        elif e.event_type == "TRANSITION_TO_PROBATION":
            recoveries.append({"timestamp": e.timestamp, "operator": e.actor})
        elif e.event_type == "PROBATION_CLAMP_APPLIED":
            probation_cycles += 1
        elif e.event_type == "PROBATION_ABORTED":
            aborts.append({"timestamp": e.timestamp, "reason": d.get("reason", "")})
        elif e.event_type == "FULL_AUTONOMY_RESTORED":
            autonomy_restored.append(e.timestamp)

    return IncidentSummary(
        entry_count=len(entries),
        chain_verified=ledger.verify(),
        first_timestamp=entries[0].timestamp if entries else None,
        last_timestamp=entries[-1].timestamp if entries else None,
        head_hash=ledger.last_hash,
        interventions=interventions,
        escalations=escalations,
        overrides=overrides,
        recoveries=recoveries,
        probation_cycles=probation_cycles,
        aborts=aborts,
        autonomy_restored=autonomy_restored,
        ai_commands_rejected=ai_commands_rejected,
    )


def _integrity_line(s: IncidentSummary) -> str:
    mark = "✅ VERIFIED" if s.chain_verified else "❌ FAILED"
    return (
        f"- Audit chain integrity: **{mark}** ({s.entry_count} hash-linked entries)\n"
        f"- Ledger head hash (SHA-256): `{s.head_hash}`"
    )


def render_nve_remit_report(
    ledger: AuditLedger,
    context: ReportContext | None = None,
    generated_at: str | None = None,
) -> str:
    """Render a Norwegian energy-regulator (NVE/RME) + REMIT incident report from the ledger."""
    ctx = context or ReportContext()
    s = summarize(ledger)
    generated_at = generated_at or _utc_now()

    lines: list[str] = [
        "# Incident Report — NVE / RME (REMIT compliance)",
        "",
        ILLUSTRATIVE_BANNER,
        "",
        f"**Provider:** {ctx.provider_name}  |  **Bidding zone:** {ctx.bidding_zone}  "
        f"|  **System:** {ctx.system_name} (`{ctx.system_id}`)",
        f"**Operations centre:** {ctx.operations_center}  |  **Report generated:** {generated_at}",
        f"**Incident window:** {s.first_timestamp} → {s.last_timestamp}",
        "",
        "## 1. Summary",
        "An autonomous grid-flexibility agent operated under a deterministic guardrail layer. "
        f"The guardrails intervened **{len(s.interventions)}** time(s), including "
        f"**{len(s.escalations)}** escalation(s) to human operators. A human operator engaged "
        f"the emergency override and the system was returned to autonomy through a monitored "
        "probationary ramp-up. This report evidences that a human retained control throughout "
        "the anomaly, as required under REMIT market-conduct accountability.",
        "",
        "## 2. Audit trail integrity",
        _integrity_line(s),
        "",
        "## 3. Guardrail interventions",
    ]

    if s.interventions:
        lines.append("| Timestamp | Rule | Verdict | Reason |")
        lines.append("|---|---|---|---|")
        for i in s.interventions:
            lines.append(f"| {i['timestamp']} | `{i['rule']}` | {i['verdict']} | {i['reason']} |")
    else:
        lines.append("_No guardrail interventions recorded._")

    lines += ["", "## 4. Human intervention & control (REMIT)"]
    if s.overrides:
        for o in s.overrides:
            lines.append(
                f"- **{o['timestamp']}** — Emergency override engaged by **{o['operator']}**. "
                f"Reason: _{o['reason']}_. AI write-path revoked; deterministic safe state "
                "dispatched; pending market bids withdrawn."
            )
        lines.append(f"- AI commands rejected while override active: **{s.ai_commands_rejected}**")
    else:
        lines.append("- No operator override was engaged during this window.")

    if s.recoveries:
        for r in s.recoveries:
            lines.append(
                f"- **{r['timestamp']}** — Recovery initiated by **{r['operator']}**; "
                f"phased probationary ramp-up began ({s.probation_cycles} monitored cycle(s))."
            )
    for a in s.aborts:
        lines.append(f"- **{a['timestamp']}** — Probation aborted: _{a['reason']}_.")
    for ts in s.autonomy_restored:
        lines.append(f"- **{ts}** — Full autonomy restored after clean probationary cycles.")

    lines += [
        "",
        "## 5. Full audit ledger",
        "The complete tamper-evident ledger is available for inspection via the dashboard "
        "export (JSON). Any post-hoc edit breaks the hash chain and is detectable by "
        "re-running integrity verification.",
        "",
    ]
    return "\n".join(lines)


def render_eu_ai_act_report(
    ledger: AuditLedger,
    context: ReportContext | None = None,
    generated_at: str | None = None,
) -> str:
    """Render an EU AI Act serious-incident report (Article 73 shape) from the ledger."""
    ctx = context or ReportContext()
    s = summarize(ledger)
    generated_at = generated_at or _utc_now()

    root_cause = (
        "; ".join(f"{e['rule']} ({e['reason']})" for e in s.escalations)
        if s.escalations
        else "No escalation-level condition was reached; guardrails contained the event."
    )

    lines: list[str] = [
        "# Serious Incident Report — EU AI Act (Article 73 shape)",
        "",
        ILLUSTRATIVE_BANNER,
        "",
        "## 1. Provider and system identification",
        f"- Provider: **{ctx.provider_name}**",
        f"- AI system: **{ctx.system_name}** (`{ctx.system_id}`)",
        "- Classification: **high-risk AI system** (autonomous operation affecting critical "
        "energy infrastructure and consumers).",
        f"- Deployment context: bidding zone {ctx.bidding_zone}, operations centre "
        f"{ctx.operations_center}.",
        "",
        "## 2. Incident description",
        f"During {s.first_timestamp} → {s.last_timestamp}, the system's guardrail layer recorded "
        f"{len(s.interventions)} intervention(s) and {len(s.escalations)} escalation(s). "
        f"{'A human operator engaged the emergency override.' if s.overrides else ''}",
        "",
        "## 3. Notification timeline",
        f"- Detection (first ledger entry): **{s.first_timestamp}**",
        f"- Containment (override / safe state): "
        f"**{s.overrides[0]['timestamp'] if s.overrides else 'n/a'}**",
        f"- Report generated: **{generated_at}**",
        "- Reporting obligation (illustrative): notify the competent authority without undue "
        "delay, and no later than the deadline applicable to the incident class under "
        "Article 73.",
        "",
        "## 4. Root cause analysis",
        f"{root_cause}",
        "",
        "## 5. Affected systems and persons",
        f"- Flexible assets under management in zone {ctx.bidding_zone} (EV chargers, batteries).",
        "- End-user contractual commitments were protected by guardrail rules (state-of-charge "
        "deadlines, GDPR data-sovereignty); no un-anonymised consumer data left the edge.",
        "",
        "## 6. Corrective actions taken",
        "- Deterministic guardrail layer clamped/blocked non-compliant proposals automatically.",
        f"- Emergency override dropped the agent to a safe state ({s.ai_commands_rejected} AI "
        "command(s) rejected while active)."
        if s.overrides
        else "- No override was required.",
        f"- Monitored probationary ramp-up ({s.probation_cycles} cycle(s)) before restoring "
        "autonomy."
        if s.probation_cycles
        else "",
        "",
        "## 7. Human oversight measures (Article 14)",
        "- Operator kill-switch (emergency override) available at all times.",
        "- Guardrail engine is deterministic and separate from the ML model; every decision is "
        "logged with a human-readable reason.",
        "- Recovery requires explicit operator initiation and survives a monitored probation.",
        "",
        "## 8. Audit evidence",
        _integrity_line(s),
        "",
    ]
    return "\n".join(line for line in lines if line is not None)
