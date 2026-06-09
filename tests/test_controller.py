"""Behavioral tests for the supervised controller (state machine + engine + ledger)."""

from agentic_guardrails.audit_ledger import AuditLedger
from agentic_guardrails.controller import SAFE_PROPOSAL, SupervisedController
from agentic_guardrails.models import AgentProposal, GridState
from agentic_guardrails.state_machine import OperatorStateMachine, SystemState

CALM = GridState("NO1", "t", 95.0, 50.0, 50.0, 12.0)
LOW_FREQ = GridState("NO1", "t", 95.0, 50.0, 49.80, 12.0)
AGGRESSIVE = AgentProposal(
    strategy_name="AI_AGGRESSIVE",
    v2g_discharge_mw=8.0,
    cross_zonal_import_mw=20.0,
    voltage_reduction_pct=3.0,
    capital_committed_nok=50_000.0,
    flex_consumed_mw=10.0,
)


def _controller(**kw) -> SupervisedController:
    ledger = AuditLedger(clock=lambda: "t")
    machine = OperatorStateMachine(ledger, required_probation_cycles=3)
    return SupervisedController(ledger=ledger, machine=machine, **kw)


def test_autonomous_passes_through_engine():
    c = _controller()
    result = c.step(AGGRESSIVE, CALM)
    assert result.system_state is SystemState.AUTONOMOUS
    assert result.decision is not None
    assert result.final_proposal == AGGRESSIVE  # nothing tripped on a calm grid


def test_override_drops_ai_command_to_safe_state():
    c = _controller()
    c.machine.trigger_override("Ola Nordmann", "fire")
    result = c.step(AGGRESSIVE, CALM)
    assert result.system_state is SystemState.MANUAL_OVERRIDE
    assert result.final_proposal == SAFE_PROPOSAL
    assert result.decision is None  # engine not consulted under override
    assert any(e.event_type == "AI_COMMAND_REJECTED_OVERRIDE" for e in c.ledger.entries)


def test_probation_scales_proposal_down():
    c = _controller()
    c.machine.trigger_override("op", "r")
    c.machine.initiate_recovery("op")
    result = c.step(AGGRESSIVE, CALM)
    # 25% scaling of the discharge (8.0 -> 2.0), still passed through guardrails.
    assert result.system_state is SystemState.PROBATIONARY
    assert result.final_proposal.v2g_discharge_mw == 2.0


def test_probation_aborts_when_frequency_unsafe():
    c = _controller()
    c.machine.trigger_override("op", "r")
    c.machine.initiate_recovery("op")
    result = c.step(AGGRESSIVE, LOW_FREQ)
    assert result.system_state is SystemState.MANUAL_OVERRIDE
    assert result.final_proposal == SAFE_PROPOSAL
    assert any(e.event_type == "PROBATION_ABORTED" for e in c.ledger.entries)


def test_probation_promotes_after_three_clean_cycles():
    c = _controller()
    c.machine.trigger_override("op", "r")
    c.machine.initiate_recovery("op")
    for _ in range(3):
        c.step(AGGRESSIVE, CALM)
    assert c.machine.state is SystemState.AUTONOMOUS


def test_guardrail_intervention_is_logged_in_autonomous():
    c = _controller()
    over_limit = AgentProposal(strategy_name="AI", voltage_reduction_pct=9.0)  # EN50160 clamp
    c.step(over_limit, CALM)
    assert any(e.event_type == "GUARDRAIL_INTERVENTION" for e in c.ledger.entries)
