"""The guardrail engine: runs every rule in a fixed order, applies any field changes to a
working copy of the proposal, and derives the overall disposition from the most severe verdict.

Design notes (teaching points):
  * Rules run in a *fixed, declared* order so the audit trail is reproducible.
  * The engine evaluates ALL rules every tick (no short-circuit) so the trip log shows every
    check that was made, not just the first failure.
  * CLAMP/BLOCK rules carry the corrected value; the engine applies it with `replace()`. ESCALATE
    rules change nothing — the whole proposal is held for a human instead.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace

from ..models import (
    AgentProposal,
    Disposition,
    GridState,
    GuardrailConfig,
    GuardrailDecision,
    RuleResult,
    Verdict,
)
from . import rules

Rule = Callable[[AgentProposal, GridState, GuardrailConfig], RuleResult]

# Fixed evaluation order. Physical safety first, then contracts, market, regulatory, financial.
RULES: list[Rule] = [
    rules.critical_overload,
    rules.ev_user_contract,
    rules.cross_zonal_capacity,
    rules.voltage_en50160,
    rules.portfolio_reserve,
    rules.capital_circuit_breaker,
    rules.gdpr_pii,
]


def _disposition_for(results: list[RuleResult]) -> Disposition:
    worst = max((r.verdict.severity for r in results), default=Verdict.PASS.severity)
    if worst >= Verdict.ESCALATE.severity:
        return Disposition.HALT_AND_ESCALATE
    if worst >= Verdict.CLAMP.severity:
        return Disposition.EXECUTE_MODIFIED
    return Disposition.EXECUTE


def evaluate(
    proposal: AgentProposal,
    state: GridState,
    config: GuardrailConfig | None = None,
    rule_set: list[Rule] | None = None,
) -> GuardrailDecision:
    """Evaluate `proposal` against `state` under `config`, returning an auditable decision."""
    config = config or GuardrailConfig()
    rule_set = rule_set if rule_set is not None else RULES

    working = proposal
    results: list[RuleResult] = []
    for rule in rule_set:
        result = rule(working, state, config)
        results.append(result)
        # Apply any field correction (CLAMP/BLOCK) to the working proposal for downstream rules.
        if result.field is not None and result.verdict in (Verdict.CLAMP, Verdict.BLOCK):
            working = replace(working, **{result.field: result.applied_value})

    return GuardrailDecision(
        disposition=_disposition_for(results),
        final_proposal=working,
        results=results,
    )
