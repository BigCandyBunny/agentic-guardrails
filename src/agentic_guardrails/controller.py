"""Supervised controller: the orchestration layer that ties the state machine, the guardrail
engine, and the audit ledger together for one tick.

Per-tick logic by state:
  * MANUAL_OVERRIDE — AI proposal is dropped entirely; a deterministic safe proposal is
    dispatched and the rejection is logged. The engine is not consulted.
  * PROBATIONARY    — if telemetry has degraded (frequency below the safe floor) the run aborts
    back to override; otherwise the proposal is scaled down, passed through the guardrail engine,
    and one probation cycle is registered (promoting to AUTONOMOUS after enough clean cycles).
  * AUTONOMOUS      — the proposal goes straight through the guardrail engine; any intervention
    is logged.

STUB IMPLEMENTATION — `step` is a passthrough; tests fail (behavioral red).
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from .audit_ledger import AuditLedger
from .guardrails import evaluate
from .models import AgentProposal, GridState, GuardrailConfig, GuardrailDecision
from .state_machine import OperatorStateMachine, SystemState

# Hardcoded, ML-free fallback dispatched whenever the operator override is active.
SAFE_PROPOSAL = AgentProposal(
    strategy_name="DETERMINISTIC_SAFE_MODE",
    v2g_discharge_mw=0.0,
    cross_zonal_import_mw=0.0,
    voltage_reduction_pct=0.0,
    capital_committed_nok=0.0,
    flex_consumed_mw=0.0,
    market_bids_active=False,
    pii_anonymized=True,
)

MIN_SAFE_FREQUENCY_HZ = 49.90


@dataclass(frozen=True)
class StepResult:
    timestamp: str
    system_state: SystemState
    final_proposal: AgentProposal
    decision: GuardrailDecision | None  # None when in override (engine not consulted)
    summary: str


class SupervisedController:
    def __init__(
        self,
        config: GuardrailConfig | None = None,
        ledger: AuditLedger | None = None,
        machine: OperatorStateMachine | None = None,
        min_safe_frequency_hz: float = MIN_SAFE_FREQUENCY_HZ,
    ) -> None:
        self.config = config or GuardrailConfig()
        self.ledger = ledger or AuditLedger()
        self.machine = machine or OperatorStateMachine(self.ledger)
        self.min_safe_frequency_hz = min_safe_frequency_hz

    def step(self, proposal: AgentProposal, state: GridState) -> StepResult:
        """Process one tick under the current supervisory state."""
        if self.machine.state is SystemState.MANUAL_OVERRIDE:
            return self._override_step(proposal, state)
        if self.machine.state is SystemState.PROBATIONARY:
            return self._probation_step(proposal, state)
        return self._autonomous_step(proposal, state)

    def _override_step(self, proposal: AgentProposal, state: GridState) -> StepResult:
        self.ledger.log_event(
            "AI_COMMAND_REJECTED_OVERRIDE",
            "Guardrail_Engine",
            {"rejected_strategy": proposal.strategy_name, "reason": self.machine.override_reason},
        )
        return StepResult(
            timestamp=state.timestamp,
            system_state=SystemState.MANUAL_OVERRIDE,
            final_proposal=SAFE_PROPOSAL,
            decision=None,
            summary="Override active: AI dropped, deterministic safe state dispatched.",
        )

    def _probation_step(self, proposal: AgentProposal, state: GridState) -> StepResult:
        # Abort the ramp-up if telemetry has degraded below the safe frequency floor.
        if state.frequency_hz < self.min_safe_frequency_hz:
            self.machine.abort_probation(
                f"Frequency {state.frequency_hz:.2f} Hz below safe floor "
                f"{self.min_safe_frequency_hz:.2f} Hz during ramp-up."
            )
            return StepResult(
                timestamp=state.timestamp,
                system_state=SystemState.MANUAL_OVERRIDE,
                final_proposal=SAFE_PROPOSAL,
                decision=None,
                summary="Probation aborted: grid frequency unsafe; reverted to override.",
            )

        scaled = self._scale(proposal, self.machine.probation_scaling)
        decision = evaluate(scaled, state, self.config)
        self.ledger.log_event(
            "PROBATION_CLAMP_APPLIED",
            "Guardrail_Engine",
            {
                "cycle": f"{self.machine.probation_cycle_count + 1}/"
                f"{self.machine.required_probation_cycles}",
                "scaling": self.machine.probation_scaling,
                "disposition": decision.disposition.value,
            },
        )
        self.machine.register_probation_cycle()
        return StepResult(
            timestamp=state.timestamp,
            system_state=SystemState.PROBATIONARY,
            final_proposal=decision.final_proposal,
            decision=decision,
            summary=f"Probationary: proposal scaled to {self.machine.probation_scaling:.0%}.",
        )

    def _autonomous_step(self, proposal: AgentProposal, state: GridState) -> StepResult:
        decision = evaluate(proposal, state, self.config)
        for r in decision.triggered:
            self.ledger.log_event(
                "GUARDRAIL_INTERVENTION",
                "Guardrail_Engine",
                {"rule": r.rule, "verdict": r.verdict.value, "reason": r.reason},
            )
        return StepResult(
            timestamp=state.timestamp,
            system_state=SystemState.AUTONOMOUS,
            final_proposal=decision.final_proposal,
            decision=decision,
            summary=decision.disposition.value,
        )

    @staticmethod
    def _scale(proposal: AgentProposal, factor: float) -> AgentProposal:
        """Scale the numeric dispatch quantities of a proposal for probationary ramp-up."""
        return replace(
            proposal,
            strategy_name=f"{proposal.strategy_name} (PHASED_PROBATION)",
            v2g_discharge_mw=round(proposal.v2g_discharge_mw * factor, 3),
            cross_zonal_import_mw=round(proposal.cross_zonal_import_mw * factor, 3),
            voltage_reduction_pct=round(proposal.voltage_reduction_pct * factor, 3),
            capital_committed_nok=round(proposal.capital_committed_nok * factor, 2),
            flex_consumed_mw=round(proposal.flex_consumed_mw * factor, 3),
        )
