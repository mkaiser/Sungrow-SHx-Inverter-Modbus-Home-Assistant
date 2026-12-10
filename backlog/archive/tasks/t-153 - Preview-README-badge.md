---
id: T-153
title: Preview README badge
status: Verify
assignee: []
created_date: '2026-12-01T13:14:00Z'
updated_date: '2026-12-02T12:37:50Z'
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

2026-12-02 13:40 CET: sync.yml copied into the preview repository (883308f there). The README there changes on the next sync that publishes; starting one by hand was blocked by the permission check, so it waits on the schedule or the maintainer's Run workflow. Next: see the badge on the preview's page, then Done.

2026-12-10 12:52 CET: done. The preview README shows the badge and *Add from link*.
<!-- SECTION:NOTES:END -->
