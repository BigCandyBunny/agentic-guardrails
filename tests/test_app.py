"""Endpoint smoke/behavioral tests for the FastAPI layer.

Each test resets the shared session first so ordering doesn't matter.
"""

import pytest
from fastapi.testclient import TestClient

from agentic_guardrails import __version__
from agentic_guardrails.app import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def _reset():
    client.post("/api/reset")


def test_health_returns_ok():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok", "version": __version__}


def test_index_serves_html():
    resp = client.get("/")
    assert resp.status_code == 200
    assert "text/html" in resp.headers["content-type"]


def test_index_is_not_cached():
    # A stale cached dashboard would run old JS against a rebuilt server (e.g. markdown reports).
    resp = client.get("/")
    assert "no-store" in resp.headers.get("cache-control", "")


def test_state_then_step():
    assert client.get("/api/state").json()["index"] == -1
    st = client.post("/api/step").json()
    assert st["index"] == 0
    assert st["grid"]["zone"] == "NO1"


def test_override_and_recover_flow():
    client.post("/api/step")
    over = client.post("/api/override", json={"operator": "Ola", "reason": "fire"}).json()
    assert over["system_state"] == "MANUAL_OVERRIDE"
    rec = client.post("/api/recover", json={"operator": "Ola"}).json()
    assert rec["system_state"] == "PROBATIONARY"


def test_config_roundtrip():
    cfg = client.put("/api/config", json={"max_voltage_reduction_pct": 3.0}).json()
    assert cfg["max_voltage_reduction_pct"] == 3.0
    assert client.get("/api/config").json()["max_voltage_reduction_pct"] == 3.0


def test_preview_does_not_advance_or_log():
    client.post("/api/step")
    before = client.get("/api/state").json()["ledger_size"]
    preview = client.post("/api/preview").json()
    assert "disposition" in preview
    assert client.get("/api/state").json()["ledger_size"] == before


def test_ledger_and_reports():
    # Play to the end so interventions are recorded regardless of which snapshot is the default.
    st = client.post("/api/step").json()
    while not st["finished"]:
        st = client.post("/api/step").json()
    ledger = client.get("/api/ledger").json()
    assert ledger["verified"] is True
    assert len(ledger["entries"]) > 0
    nve = client.get("/api/report/nve").json()
    assert "ILLUSTRATIVE" in nve["markdown"]
    assert "<table>" in nve["html"] and nve["html"].startswith("<!doctype html>")
    eu = client.get("/api/report/eu").json()
    assert "AI Act" in eu["markdown"]
    assert "<h1>" in eu["html"]
