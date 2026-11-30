---
id: T-141
title: Release workflow order
status: Blocked
assignee: []
created_date: '2026-12-01T07:00:00Z'
labels:
  - release
  - agent
milestone: m-1
dependencies: []
ordinal: 47000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide the release workflow's order and what it pins.

Found by T-127 (Code review round), unit Dev, release and CI.
1. .github/workflows/release.yml publishes the GitHub release before the PyPI upload (pypi: needs: release), and the pypi job rebuilds from a fresh checkout with unpinned build/twine, without the strict twine check or check_pinned_library, so what it uploads is not what make ci verified. An OIDC fault or a partial upload leaves a GitHub release whose manifest pin is not on PyPI (HACS installs fail with RequirementsNotFound); a re-run fails on 'file exists'. Option: build once in the release job, hand dist/ on as an artifact, PyPI first and the GitHub release after it, skip-existing for re-runs.
2. home-assistant/actions/hassfest@master and hacs/action@main float in validate.yml and in release.yml, so an upstream push changes what gates a release unseen. Option: pin to a commit SHA (and say who bumps it), or accept and note it.
3. The release checkout keeps persisted credentials while make ci runs third-party code with a contents: write token. Option: persist-credentials: false where the job does not push.
<!-- SECTION:DESCRIPTION:END -->
