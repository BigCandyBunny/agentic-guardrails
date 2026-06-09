"""Behavioral tests for the tamper-evident audit ledger."""

from dataclasses import replace

from agentic_guardrails.audit_ledger import GENESIS_HASH, AuditLedger


def _counter_clock():
    """Deterministic monotonically-increasing timestamps for reproducible tests."""
    n = 0

    def tick() -> str:
        nonlocal n
        n += 1
        return f"2024-01-17T18:00:{n:02d}Z"

    return tick


def test_first_entry_links_to_genesis():
    ledger = AuditLedger(clock=_counter_clock())
    e = ledger.log_event("EMERGENCY_OVERRIDE_ENGAGED", "Ola Nordmann", {"reason": "fire"})
    assert e.seq == 0
    assert e.previous_hash == GENESIS_HASH
    assert len(e.entry_hash) == 64
    assert e.entry_hash != GENESIS_HASH


def test_entries_are_hash_chained():
    ledger = AuditLedger(clock=_counter_clock())
    a = ledger.log_event("A", "op", {})
    b = ledger.log_event("B", "op", {})
    assert b.previous_hash == a.entry_hash
    assert b.entry_hash != a.entry_hash
    assert ledger.last_hash == b.entry_hash


def test_verify_passes_for_clean_ledger():
    ledger = AuditLedger(clock=_counter_clock())
    for i in range(4):
        ledger.log_event(f"EVT_{i}", "op", {"i": i})
    assert ledger.verify() is True


def test_verify_detects_tampering():
    ledger = AuditLedger(clock=_counter_clock())
    ledger.log_event("EVT_0", "op", {"amount": 100})
    ledger.log_event("EVT_1", "op", {"amount": 200})
    # Tamper with a recorded detail while leaving the stored hash intact.
    tampered = replace(ledger._entries[0], details={"amount": 999})
    ledger._entries[0] = tampered
    assert ledger.verify() is False


def test_export_is_json_serializable_dicts():
    import json

    ledger = AuditLedger(clock=_counter_clock())
    ledger.log_event("EVT", "op", {"k": "v"})
    exported = ledger.export()
    assert isinstance(exported, list) and isinstance(exported[0], dict)
    json.dumps(exported)  # must not raise
