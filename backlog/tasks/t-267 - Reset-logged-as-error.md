---
id: T-267
title: Reset logged as error
status: Upstream-release
assignee: []
created_date: '2026-12-26T10:33:14Z'
updated_date: '2026-12-26T17:18:50Z'
field_updated_at:
  status: '2026-12-26T15:43:38.741Z'
  content: '2026-12-26T17:18:50.054Z'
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
requires:
  - "upstream-release: tmodbus logs a connection the peer reset below ERROR (wlcrs/tmodbus issue drafted in tmp/replies.md, for the maintainer to post)"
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

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-26 11:45 CET: filed; issue text for wlcrs/tmodbus drafted in tmp/replies.md for the maintainer to post. Nothing in the code.

2026-12-26 16:45 CET: tmodbus 1.1.0, the newest, still logs it at ERROR (transport/async_tcp.py _on_connection_lost). In the meantime doc/integration_help.md, Troubleshooting, names the line as harmless and gives the logger setting that hides it (tmodbus.transport.async_tcp: critical, which also hides that logger's discarded-bytes warning). The integration does not change another library's log level. Waits on the upstream issue being posted and released; then drop the help paragraph.

2026-12-26 16:50 CET: uncommitted; running make quick + pytest (/tmp/quick271.log, /tmp/pytest271.log). On green: commit T-267 (Reset logged as error) with doc/integration_help.md and its task; T-270 (RS485 transport answer) with document_transport.py, probe_asking.py, strings.json, translations, german_texts.json, generate_devices_wanted.py, reference.md, run-diagnosis SKILL.md, text_translation_review.md, test_diagnosis_document_label.py, transport-detection.md, the archived task. Not pushed; c72e1b4 also waits for the push OK.

2026-12-26 17:20 CET: committed (c687933), with T-270 (RS485 transport answer) as b08e279; not pushed, awaiting the maintainer's OK. Next: the maintainer posts the tmodbus issue.

2026-12-26 18:20 CET: session closed. Committed, not pushed (awaiting the maintainer's OK): c72e1b4, c687933, b08e279 on top of the other session's c71d662. 1.0.9 is not tagged; its note draft is tmp/release-1.0.9-note.md.
<!-- SECTION:NOTES:END -->
