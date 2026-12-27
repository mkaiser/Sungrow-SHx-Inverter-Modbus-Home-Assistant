---
id: T-309
title: Privacy guards reach
status: Decision
assignee: []
created_date: '2026-12-27T13:05:18Z'
labels:
  - tooling
  - agent
  - privacy
milestone: m-1
dependencies: []
priority: high
ordinal: 165000
workflow_history:
  - at: '2026-12-27T13:05:19Z'
    status: Ready
parent_task_id: T-313
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide what the two privacy guard tests have to see, and when they run.

Found in the code review of 2026-12-27, T-127 (Code review round). By reading and by in-process runs.
- tests/test_no_real_addresses.py matches only 169.254/16 and 100.64/10; its docstring says the maintainer allowed all of RFC 1918 on 2026-11-29, while AGENTS.md's hard constraint says no address but those of the four cleared installations. Every house LAN address is RFC 1918, so the test named as the rule's evidence can find none; ALLOWED is empty. Unseen too: IPv6, MAC addresses, hostnames and DynDNS names, public addresses, a two-octet tail in prose.
- tests/test_no_real_serials.py: the shape is 'A' plus 10 characters at word boundaries. Unseen: other prefixes (dongle, wallbox and battery serials), lower case, a serial glued to a word character, 10- or 12-character serials, low-word-first words. Two FABRICATED placeholders are 10 characters and can never match. It globs inverter and wallbox documents only: string_inverter documents are not asserted to carry serial_anonymized_hashed (all do today).
- Both run only in make check and CI: the pre-commit hook runs make quick (no pytest), the pre-push hook checks the commit email only. A serial is caught after the commit exists, and by CI only after the push. Both read text only: tracked images and commit messages are unseen.
- No guard exists for 'nothing read from a production Home Assistant'.

Options:
(a) Reword AGENTS.md's rule to what the address test enforces, or (b) keep the rule and give the test an allow-list of the four installations' addresses.
(c) Run the two guards in the pre-commit hook over the staged files, and in pre-push.
(d) Widen the serial shape (prefixes, lengths, glued), with the false positives that brings.
<!-- SECTION:DESCRIPTION:END -->
