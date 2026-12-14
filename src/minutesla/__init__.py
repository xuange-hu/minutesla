"""minutesla - minute-scale containment SLA auditor.

Zero dependency. Distinct detector; shared evidence-first report core.
Every finding carries source, line, rule id and a truncated raw evidence line.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from ._core import (SEVERITIES, SEV_ORDER, Finding, Report, Rule, build_report,
                    make, passes, render_json, render_text)

RULES: tuple[Rule, ...] = (
    Rule("SL001", 'containment exceeded declared SLA', "critical", 'alert-to-containment gap is greater than the declared SLA'),
    Rule("SL002", 'alert without containment', "high", 'an alert has no matching containment record'),
    Rule("SL003", 'containment before alert', "medium", 'containment timestamp precedes the alert timestamp'),
    Rule("SL004", 'declared SLA breached in summary', "high", 'the report summary claims the SLA while incidents breach it'),
)
RULE_BY_ID = {r.id: r for r in RULES}


def _parse(ts):
    from datetime import datetime
    try:
        return datetime.fromisoformat(str(ts).strip().replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None


def audit_text(text: str, source: str = "events.json") -> Report:
    findings = []
    try:
        data = json.loads(text)
    except (ValueError, TypeError):
        report = build_report([])
        report.errors.append("input is not valid JSON")
        return report
    incidents = data.get("incidents", [])
    if not isinstance(incidents, list):
        report = build_report([])
        report.errors.append("incidents must be a JSON array")
        return report
    try:
        sla = float(data.get("sla_minutes", 15))
    except (ValueError, TypeError):
        sla = 15.0
    breached = 0
    scanned = 0
    for idx, incident in enumerate(incidents, 1):
        if not isinstance(incident, dict):
            continue
        scanned += 1
        asset = str(incident.get("asset", ""))
        alert = _parse(incident.get("alert"))
        contain = _parse(incident.get("contain"))
        if alert is None:
            continue
        if contain is None:
            findings.append(make(RULE_BY_ID, source, idx, "SL002", f"asset={asset} contain=null"))
            continue
        gap = (contain - alert).total_seconds() / 60.0
        if gap < 0:
            findings.append(make(RULE_BY_ID, source, idx, "SL003",
                                 f"asset={asset} gap={gap:.1f}min"))
        elif gap > sla:
            breached += 1
            findings.append(make(RULE_BY_ID, source, idx, "SL001",
                                 f"asset={asset} gap={gap:.1f}min sla={sla}min"))
    if breached and data.get("declared_sla_met"):
        findings.append(make(RULE_BY_ID, source, 1, "SL004",
                             f"declared_sla_met=true breached={breached}"))
    return build_report(findings, scanned=scanned)


def audit_file(path, *extra):
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except OSError as exc:
        report = Report()
        report.errors.append(str(exc))
        return report
    return audit_text(text, path.replace("\\", "/").split("/")[-1], *extra)
