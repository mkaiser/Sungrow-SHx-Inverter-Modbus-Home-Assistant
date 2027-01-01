---
id: T-368
title: Pin GitHub's actions
status: Done
assignee:
  - '@build-t368'
created_date: '2027-01-01T03:16:27Z'
updated_date: '2027-01-01T17:29:54Z'
field_updated_at:
  status: '2027-01-01T17:29:54.616Z'
  assignee: '2027-01-01T09:06:45.161Z'
  content: '2027-01-01T17:29:54.616Z'
labels:
  - release
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 217000
workflow_history:
  - at: '2027-01-01T03:16:29Z'
    status: Ready
  - at: '2027-01-01T09:06:45Z'
    from: Ready
    status: WIP
  - at: '2027-01-01T17:29:54Z'
    from: Verify
    status: Done
requires:
  - "event: the next release run (release.yml) passes with the pinned actions"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether GitHub's own actions are pinned to a commit in the release jobs that hold credentials, as the publishing actions are.

Found by the code review of dev, release and CI (2027-01-01). release.yml's pypi job (id-token: write, the OIDC token PyPI trusts) and github job (contents: write) run actions/download-artifact@v8 by its moving tag; doc/maintainer_setup.md says GitHub's own actions keep their tags, a choice made with T-184 (Pin the publishing actions), which looked at the two publishing actions only. A moved tag of download-artifact runs in the job that can upload to PyPI or rewrite releases.

Options:
1. Keep the tags everywhere (today's rule); GitHub's org is trusted like the runner image.
2. Pin actions/download-artifact (and whatever else runs in a credentialed job) to a commit, the tag beside it, bumped by the copier-agent-workflow-update review with the rest. Small; the doc's sentence changes to say which.
3. Pin every action in every workflow and let Renovate (.github/renovate.json5) move the digests (helpers:pinGitHubActionDigests); the update review no longer bumps them by hand.

Recommendation: 2; 3 if Renovate's pull requests are welcome for actions. Deploys only with a push: the next release run verifies it.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2027-01-01 09:58 CET: maintainer's decision: option 2. Pin every action that runs in a job holding credentials (release.yml's pypi and github jobs: download-artifact, and checkout/setup-python if they run there) to a commit with the tag in a comment; bumped by hand in the copier-agent-workflow-update review like the four already pinned; doc/maintainer_setup.md names the rule. Renovate stays limited to the cards. Verified by the next release run.

2027-01-01 10:18 CET: built, not pushed. Pinned to the commit their tag names today, tag and version in a comment: release.yml all jobs (release builds what pypi and github publish): checkout v7.0.1 3d3c42e, setup-python v7.1.0 6d4fd22, upload-artifact v7.0.2 cf430e0, download-artifact v8.0.2 9000827; diagnosis-issue.yml update (issues: write, github.token): checkout, setup-python; mark_stale_and_close.yaml close-issues (issues/pull-requests: write, GITHUB_TOKEN): stale v11.0.0 4391f3d. validate.yml's read-only jobs keep their tags. tests/test_workflow_pins.py enforces it (a write permission, id-token, an environment, a secret or the job token, or a job such a job needs). doc/maintainer_setup.md names the rule; T-130 (Method and tool updates) now bumps every pinned action. Gate: make check red only on other builders' uncommitted src/sungrow_modbus/sweep.py and custom_components/sungrow_modbus/subdevice_retry.py (ruff); make test 16562 passed, 2 failed in tests/test_sweep.py (the same uncommitted sweep work). Verify: the next release run.

2027-01-01 17:12 CET (save): v1.2.0b2 is tagged and pushed on the maintainer's go (main at 27c19c1; gate 17014 passed, build and hassfest clean). Release run 53164029352 is the proof this task waits for; it stops at the pypi approval, which is the maintainer's (send the link and a push notification when it waits). Then: gh release view v1.2.0b2 --json isPrerelease, make pin-check, the State line in tmp/replies.md, tell the gerd download session it is released. The local branch backup/before-squash-2027-01-01 may go once the release is out. Uncommitted: this note.

2027-01-01 17:46 CET: run 53164029352 was cancelled before it published, so it proves the build only; the proof is the next run of release.yml.

2027-01-01 18:12 CET: the run that proves it is 53170884608 (1.2.0b2).

2027-01-01 18:29 CET: release run 53170884608 published 1.2.0b2 with every pinned action, all three jobs green. Proven; archived.
<!-- SECTION:NOTES:END -->
