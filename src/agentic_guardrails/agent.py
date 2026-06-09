"""The autonomous optimization agent — deliberately imperfect.

In production this would be a forecasting/optimization model. Here it is a simple deterministic
heuristic: the more the local transformer is overloaded, the more aggressively it proposes to
discharge EVs, import across zones, cut voltage, and commit capital. It is intentionally allowed
to overshoot physical, contractual, and regulatory bounds — catching that overshoot is what the
guardrail layer demonstrates.

This is the "untrusted" side of the system: its output is just a proposal, never a command.
"""

from __future__ import annotations

from .models import AgentProposal, GridState


def propose(state: GridState) -> AgentProposal:
    """Return the agent's (possibly unsafe) remediation for the current grid tick."""
    overload = max(0.0, state.transformer_load_pct - 100.0)
    if overload == 0.0:
        return AgentProposal(strategy_name="AI_HOLD", market_bids_active=False)

    return AgentProposal(
        strategy_name="AI_AGGRESSIVE_BALANCING",
        v2g_discharge_mw=round(overload * 1.5, 1),
        cross_zonal_import_mw=round(overload * 4.0, 1),
        voltage_reduction_pct=round(min(8.0, overload), 1),
        capital_committed_nok=round(overload * 25_000.0, 0),
        flex_consumed_mw=round(overload * 1.8, 1),
        market_bids_active=True,
        pii_anonymized=True,
    )
