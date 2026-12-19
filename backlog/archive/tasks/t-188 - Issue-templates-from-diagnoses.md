---
id: T-188
title: Issue templates from diagnoses
status: Done
assignee:
  - '@claude'
created_date: '2026-12-13T11:41:02Z'
updated_date: '2026-12-19T10:11:33Z'
field_updated_at:
  status: '2026-12-19T10:11:33.713Z'
  assignee: '2026-12-19T09:49:39.602Z'
  content: '2026-12-19T10:11:33.713Z'
labels:
  - release
  - agent
milestone: m-3
dependencies: []
priority: high
ordinal: 70000
workflow_history:
  - at: '2026-12-19T09:49:39Z'
    from: Ready
    status: WIP
  - at: '2026-12-19T09:52:32Z'
    checked: {ac: [1, 2, 3]}
  - at: '2026-12-19T10:11:33Z'
    from: WIP
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Rework .github/ISSUE_TEMPLATE/ for the integration as main, so that a diagnosis report is the only source of truth for model, firmware, transport and attached devices, not what the reporter types.

The maintainer's decision: firmware versions, model and connection are taken from a diagnosis (or the integration's diagnostics download), never from a form field. Today bug_report.md asks the YAML user to copy Version 1-4 and the firmware by hand, and compatibility_report.yml asks model, inverter count, connection, battery, meter and wallbox as dropdowns, all of which the diagnosis already reads.

Scope:
- bug_report.md (YAML package) goes with the YAML package to archive/2026-legacy, or is replaced; feature_request.md moves to a form.
- integration_bug.yml: a diagnosis (or the diagnostics download) required; no free-text firmware or model fields; keep what no register answers (what happened, logs, HA version, the contention checkbox).
- compatibility_report.yml: drop the self-reported device dropdowns, or fold the form into the diagnosis route (#786 and issues of their own) entirely.
- config.yml: contact links checked against where people should go after the merge.
- Contributor-facing docs that describe the templates (README Help section, device-diagnosis/README.md, doc/integration_help.md) say the same.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 No issue template asks for a firmware version, model or connection type in a form field
- [x] #2 integration_bug.yml requires a diagnosis or the diagnostics download
- [x] #3 No template refers to modbus_sungrow.yaml on this branch
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-13: filed from the README review session; T-047 (Merge into main) now depends on it, because GitHub reads issue templates from the default branch. Nothing started. Next: rewrite integration_bug.yml and compatibility_report.yml around a required diagnosis, retire bug_report.md with the YAML package. Uncommitted: none.

2026-12-19 CET: built. integration_bug.yml is the one bug form and requires the diagnostics download (the standalone diagnosis's file where setup fails); feature_request.yml replaces the Markdown one; bug_report.md and compatibility_report.yml are gone, config.yml sends diagnoses to #786 and switches blank issues off. README.md, doc/integration_help.md and device-diagnosis/README.md say the same; tests/test_issue_templates.py holds it. Targeted tests green (102). The bug form links to proper-ha-integration, which T-047 (Merge into main) moves with the other links. Next: make check once the bar12 run of T-201 (Diagnosis over TLS 516) is over, then commit and archive. Uncommitted: all of it.

2026-12-19 CET: the maintainer wants users to be able to file a custom issue: blank issues stay on (config.yml, and the test holds it).

2026-12-19 CET: done; archived with the gate's result in the commit.
<!-- SECTION:NOTES:END -->
