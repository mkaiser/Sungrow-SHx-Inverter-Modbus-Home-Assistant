---
id: T-361
title: Setup reset on LAN
status: WIP
assignee: []
created_date: '2026-12-31T17:12:07Z'
updated_date: '2027-01-01T01:12:35Z'
field_updated_at:
  status: '2026-12-31T21:52:17.151Z'
  content: '2027-01-01T01:12:35.468Z'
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
  - at: '2026-12-31T21:52:17Z'
    from: Ready
    status: WIP
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Let setup ride out an inverter that resets the session on its first input-register read over the direct LAN port, as polling does since 1.0.8 (#842).

#842 (Christian-Seitz): SH10RT-20 (ARM_SAPPHIRE-H_V11_V01_B) with an SBR128, migrating from the YAML package, which reads this inverter fine over the same LAN port. On 1.0.12, manual setup to the LAN address, port 502, unit 1, fails with 'read_input_registers(4951, 51): Connection lost before response was received', tmodbus logging three resets (Errno 104). The owner read 5000 fine; reads starting at 4950 or 4951 reset the connection, no other client. The attached diagnosis was taken through the WiNet-S (WLAN), not the LAN port, and saw several resets in its first polling round too. T-265 (Ride out session resets) asks a block again in a poll; setup's probe gives up on the first lost connection. Steps: 1. find the setup read that asks 4951+51 and whether it retries after a lost connection (contention: a short retry is not a retry); 2. whether 4951-5001 is the block the YAML package never reads in one piece (compare its input reads near 4950-5000); 3. setup asks again after the link is back, or splits that block; 4. a reply for #842 asking for 1.1.0 and the LAN diagnosis, drafted in tmp/replies.md.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-31 22:48 CET (issue review): 1. Setup's identity read has one try: async_update_identity (hybrid_inverter/device.py) goes past the retry the polls have, and config_flow_probes.async_probe asks once on purpose, for the /24 sweep; a typed address gets the same single try. No setup-flow file changed between 1.0.12 and 1.1.0, so asking #842 to try 1.1.0 would not help. 2. The block's length is not the cause: dozens of published documents with the same ARM string answered the 51-register identity block over the LAN port, and #842's inverter answered it through its WiNet-S. 3. #842's own document (WiNet-S) counts 2216 link drops (the highest of 18 published ones that count them: 126), 27 blocks 'dropped the connection' then 'ok', and a dump with 0 of 2197 addresses: sessions break at that house on both paths. Cause not known: another client, a full session table or the network. Proposed: for a typed address only, ask again after a pause (contention.md: a short retry is not a retry) with the wait shown, and an error text that names a second client; the sweep stays at one try. Ask the owner for a diagnosis against the LAN address.

2026-12-31 22:58 CET: fix written, not yet seen on hardware. An address somebody typed (Add integration by address, and Reconfigure) is asked again after 5 and 20 s when it dropped the session and its port still opens (config_flow_probes.async_probe_after_drop); dropped three times gives an error of its own, connection_dropped, naming other clients. Unchanged at one try: the network search, a discovered address, a closed port, a timeout. An iHomeManager or Logger at the address is added before any pause. Whether 25 s is enough at #842's house is open: the owner has to try the next release. Tests: tests/test_config_flow_manual.py.

2026-12-31 23:12 CET: committed as 5fd4060, gate green (16302 passed, 1 skipped), not pushed: the push waits for the maintainer's go. Reply for #842 drafted in tmp/replies.md (what else talks to the inverter, a cable-out restart, a diagnosis against the LAN address). Next: push, a release with it, then the owner's answer; the task stays open until then.

2027-01-01 02:12 CET (save): pushed with v1.2.0b1 on the maintainer's go, CI on main green; release run 53064216508 is 'waiting ' (the pypi approval is the maintainer's). Next: once it is published, the maintainer posts the reply in tmp/replies.md, then the owner's answer.
<!-- SECTION:NOTES:END -->
