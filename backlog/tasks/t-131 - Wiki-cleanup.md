---
id: T-131
title: Wiki cleanup
status: Recurring
assignee: []
created_date: '2026-11-30T15:53:00Z'
updated_date: '2026-12-18T19:36:21Z'
due_date: '2027-01-15'
labels:
  - docs
  - agent
  - recurring
milestone: m-5
dependencies: []
ordinal: 37000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Lint the wiki and fix stale, orphaned or contradicted pages, monthly (skill copier-agent-workflow-wiki-cleanup).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-11-30: llmwiki v1.1.0's wiki_lint reports two broken links that tests/test_wiki.py accepts: [index](../index.md) in entities/device-sh-rt.md and concepts/capability-test.md (llmwiki does not count index.md as a page). Fix them in the first run.

2026-12-18: run done. wiki_lint, wiki_fix (dry run) and check.py clean, the two index.md links of 2026-11-30 already gone; counts and value tables on the device, register and query pages recounted over the 115 inverter diagnoses, 25 pages corrected plus the index (the findings: log.md), none deleted. Not read line by line: the source pages and most installation, firmware and query pages (checked by script for paths, code names and missing diagnoses only). Open: what 33274 = 200 does at the anonymous SH10RT-20; 13080 = 330 or 599 in EMS mode 0. Next due 2027-01-15.
<!-- SECTION:NOTES:END -->
