---
id: T-130
title: Method and tool updates
status: Recurring
assignee: []
created_date: '2026-11-30T15:53:00Z'
updated_date: '2026-12-18T15:48:00Z'
due_date: '2027-01-29'
labels:
  - tooling
  - agent
  - upstream
  - updates
  - recurring
milestone: m-5
dependencies: []
ordinal: 36000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Bring the method (a newer copier-agent-workflow tag) and the agent tooling (Backlog.md, copier, llmwiki, agent CLIs, editor extensions, the pinned hassfest and HACS actions) up to date, each tool checked to run here, every 6 weeks (skill copier-agent-workflow-update).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-02 17:05 CET: template v0.8.0 -> v0.8.5 (7abbb11; no conflicts, no manual step applies: no skeleton devcontainer, skill_dirs empty). Tool baseline, each runs here: uv 0.13.12, gh 2.106.0, copier 9.19.1, backlog 1.57.4, llmwiki v1.1.0 (= the .wiki/AGENTS.md Seed line, nothing to carry), Claude Code 2.1.334, node v22.23.5. Extensions: claude-code 2.1.334, ruff 2026.98.0, python 2026.10.0, pylance 2026.4.1, git-graph 1.30.0, yaml 2.0.0, pull-request-github 0.184.0, backlog-md 0.3.9. hassfest (9e9565e, master) and hacs/action (1ebf01c, main) pins are at their branch heads. No changelog reviewed for the tools: no earlier versions were noted, so this entry is the baseline. Next: due date.

2026-12-02 17:45 CET: wiki_lint after the update found two [index](../index.md) links (older pages) that llmwiki counts as broken while tests/test_wiki.py passed them; fixed and the test holds llmwiki's rule now (1beb31e). Nothing uncommitted from this run. Next: due date.

2026-12-02 18:15 CET: proposed upstream change to copier-agent-workflow-review-code's SKILL.md, step 2, for the maintainer to make there (the file is not patched here): split 'duplicates' into its own bullet, 'repetition: code that does the same thing with small variations, here or in another unit (git grep for its distinctive lines), becomes one function, or one table the variations are rows of; leave it when the copies are expected to diverge'; and end the test bullet with 'that fails with the fix reverted'. The project's own checklist items went into backlog/recurring/review-code.md (b328436).

2026-12-03 08:20 CET: template v0.8.5 -> v0.10.0 (b7fa273; no conflicts). Manual steps: gate's backlog-check runs precommit.sh --all with the CLI, check.py --staged in CI; the SUMMARY pitfall in doc/development.md removed; mermaid extension added, Cline left out; .gitattributes and renormalize already fine; no bare task refs; no ONE-SHOT checker here. Tools, each runs here: uv 0.13.12, gh 2.106.0, copier 9.19.1, backlog 1.57.4, llmwiki v1.1.0 (Seed line current), node v22.23.5 unchanged; Claude Code 2.1.334 -> 2.1.335 (changelog: nothing the project relies on). Extensions unchanged. hassfest and hacs/action pins still at their branch heads. anthropics/claude-code#31005 still open. Next: due date.

2026-12-06 01:59 CET: template v0.10.0 -> v0.16.5 (5851911; no conflicts). Manual steps: statuses Blocked -> the seven waiting statuses in config.yml; every requires: entry prefixed with its kind (53 tasks: Hands 25, Dependency 8, Decision 6, Event 5, Go 4, On-demand 3, Upstream-release 2); milestone Blocker deleted, its 32 tasks to Future in their order, T-003 (Finish wallbox control) to Decision; remove_when_forms: []; guard registered in .claude/settings.json, exec bits staged; ruff now excludes .agents/guards (upstream's line length); v0.13 playwright step already met (setup.sh: playwright install --with-deps). T-040 (Wallbox unit identity)'s 'the masking publishing a stand-in per masked block' is marked event: but is repo work, a task candidate. Tools, each runs here: uv 0.13.12 -> 0.13.13, gh 2.106.0 -> 2.106.1, Claude Code 2.1.335 -> 2.1.337 (changelogs: nothing the project relies on); copier 9.19.1, backlog 1.57.4, llmwiki v1.1.0 (llmwiki-mcp; Seed line current), node v22.23.5 unchanged. Extensions unchanged. hassfest and hacs/action pins at their branch heads. anthropics/claude-code#31005 still open. Next: due date.

2026-12-06 02:58 CET: proposed upstream change to copier-agent-workflow-update's SKILL.md, step 5, for the maintainer to make there: stage copier's changes (git add -A) before the gate in the temporary worktree. A file copier deleted stays in the index until then, and a test that reads git ls-files (here tests/test_one_rule_one_home.py) failed on the missing file although the update was fine. Also: the first commit there is refused until setup.sh runs once more after git add, because core.fileMode=false drops the exec bits of new files on add; the skill could say to run setup.sh after staging.

2026-12-06 11:25 CET: both proposals in this log (review-code repetition and reverted-fix test, 2026-12-02; update skill staging before the gate and the blocked fast-forward, today) are published upstream as copier-agent-workflow v0.16.7 (daf653c), on top of the maintainer's v0.16.6. This project is on v0.16.5: the next run takes v0.16.6 and v0.16.7.

2026-12-06 11:55 CET: template v0.16.5 -> v0.16.7 (no conflicts). Manual: AGENTS.md's section on the template-owned files removed, as AGENTS.workflow.md's header now says it (the maintainer-maintains-upstream fact kept in the opening paragraph); attribution was already empty (815898e), so mcp.py left .claude/settings.json alone; no REMOVE-WHEN forms or auto-memory line to drop. The gate passed first time with the new staging step. Tools unchanged since this morning: uv 0.13.13, gh 2.106.1, copier 9.19.1, backlog 1.57.4, llmwiki v1.1.0, Claude Code 2.1.337, node v22.23.5. sessionCost.py breakdown: about 44.5k tokens before the first word; the claude-artifacts MCP (about 6.2k), 13 anthropic-skills (about 3.6k) and the Claude Docs connector are candidates to hide, the maintainer's call. Next: due date.

2026-12-06 21:40 CET: Artifacts, the claude.ai connectors and the 13 anthropic-skills hidden in .claude/settings.json (8c0ecb2): a headless start went from 40.5k to 27.6k tokens. Upstream ships no such setting, by design (which parts a project can do without differs); proposed and published instead as copier-agent-workflow v0.16.10 (706de15), on top of the maintainer's v0.16.8 and v0.16.9 (prompt-cache keep-alive): the update skill's new part 4 *Session cost*, and `sessionCost.py overrides`, which found all 13 keys valid here. Template v0.16.7 -> v0.16.10 (no conflicts): the keep-alive hook is registered in .claude/settings.json; setup.sh wrote its auto mode rule to the user's ~/.claude/settings.json; this project had no keep-alive hook of its own to delete. Tools unchanged. Session cost from now on: 27.6k tokens headless (the baseline for part 4).

2026-12-10 13:00 CET: template v0.16.10 -> v0.17.3 (no conflicts). Manual steps: status Built -> Verify (config.yml, 14 tasks), each Verify task names the run it waits for; T-153 (Preview README badge) and T-154 (Stop futile dongle retries) archived, both proven; AGENTS.md trimmed as the skeleton asks. The template's managed devcontainer is not taken: the maintainer keeps this project's own, on Microsoft's Python image (devcontainer: false, own_devcontainer: true). Tools, each runs here: Claude Code 2.1.337 -> 2.1.341 (changelog 2.1.339 to 2.1.341: nothing that needs a change here; auto mode no longer refuses actions a hook changed, accept-edits mode asks before every mv); uv 0.13.13, gh 2.106.1, copier 9.19.1, backlog 1.57.4, llmwiki v1.1.0 (Seed line current), node v22.23.5 unchanged. Extensions: python 2026.10.0 -> 2026.14.0, pull-request-github 0.184.0 -> 0.186.0, the rest unchanged; changelogs of the two not read. hassfest and hacs/action pins at their branch heads. anthropics/claude-code#31005 still open. Session cost: 31.7k to 31.9k tokens at the first call of the last three sessions, 44k to 45k before Artifacts, connectors and skills were hidden; the 13 skillOverrides all name a skill. Next: due date.
2026-12-18 13:55 CET: template v0.17.3 -> v0.29.4 (6d09b91; no conflicts). Answers: vcs git (new), agents + opencode, kilo (the maintainer's choice): opencode.json, .kilo/kilo.json and both guard plugins committed; their data and config mounts and the Kilo extension carried into the own devcontainer by hand (rebuild needed). Manual steps: priority on all 70 open tasks outside Recurring (13 high, 44 medium, 13 low; the maintainer reviews them); commits through .agents/tools/commit.py, tests/test_one_rule_one_home.py marks the Git rule by commit.py's command line; loose objects packed twice, 12444 left (unreachable, gc's to prune). Mainline once, as v0.19.0 asks (c10a391): every answer kept, no template file diverges, no stale file; the pre-commit hook runs precommit.sh beside make quick (47 s, a lint failure still refuses), its --no-verify hint gone from it and doc/development.md; m-4's text names the waiting statuses. Tools, each runs here: uv 0.13.13 -> 0.14.0 (content-addressed cache, system certs on Windows/macOS: nothing breaks), gh 2.106.1 -> 2.108.0, Claude Code 2.1.341 -> 2.1.352 (nothing that needs a change), OpenCode 2.6.4 and Kilo 7.9.0 new, poppler 22.12.0 and PyMuPDF 2.3 new; copier 9.19.1, backlog 1.57.4, llmwiki v1.1.0 (Seed line current), node v22.23.5 unchanged. Extensions: ruff 2026.98.0 -> 2026.102.0, pull-request-github 0.186.0 -> 0.188.0, backlog-md 0.3.9 -> 0.4.0, mermaid 1.32.1; changelogs not read. hassfest and hacs/action pins at their branch heads. anthropics/claude-code#31005 still open. Session cost: 33.4k tokens at first call (32k before; the five new method skills); 'other' skills about 5.9k, candidates to hide proposed to the maintainer. Next: due date.

2026-12-18 16:05 CET (save): everything of this session is committed (6d09b91..the T-197 (SG export limit read) commits); nothing pushed: the maintainer deferred the push, which also rewrites #786's body. Reply drafts for #786/#808 are in tmp/replies.md (untracked). Keep-alive job 5f3f04fc on, save mode. Next: push on the maintainer's go.

2026-12-18 16:40 CET (close): session closed; reply drafts shortened in tmp/replies.md; the maintainer rebuilds the devcontainer (OpenCode/Kilo mounts, Kilo extension). Nothing pushed. Next run: due date.
<!-- SECTION:NOTES:END -->
