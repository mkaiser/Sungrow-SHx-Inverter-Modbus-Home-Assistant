---
id: T-273
title: Usage statistics
status: Ready
assignee: []
created_date: '2026-12-27T10:22:12Z'
updated_date: '2026-12-27T22:02:49Z'
field_updated_at:
  content: '2026-12-27T22:02:49.431Z'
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
- [ ] #1 A scheduled GitHub Action samples the sources above and commits the history to a data file
- [ ] #2 README or a doc shows the current numbers (badge or table)
- [ ] #3 No data from users' installations beyond what Home Assistant's own opt-in analytics publishes
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-27: created. sungrow_modbus is not in analytics.home-assistant.io/custom_integrations.json (checked: 7977 domains, none ours); PR #1091 there closed unmerged, so a home-assistant/brands entry is the way in (maintainer posts it). PyPI recent: 412/day, 3231/week, 7175/month. Next: the Action and the data file. Nothing uncommitted.

2026-12-27 23:0x CET: T-274 (Opt-in device reporter) was decided as not built (doc/architecture.md, Decisions) and archived. Installation counts come from Home Assistant's analytics after hacs/default#17023 is merged; then add analytics.home-assistant.io/custom_integrations.json to the sampled sources.
<!-- SECTION:NOTES:END -->
