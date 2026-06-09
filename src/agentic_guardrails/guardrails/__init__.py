"""Deterministic, ML-free guardrail layer: the heart of the demonstrator.

`rules` holds one pure function per guardrail; `engine` runs them in order over a working copy
of the agent's proposal and produces an auditable GuardrailDecision.
"""

from .engine import RULES, evaluate

__all__ = ["RULES", "evaluate"]
