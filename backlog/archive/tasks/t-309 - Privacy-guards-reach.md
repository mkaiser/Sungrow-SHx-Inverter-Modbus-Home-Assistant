---
id: T-309
title: Privacy guards reach
status: Ready
assignee: []
created_date: '2026-12-27T13:05:18Z'
updated_date: '2026-12-27T23:37:29Z'
field_updated_at:
  content: '2026-12-27T23:37:29.442Z'
labels:
  - tooling
  - agent
  - privacy
milestone: m-0
dependencies: []
parent_task_id: T-313
priority: high
ordinal: 165000
workflow_history:
  - at: '2026-12-27T13:05:19Z'
    status: Ready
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

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Decided by the maintainer on 2026-12-27. Intention: users may give their LAN address so a device (LAN port or WiNet-S) can be told apart later; no private user data is published. So LAN addresses are fine, anyone's.
1. Reword the rule in AGENTS.md (hard constraint) and .wiki/AGENTS.md ('no addresses, not even the last two octets'): an RFC 1918 address may be published; a public address, a hostname or a DynDNS name never. The test's docstring (2026-11-29) was right, AGENTS.md's wording of 2026-12-02 (f821620) is the stale side.
2. tests/test_no_real_addresses.py turned around: fail on every public IPv4 address in the tracked tree; exempt the documentation ranges (192.0.2.0/24, 198.51.100.0/24, 203.0.113.0/24), loopback, netmasks, and an allow-list with reasons (a public DNS server, a four-part version number). 100.64.0.0/10 stays flagged (Tailscale, carrier NAT: one node). 169.254.0.0/16 is no longer flagged.
3. Hook: one script scripts/dev/check_privacy.py --staged sharing patterns and allow-lists with the two tests (the pytest files take 1 min 51 s, 3456 cases: too slow for the hook); pre-commit over the staged blobs, a commit-msg hook over the message, pre-push over the pushed commits' diffs.
4. Serial shape, narrow: lower case and glued serials; string_inverter documents asserted to carry serial_anonymized_hashed; other prefixes and lengths only from what the diagnoses in .testdata/ show for dongle, wallbox and battery serials.
New tasks to create at implementation: (i) diagnosis documents may carry the full LAN address without the consent question (script and reference.md change); (ii) guards for IPv6, MAC addresses, hostnames and DynDNS names, tracked images, and 'nothing read from a production Home Assistant'.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 01:30 CET: implemented, uncommitted, make check running (two earlier runs stopped before pytest: two docstring lint findings, then two task titles over four words). scripts/dev/check_privacy.py holds the shapes and both lists; the two tests load it; hooks: pre-commit --staged, commit-msg --message (new .githooks/commit-msg), pre-push --push. Address test turned around (public and 100.64/10 flagged, nine declared with reasons). Serial: lower case and glued, with at least 7 digits; no other prefix or length, .testdata/ shows only A plus ten. Rule reworded in AGENTS.md, .wiki/AGENTS.md, serial-anonymization. Filed T-317 (Full LAN address), T-318 (Unseen privacy guards). tests/test_wiki.py still keeps a document's octets out of the wiki: T-317 (Full LAN address)'s.

2026-12-28 01:35 CET: make check green (14934 passed); done.
<!-- SECTION:NOTES:END -->
