---
type: source
title: mkaiser-self-consumption-balance-2026-12-24.md
source_path: raw/mkaiser-self-consumption-balance-2026-12-24.md
ingested: '2026-12-24'
created: '2026-12-24'
tags: [mkaiser, sapphire-h-b001-v000-p020, self-consumption, register-13034]
---

# The maintainer's SH10RT: the inverter's self consumption two ways

`.wiki/raw/mkaiser-self-consumption-balance-2026-12-24.md`: three minutes of reads at
[mkaiser](../entities/installation-mkaiser.md), on [P020](../entities/firmware-sapphire-h-b001-v000-p020.md), over the
cable, for #820, where an inverter without a meter of its own showed its whole PV power as its self consumption.

| Fact | Evidence |
| --- | --- |
| **PV + battery − AC output (13034) equals PV + battery − export − load** on the meter's own inverter | 36 samples every 5 s: medians 200 W and 198 W, each sample within about 15 W |
| The battery was idle and the house importing | battery 0 W, import 1910-1982 W, PV 255-405 W |
| **Not covered here** | a moving battery, and Standby at night: [the diagnoses cover both](../concepts/inverter-self-consumption.md) |

The second needs no meter, so it holds on a cluster slave or an independent inverter too; the first does not
(`Derived.inverter_self_consumption`, `src/sungrow_modbus/hybrid_inverter/derived.py`).
