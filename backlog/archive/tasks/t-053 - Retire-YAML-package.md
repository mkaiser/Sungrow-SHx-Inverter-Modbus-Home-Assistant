---
id: T-053
title: Retire YAML package
status: Done
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-24T12:28:13Z'
field_updated_at:
  content: '2026-12-24T12:28:13.504Z'
  status: '2026-12-24T12:28:13.504Z'
labels:
  - release
  - person
  - legacy-ids
milestone: m-3
dependencies: []
priority: medium
ordinal: 9000
workflow_history:
  - at: '2026-12-24T12:28:13Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Announce the YAML package's retirement where its users are, outside this repository: the Discord server and the diagnosis issue #786. The agent drafts each post; the maintainer posts it.

Rewritten 2026-12-22 with the maintainer. What retiring meant is done:
- The package is on `archive/2026-legacy`, tagged `yaml-package-2026-12-21`; `main` carries only a notice at `modbus_sungrow.yaml`.
- The archive's README announces the release, and its installation and migration guides open with a pointer to `main` (T-051 (YAML docs pointer)); it says the package gets no further changes.
- Parity is reached: `doc/migration.md` (*From the current YAML file*) lists what does not carry over, and each has a replacement (start and stop as actions, the dashboard's lock for danger mode, the dashboard's modes for the scenes).
- It does not wait for the HACS catalog (T-048 (HACS catalog submission)): the package is retired already.

The posts say: 1.0.0 is out, the YAML package is retired and stays available, how to switch (`doc/integration_migration.md`, history kept), and where to ask.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-22 15:20 CET: drafts for #786 and Discord in tmp/replies.md (gitignored); the maintainer posts them. Then archive this task.

2026-12-22 15:26 CET (save): drafts in tmp/replies.md revised: 'type Integration' removed (the Add from link dialog has only GitHub link), the preview line says it will be archived in January (T-052 (Preview users handover) on 2027-01-05). Next: the maintainer posts them on #786 and Discord, then archive this task. Uncommitted: this note.

2026-12-24 13:07 CET. Posted on #786 (2026-12-22, the maintainer). Left: whether the Discord post went out; then archive.

2026-12-24 13:28 CET. The Discord post is out too (the maintainer). Archived.
<!-- SECTION:NOTES:END -->
