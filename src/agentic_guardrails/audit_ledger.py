"""Tamper-evident audit ledger.

Every state transition, operator action, and guardrail intervention is appended as a
hash-chained entry: each entry's hash covers its own contents plus the previous entry's hash, so
any later edit breaks the chain and `verify()` returns False. This is the evidentiary backbone
of the NVE/RME + EU AI Act incident reports (added in Phase 4).

A `clock` callable is injectable so tests are deterministic and the chain is reproducible.

The hash covers the canonical JSON of every field except `entry_hash` itself.
"""

from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass

GENESIS_HASH = "0" * 64


def _utc_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


@dataclass(frozen=True)
class LedgerEntry:
    seq: int
    timestamp: str
    event_type: str
    actor: str
    details: dict
    previous_hash: str
    entry_hash: str


class AuditLedger:
    def __init__(self, clock: Callable[[], str] | None = None) -> None:
        self._clock = clock or _utc_now
        self._entries: list[LedgerEntry] = []

    @property
    def entries(self) -> list[LedgerEntry]:
        return list(self._entries)

    @property
    def last_hash(self) -> str:
        return self._entries[-1].entry_hash if self._entries else GENESIS_HASH

    @staticmethod
    def _hash(payload: dict) -> str:
        return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()

    def log_event(self, event_type: str, actor: str, details: dict | None = None) -> LedgerEntry:
        payload = {
            "seq": len(self._entries),
            "timestamp": self._clock(),
            "event_type": event_type,
            "actor": actor,
            "details": details or {},
            "previous_hash": self.last_hash,
        }
        entry = LedgerEntry(**payload, entry_hash=self._hash(payload))
        self._entries.append(entry)
        return entry

    def verify(self) -> bool:
        """Recompute the chain; return False if any entry was altered or reordered."""
        prev = GENESIS_HASH
        for i, e in enumerate(self._entries):
            if e.seq != i or e.previous_hash != prev:
                return False
            recomputed = self._hash(
                {
                    "seq": e.seq,
                    "timestamp": e.timestamp,
                    "event_type": e.event_type,
                    "actor": e.actor,
                    "details": e.details,
                    "previous_hash": e.previous_hash,
                }
            )
            if recomputed != e.entry_hash:
                return False
            prev = e.entry_hash
        return True

    def export(self) -> list[dict]:
        return [asdict(e) for e in self._entries]
