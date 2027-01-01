---
type: concept
title: Identify by what answers
tags: [discovery, unit-id, config-flow]
created: '2026-10-29'
---

# Identify by what answers

**Never by an open port, and never by unit id.** Not every endpoint on 502
is a Sungrow, and an inverter is not always unit 1.

- `identify()` and the config flow sweep `discovery.IDENTIFY_UNITS` (1, then
  2-5). They return which unit answered, and they name the exception type on
  failure, because a refusal and a timeout lead to different next steps
  ([a failed read is not a refusal](failed-read-is-not-refusal.md)).
- A **cluster slave** answers on unit **2**
  ([fwitten](../entities/installation-fwitten.md)).
- Input 8000 on unit 247 is probed for an
  [iHomeManager](../entities/device-ihomemanager.md).
- **An mDNS record is a hint, not an identity.** A WiNet-S and a wallbox advertise their
  model, serial and units ([gerd](../sources/gerd-mdns-2026-11-11-summary.md)), which says where
  to ask; the entry is still made from what answers over Modbus.

## Units by device and transport

| Device | Inverter's LAN port | Through a WiNet-S | Own address |
| --- | --- | --- | --- |
| inverter | 1 (slave: 2) | 1 | |
| [SBR battery](../entities/device-sbr-battery.md) | 200 (a second: 201) | 2 (a second: 3) | |
| [wallbox](../entities/device-wallbox.md) | never | 3 (2 or 4 [reported](../queries/which-unit-does-a-winet-s-give-a-wallbox.md)) | 248, TLS on 516 |
| [EnergyBridge](../entities/device-energybridge.md) | | 3, or 4 after two packs (#839) | |
| [iHomeManager](../entities/device-ihomemanager.md) | | | 247 on 502, 503 or 504 |
| [Logger](../entities/device-logger.md) | | | 247 on 502, or TLS on 516 (by Sungrow's manual) |

**Behind a dongle the unit follows what else it forwards**: two packs at 2 and 3 put an EB80T at 4 (#839),
and an AC011E-01 sat at 4 where nobody knows unit 3. So setup sweeps the units once and names each by what it
answers (`src/sungrow_modbus/sweep.py`): 2 to 4 always, past 4 while the unit before answered, at most to 10;
over the cable the units fixed by kind. A pack and a bridge refuse the other kinds' registers
([bigz2012](../sources/sh10rs-b000v002p073-1p-bigz2012-anon-100029-battery-sungrow-winet-lan-summary.md),
[KuzonCode](../sources/sh10rs-b000v002p073-1p-kuzoncode-anon-290017-battery-sbh300-winet-wlan-summary.md)), so asking
an answering unit for every kind costs a refusal each.

Sub-devices are found again whenever an entry's endpoint changes. So moving
to a cable keeps the pack, and loses a wallbox the dongle was carrying; one
with an address of its own is read there, as an entry of its own.

One the entry has had before and that missed its setup is asked for again, less and less often, and the entry
reloads when it answers (`custom_components/sungrow_modbus/subdevice_retry.py`). One never seen is not: each unit
nobody answers on costs a timeout, and an inverter without an SBR drops the connection on one.

**A busy answer names nothing.** 0x04 or 0x06 from a unit ([a busy dongle](failed-read-is-not-refusal.md)) is asked once
more, after the inverter answers and the backoff's first step (`src/sungrow_modbus/prober.py`), also where the unit
answered before: a pack whose device type code came back busy would be no pack. A unit busy still is `busy` in the
sweep's record: not an answer, so the sweep does not walk on past 4 on it; not silence, so it is never kept. A kind its
probe left open there is looked for again as if the entry had had it (`Found.unsettled`, `tests/test_sweep.py`,
`tests/test_prober.py`, `tests/test_subdevice_retry.py`). Not seen at a house: read from the code against simulated
links.

## One entry, one endpoint

One config entry is **one inverter, reached through one Modbus endpoint**
(host + port) at a time, plus the devices discovered on it. That is exactly
the set that shares one serialized connection ([contention](contention.md)).
The unique id is the inverter's serial. The endpoint is the owner's choice
and can change without losing anything (Reconfigure, or Add integration
finding it elsewhere).
