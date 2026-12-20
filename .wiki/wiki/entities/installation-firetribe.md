---
type: entity
title: Installation firetribe
tags: [installation, firetribe]
created: '2026-10-29'
---

# Installation firetribe

An [SH6.0RT-V112](device-sh-rt.md) on [P023](firmware-sapphire-h-b001-v000-p023.md) with an
[SBR096](device-sbr-battery.md), read from Home Assistant on the cable and through the
[WiNet-S](device-winet-s.md) on Ethernet, issues #784 and #786. Both paths are in use at once: a
WARP3 wallbox and a second Home Assistant poll the WiNet-S, and this Home Assistant the
inverter's own port, a month later through a Modbus proxy.

Since December 2026 an SH5.0RT without a battery feeds the same house, retrofitted: no cluster cable,
its output on channel 2 of the DTSU666-20 only the SH6.0RT reads (discussion #809). The house runs the
integration's Site with both inverters on it; the owner's picture of it (#786) was taken with 79 W of PV, so it says
nothing about the sums. **Not read yet**: what
33500 says at such a pair, and whether 13008 leaves a retrofitted *Sungrow* out as it leaves out
[KuzonCode](installation-kuzoncode.md)'s SolaX. The owner saw the load and the corrected load agree, both
wrong, with channel 2 and the inverter's own sensor both named; a clamp fitted the wrong way round would do
that, and so would both reading 0. No diagnosis covers the pair.

## Diagnoses

- [SH6.0RT-V112, B001.V000.P023, firetribe, the inverter's own LAN port](../sources/sh60rt-v112-b001v000p023-3p-firetribe-anon-56336064800-battery-sbr096-meter-direct-lan-summary.md)
- [SH6.0RT-V112, B001.V000.P023, firetribe, a WiNet-S on Ethernet](../sources/sh60rt-v112-b001v000p023-3p-firetribe-anon-56336064800-battery-sbr096-winet-lan-summary.md)
- [SH6.0RT-V112, B001.V000.P023, firetribe, through a Modbus proxy, second cable reading](../sources/sh60rt-v112-b001v000p023-3p-firetribe-anon-56336064800-battery-sbr096-meter-direct-lan-2-summary.md)
- [SH6.0RT-V112, B001.V000.P023, firetribe, through a Modbus proxy, third cable reading](../sources/sh60rt-v112-b001v000p023-3p-firetribe-anon-56336064800-battery-sbr096-meter-direct-lan-3-summary.md)

## What it shows

- The first SH6.0RT-V112 in the corpus: every block answers on the cable.
- The first SH6.0RT-V112 capability test ([second reading](../sources/sh60rt-v112-b001v000p023-3p-firetribe-anon-56336064800-battery-sbr096-meter-direct-lan-2-summary.md)): [13074](register-13074.md) writes in
  10 W counts on a 6 kW inverter, and the discharge windows obey on P023. A charge of about 5.3 kW that the run
  did not command spoiled its forced charge check.
- **Eight runs over three days** ([third reading](../sources/sh60rt-v112-b001v000p023-3p-firetribe-anon-56336064800-battery-sbr096-meter-direct-lan-3-summary.md)): the forced charge (1248 W for 1250 W) and discharge
  (1251 W), the export limit's effect (2328.5 → 1134.5 W under 1250 W) and the charge ceiling all did as told,
  nothing was left unrestored, and every plausibility check matched but one: the battery's level fell while 1 kWh
  went in, twice, near empty ([open](../queries/does-the-battery-level-fall-while-charging-near-empty.md)).
- Through the busy WiNet-S, holding reads and control writes were refused with
  **0x04** in some attempts, while the forced charge was obeyed: a busy
  dongle's 0x04, reproduced at gerd. See
  [busy WiNet-S](../queries/does-a-busy-winet-s-refuse-with-0x04.md).
