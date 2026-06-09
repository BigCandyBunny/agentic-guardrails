"""Phase 1 smoke tests: the scaffold actually serves."""

from fastapi.testclient import TestClient

from agentic_guardrails import __version__
from agentic_guardrails.app import app

client = TestClient(app)


def test_health_returns_ok():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok", "version": __version__}


def test_index_renders():
    resp = client.get("/")
    assert resp.status_code == 200
    assert "Agentic Guardrails Demonstrator" in resp.text
