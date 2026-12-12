---
id: T-184
title: Pin the publishing actions
status: Decision
assignee: []
created_date: '2026-12-12T23:32:07Z'
labels:
  - release
  - person
milestone: m-1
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
