---
type: query
title: "Does writing 33213 drop the link at peter-sm?"
tags: [contention, charge-window, peter-sm, sapphire-h-b001-v000-p023, open]
created: '2026-11-02'
query: "Is the connection lost on the charge window's write of 33213 at peter-sm the register's doing or the link's?"
results_count: 16
---

# Does writing 33213 drop the link at peter-sm?

**Open.** Both capability tests at [peter-sm](../entities/installation-peter-sm.md) on 2026-11-02,
13 minutes apart over the inverter's own LAN port on
[P023](../entities/firmware-sapphire-h-b001-v000-p023.md), lost the connection on the same write:
window 1's end minute, register 33213, after the start hour, start minute and end hour
(33210-33212) had been written and before the enable. The check reported "could not tell", and
the restore put every word back
([sixth reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-5-summary.md),
[seventh](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-6-summary.md)).
A third run, on 2026-11-07 with integration 0.1.0a27, lost it on the same write again, with
word 36, and restored every word
([tenth reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-thirdparty-meter-direct-lan-summary.md)).
Three more runs, on 2026-11-08 and 2026-11-09 with integrations up to 0.1.0a32, lost it on the
same write (words 59, 21 and 18), each with this entry's polling held off, and restored every word
([twelfth](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-10-summary.md),
[thirteenth](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-11-summary.md),
[fifteenth](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-13-summary.md) readings).
Three more, on 2026-11-09 and 2026-11-10 with integrations 0.1.0a33 to 0.1.0a36, lost it on the
same write (words 3, 30 and 19) and restored every word
([sixteenth](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-14-summary.md),
[seventeenth](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-15-summary.md),
[eighteenth](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-16-summary.md) readings).
A tenth, on 2026-11-15 with 0.1.0a40, lost it on the same write (word 56) and restored every word
([twentieth reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-18-summary.md)).
Three more, on 2026-11-16 (words 29 and 48) and 2026-11-18 after dark (word 51), lost it on the
same write and restored every word
([twenty-first](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-19-summary.md),
[twenty-second](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-20-summary.md),
[twenty-third](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-21-summary.md) readings).
A fourteenth, on 2026-11-24 without PV (word 49), lost it again. In the run half an hour before, which did not
write 33213, the discharge window's first write (33154) lost the connection all the same, so **33154's loss
does not need 33213's before it** ([twenty-fourth reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-22-summary.md)).
A fifteenth, on 2026-12-21 after dark, minutes after an update to `.95.15` (word 13), lost it too, with the owner's
automation stopped ([twenty-eighth reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-26-summary.md)).
Fifteen of fifteen attempts, morning, afternoon, evening and night. A fourteenth-reading run did not try it:
the owner's own charge schedule was on.

**Those three runs also lost the connection elsewhere**, where the earlier ones had not: the
write of 13059 once, EMS mode 3's write of 13050 twice, and a write of 33047 above its bound
twice, among the write-path checks that 0.1.0a33 added. In the twentieth reading EMS mode 3
went through and 33047 lost the connection a third time. **After each of those, the next write
went through at once.** After 33213 it did not: the discharge-window check that follows read the
house for 20 s, readings that vary, so the link answered reads, and then lost the connection on
its first write (33154 or 33155) in all four runs
([sixteenth](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-14-summary.md),
[eighteenth](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-16-summary.md)
readings, and the twentieth). Between the two, the window's undo writes only its enable.

The same write lost the connection once at [mkaiser](../entities/installation-mkaiser.md) on
[P020](../entities/firmware-sapphire-h-b001-v000-p020.md), and went through on the next run
that evening, among losses at three other addresses ([third reading](../sources/sh10rt-b001v000p020-3p-anonymous-anon-37323352958-battery-unknown-meter-summary.md)).

Against the register: the same window, 33213 included, was written over the cable on P023 at
[fwitten](../entities/installation-fwitten.md), and the window did as it was told
([the diagnosis](../sources/sh10rt-v112-b001v000p023-3p-fwitten-anon-86493117545-battery-sbr096-meter-direct-lan-2-summary.md)).
For it: the same write fifteen times, where [contention](../concepts/contention.md) loses
the connection at a different address each time. Against it, since 0.1.0a33: this house now loses
the connection at other addresses too, so a link that drops on writes is in play; but only 33213
has dropped in every run that wrote it, 13050 went through in two runs of four and 33047 in one, and only
33213's loss is followed by a second one on the next check's write.

**The house has a second Modbus client on the same port**, the old YAML package on another Home Assistant, by the owner's account (#786,
2026-12-21), which no document of theirs had named; holding this entry's polling off does not hold that one off. A run that day lost no write at
all, 33213 not tried ([twenty-fifth reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-91477823483-battery-sbr160-meter-direct-lan-23-summary.md)).

In the fifteenth run EMS mode 4's write of 13050 was lost as well. Whether the YAML package still polled then is not recorded.

What answers it: with the YAML package's Home Assistant stopped, a run at peter-sm with only the charge window check
(`--charge-window`), and one single write of 33213's own held value; a loss on that write alone
is the register.
