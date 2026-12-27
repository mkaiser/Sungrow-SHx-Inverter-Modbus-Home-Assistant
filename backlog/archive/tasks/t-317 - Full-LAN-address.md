---
id: T-317
title: Full LAN address
status: Done
assignee: []
created_date: '2026-12-27T23:28:58Z'
updated_date: '2026-12-28T04:00:36Z'
field_updated_at:
  content: '2026-12-28T04:00:36.200Z'
  status: '2026-12-28T04:00:36.200Z'
labels:
  - diagnosis
  - agent
  - privacy
milestone: m-0
dependencies: []
priority: medium
ordinal: 174000
workflow_history:
  - at: '2026-12-27T23:28:58Z'
    status: Ready
  - at: '2026-12-28T04:00:36Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Let a diagnosis document carry the full LAN address of the device it read, without the consent question.

Decided by the maintainer on 2026-12-27 with T-309 (Privacy guards reach): a LAN address (RFC 1918) may be published, anyone's, so a device on the LAN port can be told from one behind a WiNet-S later. Today a document carries ip_address_last_two_octets, and only with leave (the options box in options_flow_page.DIAGNOSIS_SECTION, the diagnosis script's question).

To do:
- The diagnosis script and both Home Assistant downloads write the full address when it is RFC 1918, and nothing when it is not (a public address, a hostname, a DynDNS name never: scripts/dev/check_privacy.py holds the tree to that). Decide the field: a new one beside ip_address_last_two_octets, which the committed documents keep.
- Drop the consent question and the options box where they only guard the octets; device-diagnosis/reference.md (How much of the address) and the wiki page serial-anonymization say what holds.
- tests/test_wiki.py test_no_published_address_reaches_the_wiki keeps a document's octets out of the wiki: retire or turn it around.
- The diagnosis is pinned (PEP 723 header, device-diagnosis/reference.md): read that before touching device-diagnosis/scripts/.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 05:00 CET: done. lan_address beside ip_address_last_two_octets where the host is RFC 1918, loopback or link-local; nothing of any other host. The question (--address), the options box and their texts are removed; no schema bump, an absent key says nothing. Gate exit 0, 15059 passed. Deviations for the maintainer: loopback and link-local count as LAN; a public address no longer gives even its tail; --address is gone, so a command line stored in an older document fails on that flag; an owner who had switched the box off now has the LAN address in the document; device-diagnosis/diagnosis-issue.md changed, the issue's own text is the maintainer's to update.
<!-- SECTION:NOTES:END -->
