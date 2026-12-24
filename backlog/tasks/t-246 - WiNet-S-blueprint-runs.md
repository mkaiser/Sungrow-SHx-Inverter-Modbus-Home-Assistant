---
id: T-246
title: WiNet-S blueprint runs
status: Hands
assignee: []
created_date: '2026-12-22T10:43:49Z'
updated_date: '2026-12-24T12:07:48Z'
field_updated_at:
  content: '2026-12-24T12:07:48.641Z'
labels:
  - integration
  - person
milestone: m-0
dependencies: []
priority: medium
ordinal: 109000
workflow_history:
  - at: '2026-12-22T10:43:49Z'
    status: Ready
requires:
  - "hands: an inverter behind a WiNet-S whose owner lets the blueprints write"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Run the shipped blueprints (battery modes, feed-in limit, grid import limit, negative export price) at an inverter behind a WiNet-S, where settings read back stale and 13000 is re-encoded.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
From T-228 (Battery modes as blueprints): every blueprint ran at the maintainer's SH10RT over its own LAN port (.wiki/wiki/sources/mkaiser-blueprint-modes-2026-12-21-summary.md, mkaiser-blueprint-import-limit-export-price-2026-12-22-summary.md); none through a WiNet-S. A write is judged by the integration's acceptance, not by reading back, because a WiNet-S reads old values; the stop reaction's start guard takes stop and key_stop, and a WiNet-S re-encodes 13000 (wiki: register 13000). Needs a contributor with a WiNet-S.

2026-12-24 13:07 CET. Not startable without a person: waits on a run behind a WiNet-S (bar12's took a hand write today, T-255 (Global MPP scan rollout)).
<!-- SECTION:NOTES:END -->
