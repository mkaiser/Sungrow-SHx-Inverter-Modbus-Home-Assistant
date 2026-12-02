---
id: T-153
title: Preview README badge
status: Built
assignee: []
created_date: '2026-12-01T13:14:00Z'
updated_date: '2026-12-02T11:18:56Z'
labels:
  - release
  - agent
milestone: m-0
dependencies: []
ordinal: 1000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Put the "open in your Home Assistant" badge into the preview repository's README, and its current install path.

That README is written by the README block of `doc/preview-mirror/sync.yml` (step *Write
the README*). It has no my.home-assistant badge and still says *HACS → three dots → Custom
repositories*; `README.md`'s *Trying it* has the badge and *Settings → Marketplace → Add
from link*. Fix the block; the maintainer copies `sync.yml` into the preview repository.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-01: taken in with the maintainer.

2026-12-02: the README block in doc/preview-mirror/sync.yml carries the my.home-assistant badge and Settings → Marketplace → Add from link, the repository taken from GITHUB_REPOSITORY; rendered locally, the badge URL equals README.md's. Waits on the maintainer copying sync.yml into the preview repository.
<!-- SECTION:NOTES:END -->
