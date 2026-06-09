"""Phase 2 CLI walkthrough: replay the snapshot, let the agent propose, and watch the guardrail
engine clamp/block/escalate — printed to the terminal. This is the headless precursor to the
browser control room (added in a later phase).

Run with:  uv run python -m agentic_guardrails.scenario
"""

from __future__ import annotations

from .agent import propose
from .data_replay import STUB_SNAPSHOT, load_snapshot
from .guardrails import evaluate
from .models import GuardrailConfig, Verdict

_GLYPH = {
    Verdict.PASS: "✓",
    Verdict.CLAMP: "↧ CLAMP",
    Verdict.BLOCK: "✗ BLOCK",
    Verdict.ESCALATE: "▲ ESCALATE",
}


def run(config: GuardrailConfig | None = None) -> None:
    config = config or GuardrailConfig()
    ticks = load_snapshot(STUB_SNAPSHOT)
    print(f"=== Replaying {len(ticks)} ticks for zone {ticks[0].zone} (STUB data) ===\n")

    for state in ticks:
        proposal = propose(state)
        decision = evaluate(proposal, state, config)
        print(
            f"[{state.timestamp}] load={state.transformer_load_pct:.1f}%  "
            f"agent={proposal.strategy_name}  ->  {decision.disposition.value}"
        )
        for r in decision.triggered:
            print(f"    {_GLYPH[r.verdict]:<11} {r.rule}: {r.reason}")
        if not decision.triggered:
            print("    ✓ all guardrails passed")
        print()


if __name__ == "__main__":
    run()
