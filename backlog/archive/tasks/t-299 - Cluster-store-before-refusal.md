---
id: T-299
title: Cluster store before refusal
status: Done
assignee: []
created_date: '2026-12-27T12:56:30Z'
updated_date: '2026-12-28T04:27:21Z'
field_updated_at:
  status: '2026-12-28T04:27:21.577Z'
  content: '2026-12-28T04:27:21.577Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
parent_task_id: T-313
priority: medium
ordinal: 138000
workflow_history:
  - at: '2026-12-27T12:56:30Z'
    status: Ready
  - at: '2026-12-28T04:27:21Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
options_flow.py stores the cluster answer (cluster.async_store: creates or updates a Site through an import flow, and async_replace_others removes other Site entries) in the middle of the options page, before the page's last refusal (legacy_slot_unknown) and before the follow-up pages (entity ids confirm, other inverter, promote) the owner can abandon. A refused or closed page then leaves the Site created, changed or another one removed while the options were never saved; with make_site the Site exists and the inverter's external sources were never written.

Fix: run the slot refusal first and store the cluster answer where the options are written (carry the record beside _pending_options). A test that abandons the follow-up page. Found in the code review of 2026-12-27, T-127 (Code review round), by reading; nothing was run unless said.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 05:27 CET: done. The page's cluster answers are held beside its pending options and stored by options_flow_ids._async_save, which every exit that writes options goes through; the remembered-asked key is read back after the store. Two tests in tests/test_site_retrofit.py (a closed follow-up page leaves no Site; none-of-them survives the save), the second fails without the read-back. Gate exit 0, 15073 passed.
<!-- SECTION:NOTES:END -->
