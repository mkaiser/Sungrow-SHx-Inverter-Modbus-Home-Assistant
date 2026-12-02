---
id: T-150
title: New features section
status: Done
assignee: []
created_date: '2026-12-01T12:44:00Z'
updated_date: '2026-12-02T11:18:56Z'
labels:
  - docs
  - agent
milestone: m-3
dependencies: []
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Write a "What's new against the YAML package" section at the top of `README.md`, from a user's point of view.

The README is what the Community store (HACS) shows (`hacs.json`: `render_readme`), so
every user sees it there and on the repository page. Keep it short, a list of what a user
gains, each with one concrete example:

- updates arrive through the store, no YAML to copy by hand;
- supports several firmware versions per model, which often changed behaviour;
- a default dashboard from the integration's page in one click, updated with the integration;
- repairs for broken readings (e.g. offering to continue an energy sum that restarted after a gap).

Find the rest in `doc/` and the closed tasks; the maintainer reviews the wording. The
legacy changelog stays linked as history.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-01: taken in with the maintainer: the section goes at the top of README.md, so the store shows it; not a separate changelog file. T-047 (Merge into main) waits on it.

2026-12-02: README.md has 'What's new compared with the YAML package' (all Sungrow devices, Marketplace updates, setup from a dialog, firmware fitting, one-click dashboard, the energy-sum repair, history kept); wording reviewed with the maintainer.
<!-- SECTION:NOTES:END -->
