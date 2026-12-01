---
type: source
title: mkaiser-pack-units-2026-12-01.md
source_path: raw/mkaiser-pack-units-2026-12-01.md
ingested: '2026-12-01'
created: '2026-12-01'
tags: [battery, unit-id, sh10rt, sapphire-h-b001-v000-p020, mkaiser, transport]
---

# What units 200 and 2 answer without a Sungrow pack, mkaiser, 2026-12-01

`.wiki/raw/mkaiser-pack-units-2026-12-01.md`: [mkaiser](../entities/installation-mkaiser.md)'s
[SH10RT](../entities/device-sh-rt.md) on [P020](../entities/firmware-sapphire-h-b001-v000-p020.md) with a
Pylontech Force H1 and no SBR, over its own LAN port, read-only, while production Home Assistant polled
through its proxy.

| Claim | Evidence | Status |
| --- | --- | --- |
| **Asked for a unit id with nothing behind it, the inverter closes the TCP connection** rather than sending an exception | the pack voltage (10741) at unit 200 and at unit 2: "connection lost before response" in 0.2-0.5 s, two of two at each, with unit 1 answering 5000 immediately before and after | one inverter, one firmware |
| It is not contention | each failure immediate and at the same unit, unit 1 fine on both sides, the second run after 90 s of quiet | established |
| A drop is classified `no answer` | `diagnosis.failure_state`: a `ModbusConnectionError` is not an exception response | by the code |

So no read at this house can tell a third-party pack from a lost read. Changed because of it: the filename
no longer names a third-party pack at all (`diagnosis_document._battery_word`); the make is the owner's
answer, and `device-diagnosis/devices-wanted.md` counts third-party packs from it
(`scripts/generate/generate_devices_wanted.py`). See
[a failed read is not a refusal](../concepts/failed-read-is-not-refusal.md).
