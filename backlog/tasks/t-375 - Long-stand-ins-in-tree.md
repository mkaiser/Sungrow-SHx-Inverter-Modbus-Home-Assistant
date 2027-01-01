---
id: T-375
title: Long stand-ins in tree
status: Ready
assignee: []
created_date: '2027-01-01T06:10:46Z'
updated_date: '2027-01-01T08:36:52Z'
field_updated_at:
  content: '2027-01-01T08:36:52.045Z'
labels:
  - tooling
  - agent
  - privacy
milestone: m-0
dependencies: []
priority: high
ordinal: 224000
workflow_history:
  - at: '2027-01-01T06:10:49Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Replace the two remaining copies of a real device's long-form stand-in in the tracked tree with synthetic ones, and make check_privacy.py refuse a long stand-in.

Found by the code review (tests 4/4): the test fixtures of the shortening carried the pre-conversion eleven-digit stand-in of a contributor's SH10RT (the device behind anon-914778, its old file name in git history), although their docstring says synthetic. tests/test_shorten_stand_ins.py is fixed (anon-12345678901). Still in the tree, outside that slice:
- tests/test_diagnosis_document_label.py, the long stand-in in the test of the label's cut (around line 1078): the same real value.
- scripts/dev/check_privacy.py FABRICATED's 'A' + ten digits entry (the letter and a stand-in's digits), and its lower-case use in tests/test_diagnosis_document_label.py (around line 464): ten of the eleven digits of another device's long stand-in (anon-864931's).
.wiki/wiki/concepts/serial-anonymization.md: a long stand-in leaves one or two serials to anyone who hashes them all, which is why they were cut; history keeps them by the maintainer's decision, the tree should not.

Fix: synthetic values whose first six digits are no device's (anon-123456 is a synthetic short one already used in tests); the FABRICATED entry renamed with its test in one commit (test_the_fabricated_list_has_no_dead_entries). Guard: check_privacy.py fails 'anon-' followed by seven or more digits anywhere but on a declared list of synthetic ones (the shortening's tests need one long form; no other tracked file carries one after the fixes), with a test in tests/test_check_privacy.py.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2027-01-01 07:21 CET (main session): the copy in tests/test_shorten_stand_ins.py came in today with fcc966c (the generators code review), which is NOT pushed (21 local commits ahead of origin/main); e2690ee replaced it, but fcc966c still carries it. Before the next push the maintainer decides whether to rewrite the local history so it never reaches GitHub (the unpushed range interleaves other sessions' commits). The two other copies are in files already on GitHub.

2027-01-01 09:36 CET: maintainer's decision: no history rewrite. The value has been public since 2026-10-29 in that device's diagnosis file names (renamed in 514c04a, history keeps them, as serial-anonymization records) and in a test file's content since 2026-12-22 (8fe9ba8); fcc966c adds nothing new. The push is not blocked by it. What is left: the tree fix and the guard in the description.
<!-- SECTION:NOTES:END -->
