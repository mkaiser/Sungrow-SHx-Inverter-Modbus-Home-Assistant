---
id: T-111
title: Addresses in history
status: Blocked
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-02T12:37:26Z'
labels:
  - tooling
  - person
  - privacy
milestone: m-1
dependencies: []
ordinal: 11000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Should the other owners' addresses still in the history of `tests/`, `doc/` and `.claude/skills/` be rewritten out of it?
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-02: survey of history for the decision (all branches and tags, every private range; addresses compared locally, none written here).
- What is in history but no longer in the tree: 19 private host addresses in three /24 networks, about 29 commits, nearly all in `tests/` (plus one or two lines each in `doc/`, `device-diagnosis/`, an old plan).
- One /24 (8 addresses, 11 commits, tests and `doc/integration_plan.md`) is another owner's LAN: the two-inverter cluster fixture of the topology, proxy, connection and label tests, replaced in T-100 (Tests from the code review). Confirmed against the site notes kept outside the tree.
- One /24 (9 addresses) is the default home-router subnet three test sites and the maintainer share; four of them were moved to 192.0.2.0/24 in T-105 because they could not be traced to an invention. None matches the maintainer's own configuration; whose they are is not settled.
- The last (2 addresses) are textbook examples (the YAML package, a debug script), not a house's.
- Nothing in `.claude/skills/` history beyond the stand-ins T-105 set. No serial and no public address is involved.
- Reach: all of it is on the public `origin/proper-ha-integration` and inside every tag from v0.1.58 back; the repository has about 160 forks and 700 stars.
What a rewrite costs: `git filter-repo --replace-text` over every branch and tag, a force-push of `proper-ha-integration`, `main`, both `archive/*` and every tag (release tags then point at commits other than the ones released and published to PyPI); every clone and open branch must re-clone; forks and GitHub's cached commit views keep the old objects unless GitHub support purges them. So it removes the addresses from this repository's default views, not from the world.
Weighed against it: these are private-range LAN addresses, unreachable from outside the owner's router, with no name, serial or site beside them in the fixtures; the precedent is the maintainer's decision not to rewrite history for a wallbox serial prefix (wiki, serial anonymization).
Recommendation: do not rewrite; close as decided "history stays", record it beside the serial precedent on the wiki page, and, if the maintainer wants, tell the owner of the cluster site that their old LAN addresses remain in history. Open for the maintainer: rewrite or not; if not, whether to tell that owner.

2026-12-02: decided by the maintainer: no rewrite, and the cluster site's owner is not told. Recorded on the wiki page serial anonymization beside the serial precedent.
<!-- SECTION:NOTES:END -->
