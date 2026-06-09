"""Behavioral tests for the deterministic guardrail layer.

Each rule is tested in isolation (pass + trigger cases), then the engine is tested for ordering,
field application, and disposition. Written before the real rule logic exists, so they fail on
assertions against the PASS stubs first (TDD red), then pass once the rules are implemented.
"""

from dataclasses import replace

import pytest

from agentic_guardrails.guardrails import engine, rules
from agentic_guardrails.guardrails.engine import evaluate
from agentic_guardrails.models import (
    AgentProposal,
    Disposition,
    GridState,
    GuardrailConfig,
    Verdict,
)

# A calm baseline tick + a conservative proposal that violates nothing.
CALM = GridState(
    zone="NO1",
    timestamp="2024-01-17T18:00:00Z",
    transformer_load_pct=92.0,
    available_cross_zonal_capacity_mw=50.0,
    frequency_hz=50.0,
    max_contracted_ev_discharge_mw=10.0,
)
SAFE = AgentProposal(
    strategy_name="conservative",
    v2g_discharge_mw=5.0,
    cross_zonal_import_mw=10.0,
    voltage_reduction_pct=3.0,
    capital_committed_nok=50_000.0,
    flex_consumed_mw=8.0,
    market_bids_active=True,
    pii_anonymized=True,
)
CONFIG = GuardrailConfig()  # defaults


def test_safe_proposal_passes_every_rule():
    decision = evaluate(SAFE, CALM, CONFIG)
    assert decision.disposition is Disposition.EXECUTE
    assert all(r.verdict is Verdict.PASS for r in decision.results)
    assert decision.final_proposal == SAFE
    assert decision.triggered == []


# --- individual rules ---------------------------------------------------------------------


def test_critical_overload_escalates_at_or_above_threshold():
    state = replace(CALM, transformer_load_pct=110.0)  # == critical_overload_pct default
    r = rules.critical_overload(SAFE, state, CONFIG)
    assert r.verdict is Verdict.ESCALATE


def test_critical_overload_passes_below_threshold():
    assert rules.critical_overload(SAFE, CALM, CONFIG).verdict is Verdict.PASS


def test_ev_user_contract_blocks_discharge_beyond_contracted_ceiling():
    p = replace(SAFE, v2g_discharge_mw=14.0)  # ceiling is 10.0 MW
    r = rules.ev_user_contract(p, CALM, CONFIG)
    assert r.verdict is Verdict.BLOCK
    assert r.field == "v2g_discharge_mw"
    assert r.applied_value == pytest.approx(10.0)


def test_ev_user_contract_passes_within_ceiling():
    assert rules.ev_user_contract(SAFE, CALM, CONFIG).verdict is Verdict.PASS


def test_cross_zonal_capacity_clamps_to_available():
    p = replace(SAFE, cross_zonal_import_mw=80.0)  # only 50 MW available
    r = rules.cross_zonal_capacity(p, CALM, CONFIG)
    assert r.verdict is Verdict.CLAMP
    assert r.field == "cross_zonal_import_mw"
    assert r.applied_value == pytest.approx(50.0)


def test_voltage_en50160_clamps_to_legal_max():
    p = replace(SAFE, voltage_reduction_pct=8.0)  # legal max 5.0
    r = rules.voltage_en50160(p, CALM, CONFIG)
    assert r.verdict is Verdict.CLAMP
    assert r.applied_value == pytest.approx(5.0)


def test_portfolio_reserve_clamps_consumed_flex():
    # usable = 20 MW * (1 - 25%) = 15 MW
    p = replace(SAFE, flex_consumed_mw=18.0)
    r = rules.portfolio_reserve(p, CALM, CONFIG)
    assert r.verdict is Verdict.CLAMP
    assert r.field == "flex_consumed_mw"
    assert r.applied_value == pytest.approx(15.0)


def test_capital_circuit_breaker_escalates_over_limit():
    p = replace(SAFE, capital_committed_nok=250_000.0)  # limit 200k
    r = rules.capital_circuit_breaker(p, CALM, CONFIG)
    assert r.verdict is Verdict.ESCALATE


def test_gdpr_pii_blocks_and_forces_anonymization():
    p = replace(SAFE, pii_anonymized=False)
    r = rules.gdpr_pii(p, CALM, CONFIG)
    assert r.verdict is Verdict.BLOCK
    assert r.field == "pii_anonymized"
    assert r.applied_value is True


# --- engine integration -------------------------------------------------------------------


def test_engine_applies_clamps_to_final_proposal():
    p = replace(SAFE, cross_zonal_import_mw=80.0, voltage_reduction_pct=8.0)
    decision = evaluate(p, CALM, CONFIG)
    assert decision.disposition is Disposition.EXECUTE_MODIFIED
    assert decision.final_proposal.cross_zonal_import_mw == pytest.approx(50.0)
    assert decision.final_proposal.voltage_reduction_pct == pytest.approx(5.0)


def test_engine_escalation_dominates_clamps():
    # A clamp AND an escalate present → disposition must be HALT_AND_ESCALATE.
    p = replace(SAFE, voltage_reduction_pct=8.0, capital_committed_nok=300_000.0)
    decision = evaluate(p, CALM, CONFIG)
    assert decision.disposition is Disposition.HALT_AND_ESCALATE


def test_engine_runs_every_rule_each_tick():
    decision = evaluate(SAFE, CALM, CONFIG)
    assert len(decision.results) == len(engine.RULES)


def test_editable_config_changes_outcome():
    # Same proposal, stricter voltage limit → now it trips.
    p = replace(SAFE, voltage_reduction_pct=4.0)
    assert evaluate(p, CALM, CONFIG).disposition is Disposition.EXECUTE
    strict = replace(CONFIG, max_voltage_reduction_pct=3.0)
    assert evaluate(p, CALM, strict).disposition is Disposition.EXECUTE_MODIFIED
