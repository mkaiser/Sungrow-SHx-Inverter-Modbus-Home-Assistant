---
id: T-188
title: Issue templates from diagnoses
status: Ready
assignee: []
created_date: '2026-12-13T11:41:02Z'
updated_date: '2026-12-18T22:16:58Z'
labels:
  - release
  - agent
milestone: m-3
dependencies: []
priority: high
ordinal: 70000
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
- [ ] #1 No issue template asks for a firmware version, model or connection type in a form field
- [ ] #2 integration_bug.yml requires a diagnosis or the diagnostics download
- [ ] #3 No template refers to modbus_sungrow.yaml on this branch
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-13: filed from the README review session; T-047 (Merge into main) now depends on it, because GitHub reads issue templates from the default branch. Nothing started. Next: rewrite integration_bug.yml and compatibility_report.yml around a required diagnosis, retire bug_report.md with the YAML package. Uncommitted: none.
<!-- SECTION:NOTES:END -->
