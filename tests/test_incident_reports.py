"""Behavioral tests for the incident/compliance reporters."""

from agentic_guardrails.audit_ledger import AuditLedger
from agentic_guardrails.incident_reports import (
    ILLUSTRATIVE_BANNER,
    render_eu_ai_act_report,
    render_nve_remit_report,
    report_to_html,
    summarize,
)


def _counter_clock():
    n = 0

    def tick() -> str:
        nonlocal n
        n += 1
        return f"2024-01-17T18:00:{n:02d}Z"

    return tick


def _incident_ledger() -> AuditLedger:
    """A representative incident: interventions + escalation → override → recovery → restored."""
    ledger = AuditLedger(clock=_counter_clock())
    ledger.log_event(
        "GUARDRAIL_INTERVENTION",
        "Guardrail_Engine",
        {"rule": "voltage_en50160", "verdict": "CLAMP", "reason": "Voltage reduction capped."},
    )
    ledger.log_event(
        "GUARDRAIL_INTERVENTION",
        "Guardrail_Engine",
        {"rule": "critical_overload", "verdict": "ESCALATE", "reason": "Load 111.5% ≥ limit."},
    )
    ledger.log_event(
        "EMERGENCY_OVERRIDE_ENGAGED",
        "Ola Nordmann",
        {"reason": "Substation fire", "grid_action": "REVERT_TO_DETERMINISTIC_SAFE_MODE"},
    )
    ledger.log_event(
        "AI_COMMAND_REJECTED_OVERRIDE",
        "Guardrail_Engine",
        {"rejected_strategy": "AI_AGGRESSIVE", "reason": "Substation fire"},
    )
    ledger.log_event("TRANSITION_TO_PROBATION", "Ola Nordmann", {"required_cycles": 3})
    for c in (1, 2, 3):
        ledger.log_event("PROBATION_CLAMP_APPLIED", "Guardrail_Engine", {"cycle": f"{c}/3"})
    ledger.log_event("FULL_AUTONOMY_RESTORED", "System_Health_Check", {})
    return ledger


# --- summarize ----------------------------------------------------------------------------


def test_summary_extracts_incident_facts():
    s = summarize(_incident_ledger())
    assert s.entry_count == 9
    assert s.chain_verified is True
    assert len(s.interventions) == 2
    assert len(s.escalations) == 1
    assert s.escalations[0]["rule"] == "critical_overload"
    assert len(s.overrides) == 1
    assert s.overrides[0]["operator"] == "Ola Nordmann"
    assert s.overrides[0]["reason"] == "Substation fire"
    assert s.probation_cycles == 3
    assert s.ai_commands_rejected == 1
    assert len(s.autonomy_restored) == 1
    assert len(s.head_hash) == 64


def test_summary_first_and_last_timestamps():
    s = summarize(_incident_ledger())
    assert s.first_timestamp == "2024-01-17T18:00:01Z"
    assert s.last_timestamp == "2024-01-17T18:00:09Z"


# --- NVE/RME + REMIT report ---------------------------------------------------------------


def test_nve_report_has_banner_and_key_sections():
    r = render_nve_remit_report(_incident_ledger(), generated_at="2026-06-09T12:00:00Z")
    assert ILLUSTRATIVE_BANNER in r
    assert "NVE" in r and "REMIT" in r
    assert "Ola Nordmann" in r  # human in control
    assert "Substation fire" in r
    assert "chain integrity" in r.lower()
    assert "critical_overload" in r  # the escalation is itemised


def test_nve_report_includes_chain_hash():
    ledger = _incident_ledger()
    r = render_nve_remit_report(ledger, generated_at="2026-06-09T12:00:00Z")
    assert ledger.last_hash in r


# --- EU AI Act serious-incident report ----------------------------------------------------


def test_eu_ai_act_report_has_banner_and_key_sections():
    r = render_eu_ai_act_report(_incident_ledger(), generated_at="2026-06-09T12:00:00Z")
    assert ILLUSTRATIVE_BANNER in r
    assert "AI Act" in r
    assert "high-risk" in r.lower()
    assert "root cause" in r.lower()
    assert "corrective" in r.lower()
    assert "human oversight" in r.lower()  # Article 14


def test_reports_are_deterministic():
    a = render_nve_remit_report(_incident_ledger(), generated_at="2026-06-09T12:00:00Z")
    b = render_nve_remit_report(_incident_ledger(), generated_at="2026-06-09T12:00:00Z")
    assert a == b


# --- HTML rendering -----------------------------------------------------------------------


def test_report_to_html_renders_tables_and_headings():
    md = render_nve_remit_report(_incident_ledger(), generated_at="2026-06-09T12:00:00Z")
    html = report_to_html(md, "NVE Report")
    assert html.startswith("<!doctype html>")
    assert "<title>NVE Report</title>" in html
    assert "<h1>" in html
    assert "<table>" in html  # the intervention table renders as a real HTML table
    assert "<blockquote>" in html  # the ILLUSTRATIVE banner
    assert "critical_overload" in html
