---
id: T-143
title: Field script restore
status: Done
assignee: []
created_date: '2026-12-01T07:00:00Z'
updated_date: '2026-12-01T10:32:00Z'
labels:
  - wallbox
  - agent
milestone: m-0
dependencies: []
ordinal: 49000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether scripts/dev/managed_wallbox_field.py gets a --restore path.

Found by T-127 (Code review round), unit Dev, release and CI. Its charge subcommand writes charge_snapshot.json before writing the inverter, but nothing ever reads that file back: no restore subcommand, and a Ctrl-C during _restore or a killed process leaves the charging word changed with no loud message and no exit 5 (wiki: capability-test-restore, '--restore <snapshot> is the way out of a run that died halfway'). Options: a restore subcommand reading the snapshot, and on an interrupted or failed restore the command printed and exit 5, as ha_watch does; or retire the script if the managed wallbox test (wallbox/managed_test.py) has replaced it.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-01: decided by the maintainer: drop the charge subcommand, keep the read-only ones; the managed wallbox test (sungrow_managed_wallbox_test.py) is the tool that switches a charge, with the restore rules. Update the script's docstring, doc-001 (Wallbox plan) where it names charge, and doc/development.md's script table.

2026-12-01: removed the charge subcommand from scripts/dev/managed_wallbox_field.py with all only it used (cmd_charge, _restore, WORDS, charge_snapshot.json); the read-only block, energy, watch, log, session, phase and scan stay. The docstring, doc/development.md's script table and doc-001 (Wallbox plan, section 8's field-tool table and the next-session item) now name the managed wallbox test (sungrow_managed_wallbox_test.py) as the tool that switches a charge. Tests: tests/test_managed_wallbox_field.py (scan only, untouched) passes; ruff clean.
<!-- SECTION:NOTES:END -->
