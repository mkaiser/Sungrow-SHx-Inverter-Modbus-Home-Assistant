---
id: T-081
title: Included cards upkeep
status: Verify
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-29T08:49:50Z'
field_updated_at:
  content: '2026-12-29T08:49:50.744Z'
labels:
  - docs
  - agent
  - upstream
  - updates
milestone: m-3
dependencies: []
priority: medium
ordinal: 6000
requires:
  - "event: Renovate's first pull request (power-flow-card-plus v0.6.2, energy-flow-card-plus v0.5.2), missed on 2026-12-28, next chance Monday 2027-01-04"
  - "hands: if none comes then, the maintainer reads Renovate's job log at developer.mend.io"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Keep the included cards current by Renovate's weekly pull request, and credit their author.

The credits are built. Left: Renovate's first pull request, and the thank-you note (tmp/replies.md), which the maintainer posts.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
**The included cards: keeping them current, and crediting their author**

`power-flow-card-plus` and `energy-flow-card-plus` by flixlix (Luca Félix, MIT) ride in the library's wheel
(`src/sungrow_modbus/cards/`, not committed; `scripts/release/fetch_cards.py` fetches, verifies and renames them).
Two things are left: how they stay current, and how the author is thanked.

## Where upstream lives now

Read 2026-11-24 from GitHub. In 2026 flixlix moved every card into **one monorepo, `flixlix/flixlix-cards`** (MIT, issues and
discussions on, commits almost daily: the Energy Period Selector's own features landed on 2026-11-21 and 22). The old
per-card repositories are now **release repos**: their only commits are `github-actions[bot]` release commits and the
README says the source lives in the monorepo. Stable tags there are cut from the monorepo's changesets; most of what is
published is a `-beta.N` pre-release (power-flow v0.6.2-beta.3 on 2026-11-23, against our pinned v0.6.1 of 2026-11-10).

- **The repair** is the catalog's check seeing `energy-period-selector-plus` with no commit between 2023-11 and 2026-11-08,
  when it became a release repo. A stale entry rather than a dead card; it stays installed and it simply gets no
  updates through the Marketplace until the entry is re-listed, or is added back as a custom repository.
  The same check should pass for the two cards we bundle (their last human commits are 2026-04-16 and a release commit
  on 2026-11-23), but a release repo with only bot commits is exactly what it flagged once.
- **For us**: our pins and download URLs point at the per-card release repos' stable assets, which still exist; and
  nothing of ours is in the catalog. The risks are (a) the author one day stopping the release repos and publishing only
  from the monorepo, which would leave the weekly check below seeing nothing forever, and (b) our reading *pre-release*
  as the next version. So the workflow checks stable releases of the per-card repos **and** the monorepo's tags, and goes red
  when the monorepo is more than a quarter ahead of the last per-card stable release.

## Keeping them current

**Renovate, the maintainer's decision of 2026-12-10**: every Monday, one pull request for both cards, merged by a
person. Its datasource `github-release-attachments` moves the version and the SHA-256 together, and the check *Dashboard
cards* in `validate.yml` fetches and patches the bundles, so a patch that no longer fits turns the pull request red.
What it does and what a pull request needs: `doc/maintainer_setup.md`, section 10.

## Crediting the author

MIT asks only that the licence text travel with the code, and it does: `LICENSE.power-flow-card-plus` is in the wheel, a
header names each bundle, and `doc/attribution.md` and `doc/dashboard.md` name the author, and name the per-card repositories rather than the monorepo they now come from (to change with the README). What is left is to be seen
doing it, in three places users read, and one the author does.

### README, *Acknowledgements*

A third group after the wallbox sources, in the section's voice (what it gave us, not that it is good):

> The dashboard's power flow and the day's energy flow are drawn by two cards from one author, who published them under
> the MIT licence:
>
> - **[Power Flow Card Plus](https://github.com/flixlix/power-flow-card-plus)** (v0.6.1) and
>   **[Energy Flow Card Plus](https://github.com/flixlix/energy-flow-card-plus)** (v0.5.1), by Luca Félix, from his
>   [flixlix-cards](https://github.com/flixlix/flixlix-cards) collection. They
>   come with the integration unchanged but for the element's name, so that nothing needs HACS and a copy of yours is
>   left alone. Their licence travels in the package.

In the README without the versions, so that a bump has one place to edit.

### The dashboard

- **Where**: the Diagnosis view's *Info* group, beside *Integration* and *Device page*, as a third link button,
  **Power flow cards by flixlix** (`Leistungsflusskarten von flixlix`), opening `https://cards.flixlix.com` (the collection's own documentation) in a new tab.
  Not on Home: a credit beside a circle is clutter every day for something needed once.
- **How**: a new layout card `{"type": "credit-link"}` built like `integration-link` (`linkButton`, an external address
  instead of a path), its two texts in `shared.js`. It shows only where the flow cards could be shown, so it is left out
  for a house with neither (no inverter in the family).
- **Revision**: the views change, so `layout.json`'s `revision` rises, `changes` gets a line, and the digest in
  `tests/test_dashboard_layout.py` follows. `doc/dashboard.md` names the link in *Diagnosis* and the credit in
  *The power flow*, which already carries the author's name.

### Release notes

- **A standing line in the tag message** while the cards ship, for every release, not only one that moves them:
  *"Power and energy flow cards by flixlix (MIT): power-flow-card-plus v0.6.1, energy-flow-card-plus v0.5.1."* A release
  that bumps a card says so in its own bullet above it, with what changed upstream in a sentence.
- **Where it is written down**: `doc/maintainer_setup.md` (the paragraph on the tag message as the release note) and the
  release skill's step 3, so the next session adds the line without being told; the versions come from
  `scripts/release/fetch_cards.py`.

### The author

- **Telling them**, once, as a courtesy and not a request for leave: a discussion on `flixlix/flixlix-cards` (where the
  author asks for feedback; the release repos send people there) that says the cards are bundled unchanged except for the element's name, links the integration,
  and thanks them. It is outward-facing and in the maintainer's name, so **the maintainer sends it, or says so**; the text is
  drafted in the session that does it, and one issue covers both cards.
- **Supporting them**: neither repository carries a funding file, and the profile names no sponsor page. Nothing to link
  until they publish one; look again at each bump.

## Order

1. The README group and its test, the release-note line (maintainer_setup, the release skill) and the *Info* link with its
   layout revision -- one small change.
2. Renovate: the app on the repository and its file on `main`, then the first Monday's run (it must open nothing while
   the pins are current).
3. The note to the author, with the maintainer.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
- **2026-11-24**: planned, nothing built. The versions and SHA-256 digests are written in `fetch_cards.py` (`POWER`,
  `ENERGY`) and move only by hand: v0.6.1 and v0.5.1, both from 2026-11-10.

- **2026-11-24**: the maintainer's Home Assistant raised a repair, *flixlix/energy-period-selector-plus removed from the
  catalog* ("no activity in the repository for over two years"). **Not a sign the author left**; see *Where upstream lives
  now*. Nothing of ours uses that card.

- **2026-11-24**: the wheel carries a licence file for each card (the same text, MIT); nothing else built.

2026-12-10 12:07 CET: Renovate's file, the check, its test, the maintainer section and the README credit are built. Tried with Renovate 45.25.3 in a local dry run against a copy pinned to v0.6.0 and v0.5.0: one branch, both updates, the betas left out, and the two SHA-256 it computed are the ones pinned here. Next: the app installed by the maintainer, and the file on `main`. The dashboard link, the release-note line and the note to the author are not built.

2026-12-10 12:26 CET: the maintainer installed the app, and its file is on `main` (c023837, pushed). Next: the first Monday's run, 2026-12-14, which must open nothing for this repository while both pins are current. The check *Dashboard cards* runs on GitHub only once this branch is pushed. Still open: the dashboard link, the release-note line and the note to the author.

2026-12-18 22:49 CET (save): built: the credit-link button under Info (layout revision 15, module 9), the release note's standing line (release skill, maintainer_setup), and the note to the author drafted in tmp/replies.md for the maintainer to post. Renovate opened nothing on 2026-12-14; v0.6.2 and v0.5.2 came out 2026-12-18, so its first pull request is due 2026-12-28.

2026-12-18 23:18 CET (save): committed as 37108cb, gate green, not pushed; the worktree named above is gone. Next: the maintainer posts the note to the author (tmp/replies.md); Renovate's first pull request, due 2026-12-28.

2026-12-21 15:14 CET (close): the note to the author is posted: https://github.com/flixlix/flixlix-cards/discussions/573.

2026-12-29 09:50 CET: no pull request came on Monday 2026-12-28, though both releases of 2026-12-18 were over a week old. Checked: renovate.json5's pattern finds both pins in fetch_cards.py, both releases are stable and carry their files, the app is installed (GitHub lists it on main's checks). The reason would be in Renovate's own job log at developer.mend.io, which needs the maintainer's login.
<!-- SECTION:NOTES:END -->
