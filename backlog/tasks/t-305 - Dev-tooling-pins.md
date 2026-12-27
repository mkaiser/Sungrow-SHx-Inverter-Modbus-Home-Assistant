---
id: T-305
title: Dev tooling pins
status: Decision
assignee: []
created_date: '2026-12-27T12:57:41Z'
labels:
  - tooling
  - agent
milestone: m-1
dependencies: []
priority: low
ordinal: 161000
workflow_history:
  - at: '2026-12-27T12:57:42Z'
    status: Ready
parent_task_id: T-313
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide four things about the dev tooling. Found in the code review of 2026-12-27, T-127 (Code review round), by reading; nothing was run unless said.
- validate.yml builds with python -m build and twine check, without scripts/release/fetch_cards.py: a broken [tool.hatch.build] artifacts entry is found only at tag time. Running make build in CI fetches the cards from GitHub in every run. Options: make build in CI; fetch_cards.py --check only; leave.
- scripts/dev/hacs_testbed.sh's non-marketplace branch and make hacs: HASS is the dev environment's hass, which requirements_dev.txt holds at 2026.11 or later, where the HACS installer stops; doc/development.md says so itself. Options: delete the branch, --adopt-hacs, the hacs target and the 8124 forward; or keep until T-052 (Preview users handover) with a REMOVE-WHEN.
- homeassistant==2026.11.* is hand-kept in scripts/dev/hassfest.sh and hacs_testbed.sh, while hassfest needs the Home Assistant of core's month and .reference/core is at 2026.12. Options: a venv that follows the clone's version; or say why 2026.11 stays sufficient.
- Unpinned installs in a container that holds credentials and has NET_ADMIN: the floating image python:3.14-bookworm, pip and playwright in scripts/dev/setup.sh, apt packages; .agents/tools/setup.sh at newest releases on every start is by design. Options: accept as documented; pin the image digest and Playwright.
- validate.yml still triggers on the merged branch proper-ha-integration. develop.sh, setup.sh, fetch_references.sh and simulate.sh use set -e only where the checklist asks for set -euo pipefail; no failing path found.
<!-- SECTION:DESCRIPTION:END -->
