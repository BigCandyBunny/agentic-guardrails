"""FastAPI application: thin HTTP glue over DemoSession, plus the static dashboard.

The dashboard drives the demo by polling these REST endpoints (a client-side interval handles
"play"), which keeps the server stateless-per-request and robust for an offline single-user
laptop demo — no server-side timer or socket to wedge mid-meeting.
"""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, Response
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel

from . import __version__
from .session import DemoSession

WEB_DIR = Path(__file__).resolve().parents[2] / "web"

app = FastAPI(title="Agentic Guardrails Demonstrator", version=__version__)

# Single-user demo: one in-process session. `reset` rebuilds its runtime in place.
SESSION = DemoSession()


class OverrideBody(BaseModel):
    operator: str = "Operator"
    reason: str = "Manual emergency override"


class RecoverBody(BaseModel):
    operator: str = "Operator"


class ConfigBody(BaseModel):
    critical_overload_pct: float | None = None
    max_voltage_reduction_pct: float | None = None
    max_capital_nok: float | None = None
    total_flex_capacity_mw: float | None = None
    min_portfolio_reserve_pct: float | None = None


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "version": __version__}


@app.get("/", response_class=HTMLResponse, response_model=None)
def index() -> Response:
    page = WEB_DIR / "index.html"
    if page.exists():
        return FileResponse(page)
    return HTMLResponse(f"<h1>Agentic Guardrails Demonstrator v{__version__}</h1>")


@app.get("/api/state")
def get_state() -> dict:
    return SESSION.state()


@app.post("/api/step")
def post_step() -> dict:
    return SESSION.step()


@app.post("/api/reset")
def post_reset() -> dict:
    return SESSION.reset()


@app.post("/api/override")
def post_override(body: OverrideBody) -> dict:
    return SESSION.trigger_override(body.operator, body.reason)


@app.post("/api/recover")
def post_recover(body: RecoverBody) -> dict:
    return SESSION.recover(body.operator)


@app.get("/api/config")
def get_config() -> dict:
    return SESSION.config_dict()


@app.put("/api/config")
def put_config(body: ConfigBody) -> dict:
    return SESSION.update_config(**body.model_dump(exclude_none=True))


@app.post("/api/preview")
def post_preview() -> dict | None:
    return SESSION.preview()


@app.get("/api/ledger")
def get_ledger() -> dict:
    return SESSION.ledger_dict()


@app.get("/api/report/nve")
def get_nve_report() -> dict:
    return {"markdown": SESSION.nve_report()}


@app.get("/api/report/eu")
def get_eu_report() -> dict:
    return {"markdown": SESSION.eu_report()}


def run() -> None:
    """Console-script / container entrypoint: launch uvicorn."""
    import uvicorn

    uvicorn.run(
        "agentic_guardrails.app:app",
        host=os.environ.get("HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "8000")),
        reload=False,
    )


if __name__ == "__main__":
    run()
