---
id: T-284
title: mDNS browse blocks loop
status: Ready
assignee: []
created_date: '2026-12-27T11:52:39Z'
labels:
  - diagnosis
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 142000
workflow_history:
  - at: '2026-12-27T11:52:40Z'
    status: Ready
parent_task_id: T-313
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Stop network_names.async_mdns_services from blocking the event loop.

ServiceBrowser.cancel() joins the browser thread on the loop thread, and that thread's handler calls zeroconf.get_service_info(timeout=2000), which needs the same loop: each queued event waits out its timeout and returns nothing, and exit stalls about 2 s per pending service. Reached only by device-diagnosis/scripts/python/probe.py mdns, which on a LAN with many services lists only those resolved in time. Use AsyncServiceBrowser and AsyncServiceInfo.async_request as _async_browse does. The reviewer read zeroconf's source, did not run it: reproduce first. Found in the code review of 2026-12-27, T-127 (Code review round).
<!-- SECTION:DESCRIPTION:END -->
