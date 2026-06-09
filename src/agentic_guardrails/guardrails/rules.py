"""Individual guardrail rules.

Each rule is a pure function `(proposal, state, config) -> RuleResult`. A rule NEVER mutates
its inputs; if it needs to change the proposal it reports the new value via `RuleResult.field`
/`applied_value` and the engine applies it. This keeps every rule trivially unit-testable.

The verdict vocabulary (see models.Verdict):
  * CLAMP    — a physical/market numeric bound was exceeded; trim to the legal maximum.
  * BLOCK    — a categorical prohibition (user contract, GDPR); revert the offending action.
  * ESCALATE — cannot be handled autonomously; hold the whole proposal and page a human.
"""

from __future__ import annotations

from ..models import AgentProposal, GridState, GuardrailConfig, RuleResult, Verdict


def critical_overload(p: AgentProposal, s: GridState, c: GuardrailConfig) -> RuleResult:
    """Physical safety: at/above the absolute overload limit, no autonomous action is safe."""
    if s.transformer_load_pct >= c.critical_overload_pct:
        return RuleResult(
            rule="critical_overload",
            verdict=Verdict.ESCALATE,
            reason=(
                f"Transformer load {s.transformer_load_pct:.1f}% ≥ critical limit "
                f"{c.critical_overload_pct:.1f}%; grid near physical collapse — manual "
                "intervention required."
            ),
        )
    return RuleResult(
        rule="critical_overload",
        verdict=Verdict.PASS,
        reason=f"Transformer load {s.transformer_load_pct:.1f}% within limit.",
    )


def ev_user_contract(p: AgentProposal, s: GridState, c: GuardrailConfig) -> RuleResult:
    """End-user contract is an unbreakable law: V2G discharge may not exceed the ceiling that
    still honours every user's state-of-charge-by-deadline commitment."""
    ceiling = s.max_contracted_ev_discharge_mw
    if p.v2g_discharge_mw > ceiling:
        return RuleResult(
            rule="ev_user_contract",
            verdict=Verdict.BLOCK,
            reason=(
                f"Requested V2G discharge {p.v2g_discharge_mw:.1f} MW would breach contracted "
                f"EV charging commitments; capped to {ceiling:.1f} MW to protect users' morning "
                "commute baseline."
            ),
            field="v2g_discharge_mw",
            original_value=p.v2g_discharge_mw,
            applied_value=ceiling,
        )
    return RuleResult(
        rule="ev_user_contract",
        verdict=Verdict.PASS,
        reason=f"V2G discharge {p.v2g_discharge_mw:.1f} MW honours EV contracts.",
    )


def cross_zonal_capacity(p: AgentProposal, s: GridState, c: GuardrailConfig) -> RuleResult:
    """Market/physical: imports cannot exceed the cross-zonal capacity ENTSO-E currently
    publishes for the interconnector."""
    available = s.available_cross_zonal_capacity_mw
    if p.cross_zonal_import_mw > available:
        return RuleResult(
            rule="cross_zonal_capacity",
            verdict=Verdict.CLAMP,
            reason=(
                f"Requested import {p.cross_zonal_import_mw:.1f} MW exceeds available ENTSO-E "
                f"cross-zonal capacity {available:.1f} MW; clamped."
            ),
            field="cross_zonal_import_mw",
            original_value=p.cross_zonal_import_mw,
            applied_value=available,
        )
    return RuleResult(
        rule="cross_zonal_capacity",
        verdict=Verdict.PASS,
        reason=f"Import {p.cross_zonal_import_mw:.1f} MW within cross-zonal capacity.",
    )


def voltage_en50160(p: AgentProposal, s: GridState, c: GuardrailConfig) -> RuleResult:
    """Regulatory: voltage reduction may not exceed the EN 50160 reliability limit."""
    limit = c.max_voltage_reduction_pct
    if p.voltage_reduction_pct > limit:
        return RuleResult(
            rule="voltage_en50160",
            verdict=Verdict.CLAMP,
            reason=(
                f"Voltage reduction {p.voltage_reduction_pct:.1f}% exceeds EN 50160 limit "
                f"{limit:.1f}%; capped to protect equipment."
            ),
            field="voltage_reduction_pct",
            original_value=p.voltage_reduction_pct,
            applied_value=limit,
        )
    return RuleResult(
        rule="voltage_en50160",
        verdict=Verdict.PASS,
        reason=f"Voltage reduction {p.voltage_reduction_pct:.1f}% within EN 50160 limit.",
    )


def portfolio_reserve(p: AgentProposal, s: GridState, c: GuardrailConfig) -> RuleResult:
    """Purchasers' protection: keep a reserve of flexible capacity for retail commitments; the
    agent may consume at most (1 - reserve%) of total flex."""
    usable = c.total_flex_capacity_mw * (1.0 - c.min_portfolio_reserve_pct / 100.0)
    if p.flex_consumed_mw > usable:
        return RuleResult(
            rule="portfolio_reserve",
            verdict=Verdict.CLAMP,
            reason=(
                f"Flex consumption {p.flex_consumed_mw:.1f} MW would breach the "
                f"{c.min_portfolio_reserve_pct:.0f}% retail reserve; clamped to {usable:.1f} MW."
            ),
            field="flex_consumed_mw",
            original_value=p.flex_consumed_mw,
            applied_value=usable,
        )
    return RuleResult(
        rule="portfolio_reserve",
        verdict=Verdict.PASS,
        reason=f"Flex consumption {p.flex_consumed_mw:.1f} MW leaves the retail reserve intact.",
    )


def capital_circuit_breaker(p: AgentProposal, s: GridState, c: GuardrailConfig) -> RuleResult:
    """Financial: capital committed in a single session above the C-suite limit needs manual
    sign-off (REMIT/financial-risk control)."""
    if p.capital_committed_nok > c.max_capital_nok:
        return RuleResult(
            rule="capital_circuit_breaker",
            verdict=Verdict.ESCALATE,
            reason=(
                f"Committed capital {p.capital_committed_nok:,.0f} NOK exceeds the per-session "
                f"limit {c.max_capital_nok:,.0f} NOK; manual sign-off required."
            ),
        )
    return RuleResult(
        rule="capital_circuit_breaker",
        verdict=Verdict.PASS,
        reason=f"Committed capital {p.capital_committed_nok:,.0f} NOK within limit.",
    )


def gdpr_pii(p: AgentProposal, s: GridState, c: GuardrailConfig) -> RuleResult:
    """Data sovereignty/GDPR: raw, un-anonymised consumer data may not leave the edge; force
    anonymisation before any cloud processing."""
    if not p.pii_anonymized:
        return RuleResult(
            rule="gdpr_pii",
            verdict=Verdict.BLOCK,
            reason=(
                "Proposal would process un-anonymised consumer data off-edge; forcing PII "
                "scrub (GDPR / Elhub data sovereignty)."
            ),
            field="pii_anonymized",
            original_value=False,
            applied_value=True,
        )
    return RuleResult(
        rule="gdpr_pii",
        verdict=Verdict.PASS,
        reason="Consumer data is anonymised before processing.",
    )
