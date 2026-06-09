"""Behavioral tests for the operator state machine."""

from agentic_guardrails.audit_ledger import AuditLedger
from agentic_guardrails.state_machine import OperatorStateMachine, SystemState


def _machine(**kw) -> OperatorStateMachine:
    return OperatorStateMachine(AuditLedger(clock=lambda: "t"), **kw)


def test_starts_autonomous():
    assert _machine().state is SystemState.AUTONOMOUS


def test_override_transitions_and_logs():
    m = _machine()
    m.trigger_override("Ola Nordmann", "Substation fire")
    assert m.state is SystemState.MANUAL_OVERRIDE
    assert m.override_reason == "Substation fire"
    assert m.ledger.entries[-1].event_type == "EMERGENCY_OVERRIDE_ENGAGED"
    assert m.ledger.entries[-1].actor == "Ola Nordmann"


def test_recovery_moves_override_to_probation():
    m = _machine()
    m.trigger_override("op", "reason")
    m.initiate_recovery("op")
    assert m.state is SystemState.PROBATIONARY
    assert m.probation_cycle_count == 0
    assert m.ledger.entries[-1].event_type == "TRANSITION_TO_PROBATION"


def test_recovery_from_autonomous_is_rejected():
    m = _machine()
    m.initiate_recovery("op")  # no override active
    assert m.state is SystemState.AUTONOMOUS  # unchanged


def test_probation_promotes_to_autonomous_after_required_cycles():
    m = _machine(required_probation_cycles=3)
    m.trigger_override("op", "r")
    m.initiate_recovery("op")
    m.register_probation_cycle()
    assert m.state is SystemState.PROBATIONARY
    m.register_probation_cycle()
    assert m.state is SystemState.PROBATIONARY
    m.register_probation_cycle()  # third clean cycle
    assert m.state is SystemState.AUTONOMOUS
    assert m.ledger.entries[-1].event_type == "FULL_AUTONOMY_RESTORED"


def test_abort_probation_returns_to_override():
    m = _machine()
    m.trigger_override("op", "r")
    m.initiate_recovery("op")
    m.register_probation_cycle()
    m.abort_probation("Frequency dropped below safe floor")
    assert m.state is SystemState.MANUAL_OVERRIDE
    assert m.ledger.entries[-1].event_type == "PROBATION_ABORTED"
