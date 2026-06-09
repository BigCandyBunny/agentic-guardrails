"""Phase 3 CLI walkthrough: the full supervised lifecycle on the stub snapshot.

Demonstrates: autonomous guardrail interventions → operator emergency override → operator-
initiated recovery → probationary ramp-up → restored autonomy → tamper-evident audit export.

Run with:  uv run python -m agentic_guardrails.scenario_supervised
"""

from __future__ import annotations

import json

from .agent import propose
from .controller import SupervisedController
from .data_replay import DEFAULT_SNAPSHOT, load_snapshot


def _show(label: str, controller: SupervisedController, tick) -> None:
    result = controller.step(propose(tick), tick)
    print(
        f"[{result.timestamp}] {result.system_state.value:<15} load={tick.transformer_load_pct:.1f}%"
        f"  freq={tick.frequency_hz:.2f}Hz  ->  {result.summary}"
    )


def run() -> None:
    ticks = load_snapshot(DEFAULT_SNAPSHOT)
    controller = SupervisedController()
    calm = ticks[0]  # a quiet tick to reuse during recovery

    print("=== 1. Autonomous operation (guardrails intervene as the grid stresses) ===")
    for tick in ticks:
        _show("auto", controller, tick)

    print("\n=== 2. Operator pulls the emergency override (substation fire) ===")
    controller.machine.trigger_override("Ola Nordmann (Senior Dispatcher)", "Substation fire")
    _show("override", controller, ticks[-1])

    print("\n=== 3. Operator clears the incident and initiates recovery ===")
    controller.machine.initiate_recovery("Ola Nordmann (Senior Dispatcher)")
    for _ in range(controller.machine.required_probation_cycles):
        _show("probation", controller, calm)
    _show("post-recovery", controller, calm)

    print("\n=== 4. Tamper-evident audit ledger ===")
    print(f"chain integrity verified: {controller.ledger.verify()}")
    print(f"entries: {len(controller.ledger.entries)}")
    print(json.dumps(controller.ledger.export()[:3], indent=2))
    print("  ... (truncated; full ledger feeds the Phase 4 incident reports)")


if __name__ == "__main__":
    run()
