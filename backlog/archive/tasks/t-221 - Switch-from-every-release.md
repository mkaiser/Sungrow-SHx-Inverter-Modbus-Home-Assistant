---
id: T-221
title: Switch from every release
status: Done
assignee:
  - '@t050-session'
created_date: '2026-12-20T15:29:01Z'
updated_date: '2026-12-20T16:05:43Z'
field_updated_at:
  status: '2026-12-20T16:05:43.989Z'
  assignee: '2026-12-20T15:31:38.516Z'
  content: '2026-12-20T16:05:43.989Z'
labels:
  - migration
  - agent
  - legacy-ids
milestone: m-3
dependencies: []
priority: high
ordinal: 90000
workflow_history:
  - at: '2026-12-20T15:29:01Z'
    status: Ready
  - at: '2026-12-20T15:31:38Z'
    from: Ready
    status: WIP
  - at: '2026-12-20T16:05:43Z'
    from: WIP
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Make the move to the YAML package's ids work from every state a user can be in: the YAML package, an entry made by any published preview, and the current version.

The switch moves an entity only where its id is the one Home Assistant would give it today (`_automatic_id`, `custom_components/sungrow_modbus/migration.py`). An update changes names and leaves ids, so an entry made by an earlier release keeps ids built from earlier names, and those are taken for ids the owner chose: battery counters, PV power, the limits and others stay behind, without a word. T-220 (Purged history ids) closed with a note that one sensor is affected; that is wrong.

Done when:
1. the ids each published release gave are recorded by running that release, and a test moves each of those states to the YAML package's ids;
2. a renamed entity cannot be released without its earlier name staying known;
3. what the switch leaves alone is named on its page;
4. an entity the YAML package had enabled is enabled when it takes the package's id.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-20 CET: the maintainer's go. Each published release is run from its own archive (/tmp/rel/one.sh <tag>, output /tmp/rel/out) to record the ids it gave. Next: former names known to the switch, kept entities named on the page, the test over every release.

2026-12-20 16:48 CET: implemented, uncommitted. The switch reads every name shipped (shipped_names.py, written by the generator target shipped), names what it keeps, enables what the YAML package had on, and no longer removes another integration's registry entry. tests/test_entity_id_releases.py covers all 80 releases: 37 of its 64 tests fail on the old code, all pass on the new. Running: make check, log /tmp/rel/gate.log (last line: gate exit N). Uncommitted: custom_components/sungrow_modbus/ (migration.py, options_flow_ids.py, shipped_names.py, strings.json, translations/), scripts/generate/descriptions.py, scripts/generate/tables/german_texts.json, tests/test_entity_id_releases.py, tests/data/released_entity_ids.json, doc/integration_migration.md, doc/development.md, doc/text_translation_review.md, AGENTS.md, the wiki page and its log, the T-220 (Purged history ids) note, this task. Next: gate green, commit (no push), archive this task, delete /tmp/rel.

2026-12-20 17:10 CET: done. make check: 13106 passed, 1 failed (CI did not name the new generator target); added to validate.yml, then make quick and the affected tests passed; the full gate was not repeated. Users get it with the next release.
<!-- SECTION:NOTES:END -->
