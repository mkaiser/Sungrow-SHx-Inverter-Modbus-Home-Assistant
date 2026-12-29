---
id: T-248
title: Padded YAML serial
status: Verify
assignee: []
created_date: '2026-12-22T14:39:27Z'
updated_date: '2026-12-29T08:49:51Z'
field_updated_at:
  content: '2026-12-29T08:49:51.873Z'
labels:
  - migration
  - person
  - legacy-ids
milestone: m-3
dependencies: []
priority: medium
ordinal: 110000
workflow_history:
  - at: '2026-12-22T14:39:27Z'
    status: Verify
requires:
  - "event: a two-inverter house whose YAML serials are NUL-padded migrates on 1.0.1 or later"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Confirm that a two-inverter house migrating off the YAML package finds each inverter's slot now that the NUL-padded YAML serial is cut before comparing (issue #811).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-22 15:45 CET: issue #811 (two SH8.0RT on the plain file plus inv 2) always ended at slot_unknown: core's modbus decodes the YAML serial sensor's 20 bytes untrimmed, so the state carries trailing NULs and migration.py compared by equality, live and in the recorder. Fixed: migration._yaml_serial cuts it as words_text does; the recorder query narrows with LIKE and compares in Python. The reporter's 8 tests are in tests/test_legacy_slots.py (they failed on main, 73 passed across the four migration test files with the fix). Wiki: concepts/legacy-slot.md. Next: release; the reporter confirms end to end on #811 (reply drafted for the maintainer to post).

2026-12-22 16:07 CET: committed in adaf957, make check green (13887 passed), not pushed (the maintainer said not yet). Reply to #811 drafted in tmp/replies.md for the maintainer to post. Next: push when asked, release, the reporter's confirmation.

2026-12-22 16:55 CET: released in 1.0.1 (tag v1.0.1, release run 51100605709 green, PyPI 1.0.1 pinned, make pin-check green; the preview mirror's sync is disabled, T-052 (Preview users handover)). Reply for #811 updated in tmp/replies.md: released, closing as fixed; the maintainer posts and closes. Next: the reporter's confirmation.

2026-12-29 09:50 CET: the reporter of #811 closed it unverified: they had cut the padding from the stored state by hand, so their house cannot show the fix. Proven by tests only; any other house of this kind would do.
<!-- SECTION:NOTES:END -->
