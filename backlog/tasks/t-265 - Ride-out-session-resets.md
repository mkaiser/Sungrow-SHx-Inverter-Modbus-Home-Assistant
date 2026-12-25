---
id: T-265
title: Ride out session resets
status: Ready
assignee: []
created_date: '2026-12-25T22:49:04Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
priority: high
ordinal: 123000
workflow_history:
  - at: '2026-12-25T22:49:05Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
A block that answered before and gets no answer once (a 10 s timeout, the session then reset by the inverter) is asked again in the same poll once the link is back, and keeps its entities on their last value until it fails UNSETTLED_POLLS polls in a row, logged once, so a lone reset no longer takes entities away or raises No register block answered (#826).
<!-- SECTION:DESCRIPTION:END -->

## Evidence

- #826, peter-sm's SH10RT-V112 on P023, `.95.15`, own LAN port, WiNet-S fitted but not in the path: every 6 to 16
  minutes one read of `fast_input` (5010) or `realtime_input` (12999) times out after 10 s, and tmodbus logs
  `Connection reset by peer` in the same second. When it is `realtime_input`, a tier of one block, the coordinator
  raises *No register block answered* and every entity of that tier blinks unavailable. Seen on every release since
  1.0.2 (#786), 59 resets in 15 h on 1.0.6. The owner says nothing else polls (the YAML package and their second Home
  Assistant included), so the contention explanation on the wiki (installation-peter-sm) no longer holds.
- The thirty-second reading (`...-91477823483-battery-sbr160-meter-direct-lan-4.json`, 2026-12-25 18:25 UTC): with
  the entry's polling held off, every block answered three rounds of three, no reconnect. The block is not the problem;
  a session under steady polling is.
- A second owner on #826: an SH10RT-V112 on P023 `.95.14` on its LAN port (port 5020, a proxy or a port map, unasked)
  and an SH6.0RT through a WiNet-S, "no stable connection anymore with 1.0.7". No log yet.
- fwitten's SH10RT-V112 closes the session after a timeout, too (`_async_update_components`' docstring).

## What the code does now

- `src/sungrow_modbus/hybrid_inverter/device.py` `_async_update_components`: a `ModbusConnectionError` gets one retry;
  a `ModbusTimeoutError` does not. After the timeout `_async_link_back` reads 5000: the first ask meets the RST,
  the second reconnects and answers, and the timed-out block is failed for this poll.
- `custom_components/sungrow_modbus/coordinator.py` `_log_transitions`: only `SETTLES_NOTHING` (0x04, 0x06) keeps a
  block that answered before on its last value for `UNSETTLED_POLLS`; a timeout takes its entities away at once,
  warns each time, and a one-block tier then raises `no_block_answered`.

## Plan

1. In `_async_update_components`, a block that answered before (`RefusalMemory._answered`) and timed out is asked
   once more after `_async_link_back` returned True. A block that never answered is not (the #813 and proxy cost
   stays at one timeout).
2. In `TransitionLog`, a timeout or lost connection of a block that answered before counts like `SETTLES_NOTHING`:
   last value kept up to `UNSETTLED_POLLS`, debug log, warning only when it persists. Rename the tuple's role in
   the comment, not the rule "a failed read is not a refusal" (nothing becomes False or absent).
3. Tests: a mock that times out one block once and resets the session -> no failed component, no warning, no
   `UpdateFailed`; one that times out three polls running -> unavailable, one warning.
4. Wiki: contention (a lone client's session reset), peter-sm. Ask both owners on #826 to confirm on the release.

Verify: the owner's log on the release carries no `did not answer` for a lone reset (`requires: event`).
