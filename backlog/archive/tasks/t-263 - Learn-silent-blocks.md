---
id: T-263
title: Learn silent blocks
status: Done
assignee:
  - '@agent'
created_date: '2026-12-25T13:30:00Z'
labels:
  - inverter
  - agent
  - firmware
milestone: m-4
dependencies: []
priority: high
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
A hybrid inverter's firmware that never answers a block (13250-13280 and 13200 so far: 95.01, 95.03, 51.05, 71.21
in PR #823, 51.04 in #824) breaks for its first users until a diagnosis is measured and a release adds the firmware to
`ABSENT_ON_FIRMWARE`: 10 s per poll per block, entities flapping, and behind a Modbus proxy the other clients
dropping out. `RefusalMemory` stops asking only on exception 0x02, which these firmwares never send.

Decided by the maintainer: the integration learns it. A block that never answered and got nothing (timeout, or a lost
connection) three polls in a row, each time with the inverter answering right after (`_async_link_back`), is not asked
again until the entry reloads; a Repairs issue names the device, its firmware and the blocks, and asks for a
diagnosis, which lets the next release gate the firmware from the start. `ABSENT_ON_FIRMWARE` stays the fast path for
measured firmware.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-25 CET. Built: `RefusalMemory` learns a block silent after `SILENT_AFTER` (3) polls with a timeout or lost
connection while the link answered right after, never once it answered, and never in a diagnosis run
(`tests/test_device.py`). `silent_blocks.py` raises one Repairs issue per entry naming the firmware and the blocks with a
link to the diagnosis guide, cleared on reload (`tests/test_silent_blocks.py`); troubleshooting entry in
`doc/integration_help.md`. Not yet seen on a real silent firmware: the next report from 51.04 or 71.21 users shows it.
<!-- SECTION:NOTES:END -->
