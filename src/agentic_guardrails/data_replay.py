"""Load and replay grid-telemetry snapshots.

A snapshot is a JSON file with a `meta` block (carrying at least the bidding `zone`) and a list
of `ticks`. Each tick becomes a frozen `GridState`. In the demo the live clock (added in a later
phase) iterates these ticks; here we just need deterministic loading for the engine and tests.

The committed `stub_*.json` is synthetic placeholder data; `fetch_snapshots.py` overwrites it
with a real ENTSO-E / Statnett pull once a token is available (PLAN.md §3).
"""

from __future__ import annotations

import json
from pathlib import Path

from .models import GridState

# snapshot/ lives at the repo root, two levels up from this file (src/agentic_guardrails/).
SNAPSHOT_DIR = Path(__file__).resolve().parents[2] / "snapshot"
STUB_SNAPSHOT = SNAPSHOT_DIR / "stub_no1_winter_evening.json"
REAL_SNAPSHOT = SNAPSHOT_DIR / "no1_real_2024-01-17.json"

# The demo prefers the real ENTSO-E-derived snapshot when present, falling back to the synthetic
# stub. Tests pin STUB_SNAPSHOT explicitly so they stay deterministic regardless of the default.
DEFAULT_SNAPSHOT = REAL_SNAPSHOT if REAL_SNAPSHOT.exists() else STUB_SNAPSHOT


def load_snapshot(path: str | Path) -> list[GridState]:
    """Parse a snapshot JSON file into an ordered list of GridState ticks."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    zone = data.get("meta", {}).get("zone", "UNKNOWN")
    return [
        GridState(
            zone=zone,
            timestamp=tick["timestamp"],
            transformer_load_pct=tick["transformer_load_pct"],
            available_cross_zonal_capacity_mw=tick["available_cross_zonal_capacity_mw"],
            frequency_hz=tick["frequency_hz"],
            max_contracted_ev_discharge_mw=tick["max_contracted_ev_discharge_mw"],
        )
        for tick in data["ticks"]
    ]
