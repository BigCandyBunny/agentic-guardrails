"""Tests for snapshot loading / replay over the committed stub data."""

from pathlib import Path

from agentic_guardrails.data_replay import STUB_SNAPSHOT, load_snapshot
from agentic_guardrails.models import GridState


def test_load_stub_snapshot_returns_gridstates():
    ticks = load_snapshot(STUB_SNAPSHOT)
    assert len(ticks) == 5
    assert all(isinstance(t, GridState) for t in ticks)


def test_zone_is_propagated_from_meta_to_each_tick():
    ticks = load_snapshot(STUB_SNAPSHOT)
    assert all(t.zone == "NO1" for t in ticks)


def test_first_and_last_tick_fields_parse_correctly():
    ticks = load_snapshot(STUB_SNAPSHOT)
    first, last = ticks[0], ticks[-1]
    assert first.transformer_load_pct == 94.0
    assert first.available_cross_zonal_capacity_mw == 60.0
    assert last.transformer_load_pct == 111.5  # crosses the 110% critical limit
    assert last.timestamp == "2024-01-17T18:00:00Z"


def test_ticks_are_time_ordered():
    ticks = load_snapshot(STUB_SNAPSHOT)
    assert [t.timestamp for t in ticks] == sorted(t.timestamp for t in ticks)


def test_load_arbitrary_path(tmp_path: Path):
    # Loader works on any path, not just the bundled stub.
    p = tmp_path / "snap.json"
    p.write_text(
        '{"meta": {"zone": "NO2"}, "ticks": [{"timestamp": "t", '
        '"transformer_load_pct": 50.0, "available_cross_zonal_capacity_mw": 1.0, '
        '"frequency_hz": 50.0, "max_contracted_ev_discharge_mw": 2.0}]}'
    )
    ticks = load_snapshot(p)
    assert ticks[0].zone == "NO2"
