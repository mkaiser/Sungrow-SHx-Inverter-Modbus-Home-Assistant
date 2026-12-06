---
type: query
title: "Does a busy WiNet-S refuse with 0x04?"
tags: [winet-s, contention, answered]
created: '2026-10-29'
query: "Are the 0x04 refusals through firetribe's WiNet-S contention, or the dongle refusing?"
results_count: 3
---

# Does a busy WiNet-S refuse with 0x04?

**Answered: yes.** At [firetribe](../entities/installation-firetribe.md), through a
[WiNet-S](../entities/device-winet-s.md) that a wallbox and a second Home Assistant
also poll, three holding blocks answered in some rounds of the block read test and
were refused with an exception in others, every control write of leg B was refused
with 0x04, and so was one read of 13074 -- yet the forced charge command was written
and obeyed. [Source](../sources/sh60rt-v112-b001v000p023-3p-firetribe-anon-56336064800-battery-sbr096-winet-lan-summary.md).

A refusal that comes and goes on the same register is not the register being
absent. If it is the dongle answering 0x04 when another client holds the inverter,
then on a WiNet-S 0x04 joins 0x06 as an
[answer that settles nothing](../concepts/failed-read-is-not-refusal.md), and a probe
must not read it as "not there".

Measured on [gerd](../entities/installation-gerd.md)'s WiNet-S on 2026-10-29, reads
only: holding 13002 x17, 13050 x51 and 33149 x2, six rounds each. One client: 18 of
18 answered. Three clients at once: 23 and then 25 of 54 refused with **0x04**, the
rest answered, twice over with a quiet minute between. So through a busy WiNet-S
0x04 says "busy", and the library retries it and never records it as "not there"
(`model.SETTLES_NOTHING`, with 0x06). A 0x04 to a **write** cannot be told apart
from an out-of-range refusal there, which matters to the
[13074](../entities/register-13074.md) write-scale probe.

The same four registers came and went at [GalKar](../entities/installation-galkar.md)'s SH15T on
2026-10-31: holding 13002, 13050, 33047 and 33149 answered in some rounds of the block read test
and were refused in others, the four power controls' writes and a read of 13074 were refused
with 0x04, and the forced charge was written and obeyed.
[Source](../sources/sh15t-b000v000p071-3p-galkar-anon-30195315022-battery-sbh150-winet-lan-summary.md).

On 2026-11-23, with the YAML package polling too, the same house saw it again: the same four registers came and
went, six readback writes were refused with 0x04, and so were the check's write of 33208 and five of its
restore, outcome 5, while the export limit, PV cut and forced charge were obeyed. [Source](../sources/sh15t-b000v000p071-3p-galkar-anon-30195315022-battery-sbh150-winet-lan-2-summary.md).

At gerd on 2026-11-03, with nothing else polling, the dongle's capability test had the
forced-charging window's write of 33211 refused with 0x04 and the stop refused with an
exception, where the same dongle had stopped the inverter in 4.1 s two days before.
[Source](../sources/sh80rt-v112-b001v000p022-3p-gerd-anon-00267885816-battery-sbr096-wallbox-winet-wlan-3-summary.md).

At [ra1k-0](../entities/installation-ra1k-0.md) on 2026-11-10, with the owner's iHomeManager
polling the inverter too, the charge window's write of 33209 and the discharge window's of 33155
were refused with 0x04, and so were the five restore writes of 33209, each of the value it held.
Through the dongle nothing could say whether any landed, and the run ended with outcome 5.
[Source](../sources/sh20t-b000v000p071-3p-ra1k-0-anon-94125810090-battery-sbh400-winet-wlan-3-summary.md).

At [Omar](../entities/installation-omar.md)'s SH10T on P041, through a WiNet-S2 behind a Modbus proxy that
iHomeManager and evcc poll too, twelve holding blocks came and went with 0x04 in the block read test on 2026-11-29.
On 2026-12-04, with this entry's polling held off for the test, none did; on 2026-12-05, with it polling again, the
log shows the same holding blocks refused with 0x04 now and then.
[First](../sources/sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-direct-lan-summary.md),
[second reading](../sources/sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-winet-lan-summary.md).
One such refusal took every control on that house's control dashboard unavailable, so a component that has
answered before now keeps its entities on their last value through `UNSETTLED_POLLS` polls in a row of 0x04 or
0x06 (`coordinator.TransitionLog`, `custom_components/sungrow_modbus/coordinator.py`).
