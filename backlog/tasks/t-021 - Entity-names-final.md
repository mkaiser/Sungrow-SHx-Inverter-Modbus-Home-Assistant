---
id: T-021
title: Entity names final
status: Blocked
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-01T10:13:00Z'
labels:
  - integration
  - agent
  - legacy-ids
milestone: m-1
dependencies: []
ordinal: 1000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Are the entity names final?

A rename after the release diverges new installs from existing ids, so it
is cheap only until then. *Reads*: `doc/entity_names.md`, `plans/_gen_text_translation_review.md`; a new name goes
under `NAME_DISCUSSION` in `scripts/generate/tables/naming.py`.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-01: the maintainer reviews doc/entity_names.md himself; stays in Decision until then. A name to change goes under NAME_DISCUSSION in scripts/generate/tables/naming.py.
<!-- SECTION:NOTES:END -->
