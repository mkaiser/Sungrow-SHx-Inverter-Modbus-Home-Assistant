---
id: T-368
title: Pin GitHub's actions
status: Decision
assignee: []
created_date: '2027-01-01T03:16:27Z'
labels:
  - release
  - agent
milestone: m-1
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
