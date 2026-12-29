---
id: T-273
title: Usage statistics
status: Done
assignee: []
created_date: '2026-12-27T10:22:12Z'
updated_date: '2026-12-29T13:36:42Z'
field_updated_at:
  status: '2026-12-29T13:36:42.726Z'
  content: '2026-12-29T13:36:42.726Z'
labels:
  - tooling
  - agent
  - privacy
milestone: m-4
dependencies: []
priority: low
ordinal: 129000
workflow_history:
  - at: '2026-12-27T10:22:14Z'
    status: Ready
  - at: '2026-12-28T23:58:27Z'
    from: Ready
    status: Verify
  - at: '2026-12-29T13:05:16Z'
    from: Verify
    status: Ready
  - at: '2026-12-29T13:36:42Z'
    from: Ready
    status: Done
    checked: {ac: [2, 3]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Collect public usage numbers for the integration into a tracked history, without any telemetry from users' installations.

Sources (checked 2026-12-27):
- PyPI `sungrow-modbus` via pypistats.org's API (/api/packages/sungrow-modbus/recent and /overall): counts installs plus updates plus CI and mirrors, a proxy, not users.
- Home Assistant analytics, analytics.home-assistant.io/custom_integrations.json: opt-in installs by domain and version. `sungrow_modbus` is NOT in it: the site counts only custom integrations listed in home-assistant/brands (custom_integrations/<domain>); the PR removing that gate (home-assistant/analytics.home-assistant.io#1091) was closed unmerged. A brands PR is no way in any more: since Home Assistant 2026.3 home-assistant/brands takes no new custom integration (its README; such PRs of December 2026 were closed), and the integration ships its images in its own `brand/` folder already. The analytics worker counts a domain that is in brands or in the HACS default list (worker/src/handlers/schedule.ts, read 2026-12-27; https://data-v2.hacs.xyz/integration/data.json), so `sungrow_modbus` is counted once the maintainer's PR hacs/default#17023 (open since 2026-12-22) is merged: nothing else to do. Checked 2026-12-27: not in the HACS data yet, not in custom_integrations.json.
- GitHub traffic API (views, clones): 14 days only, needs a token with push access, so it must be sampled regularly.
- GitHub release download counts: useless, releases carry no assets and HACS fetches the source zip, which is not counted.

Which devices are used stays with the opt-in diagnoses (doc/compatibility.md, devices-wanted coverage); no telemetry from the integration (see the session's answer: an opt-in reporter is a separate decision).
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Each release carries the integration as a zip that the Marketplace and HACS install, so GitHub counts its downloads
- [x] #2 README shows the number (a badge), once a release has one
- [x] #3 No data from users' installations beyond what Home Assistant's own opt-in analytics publishes
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-27: created. sungrow_modbus is not in analytics.home-assistant.io/custom_integrations.json (checked: 7977 domains, none ours); PR #1091 there closed unmerged, so a home-assistant/brands entry is the way in (maintainer posts it). PyPI recent: 412/day, 3231/week, 7175/month. Next: the Action and the data file. Nothing uncommitted.

2026-12-27 23:0x CET: T-274 (Opt-in device reporter) was decided as not built (doc/architecture.md, Decisions) and archived. Installation counts come from Home Assistant's analytics after hacs/default#17023 is merged; then add analytics.home-assistant.io/custom_integrations.json to the sampled sources.

2026-12-29 00:26 CET: asked the maintainer: may a scheduled GitHub Action commit the numbers to this repository (recommended: weekly, to a branch of its own)? Next: their answer, then the Action.

2026-12-29 00:46 CET: a simpler way, proposed to the maintainer: attach a zip of custom_components/sungrow_modbus to each release and set `zip_release` with `filename` in hacs.json. GitHub then counts the downloads per release and keeps the count, so no job, commit or token is needed for it. HACS documents the setting; Home Assistant's Marketplace honours it (components/marketplace/repositories/base.py, `should_try_releases` and `download_zip_files`, read in 2026.12.3), not tried. Counts installs plus updates, from the next release on. To check first: an older version chosen after the change, whose release has no zip. Next: their answer.

2026-12-29 01:00 CET: the maintainer chose the zip on the release; no scheduled job. Built: release.yml zips `HEAD:custom_components/sungrow_modbus`, hands it on as its own artifact and attaches it; hacs.json names it; tests/test_release_zip.py; doc/maintainer_setup.md. Tried in a throwaway configuration with the Marketplace's own install code (2026.12.3) and only GitHub's download replaced: a fresh install, back to 1.0.11 (its source archive), an update from it, and a missing zip, which leaves the installed version in place. Not tried: a real release, and the update through the Marketplace's page. Next: after the next release, install it once on the testbed, read the count, then add the README badge.

2026-12-29 CET: the zip is committed, not pushed; full gate green. The trial script is tmp/zip-release/try.py (gitignored), run with .venv-marketplace's python.

2026-12-29 03:56 CET: 1.0.12, the first release with the zip, is prepared and waits for the maintainer's go: ec7b965 and b08033c are local, gate and hassfest green, the release note is tmp/release-1.0.12.txt (gitignored), no tag yet. On the go: git tag -a v1.0.12 -F tmp/release-1.0.12.txt b08033c, git push --follow-tags origin main, print the approval link, gh run watch, make pin-check. Then install it on the testbed and read the zip's count; the maintainer posts tmp/replies.md.

2026-12-29 08:26 CET: v1.0.12 is tagged and pushed with ec7b965 and b08033c; the release run 52470839452 passed its checks and is 'waiting ' (waiting = the maintainer's approval of the pypi environment, https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/actions/runs/52470839452). A background job of this session waits for its end and runs make pin-check. Local, not pushed: bb1ba6d (T-331 (GitHub news check)). Next: after the approval check the release has sungrow_modbus.zip, make pin-check, install it on the testbed, read the count; the maintainer posts tmp/replies.md. Open question to the maintainer: ingest the two diagnoses from #786 and split the SH5K-30's silent block (T-321 (K family silent block)).

2026-12-29 08:48 CET: 1.0.12 is the first release that carries sungrow_modbus.zip (1,091,995 bytes, on the GitHub release). Left: an install and an update through HACS from it, and the download count seen rising.

2026-12-29 09:38 CET: GitHub counts 28 downloads of 1.0.12's sungrow_modbus.zip one hour after the release, so the counter works. Left: an install and an update through HACS watched on a test system.

2026-12-29 09:50 CET: the install on the testbed is under way: it runs on :8126 and waits for the maintainer to connect GitHub with a device code (tmp/testbed_install.py, log tmp/testbed_install.log).

2026-12-29 10:26 CET: the device code ran out unapproved at 10:02, so nothing is installed on the testbed. It runs on :8126 until about 13:45 (scripts/dev/marketplace_testbed.sh under a 4 h timeout, log tmp/testbed.log). Next: when the maintainer is ready, run .venv-marketplace/bin/python tmp/testbed_install.py v1.0.12 and give them the code it prints (15 minutes); it then adds the repository and installs. After it: restart the testbed, see that the integration loads with the library from PyPI, then try an update from 1.0.11. The backlog commit 82f625d is local; the push was asked, not answered. Uncommitted: this note.

2026-12-29 10:56 CET: the maintainer asked whether the update can be tested on their own Home Assistant instead. Looked at read-only (/tmp/prod_read.py), nothing changed there; nothing read there belongs in this repository. Asked, not answered: refresh the repository in its Marketplace, install 1.0.12, restart, compare entity ids, totals and the log, settings back; the version before again if it fails. Needs their yes for that day. Uncommitted: this task's notes.

2026-12-29 14:05 CET: proven on a real installation, with the maintainer's yes: an update through Home Assistant's Marketplace from an older version without the zip to 1.0.12. The installed files are the tag's, byte for byte; Home Assistant came back, no entity id, unit or total changed. The Marketplace offered 1.0.12 only after its entry was refreshed by hand. The testbed is stopped; a first installation from the zip through the Marketplace's page is not watched. Left: criterion 2, the badge in README, with the maintainer's word on it.

2026-12-29 14:06 CET: owed, offered to the maintainer: doc/installing.md should say that the Marketplace looks for updates of a repository added by link only every 48 hours and only with GitHub connected (components/marketplace/base.py, 2026.12.3; doc/maintainer_setup.md has the interval), and that refreshing the repository there shows a release at once; and the download badge in README. 82f625d and dedaf1e are local, the push asked, not answered. Uncommitted: this note.

2026-12-29 14:37 CET: proven on a fresh Home Assistant 2026.12.3 (make marketplace ARGS=--reset, simulator as the inverter, no GitHub account): a first installation of 1.0.12 from the zip, and an update from 1.0.11 through the update entity. 278 entities before, 280 after, none gone, no unique id, unit or class changed, no total fell, an entity renamed by hand kept its name; the two new ones are the clock and its offset, disabled by default. Found: a version older than 1.0.12 cannot be the very first installation (the Marketplace looks for a zip it does not have); over an installed version it works. doc/maintainer_setup.md corrected. README has two badges, all releases and the latest one. doc/installing.md says when a release shows up: hours, through the catalog; Refresh information shows it at once, tried without GitHub.

<!-- SECTION:NOTES:END -->
