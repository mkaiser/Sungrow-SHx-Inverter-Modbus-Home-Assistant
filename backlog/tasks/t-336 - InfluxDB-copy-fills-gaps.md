---
id: T-336
title: InfluxDB copy fills gaps
status: Verify
assignee: []
created_date: '2026-12-29T14:39:39Z'
updated_date: '2026-12-30T19:00:18Z'
field_updated_at:
  status: '2026-12-30T19:00:18.452Z'
  content: '2026-12-30T18:54:04.913Z'
labels:
  - tooling
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 187000
workflow_history:
  - at: '2026-12-29T14:39:42Z'
    status: Ready
  - at: '2026-12-30T18:49:25Z'
    from: Ready
    status: WIP
  - at: '2026-12-30T19:00:18Z'
    from: WIP
    status: Verify
requires:
  - "hands: the #836 owner runs the dry run and the copy on their InfluxDB 1.x and the gaps fill"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Copy the points an older id holds inside a gap of the living series too, not only those before its first point (#836).

scripts/helpers/influx_copy.py decides one cut-off per pair and copies the old series' points before it. Where the YAML package's two ids took turns, the old id's later months stay out, as they did in the repair before T-334 (Split history gaps).
- Per pair, a list of windows (before the first living point, and each gap of a day or more) instead of one cut-off; the plan file keeps them, so a resumed run asks the same.
- No point the living series holds is overwritten; the check that counts the points per window stays.
- Memory: finding the gaps must not read a whole series at once (the copy once took a Raspberry Pi down); count per day, window by window.
- skills/sungrow-influx-migration and doc/influx_migration_llm_guide.md say what is copied.
- tests/test_influx_copy.py: a pair that took turns, and one without a gap, which copies as before.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-30 19:54 CET: V1 only (V2 was never run on a server and copies server-side in one query; documented as before the cut-off only). Plan.gaps: whole UTC days inside [new first, min(old last, new last)] without a new point and with an old one, counted a week per query (GROUP BY time(1d)), each run reaching out to the new series' nearest points within a day. to_copy, copy_all, the plan file (old files load without gaps), the delete's completeness and the table go by them. Tests: took_turns fixture in tests/test_influx_copy.py.
<!-- SECTION:NOTES:END -->
