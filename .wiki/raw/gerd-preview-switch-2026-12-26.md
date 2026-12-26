# gerd: from the preview to 1.0.8 (2026-12-26)

Notes from the session, CET. Through the tunnel, host proven by its SSH key.

- 11:57 the `sungrow_modbus.*` stores copied to `/share/preview-switch/`;
  read-only snapshot of entries, registry, devices, options (options-flow
  forms) and addresses (reconfigure forms). 11:59 a backup of Home Assistant
  only, without its database.
- Entries deleted (wallbox, then inverter); in the Marketplace the preview
  uninstalled and removed, main added, v1.0.8 installed (manifest 1.0.8,
  library `sungrow-modbus==1.0.8`); 12:06 restart, RUNNING at 12:07.
- Config flow: inverter by hand at the Modbus proxy (port 502, unit 1), the
  entity-ids step answered `new` as before; the wallbox at its own address.
  Both entries loaded. 337 of 344 entity ids came back unchanged; 7 gone, all
  unavailable before the switch (pv power limitation, two signed battery
  powers, four positive/negative load power binary sensors); one new (the
  global MPP scan button). The wallbox device's area came back. The options
  of both entries were put back through the options flow.
- The wallbox's unfinished-test snapshot, carried over: the store file
  copied back under the new entry's id. A reload did not raise the repair;
  after a restart (12:15) it was back.
- The repair on 1.0.8: the output current (register 21203) is left to the
  managing inverter, as the log says ("the output current is the managing
  inverter's; not put back from the snapshot"). The snapshot's other
  register, the phase setpoint 21204 (raw 0, three-phase), was written
  without an error but did not read back as 0 within the restore's attempts:
  `restore_refused`, twice (12:16, 12:17). The wallbox used three phases at
  the time (21270 reads 0, three phase), idle, no car.
- After the switch: the update entity reads v1.0.8; the inverter's diagnosis
  mode is `extended_auto_repeat` again, the wallbox's `read_only`.

What it shows: on a managed AC22E-01, 21204 does not hold a word written
from outside either, like 21203; the inverter decides the phases, which fits
`concepts/managed-wallbox-phases`.
