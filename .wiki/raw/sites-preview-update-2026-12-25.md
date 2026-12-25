# bar12's, fwitten's and gerd's Home Assistants updated within the preview channel, 2026-12-25

Raw note. The maintainer asked for the three sites to go to the latest release from main. Over each site's WireGuard
tunnel from the devcontainer, one at a time; gerd's host proven by its SSH key first. Times are CET.

## Found

- **All three still install from the archived preview repository**, not from main, so the Marketplace offered them no
  release: gerd preview `5fa50bb` (0.1.59, Home Assistant 2026.11.3), fwitten `bc84988` (0.1.69, 2026.12.1), bar12
  `fd53d1b` (0.1.79, 2026.12.3). The preview's last commit, `62206c5`, is 0.1.88 with the handover repair.
- No diagnosis or capability test was running on any of them; all inverter entries are on `extended_auto_repeat`
  (gerd's wallbox entry on `read_only`), no control held by a test.

## Done

- At each, in turn: `update.install` on the preview's update entity (fwitten 21:35, bar12 21:39, gerd 21:43), a
  config check (valid), a restart. Afterwards every entry loaded (fwitten three, bar12 one, gerd two), the update
  entity at `62206c5`, and **no unique id changed and no entity left the registry**, compared before and after.
- The release's own id changes, shown in the *ids changed* repair: at fwitten `number.*_feed_in_limit` became
  `sensor.*_feed_in_limit` on master and slave, `sensor.*_master_external_ems_heartbeat` became a `number`. At bar12
  none. At gerd ten new entities (forced charging windows, wallbox window times, the EMS heartbeat number, *Look for
  new devices*), none gone.
- The `preview_handover` repair is raised on all three.

## Found after

- **gerd's wallbox entry has carried a `wallbox_capability_test_unfinished` repair since 2026-11-29**, fixable, with
  the snapshot charge current setpoint 32 A (holding 21203) and three-phase (holding 21204). Now the phase mode reads
  three-phase and the setpoint sensor 0 A with no car (the wallbox is managed by the inverter). Left as it was.
- **gerd's diagnostics download lists 40 id changes, all `fresh_beside_yaml`, stamped with this restart**: the old
  ids whose recorder history still sits under them. The options switch of 2026-11-25 (119 renamed, six by hand) came
  before the integration kept `id_changes`, so none of those pairs is in it, and they are the ones whose InfluxDB
  series are split.
- gerd's host: 3.8 GB of memory, about 1.9 GB available; 193 GB free disk. The newest backup holding the InfluxDB
  add-on is of 2026-11-24.

## Not done

- The switch to main (delete the entries, remove the preview, download main, restart, add again): never run
  anywhere yet; waits for the maintainer.
- gerd's InfluxDB copy: no dry run yet (needs the InfluxDB credentials and a fresh backup).

## gerd's wallbox repair, 22:29

- The maintainer asked for the `wallbox_capability_test_unfinished` repair to be run. Host proven by its SSH key, the
  wallbox idle with no car. The repair's confirm step aborted with `restore_failed`, its text the generic one (a
  disabled charger takes no write, set the values in the app); the repair and the snapshot stay. Nothing about it in
  Home Assistant's log at the default level, so no write was lost or refused outright.
- The snapshot is a standalone run's (wallbox registers 21203 and 21204, not the inverter's 33539-33544). This
  wallbox is managed by the inverter, which writes 21203 itself; idle it reads 0, and the restore's read-back wanted
  the snapshot's 32 A. 21204 read three-phase, as in the snapshot. So the restore cannot match on a managed wallbox
  while the inverter writes 21203, and the repair cannot come down by itself.
