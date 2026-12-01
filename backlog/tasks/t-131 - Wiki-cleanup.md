---
id: T-131
title: Wiki cleanup
status: Recurring
assignee: []
created_date: '2026-11-30T15:53:00Z'
updated_date: '2026-11-30T17:05:00Z'
due_date: '2026-12-15'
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
<!-- SECTION:NOTES:END -->
