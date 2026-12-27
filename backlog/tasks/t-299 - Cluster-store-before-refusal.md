---
id: T-299
title: Cluster store before refusal
status: Ready
assignee: []
created_date: '2026-12-27T12:56:30Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 138000
workflow_history:
  - at: '2026-12-27T12:56:30Z'
    status: Ready
parent_task_id: T-313
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
options_flow.py stores the cluster answer (cluster.async_store: creates or updates a Site through an import flow, and async_replace_others removes other Site entries) in the middle of the options page, before the page's last refusal (legacy_slot_unknown) and before the follow-up pages (entity ids confirm, other inverter, promote) the owner can abandon. A refused or closed page then leaves the Site created, changed or another one removed while the options were never saved; with make_site the Site exists and the inverter's external sources were never written.

Fix: run the slot refusal first and store the cluster answer where the options are written (carry the record beside _pending_options). A test that abandons the follow-up page. Found in the code review of 2026-12-27, T-127 (Code review round), by reading; nothing was run unless said.
<!-- SECTION:DESCRIPTION:END -->
