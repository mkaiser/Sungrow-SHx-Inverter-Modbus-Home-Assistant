---
type: query
title: "Do models on one firmware answer alike?"
tags: [firmware, capability, battery, answered]
created: '2026-11-05'
query: "Do inverters, and battery packs, on the same firmware version answer the same registers, whatever the model?"
results_count: 9
---

# Do models on one firmware answer alike?

**Answered, so far: yes.** `doc/firmware_support.md` pools every diagnosis by
platform and firmware, split by link, and replays each one's register dump
through the integration's decoding and capability probe
(`scripts/generate/generate_firmware_support.py`). Wherever two models on one
firmware were both diagnosed over the same kind of link, they answered every
inverter entity's registers alike, once what a house has fitted is set aside.

**A Logger is a link of its own.** On [PEARL-H P067](../entities/firmware-pearl-h-b000-v000-p067.md) the two
houses read through a Logger do not answer the grid power or the communication module's firmware, and the SH15T
behind a WiNet-S does (`device-diagnosis/results/inverter/`, the two P067 documents named `-logger`). So the page
gives a Logger its own column, by the owner's answer: no register tells it from a WiNet-S.

Six columns pool more than one model, and only these test the question:

| Platform, firmware, link | Models |
| --- | --- |
| [SAPPHIRE-H P020](../entities/firmware-sapphire-h-b001-v000-p020.md), direct | SH10RT, SH10RT-V112 |
| [SAPPHIRE-H P022](../entities/firmware-sapphire-h-b001-v000-p022.md), direct | SH6.0RT-20, SH8.0RT-V112 |
| [SAPPHIRE-H P023](../entities/firmware-sapphire-h-b001-v000-p023.md), direct | SH10RT, SH10RT-20, SH10RT-V112, SH5.0RT-V112, SH6.0RT-V112, SH8.0RT-V112 |
| [SAPPHIRE-H P023](../entities/firmware-sapphire-h-b001-v000-p023.md), WiNet-S | SH10RT-20, SH10RT-V112, SH5.0RT-V112, SH6.0RT-V112 |
| [PEARL-H P071](../entities/firmware-pearl-h-b000-v000-p071.md), WiNet-S | SH15T, SH20T |
| [PEARL-H P067](../entities/firmware-pearl-h-b000-v000-p067.md), Logger | SH15T, SH25T |

What does move is the firmware, within one platform and one link: the PV cut
at [register 31211](../entities/register-31211.md) is absent on P020 and
present from P022. That
[01011.95.03](../entities/firmware-sapphire-h-01011-95-03.md) lacks the
firmware block is recorded in `ABSENT_ON_FIRMWARE`
(`src/sungrow_modbus/hybrid_inverter/capabilities.py`), but the page no longer
lists it as a difference: its dumps hold the block as words that did not read,
and a document before schema 31 cannot tell a refusal from a lost read, so
such a ✗ never counts ([a failed read is not a refusal](../concepts/failed-read-is-not-refusal.md)).

**Battery packs: yes, too.** The pack table columns by BCU firmware, the
string the inverter reports at 13280, with the model the capacity register
matches. Four columns pool more than one pack model and none is split:
`SBRBCU-S_22011.01.27` over the cable (SBR096, SBR128, SBR256),
`SBRBCU-S_22011.01.30` over the cable (SBR064, SBR096, SBR128, SBR160,
SBR224) and through a dongle, and `SBHBCU-S_22011.04.11` through a dongle
(SBH150, SBH200, SBH400). Across the SBR firmware nothing moves; what moves
is the link, as the [SBR page](../entities/device-sbr-battery.md) records:
unit 2 refuses the cell and module blocks for an
[SBH](../entities/device-sbh-battery.md) as for an SBR.

**Still open:** the SUNSTONE-H firmware seen so far each have one model
(SH6.0RS on P068, SH10RS on P059, P065 and P067), and every SH-RS and SH-T
reading went through a WiNet-S. A second model on one of those firmware, or
any of them over a cable, would test it there. No SBH pack has been read over
a cable, so whether its unit 200 answers the cell and module blocks is
untested.

What the method cannot see is listed on the page: an address no dump reached
is untested; a register that reports a part the house lacks (a meter, a
Sungrow pack, a communication module) is *not fitted*; and the masked serial
and the padded strings at 2613 and 2629 ([padded
frames](../concepts/padded-frames.md)) are untested by construction.
