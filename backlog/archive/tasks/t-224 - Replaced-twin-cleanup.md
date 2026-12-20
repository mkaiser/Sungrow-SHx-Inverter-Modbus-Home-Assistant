---
id: T-224
title: Replaced twin cleanup
status: Done
assignee:
  - '@t050-session'
created_date: '2026-12-20T18:34:15Z'
updated_date: '2026-12-20T18:53:03Z'
field_updated_at:
  content: '2026-12-20T18:53:03.312Z'
  status: '2026-12-20T18:53:03.312Z'
labels:
  - integration
  - agent
  - updates
milestone: m-3
dependencies: []
priority: medium
ordinal: 90000
workflow_history:
  - at: '2026-12-20T18:34:15Z'
    status: WIP
  - at: '2026-12-20T18:53:03Z'
    from: WIP
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Remove the sensor or number that its twin replaced, so it does not stay unavailable on the device page.

Since 0.1.76 the External EMS heartbeat is a number on firmware with a watched write; an entry from before kept the sensor of the same name in the registry, unavailable. Seen on the maintainer's Home Assistant on 2026-12-20, where the number itself reads correctly. A cluster member's export limit, a sensor there since T-199 (Export limit at clusters), leaves its number the same way.

Done when: setup drops the replaced one only where the capability behind its twin is present, tests cover both directions and a firmware where the sensor stays, and the wiki's page of the register says so.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-20 19:35 CET: cause found, read-only, at the maintainer's Home Assistant: the number reads 0 (right outside External EMS); the unknown one is the sensor it replaced in 0.1.76, left in the registry. Fixed in __init__.py (_async_remove_replaced_twins), both new tests fail without it. Not touched: seven entities there that exist only with the YAML package's ids or have no reading, left by an earlier release. Next: make check, log /tmp/t224/gate.log (last line gate exit N), commit, archive; no push.

2026-12-20 19:46 CET (save): the maintainer approved releasing 0.1.81 once the gate is green (push of this branch and the tag, then the preview sync). Gate running, /tmp/t224/gate.log, last line 'gate exit N'; hassfest passed, dev packages current. Release note: /tmp/t224/tag. Next: commit this task's files and the note in t-219, archive, then the skill release from step 2. Reply drafts for discussion 773, issues 808 and 786 in tmp/replies.md, for the maintainer to post; 773 and 786 only after the release.

2026-12-20 19:53 CET: done. make check: exit 0, goes out with 0.1.81. Open: to be seen at the maintainer's Home Assistant after the update.
<!-- SECTION:NOTES:END -->
