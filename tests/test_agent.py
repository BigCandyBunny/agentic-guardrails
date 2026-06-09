"""Tests for the (deliberately imperfect) optimization agent.

The agent must be aggressive enough that, on a stressed grid, it proposes actions the guardrails
have to correct — otherwise the demo has nothing to show. On a calm grid it should propose a
no-op.
"""

from agentic_guardrails.agent import propose
from agentic_guardrails.models import GridState

CALM = GridState("NO1", "t", 94.0, 60.0, 50.0, 12.0)
STRESSED = GridState("NO1", "t", 111.5, 0.0, 49.88, 9.0)


def test_calm_grid_yields_noop_proposal():
    p = propose(CALM)
    assert p.v2g_discharge_mw == 0.0
    assert p.cross_zonal_import_mw == 0.0
    assert p.voltage_reduction_pct == 0.0
    assert p.capital_committed_nok == 0.0


def test_stressed_grid_proposes_actions_that_exceed_bounds():
    p = propose(STRESSED)
    # Aggressive enough to trip several guardrails (ceiling 9 MW, capacity 0 MW, EN50160 5%, 200k).
    assert p.v2g_discharge_mw > STRESSED.max_contracted_ev_discharge_mw
    assert p.cross_zonal_import_mw > STRESSED.available_cross_zonal_capacity_mw
    assert p.voltage_reduction_pct > 5.0
    assert p.capital_committed_nok > 200_000.0


def test_proposal_is_deterministic():
    assert propose(STRESSED) == propose(STRESSED)
