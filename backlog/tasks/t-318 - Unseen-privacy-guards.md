---
id: T-318
title: Unseen privacy guards
status: Ready
assignee: []
created_date: '2026-12-27T23:28:59Z'
updated_date: '2026-12-27T23:31:52Z'
field_updated_at:
  content: '2026-12-27T23:31:52.957Z'
labels:
  - tooling
  - agent
  - privacy
milestone: m-4
dependencies: []
priority: low
ordinal: 175000
workflow_history:
  - at: '2026-12-27T23:28:59Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Widen scripts/dev/check_privacy.py to what it cannot see today.

Left over from T-309 (Privacy guards reach), which holds the tree, the commit messages and every pushed commit to: no device serial (A plus ten characters, also lower case, glued and as register words) and no IPv4 address outside the LAN ranges.

Unseen:
- IPv6 addresses, MAC addresses, hostnames and DynDNS names (the rule in AGENTS.md names the last two; only a reviewer keeps them out).
- Tracked images: a screenshot can show a serial or an address.
- Serials of other shapes: no diagnosis in .testdata/ shows a prefix but A or another length (checked 2026-12-28); a dongle's, a wallbox's or a battery's own serial of another shape would pass.
- 'Nothing read from a production Home Assistant' has no guard at all.

Each brings false positives: measure them over the tracked tree before turning one on.
<!-- SECTION:DESCRIPTION:END -->
