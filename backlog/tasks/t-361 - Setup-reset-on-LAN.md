---
id: T-361
title: Setup reset on LAN
status: Verify
assignee: []
created_date: '2026-12-31T17:12:07Z'
updated_date: '2027-01-01T15:59:25Z'
field_updated_at:
  status: '2027-01-01T15:59:25.792Z'
  content: '2027-01-01T15:59:25.792Z'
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
  - at: '2027-01-01T15:59:25Z'
    from: WIP
    status: Verify
requires:
  - "event: #842's owner sets the inverter up by its address on 1.2.0b1 or later"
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

2027-01-01 CET (code review, integration setup; read, no change): where setup reads 4951+51 and what a lost connection does there, as of 5fd4060. The read: config_flow_probes.async_probe -> SungrowInverter.async_update_identity (src/sungrow_modbus/hybrid_inverter/device.py) -> identity.async_update(), one try; polls go through device._async_attempt, which asks a component once more at once after a ModbusConnectionError, the identity never does. The error type is right: tmodbus's 'Connection lost before response was received' arrives as modbus_connection.ModbusConnectionError (modbus_connection/tmodbus/__init__.py translates), so async_probe_after_drop's isinstance test matches #842's error. Who retries: only a typed address -- config_flow.async_step_reconfigure and config_flow_search._async_add_typed(patient=True) from async_step_manual -- via async_probe_after_drop: port still open (async_port_open), pauses 5 and 20 s (DROP_PAUSES = dump.CONTENTION_BACKOFF[:2]), each a fresh async_probe on a new temporary unit, then SessionDroppedError -> connection_dropped, after which manual still tries the other ports (_async_add_at_other_ports). One try, silently skipped to the next unit id: the network search and discovered addresses (config_flow_search._async_identify). Two extra questions go out into the reset session before the first pause, which a session-table-full device counts: (a) on unit 1, async_probe asks _async_micro on the same unit right after the failed identity (a ModbusConnectionError from it replaces the identity's error; same type, so harmless for the retry); (b) in manual, probes.async_probe_unit_247 opens a connection at once after the drop, before the 5 s pause, by design (an iHomeManager must not wait). If #842 still fails on 1.2.0b1, moving (b) after the first pause, or skipping (a) on a ModbusConnectionError, are the small knobs; entry setup after the flow rides resets out on its own (entry_setup.py raises ConfigEntryNotReady on a failed identity).

2027-01-01 CET (code review, library core; read, no change): the terminal diagnosis identifies through src/sungrow_modbus/discovery.async_identify (probe.identify, diagnosis_finding.py), which reads 4990+10 (the serial, not the 4951+51 identity block) once per unit on one connection; a ModbusConnectionError at unit 1 is noted and the loop goes on to units 2-5, then the microinverter and unit 247, and ends 'no serial at unit 1, 2, 3, 4, 5 (ModbusConnectionError)'. So a house that resets the session on the first read also fails the LAN-address diagnosis the #842 reply asks for, with nothing asked again at unit 1 after a pause. If that reply comes back empty-handed, the same ride-out (ask unit 1 again after dump.CONTENTION_BACKOFF[:2] on a ModbusConnectionError, where the port still opens) belongs in async_identify; the script's PEP 723 pin means it reaches contributors only with a library release.

2027-01-01 13:15 CET: #842's document ingested (sh10rt-20-3p-anonymous-anon-357466): version 1 01011.51.05, 2216 drops through the WiNet-S, 27 of 40 blocks dropping then answering, the identity block 4952-5002 answering every round.

2027-01-01 16:59 CET: the setup fix is released since 1.2.0b1, so this waits on #842's owner. Left open: the terminal diagnosis does not ask unit 1 again after a dropped session (discovery.async_identify); build it if the owner's LAN diagnosis comes back empty.
<!-- SECTION:NOTES:END -->
