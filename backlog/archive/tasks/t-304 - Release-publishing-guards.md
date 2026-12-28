---
id: T-304
title: Release publishing guards
status: Done
assignee: []
created_date: '2026-12-27T12:57:40Z'
updated_date: '2026-12-28T11:07:15Z'
field_updated_at:
  status: '2026-12-28T11:07:15.160Z'
  content: '2026-12-28T11:07:15.160Z'
labels:
  - release
  - person
milestone: m-0
dependencies: []
parent_task_id: T-313
priority: high
ordinal: 160000
workflow_history:
  - at: '2026-12-27T12:57:41Z'
    status: Ready
  - at: '2026-12-27T23:46:48Z'
    from: Ready
    status: Verify
  - at: '2026-12-28T11:07:15Z'
    from: Verify
    status: Done
requires:
  - "event: the next release run of release.yml on a pushed tag"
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

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Decided by the maintainer on 2026-12-27; the settings are applied and read back with gh api at 22:16 CET.
Settings, the maintainer's (done):
- Tag ruleset 'release tags', active, refs/tags/v*: creation, update, deletion restricted, non_fast_forward; bypass repository admin, always. Read back: as intended.
- pypi environment: required reviewer mkaiser, prevent_self_review false. Read back: as intended.
- pypi deployment policy v*: read back with type 'branch', not 'tag'. OPEN: as it stands a tag push is refused and a branch named v... is let through. Replace by a rule of ref type Tag, then read back again (gh api .../environments/pypi/deployment-branch-policies).
- Default workflow token read, can_approve_pull_request_reviews false. Read back: as intended.
- testpypi environment: deleted by the maintainer; the rehearsal is retired (below).
The agent's part (open):
1. Delete .github/workflows/testpypi.yml and its mentions (doc/maintainer_setup.md, the release skill, anything grep finds): the rehearsal proved trusted publishing before the first release and does not test release.yml (TestPyPI has its own publisher entry). A developer preview is a pre-release through release.yml (vX.Y.ZbN: real PyPI, GitHub pre-release, HACS offers it only where pre-releases are on); check doc/maintainer_setup.md's Versioning says so.
2. release.yml: a step failing unless the tag is an ancestor of origin/main. A mistake check only: a tag push runs the tagged commit's own release.yml, so the guards against misuse are the settings above.
3. release.yml: when PyPI already has the version, compare the built files' SHA-256 with PyPI's and fail on a difference. First check that two builds of one commit are byte-identical; if not, compare with the first run's artifact instead.
4. doc/maintainer_setup.md: the settings above as a checklist (nothing in the repository holds them); the release needs the maintainer's approval click (Actions, the run, Review deployments); a manual re-run starts from the tag: gh workflow run release.yml --ref vX.Y.Z -f tag=vX.Y.Z. Same in the release skill.
Known: Gnarfoz and Louisbertelsmann have write access; the archive branches' old workflows may rely on the write default and would fail on a push there (retired branches).
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-27 22:2x CET: the pypi deployment rule v* was replaced by the maintainer and reads back with type 'tag'. All settings are as intended; the plan's OPEN point is closed. Open: the agent's part, items 1-4.

2026-12-28 01:50 CET: the agent's part done. testpypi.yml deleted with its mentions. release.yml: 'The tagged commit must be on main' (merge-base --is-ancestor, before anything is installed) and 'A version PyPI already has must be these files' (scripts/release/check_published_files.py, after the build is handed on and before a container runs; exit 2 when PyPI gave no answer). Measured: two builds of one commit from checkouts with different file dates are byte-identical, and the v1.0.9 tag rebuilt here with fetch_cards.py has PyPI's SHA-256 for both files. doc/maintainer_setup.md: the approval click, the re-run from the tag, the settings as a checklist with the gh api calls, a developer preview is vX.Y.ZbN. Release skill step 5 gives the run's link for the approval. Unproven until the next release: the two new steps and the approval on a real tag push; the pypi environment's tag rule was read back after the maintainer's fix on 2026-12-27.

2026-12-28 12:07 CET: verified on a real tag. v1.0.10's first run (52274152267) failed in Verify and build on a test and published nothing: both publish jobs skipped. The tag was moved to the fixed commit on the maintainer's yes; the second run (52278231301) passed Verify and build with the two new checks (the tagged commit on main; no differing files on PyPI), stopped at the pypi review, and after the maintainer's approval uploaded to PyPI and published the GitHub release; make pin-check exit 0 against PyPI 1.0.10. The tag ruleset printed 'Cannot create ref due to creations being restricted', bypassed under the maintainer's account, on both tag pushes.
<!-- SECTION:NOTES:END -->
