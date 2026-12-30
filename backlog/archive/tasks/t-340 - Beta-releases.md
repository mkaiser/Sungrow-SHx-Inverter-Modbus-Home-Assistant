---
id: T-340
title: Beta releases
status: Done
assignee: []
created_date: '2026-12-29T15:10:04Z'
updated_date: '2026-12-30T07:54:11Z'
field_updated_at:
  status: '2026-12-29T15:13:15.733Z'
  content: '2026-12-30T07:54:11.490Z'
labels:
  - release
  - agent
milestone: m-3
dependencies: []
priority: medium
ordinal: 191000
workflow_history:
  - at: '2026-12-29T15:10:05Z'
    status: Ready
  - at: '2026-12-29T15:13:15Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Pre-releases (tag vX.Y.ZbN) already work in release.yml and reach only Marketplace users who switched on the repository's Pre-release switch. The release skill has no beta step and testers have no instructions.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-29 16:10 CET: the switch is the Marketplace's Pre-release entity (switch.py RepositoryPreReleaseSwitchEntity, translation key pre-release, EntityCategory.CONFIG, disabled by default), on the Marketplace device named by hacs.json, Sungrow Modbus: Settings > Devices & services > Marketplace > Sungrow Modbus > +1 disabled entity > Pre-release > Enabled, then on. Searching Entities finds nothing while it is disabled. Owed: a beta step in .agents/skills/release/SKILL.md (bN tag via sync_version.py --set X.Y.ZbN, no announcement), these tester steps in doc/maintainer_setup.md (it says only an entity disabled by default). Maintainer not yet asked to go.

2026-12-29 16:35 CET: done. Release skill has a beta section; doc/installing.md *Testing a pre-release* holds the tester steps; doc/maintainer_setup.md section 1 says a beta is tagged on main (release.yml refuses a tag off main, so a beta branch does not work) and that main's diagnosis launchers then pin the beta until the next version commit. The Marketplace switch's location is read from core's source, not yet seen on a live install.

2026-12-29 16:40 CET: first beta 1.0.13b1 under way at the maintainer's ask: version set and built (uncommitted: pyproject.toml, manifest.json, the four diagnosis script headers); make check running (log /tmp/cyc/check2.log). Next: commit 'Beta 1.0.13b1', tag v1.0.13b1 with /tmp/cyc/tag-1.0.13b1.txt, then ask before the push (19+ commits incl. other sessions').

2026-12-29 17:09 CET: gate green (15749 passed), hassfest clean; Beta 1.0.13b1 committed d4fa1dc, tag v1.0.13b1 on it (local, unpushed), notes 97529f2. Waiting for the maintainer's go to push (git push --follow-tags origin main, 17 commits incl. other sessions'); then the pypi approval link (gh run list -w release.yml -L 1 --json url -q '.[0].url').

2026-12-29 17:39 CET: pushed (main 5e1a3ff, tag v1.0.13b1); release run 52563445151 built and verified, waiting for the maintainer's pypi approval (https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/actions/runs/52563445151). Then: gh run watch 52563445151 --exit-status, make pin-check, gh release view v1.0.13b1 --json isPrerelease. check-github skill now asks for the full comment link under each draft (d632bbc).

2026-12-29 18:36 CET: 1.0.13b1 installed at bar12 (18:19) and gerd (18:23) at the maintainer's ask, over the tunnels (now down): Pre-release switch enabled and on, update.install with version v1.0.13b1 (the entity kept offering v1.0.12 otherwise), restart; every entry loaded, no id lost or changed. Raw note .wiki/raw/sites-beta-install-2026-12-29.md + summary page, index, log: uncommitted. Owed: doc/installing.md *Testing a pre-release* should say the version may have to be picked by hand. Open question to the maintainer: clock check (#22 of devices-wanted) at bar12 (P023) and gerd (P022).

2026-12-29 22:35 CET: committed 525206d (architecture.md: the clock check's default-off reason, no longer 'never watched') and the beta-install notes; both unpushed, waiting for the maintainer's go. Maintainer guided by hand through the clock check (#22) at bar12 and gerd; their diagnostics JSON to be ingested when handed over. Still owed: doc/installing.md, the version may have to be picked by hand.

2026-12-30 09:00 CET: the owed tester step is in doc/installing.md (Include pre-releases, then Refresh information); the install at bar12 and gerd skipped Refresh information, which is why the version had to be picked by hand there. Archived.
<!-- SECTION:NOTES:END -->
