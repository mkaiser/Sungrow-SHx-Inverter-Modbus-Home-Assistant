---
id: T-311
title: Preview mirror leftovers
status: Decision
assignee: []
created_date: '2026-12-27T13:57:15Z'
labels:
  - docs
  - agent
milestone: m-1
dependencies: []
priority: low
ordinal: 167000
workflow_history:
  - at: '2026-12-27T13:57:16Z'
    status: Ready
parent_task_id: T-313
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
