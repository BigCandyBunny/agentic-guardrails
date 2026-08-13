"""Behavioral tests for the DemoSession orchestration layer."""

from agentic_guardrails.controller import SAFE_PROPOSAL
from agentic_guardrails.data_replay import STUB_SNAPSHOT
from agentic_guardrails.session import DemoSession


def _new() -> DemoSession:
    # Pin to the deterministic 5-tick stub so assertions are independent of the default snapshot.
    return DemoSession(STUB_SNAPSHOT)


def test_new_session_is_unstarted_and_autonomous():
    s = _new()
    st = s.state()
    assert st["index"] == -1
    assert st["started"] is False
    assert st["system_state"] == "AUTONOMOUS"
    assert st["ledger_size"] == 0


def test_step_advances_and_returns_grid():
    s = _new()
    st = s.step()
    assert st["index"] == 0
    assert st["started"] is True
    assert st["grid"]["transformer_load_pct"] == 94.0
    assert st["disposition"] in {"EXECUTE", "EXECUTE_MODIFIED", "HALT_AND_ESCALATE"}


def test_stepping_to_end_escalates_and_finishes():
    s = _new()
    total = s.state()["total"]
    # A zero-step session would make everything below vacuous: the loop would not
    # run, st would stay None, and the test would pass having asserted nothing.
    # pyright flagged it as an unsubscriptable None; the type error was the
    # symptom, this is the defect.
    assert total > 0, "session reports no steps — the assertions below would not run"
    st = None
    for _ in range(total):
        st = s.step()
    assert st is not None
    assert st["finished"] is True
    assert st["disposition"] == "HALT_AND_ESCALATE"  # last stub tick crosses 110%


def test_step_at_end_is_noop():
    s = _new()
    total = s.state()["total"]
    assert total > 0, "session reports no steps — the assertion below would not run"
    # Bound before the loop: st was assigned only inside it, so it was
    # "possibly unbound" to the type checker and genuinely unbound had the range
    # ever been empty.
    st = s.state()
    for _ in range(total + 5):  # over-step
        st = s.step()
    assert st["index"] == total - 1


def test_ledger_uses_replay_timestamps():
    s = _new()
    for _ in range(s.state()["total"]):
        s.step()
    # All ledger timestamps must be replay (2024) timestamps, never wall-clock.
    assert all(e["timestamp"].startswith("2024-01-17") for e in s.ledger_dict()["entries"])


def test_override_then_step_dispatches_safe_state():
    s = _new()
    s.step()
    s.trigger_override("Ola Nordmann", "fire")
    st = s.step()
    assert st["system_state"] == "MANUAL_OVERRIDE"
    assert st["disposition"] == "OVERRIDE_SAFE_MODE"
    assert st["final_proposal"]["strategy_name"] == SAFE_PROPOSAL.strategy_name


def test_recover_moves_to_probation():
    s = _new()
    s.step()
    s.trigger_override("op", "r")
    st = s.recover("op")
    assert st["system_state"] == "PROBATIONARY"


def test_update_config_changes_threshold():
    s = _new()
    cfg = s.update_config(max_voltage_reduction_pct=3.0)
    assert cfg["max_voltage_reduction_pct"] == 3.0
    assert s.config.max_voltage_reduction_pct == 3.0


def test_update_config_ignores_unknown_fields():
    s = _new()
    cfg = s.update_config(bogus_field=1.0, max_capital_nok=99_000.0)
    assert "bogus_field" not in cfg
    assert cfg["max_capital_nok"] == 99_000.0


def test_preview_is_whatif_without_ledger_write():
    s = _new()
    s.step()  # tick 0 (calm) — agent proposes a no-op
    # Advance to a stressed tick where the agent overshoots.
    for _ in range(3):
        s.step()  # index 3, load 107.8% -> clamps
    size_before = s.state()["ledger_size"]
    preview = s.preview()
    assert preview is not None
    assert s.state()["ledger_size"] == size_before  # preview must not write to the ledger


def test_reset_clears_progress_and_ledger():
    s = _new()
    for _ in range(3):
        s.step()
    st = s.reset()
    assert st["index"] == -1
    assert st["ledger_size"] == 0
