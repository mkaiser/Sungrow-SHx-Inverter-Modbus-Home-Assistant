# T108 - Structure, no behaviour change

What is left:

- Move `probe.py mdns` to `sungrow_modbus.network_names.async_mdns_services` once the diagnosis's pinned wheel
  has it (the pin is 0.1.59, which has it only in `discovery`); then drop the re-export in `discovery.py`.
- Split `config_flow.py` (2,856 lines) only together with one helper for the setup flow's `entity_ids` and the
  options flow's `promote`.
- `test_wallbox_capability_test_cli.py` and `test_wallbox_managed_test_cli.py` still import `FakeWallbox`,
  `FakeHouse` and `WallboxSide` from other test modules: public fakes, left while T094 and T107 had those files
  open.

## Status

- 2026-11-29: done, uncommitted: `async_mdns_services` lives in `network_names` beside the `_http._tcp` browse,
  sharing its `zeroconf` import guard (`discovery` re-exports it for the pinned `probe.py`);
  `coordinator.TransitionLog` is the inverter's and the iHomeManager's coordinators' one component transition
  log (new test in `test_ihomemanager_entities.py`); `__init__._identifiers` reads `DeviceInfo.identifiers`;
  the helpers 23 test modules imported from each other are in `tests/{flow,wallbox,one_device,
  wallbox_capability,sg,unit_247,capability_test}_helpers.py`, public names. Next: the config flow split.
- 2026-11-28: moved here from `Todo.md`'s entry; nothing started.
