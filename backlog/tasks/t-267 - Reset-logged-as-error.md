---
id: T-267
title: Reset logged as error
status: Ready
assignee: []
created_date: '2026-12-26T10:33:14Z'
labels:
  - integration
  - agent
  - upstream
milestone: m-0
dependencies: []
priority: low
ordinal: 124000
workflow_history:
  - at: '2026-12-26T10:33:14Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Ask tmodbus (wlcrs/tmodbus) to log a connection the peer reset below ERROR, or have the integration say once that it reconnects, since since 1.0.8 the next read reconnects and nothing is lost (#826).
<!-- SECTION:DESCRIPTION:END -->

## Evidence

#826 on 1.0.8: every integration-side warning is gone, but each session reset still writes
`Async TCP connection lost due to error: [Errno 104] Connection reset by peer` at ERROR, logger
`tmodbus.transport.async_tcp` (9 in two hours at peter-sm). The line comes from
`AsyncTcpTransport._on_connection_lost` in tmodbus (installed 1.1.0), which logs any `exc` at ERROR and a clean
close at INFO. modbus_connection reconnects on the next request, and the integration reads the block again
(T-265 (Ride out session resets)), so the reading is not lost.

## Options

1. Upstream (recommended): an issue at wlcrs/tmodbus proposing WARNING (or INFO, as for a clean close) for a
   peer's reset, since the client owning the transport decides whether it matters. Draft it in `tmp/replies.md`;
   the maintainer posts.
2. Here: nothing -- the integration must not lower another library's logger for the whole of Home Assistant.

Done when upstream released it and the pin moves (`upstream-release:`), or the maintainer declines.
