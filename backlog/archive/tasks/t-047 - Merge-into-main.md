---
id: T-047
title: Merge into main
status: Ready
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-22T12:50:34Z'
field_updated_at:
  content: '2026-12-22T12:50:34.949Z'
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

2026-12-22 11:20 CET (save): the maintainer kept the older university and contributor addresses in the history (no full rewrite). Added and committed 5defbe7: scripts/dev/check_commit_email.sh from .githooks/pre-commit and pre-push refuses a non-noreply commit address. Not pushed yet (with b9ee915, 01ba9b1, d8f5ae2). Branch work (a)-(f) above waits for the maintainer's go.

2026-12-22 12:25 CET (save): steps (b)-(e) done, nothing pushed. Branch `release-main` (worktree .claude/worktrees/release-main) = the new main: "(preview)" and the preview_release repair gone, links on main, doc/installing_a_preview.md -> doc/installing.md with "Coming from the preview channel", main's history merged in with `-s ours` (tree unchanged; 48709eb an ancestor). #807 and #804 need nothing: 5214 declares 0x7FFFFFFF, daily_consumed_energy is a SungrowDailyTotalSensor with last_reset. Branch `preview-handover` (worktree .claude/worktrees/preview-handover) = release-main + 0921c49, the handover repair of T-052 (Preview users handover) keeping the "(preview)" name: on merge day it goes to proper-ha-integration (the mirror publishes it once), release-main to main. No 0.1.89 needed. On proper-ha-integration: d33dd95 and 846ef06 fix 5defbe7 (Every script row, executable bit; core.fileMode is false here, so commit a mode with GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.fileMode GIT_CONFIG_VALUE_0=true). The first stable release is 1.0.0: release.yml marks every 0.x a pre-release. Running: make check on release-main (log /tmp/release-main-check.log); next make check on preview-handover. Merge day: merge proper-ha-integration forward into both branches first. Owed: doc-002's tag name (yaml-package-2026-12-21) and the release-main/preview-handover procedure; a screenshot of Add integration without "(preview)".

2026-12-22 12:55 CET (save): merge day under way, with the maintainer's go. Done: main renamed to archive/2026-legacy (header links fixed, 218855e; tagged yaml-package-2026-12-21); release-main pushed as main (9103244) and made the default branch; preview-handover pushed to proper-ha-integration (002a2a5, the handover repair). T-247 (Screenshots without preview) created, uncommitted in this tree. T-156 (Upstream description and topics) done by the maintainer: archive it. Running: CI on main and proper-ha-integration; hassfest in .claude/worktrees/release-main (log /tmp/hassfest.log). Uncommitted in release-main: version 1.0.0 (make version; make check green, 13876 passed). Next: commit "Release 1.0.0", tag v1.0.0 with the note in /tmp/release-1.0.0-notes.md once the maintainer approves it, push with their yes; then the mirror's sync for 002a2a5, archive the mirror, switch this checkout to main (git branch -f main origin/main; it is on the old proper-ha-integration) and reinstall the library editable from here (make version left it pointing at the release-main worktree).

2026-12-22 13:22 CET (save): CI green on main 9103244 and proper-ha-integration 002a2a5; hassfest 0 invalid; the mirror synced 002a2a5 (handover repair live for preview users). On release-main, not pushed: b32c919 (README: the comparison table under Switching from the YAML package, as the maintainer asked) and 64b407f (Release 1.0.0; make check 13876 passed, wheel check passed). Waiting on the maintainer's yes for the note (/tmp/release-1.0.0-notes.md) and the push: then git tag -a v1.0.0 -F the note on 64b407f, git push --follow-tags origin release-main:main, watch release.yml, make pin-check. Afterwards: archive the mirror (after a few days, proposed), switch this checkout to main, reinstall the library editable from here, commit T-247 (Screenshots without preview), archive T-156 (Upstream description and topics).

2026-12-22 13:45 CET: done. main is the integration (default branch), archive/2026-legacy the YAML package (tag yaml-package-2026-12-21), proper-ha-integration ends at 002a2a5 (the handover repair, synced to the mirror); v1.0.0 released. This checkout is on main.
<!-- SECTION:NOTES:END -->
