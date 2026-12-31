---
type: entity
title: Register 30230 (global MPP scan)
tags: [register, holding, mpp-scan, firmware-gated, undocumented]
created: '2026-12-24'
---

# Register 30230 (global MPP scan)

Holding register 30230 starts one global MPP scan when written `0xAA`, and the inverter writes `0x55` back by itself.
**It is not in Sungrow's protocol document**: no hybrid protocol from V1.1.2 to V1.1.17, no SG protocol and no
SH user manual names it; owners found it by what iSolarCloud writes (discussion #261, #819). The YAML package read and
wrote it in 2025 and dropped it as not working; the measurement below says it works.

## Measured

On the maintainer's [SH10RT](device-sh-rt.md) on [P020](firmware-sapphire-h-b001-v000-p020.md), over the cable, with
about 220 W of PV ([the measurement](../sources/mkaiser-global-mpp-scan-2026-12-24-summary.md)):

- It reads **0x55** before any write, and again by the next read after one: a readback of 0xAA is never seen.
- **A write of 0xAA starts a scan**: within 0.4-1.6 s both trackers swept their voltage (MPPT1 358-518 V, MPPT2
  277-518 V, from 414 V and 471 V), total DC power read 0 W twice, and both settled about 1.6 s after the write.
- The capability test's check, run alone, confirmed it: MPPT2 from 481 V to 369 V.

On four more inverters, one hand write each ([the sites](../sources/global-mpp-scan-sites-2026-12-24-summary.md)):
bar12's SH10RT-20 and fwitten's master and slave on [P023](firmware-sapphire-h-b001-v000-p023.md), gerd's SH8.0RT-V112
on [P022](firmware-sapphire-h-b001-v000-p022.md). Each read 0x55, swept both trackers with DC power at 0 W for a moment,
and was back at full PV within 1.4-2.2 s. **Through bar12's [WiNet-S](device-winet-s.md)** 30230 reads 0x55 too, the
write is taken, and the sweep shows in the dongle's readings.

On an [MG6RL](device-mg.md) on [BARITE-H P021](firmware-barite-h-b001-v001-p021.md) through a WiNet-S2, the capability test's check: tracker 2 from 297 V to 137 V
([the run](../sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-2-summary.md)), the first MG.

On an SH15T on [PEARL-H 01.30](firmware-pearl-h-01011-01-30.md) over RS485, the capability test's check: tracker 2 from 81 V to 839 V
([the reading](../sources/sh15t-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan-summary.md)).

On an SH15T on [PEARL-H 01.31](firmware-pearl-h-01011-01-31.md) through a WiNet-S: tracker 1 from 327 V to 780 V
([the reading](../sources/sh15t-3p-brucesm-anon-307672-battery-sbh400-winet-wlan-summary.md)). On an SH25T on [P071](firmware-pearl-h-b000-v000-p071.md) through a
WiNet-S2: tracker 1 from 445 V to 306 V ([the reading](../sources/sh25t-b000v000p071-3p-adam-grieger-anon-542140-battery-sungrow-winet-lan-summary.md)). On an SH15T on P069 through a
WiNet-S no tracker left its range in the 10 s after the write, which through a dongle's cache says nothing
([the reading](../sources/sh15t-b000v000p069-3p-jusmop-anon-401780-battery-sbr224-winet-wlan-2-summary.md)).

The same check on two more SH-T firmwares: on [P071](firmware-pearl-h-b000-v000-p071.md) over RS485, tracker 2 from
656 V to 323 V ([oliver-graf](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-112917-battery-sbh400-meter-rs485-summary.md)), and on [P073](firmware-pearl-h-b000-v000-p073.md) through a WiNet-S2, tracker 1
from 608 V to 222 V ([the reading](../sources/sh15t-b000v000p073-3p-anonymous-anon-400533-battery-sbh200-winet-lan-summary.md)) and, on a second one,
tracker 2 from 574 V to 324 V ([Tobi](../sources/sh15t-b000v000p073-3p-tobi-anon-386851-battery-sbh100-winet-lan-summary.md)).

Not measured: a scan with the battery charging or discharging hard, or on any other firmware.

## In the code

- `InverterGlobalMppScan` (`src/sungrow_modbus/hybrid_inverter/registers.py`), polled every 600 s only so that
  `Capability.GLOBAL_MPP_SCAN` can be probed; granted only by a mode code (`GRANTED_ONLY_BY`).
- The button *Start global MPP scan* (`scripts/generate/tables/writes.py`, `BUTTONS`), gated by
  `GLOBAL_MPP_SCAN_CONTROL`: granted on P020, P022, P023 and the SH-T's P071, P073 and version 1 01.30 (`CONFIRMED_ON_FIRMWARE`), and elsewhere only where a
  device's own capability test watched a scan (`capability_test.unlock`).
- The capability test's *global MPP scan* check (`src/sungrow_modbus/capability_test/effects_scan.py`) writes 0xAA with
  at least 100 W of PV and confirms where a tracker's voltage leaves its own range by 30 V and 10 %; through a dongle,
  nothing seen is *could not tell*. Never restored (`NEVER_SNAPSHOTTED`).
