---
id: T-284
title: mDNS browse blocks loop
status: Done
assignee: []
created_date: '2026-12-27T11:52:39Z'
updated_date: '2026-12-28T04:54:44Z'
field_updated_at:
  status: '2026-12-28T04:54:44.629Z'
  content: '2026-12-28T04:54:44.629Z'
labels:
  - diagnosis
  - agent
milestone: m-0
dependencies: []
parent_task_id: T-313
priority: low
ordinal: 142000
workflow_history:
  - at: '2026-12-27T11:52:40Z'
    status: Ready
  - at: '2026-12-28T04:54:44Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Stop network_names.async_mdns_services from blocking the event loop.

ServiceBrowser.cancel() joins the browser thread on the loop thread, and that thread's handler calls zeroconf.get_service_info(timeout=2000), which needs the same loop: each queued event waits out its timeout and returns nothing, and exit stalls about 2 s per pending service. Reached only by device-diagnosis/scripts/python/probe.py mdns, which on a LAN with many services lists only those resolved in time. Use AsyncServiceBrowser and AsyncServiceInfo.async_request as _async_browse does. The reviewer read zeroconf's source, did not run it: reproduce first. Found in the code review of 2026-12-27, T-127 (Code review round).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 05:54 CET: done. Reproduced first: five instances advertised by PTR record alone, 13.3 s for a 2 s browse and EventLoopBlocked; instances that resolve did not show it. Rewritten on AsyncServiceBrowser, names resolved together (RESOLVE_MS, 3 s, shared with the Sungrow browse): 5 and 40 instances both 5.0 s. A TXT value without content now reads as an empty string. Gate: exit 0, 15097 passed. Not run against a real LAN.
<!-- SECTION:NOTES:END -->
