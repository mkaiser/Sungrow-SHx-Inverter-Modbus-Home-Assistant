---
id: T-368
title: Pin GitHub's actions
status: Ready
assignee: []
created_date: '2027-01-01T03:16:27Z'
updated_date: '2027-01-01T08:58:37Z'
field_updated_at:
  content: '2027-01-01T08:58:37.193Z'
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
<!-- SECTION:NOTES:END -->
