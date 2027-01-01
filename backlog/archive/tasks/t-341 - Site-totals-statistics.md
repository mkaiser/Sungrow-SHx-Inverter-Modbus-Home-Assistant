---
id: T-341
title: Site totals statistics
status: Ready
assignee: []
created_date: '2026-12-30T07:53:25Z'
updated_date: '2027-01-01T09:06:35Z'
field_updated_at:
  labels: '2027-01-01T08:50:23.171Z'
  content: '2027-01-01T09:06:35.464Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 192000
workflow_history:
  - at: '2026-12-30T07:53:26Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide what owners whose statistics used the Site's lifetime totals get now that those carry no state class (#838).

T-301 (Site totals membership step) chose option (c): site_total_pv_generation and site_total_consumed_energy carry no state class (66e3833), so a membership change cannot book a member's whole lifetime as one hour's energy. Home Assistant now raises its 'no longer has a state class' repair and offers to delete the totals' long-term statistics, as #838 reports (de).
Options: (a) keep, and say in the release notes and doc/ which entities the Energy dashboard should use instead (each inverter's own counters) and that the statistics may be deleted or kept; (b) a state class again, with option (a) of T-301 (Site totals membership step), a last_reset that moves when the member set changes.
Reply draft to #838 owed either way.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-31 22:48 CET (issue review): option (b) does not work. Home Assistant's statistics (sensor/recorder.py) start an existing sensor again at 0 when last_reset moves, so the whole new value is booked, the very jump T-301 (Site totals membership step) avoided; site_descriptions.py says so already. What would work is a value that carries an offset across a membership change, a restored state of its own. Recommended: (a), since doc/energy_dashboard.md already says to keep one source per inverter there; add a sentence on the repair. First release without the class: 1.0.10. Draft in tmp/replies.md.

2027-01-01 09:50 CET: maintainer's decision: (a) keep the totals without a state class. An agent adds to doc/energy_dashboard.md a sentence on Home Assistant's 'no longer has a state class' repair (use each inverter's own counters in the Energy dashboard; the old statistics may be deleted or kept) and brings the #838 reply draft in tmp/replies.md in line for the maintainer to post.

2027-01-01 10:06 CET: done. doc/energy_dashboard.md (A Site) says why the two Site totals keep no long-term statistics and what to do about Home Assistant's 'no longer has a state class' repair. The #838 reply in tmp/replies.md matches it, for the maintainer to post.
<!-- SECTION:NOTES:END -->
