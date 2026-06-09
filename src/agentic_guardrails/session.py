"""DemoSession: the orchestration layer behind the dashboard.

Holds the loaded replay ticks plus a SupervisedController, and exposes the actions the UI needs
(step, reset, override, recover, edit guardrails, preview a what-if, export reports/ledger) as
plain methods returning JSON-serialisable dicts. Keeping this HTTP-free makes it unit-testable;
app.py is thin glue over it.

The audit ledger's clock is driven by the *replay* timestamp of the current tick, so the audit
trail and incident reports read in the snapshot's own time (the wall-clock issue noted in earlier
phases).

STUB IMPLEMENTATION — mutating actions are no-ops; tests fail (behavioral red).
"""

from __future__ import annotations

from dataclasses import asdict, replace
from pathlib import Path

from .agent import propose
from .audit_ledger import AuditLedger
from .controller import SupervisedController
from .data_replay import DEFAULT_SNAPSHOT, load_snapshot
from .guardrails import evaluate
from .incident_reports import (
    ReportContext,
    render_eu_ai_act_report,
    render_nve_remit_report,
    report_to_html,
)
from .models import GuardrailConfig
from .state_machine import OperatorStateMachine

CONFIG_FIELDS = (
    "critical_overload_pct",
    "max_voltage_reduction_pct",
    "max_capital_nok",
    "total_flex_capacity_mw",
    "min_portfolio_reserve_pct",
)


class DemoSession:
    def __init__(
        self, snapshot_path: str | Path = DEFAULT_SNAPSHOT, config: GuardrailConfig | None = None
    ) -> None:
        self._snapshot_path = snapshot_path
        self.ticks = load_snapshot(snapshot_path)
        self.config = config or GuardrailConfig()
        self._build_runtime()

    def _build_runtime(self) -> None:
        self._ts = self.ticks[0].timestamp
        self.ledger = AuditLedger(clock=lambda: self._ts)
        self.machine = OperatorStateMachine(self.ledger)
        self.controller = SupervisedController(
            config=self.config, ledger=self.ledger, machine=self.machine
        )
        self.index = -1
        self.last_proposal = None
        self.last_result = None

    # --- properties -----------------------------------------------------------------------

    @property
    def current_tick(self):
        if 0 <= self.index < len(self.ticks):
            return self.ticks[self.index]
        return None

    @property
    def finished(self) -> bool:
        return self.index >= len(self.ticks) - 1

    # --- actions --------------------------------------------------------------------------

    def step(self) -> dict:
        """Advance one replay tick: agent proposes, controller supervises, ledger records."""
        if self.index >= len(self.ticks) - 1:
            return self.state()  # at end: no-op
        self.index += 1
        tick = self.ticks[self.index]
        self._ts = tick.timestamp  # drive the audit clock from replay time
        self.last_proposal = propose(tick)
        self.last_result = self.controller.step(self.last_proposal, tick)
        return self.state()

    def reset(self) -> dict:
        """Rebuild the runtime (fresh ledger/machine/controller); keep the current config."""
        self._build_runtime()
        return self.state()

    def trigger_override(self, operator: str, reason: str) -> dict:
        self.machine.trigger_override(operator, reason)
        return self.state()

    def recover(self, operator: str) -> dict:
        self.machine.initiate_recovery(operator)
        return self.state()

    def update_config(self, **kwargs) -> dict:
        """Update editable guardrail thresholds, ignoring unknown fields. Takes effect on the
        next step / preview so experts see outcomes diverge."""
        updates = {k: float(v) for k, v in kwargs.items() if k in CONFIG_FIELDS}
        self.config = replace(self.config, **updates)
        self.controller.config = self.config
        return self.config_dict()

    def preview(self) -> dict | None:
        """What-if guardrail evaluation of the current tick under the current config, WITHOUT
        touching the ledger — powers the live guardrail-editor feedback."""
        tick = self.current_tick
        if tick is None or self.last_proposal is None:
            return None
        decision = evaluate(self.last_proposal, tick, self.config)
        return {
            "disposition": decision.disposition.value,
            "final_proposal": asdict(decision.final_proposal),
            "triggered": [
                {"rule": r.rule, "verdict": r.verdict.value, "reason": r.reason}
                for r in decision.triggered
            ],
        }

    # --- serialization --------------------------------------------------------------------

    def config_dict(self) -> dict:
        return asdict(self.config)

    def state(self) -> dict:
        tick = self.current_tick
        triggered: list[dict] = []
        disposition = None
        final_proposal = None
        summary = None
        if self.last_result is not None:
            decision = self.last_result.decision
            if decision is not None:
                triggered = [
                    {"rule": r.rule, "verdict": r.verdict.value, "reason": r.reason}
                    for r in decision.triggered
                ]
                disposition = decision.disposition.value
            else:
                disposition = "OVERRIDE_SAFE_MODE"
            final_proposal = asdict(self.last_result.final_proposal)
            summary = self.last_result.summary
        return {
            "index": self.index,
            "total": len(self.ticks),
            "finished": self.finished,
            "started": self.index >= 0,
            "timestamp": tick.timestamp if tick else None,
            "system_state": self.machine.state.value,
            "override_reason": self.machine.override_reason,
            "probation": {
                "count": self.machine.probation_cycle_count,
                "required": self.machine.required_probation_cycles,
            },
            "grid": asdict(tick) if tick else None,
            "agent_proposal": asdict(self.last_proposal) if self.last_proposal else None,
            "final_proposal": final_proposal,
            "disposition": disposition,
            "triggered": triggered,
            "summary": summary,
            "config": self.config_dict(),
            "ledger_size": len(self.ledger.entries),
            "zone": self.ticks[0].zone,
        }

    def ledger_dict(self) -> dict:
        return {"verified": self.ledger.verify(), "entries": self.ledger.export()}

    def _context(self) -> ReportContext:
        return ReportContext(bidding_zone=self.ticks[0].zone)

    def nve_report(self) -> str:
        return render_nve_remit_report(self.ledger, self._context())

    def eu_report(self) -> str:
        return render_eu_ai_act_report(self.ledger, self._context())

    def report(self, kind: str) -> dict:
        """Return a report as both raw markdown and rendered standalone HTML."""
        if kind == "nve":
            md, title = self.nve_report(), "NVE / RME Incident Report"
        elif kind == "eu":
            md, title = self.eu_report(), "EU AI Act Serious-Incident Report"
        else:
            raise ValueError(f"unknown report kind: {kind}")
        return {"markdown": md, "html": report_to_html(md, title), "title": title}
