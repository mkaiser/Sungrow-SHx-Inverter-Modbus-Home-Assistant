# The blueprint modes on hardware, mkaiser's SH10RT, 2026-12-21

From the development instance (`config-real`, :8125, integration 0.1.82 from the tree, commit 53dc6f1) against the
inverter's own LAN port, with the maintainer's leave. The production Home Assistant polled through its modbus-proxy
meanwhile. The six scripts were made by the dashboard's *Add these for me*, in a browser. Times are CET.

Snapshot at 11:04: EMS mode self-consumption, command stop, forced power 0 W, discharge limit 5000 W, charge limit 4500 W,
feed-in limitation off with 10000 W held, battery 0.0 %, PV 773 W, load 501 W.

The device is called "SH10RT" and stands in an area, so its entity ids start with `hwr_sh10rt_` while the scripts are
`script.sh10rt_...`: the script id comes from the device's name alone.

## Charge battery, 4500 W for 18 min

- 11:07:17 pressed. First sample after, 11:07:32: forced / charge / 4500 W, battery -4500 W, meter +4463 W.
- Steady at -4500 to -4502 W to 11:25:17; level 0.0 % to 9.1 %.
- 11:25:32: self-consumption / stop, script ended, battery +129 W. The end came by itself within 15 s of the 18 min.
- The forced power stays at 4500 W afterwards; without forced mode it does nothing.

## Hold, self-consumption, bypass

House 560-590 W, PV 456-486 W, level 10.3 %; each value from the poll after the press.

- **Hold battery**, 11:25:57: discharge limit 5000 to 10 W by 11:26:02, battery +159 W to 0 W by 11:26:07, import 18 to 155 W.
- **Self-consumption**, 11:26:33: limit back to 5000 W (the number's maximum) by 11:26:38, battery 0 to +194 W by 11:26:43.
- **Bypass** (a script made for this from the same blueprint), 11:26:58: forced / stop by 11:27:03, battery +199 W to 0 W by 11:27:13.

## Discharge, and the feed-in modes during it

- **Discharge battery**, 2000 W for 3 min, 11:27:36: forced / discharge / 2000 W by 11:27:41, battery +2001 W and export 1766 W by
  11:27:46, steady to 11:28:31.
- **No feed-in**, 11:28:21, during that discharge: switch on and limit 0 W by 11:28:26, export 1801 W to 0 W by 11:28:36. The inverter
  held the battery back to 141-168 W, just the house, and stayed in forced mode.
- **Maximum feed-in**, 11:29:02: limit 10000 W by 11:29:07 (the number's maximum, at the stored write scale of ten), export 981 W by
  11:29:12, 1444 W by 11:29:22, 1804 W by 11:29:32: a ramp of about 25 s.
- The discharge ended by itself: self-consumption / stop, script ended, at the sample of 11:30:51 (due 11:30:40).

## Restored

Forced power 0 W and feed-in limitation off by hand at 11:30:51; at 11:30:59 every control read as in the 11:04 snapshot. No write was
lost, no script retried, no notification, no error in the log. Not run: *Grid import limit*, *Negative export price*, any of them
through a WiNet-S, and a restart of Home Assistant during a timed mode.
