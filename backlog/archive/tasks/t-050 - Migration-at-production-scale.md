---
id: T-050
title: Migration at production scale
status: Done
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-20T15:06:46Z'
field_updated_at:
  content: '2026-12-20T15:06:46.231Z'
  status: '2026-12-20T15:06:46.231Z'
labels:
  - migration
  - agent-live
  - legacy-ids
milestone: m-3
dependencies: []
priority: high
ordinal: 6000
workflow_history:
  - at: '2026-12-20T15:06:46Z'
    from: Hands
    status: Done
requires:
  - "hands: a copy of the maintainer's instance files, or an IPv4 route to it"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Verify the migration against the production database at real scale, or decide to go without.

*Needs*: a copy of the maintainer's instance files, or an IPv4 route to it.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-20 CET: the maintainer's Home Assistant is reachable from the devcontainer, read only. Next: the maintainer's OK to copy its files for a local test.

2026-12-20 CET: feasibility checked, nothing copied. Both houses work as local copies in .testdata/ against the simulator: the maintainer's (YAML package and a fresh entry side by side: remove the YAML, switch the ids) and gerd's backup of 2026-11-20, from before the integration was set up (first-time migration; no tunnel needed). Gerd's live instance has already migrated, so it cannot be the test. Needs: MariaDB 11.8 locally (Debian has 10.11), only the recorder, registry, energy and Sungrow parts started, a simulator carrying the last counter values and, locally only, the matching serial. Next: the maintainer's go to copy.

2026-12-20 CET: the maintainer gave the go for both copies. Their database export (complete, gzip tested) and the needed files are in .testdata/t050/mine/; build, seed and database scripts and the block that refuses every connection but loopback (pylib/sitecustomize.py, tested) are in .testdata/t050/. Stopped: the Windows drive holding the repository is full (under 1 GB free), so the databases cannot be unpacked; the test itself has not run. Next: 15 GB free there, then MariaDB 11.8.9 (archive.mariadb.org, bintar), import, python3 build.py mine, seed.py, the switch, the comparison; then gerd's backup from tmp/gerd-backup-ha. seed.py and build.py have not been run yet. Delete .testdata/t050 afterwards.

2026-12-20 15:47 CET: both houses run as local copies in /tmp/t050 (link into the session scratchpad; MariaDB 11.8.9 per house by dbup.sh, simulator and Home Assistant by up.sh mine|gerd, loopback only). Done: the switch to the YAML package's ids (mine, flow.py) and the first setup (gerd, flow.py); every old statistics row unchanged (check.py). Found T-220 (Purged history ids). Running: the wait for the 15:00 hour's statistics of both. Next: python3 repair.py (gerd's restarted sums and the Repairs fix), restart mine with the fixed code, python3 back.py (device-scoped ids) and flow.py mine again, no 'Cannot rename statistic_id' in mine/hass.log; then stop the programs by mine|gerd/*.pid and delete /tmp/t050, its scratchpad folder and .testdata/t050. Owed in doc/development.md: a hass started with --skip-pip and without hass_frontend falls into recovery mode, which loads no custom integration ('Cannot find integration').

2026-12-20 CET: verified on local copies of both houses: the first setup after a long gap, the Repairs fix for the restarted sums, the switch to the YAML package's ids and back. No older statistics row missing or changed, lifetime sums continuous, the Energy dashboard's sensors kept. Found and fixed T-220 (Purged history ids). The finding is in the wiki (adopting the legacy entity ids); the recovery-mode trap is in doc/development.md, Pitfalls. The copies are deleted.
<!-- SECTION:NOTES:END -->
