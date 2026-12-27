---
id: T-311
title: Preview mirror leftovers
status: Done
assignee: []
created_date: '2026-12-27T13:57:15Z'
updated_date: '2026-12-28T03:19:59Z'
field_updated_at:
  content: '2026-12-28T03:19:59.128Z'
  status: '2026-12-28T03:19:59.128Z'
labels:
  - docs
  - agent
milestone: m-0
dependencies: []
parent_task_id: T-313
priority: low
ordinal: 167000
workflow_history:
  - at: '2026-12-27T13:57:16Z'
    status: Ready
  - at: '2026-12-28T03:19:59Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide what happens to doc/preview-mirror/sync.yml before the preview repository is archived.

Found in the doc round of 2026-12-27, T-128 (Doc review round). The file is stale throughout: it calls main the old YAML package, links the gone doc/installing_a_preview.md and describes a development branch. validate.yml's drift step holds it byte-identical to the preview repository's copy, so correcting it here alone turns CI red. Read with gh: the preview repository is not archived, its sync workflow is disabled by hand. The release plan (backlog doc-002) names the gone doc/installing_a_preview.md in three places.

Options:
(a) Leave it until T-052 (Preview users handover) archives the preview, then delete the file, the drift step and doc/maintainer_setup.md's paragraph together.
(b) Correct both copies now; the preview repository's is a push by the maintainer.
(c) Delete the doc copy and the drift step now: a disabled workflow has no reader.
The release plan's three lines are corrected in any case.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Decided by the maintainer on 2026-12-27. (c). doc/preview-mirror/sync.yml and validate.yml's drift step are deleted now, with doc/maintainer_setup.md's paragraph; the release plan (backlog doc-002) loses its three mentions of doc/installing_a_preview.md. Archiving the preview repository stays with T-052 (Preview users handover).
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 04:35 CET: done. doc/preview-mirror/sync.yml and CI's drift step removed, doc/maintainer_setup.md and the release plan corrected.
<!-- SECTION:NOTES:END -->
