---
id: T-141
title: Release workflow order
status: Done
assignee: []
created_date: '2026-12-01T07:00:00Z'
updated_date: '2026-12-01T10:25:00Z'
labels:
  - release
  - agent
milestone: m-0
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

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-01: decided by the maintainer: (1) build sdist and wheel once in the release job, after make ci and the strict twine check, hand dist/ on as an artifact; the PyPI job uploads exactly that with skip-existing; the GitHub release is created only after PyPI has the files. (2) Pin hassfest and hacs/action to commit SHAs (branch in a comment) in validate.yml and release.yml; the tool-updates review bumps them. (3) persist-credentials: false on the release checkout.

2026-12-01: done. release.yml is three jobs: release (verify: version agreement, make ci, hassfest, HACS; make ci's build is the one build, uploaded as the dist artifact; checkout with persist-credentials: false, workflow token read-only), pypi (downloads that artifact and publishes it with skip-existing, no checkout, no build), github (needs pypi; creates the GitHub release from the release job's outputs, the only job with contents: write). hassfest and hacs/action pinned to commit SHAs (branch in a comment) in release.yml and validate.yml; doc/maintainer_setup.md names the tool-updates review as who bumps them. Not verified by a run: only the next tag proves the artifact hand-off and the job order.
<!-- SECTION:NOTES:END -->
