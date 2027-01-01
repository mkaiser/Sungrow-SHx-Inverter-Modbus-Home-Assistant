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
| `ModbusExceptionError` with code 0x00 | an answer no document names; one WiNet-S gives it for every register it does not forward ([the reading](../sources/sh80rt-20-3p-anonymous-anon-733159-battery-sungrow-direct-lan-summary.md)) |
| `ModbusConnectionError`, `ModbusTimeoutError`, `ModbusProtocolError` | not an answer |

Consequences:

- **Probes are three-valued**: yes, no, undetermined. `None` must never read
  as `False`.
- **A probe that decides something published gets retries.**
- **A write refused with 0x04 through a dongle settles nothing either**: the
  diagnosis's feature report calls it inconclusive, not refused
  (`src/sungrow_modbus/features.py`). Mike Grant's WiNet-S2 refused six writes
  with 0x04 that the same registers took in other runs, and took their
  restores minutes later
  ([the reading](../sources/sh15t-b000v000p067-3p-mike-grant-anon-880830-battery-sbh200-winet-lan-4-summary.md)).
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
- **A pack unit's silence names no battery, and neither does anything else.** The sibling
  probes record an exception response as `refused` and a lost read as `no answer`
  (`diagnosis.async_probe_siblings`, schema 30), the pack units 200 and 2 after the
  [contention](contention.md) back-off. Only a Sungrow pack is named from the wire. Battery
  registers answering without one are `battery-unknown` (`document_label.battery_word`):
  without an SBR, [mkaiser](../entities/installation-mkaiser.md)'s SH10RT drops the connection at
  units 200 and 2 rather than refusing
  ([the reads](../sources/mkaiser-pack-units-2026-12-01-summary.md)), and a lost read at unit 200
  looks the same; [peter-sm](../entities/installation-peter-sm.md)'s SBR160 was once named
  third-party from a document whose pack units were never asked. The make is the owner's answer.
- **A meter probe without an answer names no missing meter.** Where 5741's probe got *no answer*,
  the file name takes the poll's reading of the same register (`document_label._has_meter`); a
  refusal, an unavailable word or a 0 still names none. peter-sm's meter timed out once while the
  same document read 235.9 V ([twenty-ninth reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-27-summary.md)).
- **A dump keeps its lost reads apart.** From schema 31 `register_dump.no_answer`
  lists the addresses that got no answer (`dump.no_answer_addresses`); every
  other `null` was refused. `doc/firmware_support.md` marks a lost read `?`, and a
  ✗ from a document before 31 never counts as a firmware difference.
  `doc/compatibility.md` merges every reading of a firmware and compares a probe
  only where both firmwares answered it.
- **A refusal from the start is believed, until a reload.** The integration's polled devices do not
  ask a component again once it was refused with 0x02, or three times in a row with 0x00, before it ever answered, and the coordinator
  logs that at debug, not as a warning; a timeout or a lost link never counts, and a component that
  once answered is always asked (`sungrow_modbus.device.RefusalMemory`, `skip_refused`; the
  diagnosis leaves it off). Asked for by GalKar83's WiNet-S warnings ([WiNet-S](../entities/device-winet-s.md)).

Related: [contention](contention.md), which looks like refusal and is not.

## A pack at unit 2 refuses the device type code

Behind a WiNet-S the [battery](../entities/device-sbr-battery.md) sits at unit 2, where a slave inverter would be, and
the read of the device type code (5000) tells them apart. A pack **refuses** it with an exception response that
settles the question, at four houses: [bar12](../sources/sh10rt-20-b001v000p023-3p-bar12-anon-812576-battery-sbr096-winet-wlan-3-summary.md),
[gerd](../sources/sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-wallbox-winet-wlan-4-summary.md),
[KuzonCode](../sources/sh10rs-b000v002p073-1p-kuzoncode-anon-290017-battery-sbh300-winet-wlan-summary.md) (SBH300) and
[s-hamann](../sources/sh20t-b000v000p071-3p-anonymous-anon-313924-battery-sbh100-winet-lan-summary.md) (SBH100).
Documents before schema 30 say `no answer` there, because they did not keep a refusal apart from a lost read. So
`src/sungrow_modbus/battery/discovery.py` takes a refusal for a pack, and a timeout, a lost link or a busy dongle's
0x04 for neither: a slave whose answer got lost is not granted a pack, which would move write bounds.

## A retry that answered after a timeout

The block read test's raw client reconnects and asks again, and a block that
answered only then is reported failed, because the integration has no
mid-block retry. Which failure depends on why it reconnected: after a hang-up
it is a dropped connection, which is evidence; after a timeout it is a
timeout, which never is (`block_test.attempt`, `RawClient.after_timeout`,
`tests/test_block_read_test.py`).

## A busy dongle is no answer about a register

0x04 and 0x06 from a WiNet-S say "ask me later" of any register
(`SETTLES_NOTHING` in `src/sungrow_modbus/model.py`). The pack's probe counts
them as no pack without naming a refusal, and the EnergyBridge's and the
wallbox's raise on them instead of reading "nothing here"
(`src/sungrow_modbus/battery/discovery.py`,
`src/sungrow_modbus/energybridge/device.py`, `src/sungrow_modbus/wallbox/discovery.py`,
`tests/test_energybridge.py`, `tests/test_wallbox_discovery.py`). Setup's prober
asks such a read once more, and a unit busy still is asked again later
([identify by what answers](identify-by-what-answers.md)).

