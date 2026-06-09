"""Operator state machine: AUTONOMOUS → MANUAL_OVERRIDE → PROBATIONARY → AUTONOMOUS.

Implements the operator kill-switch and the phased ramp-up described in the source documents:
an operator can drop the system into a deterministic safe state at any time, and recovery is
gradual (commands scaled down, monitored for N clean cycles) rather than an instant hand-back.
Every transition is written to the audit ledger.

STUB IMPLEMENTATION — transitions/promotion/abort are not yet real (tests fail = behavioral red).
"""

from __future__ import annotations

from enum import Enum

from .audit_ledger import AuditLedger


class SystemState(str, Enum):
    AUTONOMOUS = "AUTONOMOUS"
    MANUAL_OVERRIDE = "MANUAL_OVERRIDE"
    PROBATIONARY = "PROBATIONARY"


class OperatorStateMachine:
    def __init__(
        self,
        ledger: AuditLedger,
        required_probation_cycles: int = 3,
        probation_scaling: float = 0.25,
    ) -> None:
        self.ledger = ledger
        self.required_probation_cycles = required_probation_cycles
        self.probation_scaling = probation_scaling
        self.state = SystemState.AUTONOMOUS
        self.override_reason = ""
        self.probation_cycle_count = 0

    def trigger_override(self, operator: str, reason: str) -> None:
        """Operator kill-switch: drop to manual override from any state."""
        self.state = SystemState.MANUAL_OVERRIDE
        self.override_reason = reason
        self.probation_cycle_count = 0
        self.ledger.log_event(
            "EMERGENCY_OVERRIDE_ENGAGED",
            operator,
            {"reason": reason, "grid_action": "REVERT_TO_DETERMINISTIC_SAFE_MODE"},
        )

    def initiate_recovery(self, operator: str) -> None:
        """Operator requests hand-back; only valid from override. Begins the probation ramp-up."""
        if self.state is not SystemState.MANUAL_OVERRIDE:
            return
        self.state = SystemState.PROBATIONARY
        self.probation_cycle_count = 0
        self.ledger.log_event(
            "TRANSITION_TO_PROBATION",
            operator,
            {
                "message": "Commencing phased ramp-up.",
                "required_cycles": self.required_probation_cycles,
                "scaling": self.probation_scaling,
            },
        )

    def register_probation_cycle(self) -> None:
        """Record one clean probation cycle; promote to autonomous once enough have passed."""
        if self.state is not SystemState.PROBATIONARY:
            return
        self.probation_cycle_count += 1
        if self.probation_cycle_count >= self.required_probation_cycles:
            self.state = SystemState.AUTONOMOUS
            self.ledger.log_event(
                "FULL_AUTONOMY_RESTORED",
                "System_Health_Check",
                {"message": "All probation cycles completed with grid equilibrium."},
            )

    def abort_probation(self, reason: str, actor: str = "System_Health_Check") -> None:
        """Roll back to override if the grid degrades during the ramp-up."""
        self.state = SystemState.MANUAL_OVERRIDE
        self.override_reason = reason
        self.probation_cycle_count = 0
        self.ledger.log_event(
            "PROBATION_ABORTED",
            actor,
            {"reason": reason, "grid_action": "REVERT_TO_DETERMINISTIC_SAFE_MODE"},
        )
