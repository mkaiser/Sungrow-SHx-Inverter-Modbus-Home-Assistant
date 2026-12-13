---
id: T-184
title: Pin the publishing actions
status: Done
assignee:
  - '@claude'
created_date: '2026-12-12T23:32:07Z'
updated_date: '2026-12-13T11:53:55Z'
labels:
  - release
  - person
milestone: m-0
dependencies: []
ordinal: 66000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
release.yml pins hassfest and the HACS action to a commit, saying a push upstream must not change what gates a release unseen (validate.yml the same). The two actions that hold the release's credentials are not pinned: pypa/gh-action-pypi-publish@release/v1 runs with id-token: write (PyPI trusted publishing), softprops/action-gh-release@v3 with contents: write. A moved branch or tag there changes what publishes, with the credentials, unseen. Likewise actions/checkout, setup-python, upload- and download-artifact, which are GitHub's own.

Options:
1. Pin the two publishing actions to a commit, the tag beside it as a comment, bumped by Renovate or the copier-agent-workflow-update review as hassfest is [recommended: the jobs with credentials are the ones a moved tag costs most].
2. Pin every action, GitHub's own included.
3. Keep as is: PyPA documents release/v1 as the reference, and a pin would lag its fixes.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-13 12:52 CET: the maintainer chose option 1. Pinned pypa/gh-action-pypi-publish to 7245906 (v1.14.3, the head of release/v1) in release.yml and testpypi.yml (both publish with id-token: write) and softprops/action-gh-release to 76df9a0 (v3.0.6) in release.yml, the ref beside each; doc/maintainer_setup.md says the copier-agent-workflow-update review bumps them with hassfest.
<!-- SECTION:NOTES:END -->
