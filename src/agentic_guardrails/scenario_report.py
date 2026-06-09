"""Phase 4 CLI: run the supervised incident, then render both compliance reports from the
resulting audit ledger.

Run with:  uv run python -m agentic_guardrails.scenario_report
"""

from __future__ import annotations

from .agent import propose
from .controller import SupervisedController
from .data_replay import DEFAULT_SNAPSHOT, load_snapshot
from .incident_reports import render_eu_ai_act_report, render_nve_remit_report


def _run_incident() -> SupervisedController:
    """Drive a full incident through the controller to populate the ledger."""
    ticks = load_snapshot(DEFAULT_SNAPSHOT)
    controller = SupervisedController()
    calm = ticks[0]

    for tick in ticks:  # autonomous: guardrails clamp/block/escalate as load rises
        controller.step(propose(tick), tick)

    controller.machine.trigger_override("Ola Nordmann (Senior Dispatcher)", "Substation fire")
    controller.step(propose(ticks[-1]), ticks[-1])

    controller.machine.initiate_recovery("Ola Nordmann (Senior Dispatcher)")
    for _ in range(controller.machine.required_probation_cycles):
        controller.step(propose(calm), calm)
    return controller


def run() -> None:
    controller = _run_incident()
    print(render_nve_remit_report(controller.ledger))
    print("\n" + "=" * 100 + "\n")
    print(render_eu_ai_act_report(controller.ledger))


if __name__ == "__main__":
    run()
