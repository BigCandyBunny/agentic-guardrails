"""Fetch real Nordic grid data and write a replay snapshot.

WHAT IS REAL vs. MODELLED
-------------------------
* **Transformer load** is derived from *real* ENTSO-E Actual Total Load (documentType A65,
  processType A16) for the chosen bidding zone, normalised so the window's peak maps to a
  plausible local-transformer overload (~112%). The *shape* of the curve is real Nordic demand.
* **Cross-zonal capacity, frequency, and contracted-EV ceiling** are MODELLED, calibrated to the
  real load curve (capacity tightens as load rises). Individual residential AMS data is not
  publicly accessible, and the NTC/frequency endpoints are intentionally left out of the
  auto-generated snapshot until they can be validated against a live token (see PLAN.md §3).

Usage:
    export ENTSOE_API_TOKEN=...            # free token from the ENTSO-E Transparency team
    uv run python fetch_snapshots.py --zone NO1 --date 2024-01-17

Writes snapshot/<zone>_real_<date>.json (does NOT overwrite the committed stub). Point the demo
at it by editing data_replay.STUB_SNAPSHOT or loading it explicitly.

NOTE: the parser/normaliser are unit-tested against an embedded sample; the live HTTP path is
not exercised in CI and should be sanity-checked the first time a real token is used.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from pathlib import Path

ENTSOE_API = "https://web-api.tp.entsoe.eu/api"
ZONE_EIC = {
    "NO1": "10YNO-1--------2",
    "NO2": "10YNO-2--------T",
    "NO3": "10YNO-3--------J",
    "NO4": "10YNO-4--------9",
    "NO5": "10Y1001A1001A48H",
}
SNAPSHOT_DIR = Path(__file__).resolve().parent / "snapshot"


def _local(tag: str) -> str:
    """Strip the XML namespace from a tag name."""
    return tag.rsplit("}", 1)[-1]


def _resolution_to_minutes(resolution: str) -> int:
    return {"PT15M": 15, "PT30M": 30, "PT60M": 60, "PT1H": 60, "PT1M": 1, "P1D": 1440}[resolution]


def _find_local(elem, name: str):
    """All descendants whose local (namespace-stripped) tag equals `name`."""
    return [e for e in elem.iter() if _local(e.tag) == name]


def _parse_entsoe_timeseries(xml_text: str) -> list[tuple[str, float]]:
    """Parse an ENTSO-E GL_MarketDocument into (ISO-8601 UTC timestamp, value) pairs.

    Namespace-agnostic; computes each Point's timestamp from the Period start plus
    (position - 1) × resolution, the standard ENTSO-E curve convention.
    """
    root = ET.fromstring(xml_text)
    points: list[tuple[str, float]] = []
    for period in _find_local(root, "Period"):
        interval = _find_local(period, "timeInterval")[0]
        start_text = _find_local(interval, "start")[0].text or ""
        step = _resolution_to_minutes(_find_local(period, "resolution")[0].text or "")
        start_dt = datetime.fromisoformat(start_text.replace("Z", ""))
        for pt in _find_local(period, "Point"):
            position = int(_find_local(pt, "position")[0].text or "1")
            quantity = float(_find_local(pt, "quantity")[0].text or "0")
            ts = start_dt + timedelta(minutes=step * (position - 1))
            points.append((ts.strftime("%Y-%m-%dT%H:%M:%SZ"), quantity))
    return points


def build_snapshot(load_points: list[tuple[str, float]], zone: str, date: str) -> dict:
    """Build a replay snapshot dict from real load points, modelling the remaining GridState
    fields calibrated to the real load curve. See module docstring for what is real vs. modelled.
    """
    if not load_points:
        raise ValueError("no load points to build a snapshot from")

    peak = max(mw for _, mw in load_points)
    base = peak / 1.12  # peak demand maps to ~112% local-transformer overload

    ticks = []
    for ts, mw in load_points:
        load_pct = round(100.0 * mw / base, 1)
        # Modelled: capacity tightens as load climbs; frequency sags slightly under heavy load.
        capacity = round(max(0.0, 60.0 - max(0.0, load_pct - 95.0) * 3.0), 1)
        frequency = round(50.0 - max(0.0, load_pct - 100.0) * 0.01, 3)
        ticks.append(
            {
                "timestamp": ts,
                "transformer_load_pct": load_pct,
                "available_cross_zonal_capacity_mw": capacity,
                "frequency_hz": frequency,
                "max_contracted_ev_discharge_mw": 10.0,  # modelled fleet ceiling
            }
        )

    return {
        "meta": {
            "name": f"{zone.lower()}_real_{date}",
            "zone": zone,
            "description": (
                f"Transformer load derived from REAL ENTSO-E Actual Total Load for {zone} on "
                f"{date} (normalised so peak ≈ 112%). Cross-zonal capacity, frequency, and the "
                "contracted-EV ceiling are MODELLED, calibrated to the real load curve."
            ),
            "source": "ENTSO-E Transparency Platform (load) + modelled fields",
            "resolution": "as-published",
        },
        "ticks": ticks,
    }


# --- live HTTP (not unit-tested) ----------------------------------------------------------


def fetch_actual_load(token: str, zone: str, date: str) -> list[tuple[str, float]]:
    import httpx

    eic = ZONE_EIC[zone]
    start = datetime.fromisoformat(date).strftime("%Y%m%d") + "0000"
    end = (datetime.fromisoformat(date) + timedelta(days=1)).strftime("%Y%m%d") + "0000"
    params = {
        "documentType": "A65",
        "processType": "A16",
        "outBiddingZone_Domain": eic,
        "periodStart": start,
        "periodEnd": end,
        "securityToken": token,
    }
    resp = httpx.get(ENTSOE_API, params=params, timeout=30.0)
    resp.raise_for_status()
    return _parse_entsoe_timeseries(resp.text)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Fetch a real-data replay snapshot.")
    parser.add_argument("--zone", default="NO1", choices=sorted(ZONE_EIC))
    parser.add_argument("--date", default="2024-01-17", help="UTC day, YYYY-MM-DD")
    args = parser.parse_args(argv)

    token = os.environ.get("ENTSOE_API_TOKEN")
    if not token:
        print(
            "ENTSOE_API_TOKEN not set. Request a free token from the ENTSO-E Transparency team\n"
            "(https://transparency.entsoe.eu/), then:\n"
            "    export ENTSOE_API_TOKEN=...\n"
            "    uv run python fetch_snapshots.py --zone NO1 --date 2024-01-17\n"
            "The committed stub snapshot remains usable offline in the meantime.",
            file=sys.stderr,
        )
        return 1

    load_points = fetch_actual_load(token, args.zone, args.date)
    snapshot = build_snapshot(load_points, args.zone, args.date)
    out = SNAPSHOT_DIR / f"{args.zone.lower()}_real_{args.date}.json"
    out.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
    print(f"Wrote {len(snapshot.get('ticks', []))} ticks to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
