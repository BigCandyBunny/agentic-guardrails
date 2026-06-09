"""FastAPI application entrypoint.

Phase 1 scaffold: serves a health check and a placeholder landing page so the container and
local dev server are verifiable end-to-end. The control-room dashboard, WebSocket tick stream,
guardrail editor, and report exports are added in later build phases (see PLAN.md §11).
"""

from __future__ import annotations

import os

from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from . import __version__

app = FastAPI(title="Agentic Guardrails Demonstrator", version=__version__)


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness probe used by Docker healthcheck and presenters."""
    return {"status": "ok", "version": __version__}


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Agentic Guardrails Demonstrator</title></head><body>"
        f"<h1>Agentic Guardrails Demonstrator v{__version__}</h1>"
        "<p>Phase 1 scaffold is running. Control room dashboard arrives in a later phase.</p>"
        "</body></html>"
    )


def run() -> None:
    """Console-script / container entrypoint: launch uvicorn.

    Host/port are overridable via HOST and PORT env vars so the same image works on a laptop
    in a meeting (default http://127.0.0.1:8000) or behind a container port mapping.
    """
    import uvicorn

    uvicorn.run(
        "agentic_guardrails.app:app",
        host=os.environ.get("HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "8000")),
        reload=False,
    )


if __name__ == "__main__":
    run()
