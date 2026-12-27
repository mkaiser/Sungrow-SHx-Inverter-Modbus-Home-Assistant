---
id: T-304
title: Release publishing guards
status: Decision
assignee: []
created_date: '2026-12-27T12:57:40Z'
labels:
  - release
  - person
milestone: m-1
dependencies: []
priority: high
ordinal: 160000
workflow_history:
  - at: '2026-12-27T12:57:41Z'
    status: Ready
parent_task_id: T-313
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide which guards the release to PyPI gets; most are repository settings only the maintainer can change.

Read with gh api on 2026-12-27: the pypi environment has no protection rules and no deployment branch or tag policy; the repository has no rulesets, so no tag protection; the default workflow token is write and may approve pull request reviews. PyPI's trusted publisher matches repository, workflow file name and environment, not the ref: anyone with write access can push a v* tag on any commit, or dispatch a branch's edited release.yml, and publish. Nothing checks that the tagged commit is on main. Fork pull requests cannot reach it (no id-token).

Second: release.yml uploads with skip-existing true, so a tag moved after its upload passes green with a mismatch: PyPI keeps the first commit's wheel, the GitHub release (what the Marketplace installs) is the new commit. The reviewer read v1.0.9's run history as a moved tag that did no harm only because the first run never reached PyPI; not re-checked.

Options, any combination:
(a) The pypi environment restricted to v* tags, with a required reviewer.
(b) A tag ruleset forbidding update and delete of v*.
(c) The default token set to read.
(d) A step in release.yml requiring the tag to be an ancestor of origin/main.
(e) A step that, when PyPI already has the version, compares the built files' SHA-256 with PyPI's and fails on a difference.
(d) and (e) are an agent's work once decided. Found in the code review of 2026-12-27, T-127 (Code review round).
<!-- SECTION:DESCRIPTION:END -->
