---
id: T-305
title: Dev tooling pins
status: Done
assignee: []
created_date: '2026-12-27T12:57:41Z'
updated_date: '2026-12-28T03:19:58Z'
field_updated_at:
  content: '2026-12-28T03:19:58.745Z'
  status: '2026-12-28T03:19:58.745Z'
labels:
  - tooling
  - agent
milestone: m-0
dependencies: []
parent_task_id: T-313
priority: low
ordinal: 161000
workflow_history:
  - at: '2026-12-27T12:57:42Z'
    status: Ready
  - at: '2026-12-28T03:19:58Z'
    from: Ready
    status: Done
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

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Decided by the maintainer on 2026-12-27. 1. validate.yml runs scripts/release/fetch_cards.py --check (no make build, no fetch of the cards per run).
2. scripts/dev/hacs_testbed.sh's non-marketplace branch, --adopt-hacs, make hacs and the 8124 forward are deleted, with doc/development.md's lines on them.
3. hassfest: a venv that follows the Home Assistant version of the .reference/core clone, in place of the hand-kept homeassistant==2026.11.* in scripts/dev/hassfest.sh and hacs_testbed.sh.
4. The unpinned installs (floating image, pip, playwright, apt) are accepted; doc/development.md says so and why.
5. Done: validate.yml no longer triggers on proper-ha-integration. The branch still exists on origin, the maintainer's to delete.
Left as found: set -e in develop.sh, setup.sh, fetch_references.sh and simulate.sh (no failing path found) becomes set -euo pipefail while these files are touched.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-27 22:4x CET: the maintainer's word: the proper-ha-integration trigger in validate.yml goes now. Done in .github/workflows/validate.yml (branches: [main]); the branch itself still exists on origin, the maintainer's to delete. The task's other points are proposed, not yet decided: fetch_cards.py --check in CI; the HACS testbed branch, make hacs and the 8124 forward deleted; a hassfest venv that follows the clone's version; the unpinned installs accepted and documented.

2026-12-28 04:35 CET: done. HACS testbed removed, scripts/dev/ha_venv.sh builds the venv for the Marketplace testbed and hassfest from the reference clone's Home Assistant month; make hassfest on the rebuilt venv: 1 integration, 0 invalid. CI's cards job checks the built archives; that step runs only in CI and is unproven until the next push. config-hacs/ stays in .gitignore because a local folder of that name exists.
<!-- SECTION:NOTES:END -->
