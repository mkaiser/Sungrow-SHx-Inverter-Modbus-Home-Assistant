---
id: T-306
title: Measured transport first
status: Done
assignee: []
created_date: '2026-12-27T12:58:26Z'
updated_date: '2026-12-28T04:37:12Z'
field_updated_at:
  status: '2026-12-28T04:37:12.371Z'
  content: '2026-12-28T04:37:12.371Z'
labels:
  - docs
  - agent
milestone: m-0
dependencies: []
parent_task_id: T-313
priority: medium
ordinal: 139000
workflow_history:
  - at: '2026-12-27T12:58:27Z'
    status: Ready
  - at: '2026-12-28T04:37:12Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
One helper for a document's transport in the three generators, the measured claim first and the owner's testimony only where the verdict claims nothing.

generate_compatibility.py lets user_inputs.transport outrank the measured verdict for the Connection cell and derives through_module from that cell's text, so a document whose owner said direct_lan while 6100 was refused loses the dongle mark: doc/compatibility.md prints MPPT3 and MPPT4 'yes' for the sh10t omar direct-lan document (winet_restricted_block_6100 refused, a WINET-S module firmware, both voltages 0), where the same inverter's two winet-lan rows print the questioned yes. Two maximo101 direct-lan documents contradict the same way. Against the rules '6100 decides transport' and 'a dongle's 0 is not evidence of a capability'. The generators disagree: firmware_readings._dongle takes the measurement first; _connection_cell, _comparable and generate_devices_wanted._route take testimony first.

Fix: a shared helper; through_module from claim_of, not from the cell text; the cell shows a contradiction ('direct LAN port (reported); measured: module'). Also from the same review: REPORTED_ROUTES and MEASURED_CELLS duplicate document_transport.REPORTED_TRANSPORTS, the field-to-register lookup exists four times, version 1 is extracted three ways, five generators repeat the same --check/write main, and the description tuples are listed in both descriptions.py and review_names.py. compatibility.md has no row for the 7 wallbox and 7 iHomeManager documents and does not say so. Found in the code review of 2026-12-27, T-127 (Code review round), by reading; nothing was run unless said.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 05:37 CET: done. scripts/generate/document_route.py route_of: the measured claim first, the owner's answer where it agrees or nothing was measured; used by the compatibility page (cell, dongle mark, firmware comparison), the firmware readings and the wanted list. Three rows changed, the ones named here. The page says what has no table. Gate exit 0, 15085 passed. The duplicates listed here went to T-320 (Generator duplication).
<!-- SECTION:NOTES:END -->
