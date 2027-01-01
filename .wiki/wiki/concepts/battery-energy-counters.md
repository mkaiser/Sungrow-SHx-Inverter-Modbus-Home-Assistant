---
type: concept
title: The inverter's battery counters are exact on the SH-RT, not everywhere else
tags: [counters, battery, sh-rt, sh-t, sh-rs]
created: '2026-12-21'
---

# The inverter's battery counters are exact on the SH-RT, not everywhere else

The inverter keeps lifetime totals of the battery's charge (13041) and discharge (13027), and the battery keeps its own.
Compared over the 33 inverters in `device-diagnosis/results/inverter/` whose document holds both, one reading each:

| Series | Inverters | Inverter against battery |
| --- | --- | --- |
| [SH-RT](../entities/device-sh-rt.md) | 14, all with an [SBR](../entities/device-sbr-battery.md) | equal to within 1 kWh, up to 32,571 kWh |
| [SH-T](../entities/device-sh-t.md) | 8 with an [SBH](../entities/device-sbh-battery.md) | charge -1.6 to +1.7 %, discharge -6.1 to +5.7 %, in both directions |
| [SH-RS](../entities/device-sh-rs.md) with one battery | 4 | charge -7.6 to +1.1 %, discharge 0 to -9.9 % |

Since then the first SH-RS with every battery read, [bigz2012](../entities/installation-bigz2012.md)'s SH10RS with two SBR224,
**agrees exactly**: 22,360.2 kWh discharged against the stacks' 22,360.5, and the charge to the last digit once its missing wrap
is added ([the reading](../sources/sh10rs-b000v002p073-1p-bigz2012-anon-100029-battery-sungrow-winet-lan-2-summary.md)). So being an SH-RS does not make the pair wrong.

- **More out than in is possible in the inverter's pair**: 101.9 % at [oliver-graf](../entities/installation-oliver-graf.md)'s
  SH25T. The battery's own pair never exceeds 100 %, so it is the one to trust on an SH-T or SH-RS.
- **It is not the transport**: oliver-graf's was read over RS485 and [icefest](../entities/installation-icefest.md)'s SH6.0RS
  as well, and both are off.
- **Whether series or battery decides is open**: no SH-RT with an SBH is in the corpus. An SBR alone does not make it exact:
  icefest's SH6.0RS has one.

## Two things that look like this and are not

- **A wrong high word** moves 13041 by a multiple of 6553.6 kWh
  ([a million kWh is not a reading](a-million-kwh-is-not-a-reading.md)). Undone, [bigz2012](../entities/installation-bigz2012.md)
  goes from 141 % to 97.6 % discharged of charged and [brendan](../entities/installation-brendan.md) from 199 % to 98.3 %.
- **Several batteries**: the document holds the first one's counters, the inverter counts all. bigz2012's two SBR224 make
  the inverter's total 1.98 times the first pack's, and equal to both together ([the reading](../sources/sh10rs-b000v002p073-1p-bigz2012-anon-100029-battery-sungrow-winet-lan-2-summary.md)), [adelin](../entities/installation-adelin.md)'s three SBS050 2.3 times.
  Brendan's and [Maximo101](../entities/installation-maximo101.md)'s two make it 3.3 and 3.2 times, which two equal
  batteries do not explain. An anonymous SH20T with an SBR stands at 3.2 times, its number of batteries unchecked.
