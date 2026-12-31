---
id: T-361
title: Setup reset on LAN
status: Ready
assignee: []
created_date: '2026-12-31T17:12:07Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
priority: high
ordinal: 203000
workflow_history:
  - at: '2026-12-31T17:12:08Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Let setup ride out an inverter that resets the session on its first input-register read over the direct LAN port, as polling does since 1.0.8 (#842).

#842 (Christian-Seitz): SH10RT-20 (ARM_SAPPHIRE-H_V11_V01_B) with an SBR128, migrating from the YAML package, which reads this inverter fine over the same LAN port. On 1.0.12, manual setup to the LAN address, port 502, unit 1, fails with 'read_input_registers(4951, 51): Connection lost before response was received', tmodbus logging three resets (Errno 104). The owner read 5000 fine; reads starting at 4950 or 4951 reset the connection, no other client. The attached diagnosis was taken through the WiNet-S (WLAN), not the LAN port, and saw several resets in its first polling round too. T-265 (Ride out session resets) asks a block again in a poll; setup's probe gives up on the first lost connection. Steps: 1. find the setup read that asks 4951+51 and whether it retries after a lost connection (contention: a short retry is not a retry); 2. whether 4951-5001 is the block the YAML package never reads in one piece (compare its input reads near 4950-5000); 3. setup asks again after the link is back, or splits that block; 4. a reply for #842 asking for 1.1.0 and the LAN diagnosis, drafted in tmp/replies.md.
<!-- SECTION:DESCRIPTION:END -->
