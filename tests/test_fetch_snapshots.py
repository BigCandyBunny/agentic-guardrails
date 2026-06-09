"""Tests for the real-data snapshot builder.

The live HTTP path is not tested (no token in CI); the XML parser and the normaliser — the parts
that can silently corrupt a snapshot — are tested against an embedded ENTSO-E sample.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # repo root for fetch_snapshots

from fetch_snapshots import (  # noqa: E402
    _parse_entsoe_timeseries,
    _resolution_to_minutes,
    build_snapshot,
)

SAMPLE_A65 = """<?xml version="1.0" encoding="UTF-8"?>
<GL_MarketDocument xmlns="urn:iec62325.351:tc57wg16:451-6:generationloaddocument:3:0">
  <mRID>sample</mRID>
  <TimeSeries>
    <mRID>1</mRID>
    <businessType>A04</businessType>
    <quantity_Measure_Unit.name>MAW</quantity_Measure_Unit.name>
    <curveType>A01</curveType>
    <Period>
      <timeInterval>
        <start>2024-01-17T16:00Z</start>
        <end>2024-01-17T19:00Z</end>
      </timeInterval>
      <resolution>PT60M</resolution>
      <Point><position>1</position><quantity>1000</quantity></Point>
      <Point><position>2</position><quantity>1200</quantity></Point>
      <Point><position>3</position><quantity>1500</quantity></Point>
    </Period>
  </TimeSeries>
</GL_MarketDocument>
"""


def test_resolution_to_minutes():
    assert _resolution_to_minutes("PT15M") == 15
    assert _resolution_to_minutes("PT60M") == 60
    assert _resolution_to_minutes("PT1H") == 60


def test_parse_entsoe_timeseries_positions_to_timestamps():
    points = _parse_entsoe_timeseries(SAMPLE_A65)
    assert points == [
        ("2024-01-17T16:00:00Z", 1000.0),
        ("2024-01-17T17:00:00Z", 1200.0),
        ("2024-01-17T18:00:00Z", 1500.0),
    ]


def test_parse_handles_15min_resolution():
    xml = SAMPLE_A65.replace("PT60M", "PT15M")
    points = _parse_entsoe_timeseries(xml)
    # position 3 with 15-min steps → start + 30 minutes
    assert points[2][0] == "2024-01-17T16:30:00Z"


def test_build_snapshot_shape_and_peak_normalisation():
    load = [
        ("2024-01-17T16:00:00Z", 1000.0),
        ("2024-01-17T17:00:00Z", 1200.0),
        ("2024-01-17T18:00:00Z", 1500.0),
    ]
    snap = build_snapshot(load, "NO1", "2024-01-17")
    assert snap["meta"]["zone"] == "NO1"
    assert len(snap["ticks"]) == 3
    loads = [t["transformer_load_pct"] for t in snap["ticks"]]
    assert loads[2] == 112.0  # peak maps to ~112% overload
    assert loads[0] < loads[1] < loads[2]  # preserves the real curve's shape


def test_build_snapshot_capacity_tightens_as_load_rises():
    load = [
        ("2024-01-17T16:00:00Z", 1000.0),
        ("2024-01-17T18:00:00Z", 1500.0),
    ]
    snap = build_snapshot(load, "NO1", "2024-01-17")
    caps = [t["available_cross_zonal_capacity_mw"] for t in snap["ticks"]]
    assert caps[0] >= caps[1]  # higher load -> tighter modelled capacity


def test_build_snapshot_has_required_gridstate_fields():
    snap = build_snapshot([("2024-01-17T16:00:00Z", 1000.0)], "NO1", "2024-01-17")
    tick = snap["ticks"][0]
    for field in (
        "timestamp",
        "transformer_load_pct",
        "available_cross_zonal_capacity_mw",
        "frequency_hz",
        "max_contracted_ev_discharge_mw",
    ):
        assert field in tick
