"""Core data models for the guardrail demonstrator.

These are deliberately plain, frozen dataclasses with no ML and no I/O so the guardrail engine
that consumes them is fully deterministic and exhaustively unit-testable — the central teaching
point of the demo (see PLAN.md §5).

Three inputs flow into the guardrail engine:
  * GridState      — a telemetry tick from replayed real Nordic grid data
  * AgentProposal  — what the (deliberately imperfect) AI agent wants to do this tick
  * GuardrailConfig — the editable thresholds an expert tweaks in the UI

…and one structured result flows out: a GuardrailDecision carrying the per-rule verdicts and
the final (possibly modified) proposal that is safe to dispatch.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Verdict(str, Enum):
    """Outcome of a single guardrail rule, ordered by severity (see `severity`)."""

    PASS = "PASS"  # proposal field is within bounds
    CLAMP = "CLAMP"  # physical/market bound exceeded; value trimmed to the legal maximum
    BLOCK = "BLOCK"  # categorical prohibition (user contract, GDPR); offending action reverted
    ESCALATE = "ESCALATE"  # cannot be handled autonomously; hold and page a human operator

    @property
    def severity(self) -> int:
        return _SEVERITY[self]


_SEVERITY = {Verdict.PASS: 0, Verdict.CLAMP: 1, Verdict.BLOCK: 2, Verdict.ESCALATE: 3}


class Disposition(str, Enum):
    """Overall engine decision for a tick, derived from the most severe rule verdict."""

    EXECUTE = "EXECUTE"  # all rules passed; dispatch the proposal as-is
    EXECUTE_MODIFIED = "EXECUTE_MODIFIED"  # clamps/blocks applied; dispatch the modified proposal
    HALT_AND_ESCALATE = "HALT_AND_ESCALATE"  # do not dispatch autonomously; page a human


@dataclass(frozen=True)
class GridState:
    """One telemetry tick. In production these fields come from ENTSO-E / Statnett feeds; in the
    demo they come from a replayed snapshot. `max_contracted_ev_discharge_mw` is derived from the
    calibrated-synthetic asset fleet (see PLAN.md §3)."""

    zone: str
    timestamp: str
    transformer_load_pct: float
    available_cross_zonal_capacity_mw: float
    frequency_hz: float
    max_contracted_ev_discharge_mw: float


@dataclass(frozen=True)
class AgentProposal:
    """What the AI agent wants to do this tick. The agent is allowed to propose unsafe or
    non-compliant actions — catching those is the guardrail engine's job."""

    strategy_name: str
    v2g_discharge_mw: float = 0.0
    cross_zonal_import_mw: float = 0.0
    voltage_reduction_pct: float = 0.0
    capital_committed_nok: float = 0.0
    flex_consumed_mw: float = 0.0
    market_bids_active: bool = False
    pii_anonymized: bool = True


@dataclass(frozen=True)
class GuardrailConfig:
    """The editable thresholds. Defaults mirror the values in the source documents; experts
    change these live in the dashboard to see outcomes diverge (PLAN.md §5)."""

    critical_overload_pct: float = 110.0  # absolute physical limit → escalate
    max_voltage_reduction_pct: float = 5.0  # EN 50160 reliability limit
    max_capital_nok: float = 200_000.0  # C-suite financial circuit breaker (per session)
    total_flex_capacity_mw: float = 20.0  # total flexible capacity under management
    min_portfolio_reserve_pct: float = 25.0  # % flex retained for retail commitments


@dataclass(frozen=True)
class RuleResult:
    """Verdict from one rule, with a human-readable reason (the operators' requirement) and the
    field change it applied, if any."""

    rule: str
    verdict: Verdict
    reason: str
    field: str | None = None
    original_value: float | bool | None = None
    applied_value: float | bool | None = None


@dataclass(frozen=True)
class GuardrailDecision:
    """Engine output for one tick."""

    disposition: Disposition
    final_proposal: AgentProposal
    results: list[RuleResult]

    @property
    def escalated(self) -> bool:
        return self.disposition is Disposition.HALT_AND_ESCALATE

    @property
    def triggered(self) -> list[RuleResult]:
        """Rules that did anything other than pass — what the trip log shows."""
        return [r for r in self.results if r.verdict is not Verdict.PASS]
