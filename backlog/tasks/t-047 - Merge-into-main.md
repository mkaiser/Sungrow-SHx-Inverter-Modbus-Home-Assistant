---
id: T-047
title: Merge into main
status: Ready
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-22T09:52:18Z'
field_updated_at:
  content: '2026-12-22T09:52:18.414Z'
labels:
  - release
  - person
  - upstream
milestone: m-3
dependencies: []
priority: high
ordinal: 1000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Merge into `main`, after which `main` takes pull requests only, with CI as the gate.

Steps (the release plan, doc-002, has the detail):

1. Rename today's `main` to `archive/2026-legacy`, tag its final state, and point the two deep links in its `modbus_sungrow.yaml` header there. The comments-only `modbus_sungrow.yaml` for the new `main` is on this branch already.
2. Move the links naming `proper-ha-integration` to `main` (`git grep proper-ha-integration`: code, README, workflows, issue templates, the diagnosis issue, the preview mirror's sync, Renovate's base branch).
3. Merge.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-02: dependency on T-150 (New features section) removed: it is done and archived.

2026-12-10: the brand requirement removed: home-assistant/brands asks custom integrations to ship their images themselves, and custom_components/sungrow_modbus/brand/ does.

2026-12-18 CET (audit): T-068 (Legacy branch and pointer) merged in, as its first step comes before the merge; moving the links is a step, not an event; the migration at scale is settled first.

2026-12-21 CET: the blueprints of T-228 (Battery modes as blueprints) add links to move: `source_url` in custom_components/sungrow_modbus/blueprints/ and the import links in doc/scenes.md (`git grep proper-ha-integration` finds them, URL-encoded ones too). Blueprints people imported keep the old address, so the branch must stay readable or Home Assistant's re-import fails for them.

2026-12-22 10:52 CET (save): the maintainer wants the release now; T-228 (Battery modes as blueprints) runs in another session, T-234 (Wallbox address flipping) and T-235 (Slow forced charge) wait until after it. Done: main rewritten to drop a private commit address (310635c, the TestPyPI workflow, now 0430814; main d68f6cc -> 48709eb, force-pushed with the maintainer's OK, trees byte-identical; forks and GitHub's cache still hold the old commit). Found: main has 15 commits this branch lacks (YAML fixes #807 nan_value on 5214 and #804 last_reset on daily consumed energy, FUNDING, Renovate, testpypi), and after the rename there is no main to merge into: the new main is this branch pushed as main, with origin/main merged in first (keep this branch's files). Agreed next, nothing pushed until the maintainer's go: (a) the handover repair of T-052 (Preview users handover) naming the five steps, shipped in one last preview release; (b) drop '(preview)' from manifest.json and hacs.json and take out the preview_release notice; (c) move the 19 files naming proper-ha-integration to main, the branch staying readable for imported blueprints; (d) merge origin/main into this branch; (e) check whether #807/#804 need the integration's counterpart; (f) make check. Merge day (maintainer): rename main -> archive/2026-legacy right before pushing the new main (not earlier: raw links do not follow the redirect), fix the two header deep links there, tag yaml-package-2026-12-21 (doc-002 still says 2026-06-19: owed), then T-207 (First stable release); version number (0.2.0 or 1.0.0) is the maintainer's. Owed in doc-002: the divergence and the tag name. T-157 (Preview description and topics) is likely moot with the mirror archived.
<!-- SECTION:NOTES:END -->
