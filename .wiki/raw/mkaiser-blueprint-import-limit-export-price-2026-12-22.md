# Grid import limit and negative export price blueprints on hardware, mkaiser's SH10RT, 2026-12-22

From the development instance (`config-real`, :8125, integration from the tree at 01ba9b1) against the inverter's own
LAN port, with the maintainer's leave. Blueprints as `modes.py` copied them on 2026-12-21 (same content as the tree,
re-serialised). Price is a stand-in `input_number.test_export_price` (-100..100), threshold 0. Times are CET.

Set up in `config-real`: script *Grid import limit 2000 W* from `grid_import_limit.yaml`; automations *Negative export
price, no feed-in* (enabled) and *Negative export price, stop* (disabled) from `negative_export_price.yaml`.

## Start of Home Assistant, price above the threshold

- 10:35:12 the *no feed-in* automation ran on the `homeassistant: start` trigger with the price at 10 (the helper's
  first-boot value). It wrote: feed-in limitation switch **on** and the limit **10000 W** (its maximum, the
  `normal_limit` default of 100000 clamped). The day before (2026-12-21 11:04 snapshot and restore) the switch was
  **off** with 10000 W held.
- So with the price above the threshold at a start, the blueprint turns feed-in limitation on at the maximum where
  the owner had it off. No change in power at the maximum, but a changed setting the owner did not ask for.
- First snapshot 10:35:15: self-consumption / stop, forced power 0 W, import limit 20000 W, feed-in switch on at
  10000 W, running, battery 10.3 % charging 2026 W, export 128 W, load 1082 W, PV 3410 W.

## Grid import limit, 1000 W, under a 4500 W forced charge

The script set to 1000 W rather than 2000 W: PV was about 3.4 kW, so a 4500 W charge alone imported only about 2.2 kW.
Restore note entries for every control touched; ha_watch put them back at the end. Samples every 5 s (the integration
polls every 10 s, so values come in pairs).

- 10:36:32 *Grid import limit 1000 W* pressed: the limit read 1000 W by 10:36:37 (20000 W before). No notification,
  no retry in the log.
- 10:36:52 *Charge battery* (4500 W, 18 min) pressed: forced / charge / 4500 W by 10:37:07.
- 10:37:17 to 10:40:54, forced charge under the cap: import at 1067, 1254, 1091, 933, 1155, 1204, 1093, 1202, 1017,
  1007, 923, 852, 648, **1365**, **1806**, 1090, 1051, 1037, 1003, 913, 1337, 1180, 1082 W; the battery took 1733 to
  3671 W instead of 4500; load 565-1150 W. So the cap held around 1000 W, with excursions of up to 0.8 kW lasting
  one or two polls (10:39:23-10:39:38) while PV changed. The 2000 W run of 2026-11-07 (register 32998 directly) held
  1978 W.
- 10:40:54 *Self-consumption* pressed (the charge script turned off, so its timed end did not write again):
  self-consumption / stop by 10:40:59, import 133 W by 10:41:04. Forced power stays 4500 W, as on 2026-12-21.
- 10:41:24 restore: EMS mode, command, forced power 0 W, import limit 20000 W, feed-in limit 10000 W, feed-in switch
  off, each written and read back. Exit 0.

## Negative export price, reaction *no feed-in*, during a 2000 W discharge

The discharge (the *Discharge battery* script, 2000 W, 3 min) only to make export for the reaction to take away.

- 10:42:39 discharge pressed: forced / discharge / 2000 W by 10:42:44, export 3433 W by 10:42:54.
- 10:43:04 price set to -5: switch **on** and limit **0 W** by 10:43:09 (the limit's minimum). Export 3876 W at
  10:43:14, then **0-23 W from 10:43:19** to 10:44:04. The battery went to **0 W** (it stayed in forced discharge) and PV
  fell from 2719 to 700-815 W, the house's 630-750 W. On 2026-12-21 the *No feed-in* script under a discharge held
  the battery at the house's load (141-168 W) instead; this time PV covered the house.
- 10:44:04 price set to 5: limit **10000 W** by 10:44:09, switch left on. Export back at 2759 W by 10:44:19, 3345 W
  by 10:44:39: about 15 s.
- 10:45:05 the discharge script turned off and *Self-consumption* pressed; 10:45:20 restore of EMS mode, command,
  forced power 0 W, feed-in limit 10000 W, switch off, each read back. Exit 0. No notification, no retry.

## Negative export price, reaction *stop*

*No feed-in* automation off, *stop* automation on; no discharge.

- 10:46:26 price set to -5: PV 1679 W to **0 W** by 10:46:31, running state **`key_stop`** by 10:46:36 (not `stop`),
  the house's 600-680 W all from the grid.
- 10:47:56 price set to 5: **`standby`** by 10:48:01, **`starting`** at 10:50:12, **`running`** at 10:51:14 (PV
  506 W, 1333 W by 10:51:29). 3 min 18 s from the start command to Running, as the forced startup's 208 s on
  2026-11-16. Nothing in between: no retry, no notification.
- 10:50:27 *stop* automation off, restore of feed-in limit and switch (untouched) read back. Exit 0.

**The start guard does not know `key_stop`.** At a start of Home Assistant the blueprint skips the action when
`is_state(state_entity, 'stop') == negative`. A stop command leaves this SH10RT in `key_stop` (code 0x0002 or
0x1300 in `RUNNING_STATES`), so with the price back above the threshold at a start, `False == False` skips the
start: an inverter stopped while Home Assistant was down, or whose price recovered during a restart, stays stopped
until the price next crosses the threshold.

## A start of Home Assistant with the inverter in Key stop, the fixed blueprint

The guard changed to `is_state(state_entity, ['stop', 'key_stop'])` and the fixed file copied into `config-real`; the
*stop* automation on, the price helper without an initial value so it keeps its state across a start.

- 10:54:38 price -5: `key_stop` by 10:54:43, PV 0 W by 10:54:48.
- 10:55:03 the automation turned off, price set to 5, the automation turned on again: no trigger, as while Home
  Assistant is down. Still `key_stop`.
- 10:55:13 `homeassistant.restart`: the `make dev-real` instance exited and stayed down (`doc/development.md`,
  *Pitfalls*, already says so); started again by hand at about 10:57.
- 10:57:24 on the start trigger the automation ran and requested the start (`start_inverter` by an automation).
  `standby` by 10:58:04, `starting` at 10:59:39, **`running`** by 11:01:14 with PV 1341 W: about 3 min 50 s.
- Both test automations turned off; every control read as before the session's first write (self-consumption /
  stop, forced power 0 W, import limit 20000 W, feed-in switch off at 10000 W). The instance stopped.
