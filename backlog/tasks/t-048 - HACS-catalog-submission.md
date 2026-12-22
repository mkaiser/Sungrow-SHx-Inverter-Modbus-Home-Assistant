---
id: T-048
title: HACS catalog submission
status: Event
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-22T13:59:28Z'
field_updated_at:
  status: '2026-12-22T13:45:10.055Z'
  assignee: '2026-12-22T13:59:28.230Z'
  content: '2026-12-22T13:59:28.230Z'
labels:
  - release
  - person
  - upstream
milestone: m-3
dependencies: []
requires:
  - "event: hacs/default#17012 merged"
priority: medium
ordinal: 4000
workflow_history:
  - at: '2026-12-22T13:45:10Z'
    from: Ready
    status: WIP
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Submit to the HACS catalog.

*Needs*: "(preview)" dropped from the name on `main`, and one full release.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-22 CET: both needs met: "(preview)" is off the name on main and v1.0.0 is a full release.

2026-12-22 CET: deferred by the maintainer.

2026-12-22 CET: going ahead with the maintainer. Draft ready: the entry goes between mkaaaaaay/mowbite-ha and mkappsch/ha-precipitation-watch in hacs/default's integration file (sorted case-insensitively); PR title 'Adds new integration [mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant]', body in /tmp/hacs-pr.md: release v1.0.0, HACS job 157655132535 and hassfest job 157655132384 of run 51060457018 (both done before the release was published). Next, with the maintainer's yes: fork hacs/default to their account, commit the entry with the noreply identity, push to the fork; the maintainer opens the PR.

2026-12-22 CET: with the maintainer's yes: forked hacs/default to mkaiser/default and pushed branch add-sungrow-modbus (8ae9f25, one line, noreply identity; the file stays sorted, 6691 entries, no duplicate). Left: the maintainer opens the PR (title and /tmp/hacs-pr.md body as drafted); then it waits in hacs/default's queue.

2026-12-22 CET: the maintainer opened https://github.com/hacs/default/pull/17012 (branch mkaiser:add-sungrow-modbus, template marker in the body). Passed: Preflight, Editable PR, JQ, JSON schema, Sorted. Failed: Require Pull Request labels (no label yet; their labeller or a maintainer sets New default repository, which starts the skipped repository checks: Owner, Releases, HACS action, Hassfest, Core domain conflict). Proposed to the maintainer: the title as [owner/repo], not the full URL, as every labelled PR has. Waits for the merge; then check the integration in the Marketplace's catalog and drop the Add-from-link step from README.md and doc/installing.md.
<!-- SECTION:NOTES:END -->
