---
id: T-315
title: Gzipped download ingest
status: Done
assignee: []
created_date: '2026-12-27T22:14:06Z'
updated_date: '2026-12-28T03:20:13Z'
field_updated_at:
  status: '2026-12-28T03:20:13.016Z'
  content: '2026-12-28T03:20:13.016Z'
labels:
  - tooling
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 170000
workflow_history:
  - at: '2026-12-27T22:14:07Z'
    status: Ready
  - at: '2026-12-28T03:20:13Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Say in the ingest skill, and decide for the generators, how a gzipped diagnosis download is committed.

A document over the size limit in `custom_components/sungrow_modbus/download.py` is served as `.json.gz` (a long recording). The first one arrived on 2026-12-27 (oligraf, #786, 6.6 MB of JSON in 0.46 MB). Every generator and corpus test globs `*.json` in `device-diagnosis/results/`, and `.agents/skills/ingest-diagnoses/SKILL.md` has no step for it, so that run committed the decompressed document under the name without `.gz` (`sh25t-b000v000p071-3p-oliver-graf-anon-11291759090-battery-sbh400-meter-rs485.json`). Write that into step 4 of the skill, or teach the readers `.json.gz` and commit the attachment as sent; the results folder already holds several documents over 5 MB, so size in git is the other half of the decision.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 04:40 CET: done, by the skill: step 4 says a .json.gz attachment is committed unpacked under its name without .gz. The readers stay on *.json; git's own packing makes the size in the repository the same either way, and four such documents are committed that way already.
<!-- SECTION:NOTES:END -->
