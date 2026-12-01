---
type: concept
title: A failed read is not a refusal
tags: [modbus, probes, evidence]
created: '2026-10-29'
---

# A failed read is not a refusal

An exception **response** is the device answering: it is there, and it
declined. That is evidence. A connection lost, a timeout or a desync is the
link failing to carry the question, and it says nothing about the register.

In `modbus_connection`:

| Type | Means |
| --- | --- |
| `ModbusExceptionError` and subclasses | an answer |
| `ServerDeviceBusyError` (0x06) | an answer that settles nothing |
| `ServerDeviceFailureError` (0x04) | the same, through a busy WiNet-S ([measured](../queries/does-a-busy-winet-s-refuse-with-0x04.md)); `model.SETTLES_NOTHING` holds both |
| `ModbusConnectionError`, `ModbusTimeoutError`, `ModbusProtocolError` | not an answer |

Consequences:

- **Probes are three-valued**: yes, no, undetermined. `None` must never read
  as `False`.
- **A probe that decides something published gets retries.**
- **The CLI exits 1 on a link failure** and prints the exit codes last,
  because a pasted transcript loses `$?`.
- **A test fixture that fakes a refusal with a bare `ModbusError` cannot see
  any of this.** Raise the real type.
- **A refusal can arrive as a 10 s timeout** over a slow link, instead of
  exception 0x02. `blocks.NARROW_BUDGET` bounds the narrowing of failing
  blocks and marks what it did not reach. Over a slow link, check for
  `not narrowed` before believing a range. Never put a timeout-only finding
  in `layout.py`.
- **A refusal can arrive as a closed connection**, which on the wire is
  `ModbusConnectionError`, the same as [contention](contention.md): fwitten's
  01011.95.03 closed it on the 13250 block
  ([firmware page](../entities/firmware-sapphire-h-01011-95-03.md)). A pooled
  component then loses every field. Only repetition tells them apart: a refusing
  register fails at the same address each time while its neighbours read in the
  same session; contention fails at moving addresses that read fine alone.
- **A pack unit's silence names no battery.** The sibling probes record an
  exception response as `refused` and a lost read as `no answer`
  (`diagnosis.async_probe_siblings`, schema 30), the pack units 200 and 2 after
  the [contention](contention.md) back-off; a filename says `battery-thirdparty`
  only when every pack unit refused (`diagnosis_document.no_sungrow_pack`).
  Before 30 every failure there was `no answer`, and silence read as no Sungrow
  pack: [peter-sm](../entities/installation-peter-sm.md)'s SBR160 was named
  third-party from a document whose pack units were never asked.
  Home Assistant's document does not probe again: it publishes what setup's
  pack search got at each unit under the same labels
  (`diagnosis.pack_probe_states`), so one rule names both producers' files.
  A gateway's 0x0B ("target failed to respond") still counts as refused there;
  no document records one, and documents do not keep the exception code.
- **A dump keeps its lost reads apart.** From schema 31 `register_dump.no_answer`
  lists the addresses that got no answer (`dump.no_answer_addresses`); every
  other `null` was refused. `doc/firmware_support.md` marks a lost read `?`, and a
  ✗ from a document before 31 never counts as a firmware difference.
  `doc/compatibility.md` merges every reading of a firmware and compares a probe
  only where both firmwares answered it.

Related: [contention](contention.md), which looks like refusal and is not.

## Where the code still reads a non-answer as an answer

Found by the code review of 2026-11-28, from the source; each is a task in the backlog:

- `src/sungrow_modbus/battery/discovery.py` reads a timeout on the device type read at unit 2 as "no type
  code, a pack" (T-112 (Unit 2 lost answer), which waits on a read of what a pack at unit 2 answers through a WiNet-S).
