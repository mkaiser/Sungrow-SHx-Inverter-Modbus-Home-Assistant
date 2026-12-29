---
id: T-048
title: HACS catalog submission
status: Done
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-29T13:36:42Z'
field_updated_at:
  status: '2026-12-29T13:36:42.302Z'
  assignee: '2026-12-22T13:59:28.230Z'
  content: '2026-12-29T13:36:42.302Z'
labels:
  - release
  - person
  - upstream
milestone: m-3
dependencies: []
priority: medium
ordinal: 4000
workflow_history:
  - at: '2026-12-22T13:45:10Z'
    from: Ready
    status: WIP
  - at: '2026-12-29T13:36:42Z'
    from: Event
    status: Done
requires:
  - "event: hacs/default#17023 merged"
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

2026-12-22 18:32 CET status: hacs/default PR #17012 (title opened with full URL) and #17023 (title cut at 72 chars by GitHub: '…Home-Assist…', '…ant]' moved into body; Links section missing) both got no 'New default repository' label, so 'Require Pull Request labels' fails and Preflight skips every check. #17012 closed, #17023 open. Not the title alone: since 2026-12-14 hacs-bot leaves ~1 in 4 new-repository PRs unlabelled (62 of 242; e.g. #16908 #16951 #16982 #17022), at every title length; no issue reported in hacs/default. Next: maintainer fixes #17023's title/body and decides whether to post the drafted hacs/default issue (draft in the session's reply; not yet in tmp/replies.md). Owed (doc, not written by a save): doc/maintainer_setup.md Marketplace section — exact title 'Adds new integration [owner/repo]' at opening, GitHub's 72-char cut of a pre-filled title, gh pr create --title avoids it, an unlabelled PR runs no checks. Uncommitted files: none.

2026-12-22 21:10 CET status: correction — nothing broke on 2026-12-14. Over 2026-12-01..22 hacs-bot labels ~70% of well-formed 'Adds new' PRs within seconds and never the rest (975 bot vs 440 missed); frenck backfills by hand in batches (12-11: 32, 12-14: 78, 12-18: 61; last batch 12-18 03:37 UTC reached PRs opened up to 12-14). Malformed titles: 0 of 3 labelled by the bot (both ours among them). Next: maintainer fixes #17023's title and removes '…ant]' from its body, then waits for the next hand batch (no third PR); issue draft for hacs/default is in tmp/replies.md (gitignored), not posted. Analysis scripts/data in /tmp/hacs/ (scratch). Owed: doc/maintainer_setup.md Marketplace note as in the previous entry. Uncommitted files: none tracked.

2026-12-22 22:00 CET status: #17023 title fixed to 'Adds new integration [mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant]', stray '…ant]' and the outdated FYI sentence removed from its body. hacs-bot source (hacs/bot, src/plugins/pull_request.opened.default.ts) never reads the title: on opened/synchronize/ready_for_review it checks branch, maintainer edits, one file, 6 ticked boxes, 3 repo links, case; then labels and sets the title itself; failures get a REQUEST_CHANGES review. #17023 passes all checks, so the handler never ran (possible: index.ts 403s requests whose cf.asOrganization differs, or an exception). Late bot labels coincide with ready_for_review/push: draft→ready re-runs it; reopened/edited are not handled. Next: maintainer decides whether I toggle #17023 draft→ready; issue draft for hacs/bot in tmp/replies.md (not posted). Owed: doc/maintainer_setup.md Marketplace note — the bot sets the title and label itself; if no label and no review, convert to draft and back. Uncommitted files: none tracked.

2026-12-22 23:35 CET status: #17023 toggled draft→ready at 23:21; hacs-bot labelled it, posted the review-queue comment, and all checks passed (Hassfest, HACS action, Owner, Releases, Core domain conflict, Existing/Removed repository). Waiting for a HACS maintainer to review and merge. Bot misses analysed: independent ~31% coin flip, no PR property predicts it; likely cause hacs/bot index.ts 403 on cf.asOrganization while GitHub's hooks ranges now include 9.234.x/28 blocks (Microsoft AS8075). Issue draft for hacs/bot in tmp/replies.md (gitignored), not posted. Dropped: the doc/maintainer_setup.md note owed in earlier entries — the maintainer decided the bot's behaviour doesn't belong in this repository. Uncommitted files: none tracked.

2026-12-23 11:05 CET close: requires moved from #17012 (closed) to hacs/default#17023 (labelled, checks green, in HACS's review queue). Next: wait for the merge; the hacs/bot issue draft in tmp/replies.md is the maintainer's to post. Nothing owed in this repository. Uncommitted: none.

2026-12-29 09:50 CET: hacs/default#17023 has no conflict and all 14 checks pass; GitHub's blocked merge button only means that a HACS reviewer's approval is missing. 353 older requests for new repositories are open; about 39 a day were merged in the last 30 days, not strictly in order. Nothing to do; no comment and no rebase there, the HACS bot asks for neither.

2026-12-29 14:37 CET: hacs/default#17023 was approved and merged at 11:12 CET, and the catalog lists this repository with v1.0.12. On a fresh Home Assistant 2026.12.3 without a GitHub account the integration was found by search, installed and set up. The reviewer's request is done: README.md and doc/installing.md lead with the search, Add from link is the fallback; the install skill, llms.txt, the maintainer and development docs and the testbed follow.
<!-- SECTION:NOTES:END -->
