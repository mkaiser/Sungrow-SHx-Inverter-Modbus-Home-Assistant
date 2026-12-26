---
id: T-265
title: Ride out session resets
status: Done
assignee:
  - '@claude'
created_date: '2026-12-25T22:49:04Z'
updated_date: '2026-12-26T10:32:54Z'
field_updated_at:
  status: '2026-12-26T10:32:54.305Z'
  assignee: '2026-12-25T23:05:31.371Z'
  content: '2026-12-26T10:32:53.931Z'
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
  - at: '2026-12-25T23:05:31Z'
    from: Ready
    status: WIP
  - at: '2026-12-25T23:18:57Z'
    from: WIP
    status: Verify
  - at: '2026-12-26T10:32:54Z'
    from: Verify
    status: Done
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

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-25 23:56 CET: filed from #826 and the thirty-second reading (committed with the ingest, not pushed). Nothing implemented yet. Next: plan step 1 in src/sungrow_modbus/hybrid_inverter/device.py _async_update_components, step 2 in custom_components/sungrow_modbus/coordinator.py TransitionLog. Questions for both #826 owners drafted in tmp/replies.md, not posted. Uncommitted: none.

2026-12-26 00:25 CET: implemented. device.py _async_update_components asks a block that answered before once more after _async_require_link (_async_attempt, _no_answer); a block that never answered is asked once. coordinator.py RIDDEN_OUT (SETTLES_NOTHING + timeout + lost connection) on SungrowDataUpdateCoordinator only (TransitionLog.ridden_out); battery and wallbox keep SETTLES_NOTHING because their poll does not vouch for the link. Tests: test_device (reset asked again, never-answered asked once, persistent silence asked twice), test_busy_dongle_availability (ridden out vs not, one-block tier through a timeout). doc/architecture.md Decisions, quality_scale.yaml, wiki contention and peter-sm. Gate running: make check > /tmp/check265.log. Next: commit, then Verify on the release with both #826 owners.

2026-12-26 00:45 CET: first make check failed only in backlog-check (Verify without requires); requires added, make check rerunning > /tmp/check265.log. Uncommitted: the code of T-265 (Ride out session resets) and T-266 (Module cells by default), tests, docs, wiki (contention, installation-peter-sm, device-sbr-battery, log) and backlog files; others' files (influx_copy, skills, doc/installing.md, t-052, legacy-id-adoption) stay out. Next: commit when green, ask before push.

2026-12-26 00:32 CET: committed 732d147, released as 1.0.8 (19883e1, tag v1.0.8, pushed on the maintainer's go). Release run 51864539967 being watched (gh run watch 51864539967 --exit-status, log /tmp/release108.log). Next: make pin-check, then the #826/#827 drafts in tmp/replies.md name 1.0.8; Verify waits for the #826 owners.

2026-12-26 01:00 CET: 1.0.8 published (release run 51864539967 green, GitHub release up, make pin-check green against PyPI 1.0.8). Drafts for #826 and #827 in tmp/replies.md name 1.0.8, not posted. Next: Verify when both #826 owners report on 1.0.8. Uncommitted: none of this session's.

2026-12-26 11:50 CET: verified on 1.0.8 by both #826 owners (polojoe 05:59 UTC: no issues any more; Korsberg 07:05 UTC: all did-not-answer and No register block answered gone, no unavailable drops). Left: tmodbus's own ERROR line per reset, filed as T-267 (Reset logged as error).
<!-- SECTION:NOTES:END -->
