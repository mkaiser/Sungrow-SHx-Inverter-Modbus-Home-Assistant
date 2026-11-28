# T108 - Structure, no behaviour change

- Fold the two mDNS browses into `network_names`, and move `probe.py mdns` once the pin has it.
- Share the coordinator's component transition log with the iHomeManager's, so `log-when-unavailable` holds there
  too.
- Read `DeviceInfo` by attribute in `__init__.py`.
- Split `config_flow.py` (2,856 lines) only together with one helper for the setup flow's `entity_ids` and the
  options flow's `promote`.
- Move the private helpers 38 test modules import from each other into helper modules beside `tests/corpus.py`.

## Status

- 2026-11-28: moved here from `Todo.md`'s entry; nothing started.
