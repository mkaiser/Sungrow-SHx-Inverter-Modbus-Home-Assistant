---
id: T-065
title: Acknowledgements names
status: Done
assignee:
  - '@claude'
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-13T14:29:10Z'
labels:
  - docs
  - agent
milestone: m-0
dependencies: []
ordinal: 10000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Whom should the README's *Acknowledgements* name among the people who answer others' questions?

`gh` can rank who replied most, not who replied well.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-01: decided by the maintainer: I draft a ranked list (answers to other people's issues and discussions, maintainer and bots excluded) into this task; the maintainer chooses who is named.

2026-12-01: drafted, for the maintainer to choose from. Replies in issue threads someone else opened (gh api issues/comments, all states; maintainer and bots excluded; GitHub Discussions not counted, the REST API does not list them). Replies / threads: Gnarfoz 453/158, Louisbertelsmann 87/43, dylan09 67/34, elektrinis 30/16, TCzerny 28/19, mastameista 19/12, lassej01 18/14, Jam3s97 22/9, RafAustralia 21/8, Tr1n0va 17/5. High counts in one or few threads are conversations rather than help across issues and are left out of this list: shodan65 63/1, Korsberg 45/6, little-penguin88 17/1, githublakeware 16/1, theunknown86 18/4. Breadth (threads) is the better sign of helping others; quality is the maintainer's to judge.

2026-12-13 15:17 CET: the maintainer chose the top five by threads (Gnarfoz, Louisbertelsmann, dylan09, TCzerny, elektrinis), now named in the README's Acknowledgements, and asked for a list of everyone who contributed a diagnosis: generated between markers in README.md by scripts/generate/generate_contributors.py from user_inputs.reporter (anonymous and the maintainer's left out; case variants and names sharing a stand-in serial merged), in make gen, gen-check and validate.yml, named in AGENTS.md's do-not-hand-edit list, doc/development.md and the ingest skill's step 9; tests/test_generate_contributors.py. 27 names today.
<!-- SECTION:NOTES:END -->
