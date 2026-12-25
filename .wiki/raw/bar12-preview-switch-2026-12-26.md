# bar12: from the preview channel to the release, the five steps over the API, 2026-12-26

Raw note. The maintainer asked for it. Over bar12's WireGuard tunnel; times are CET. The site's Home Assistant 2026.12.3,
the integration at the preview's last commit (0.1.88) since the evening before, one entry (SH10RT-20 with an SBR096,
`anon-81257679535`), entity ids "new", both devices in the area *Heizungsraum*, no entity named, hidden or disabled by
hand, no repair but `preview_handover`. The Marketplace connected to GitHub.

- Snapshot first (scratchpad only): the entry list, the entity registry, the devices, the Energy preferences, the
  entry's diagnostics. **The diagnostics download shows the address as `**REDACTED**`**; the flow given that answered
  `cannot_connect`, and the address came from the site notes. The reconfigure form is filled with the stored address
  (`async_step_reconfigure`, `config_flow.py`).
- 00:18 `DELETE /api/config/config_entries/entry/<id>`: no restart needed; no Sungrow entity left in the registry.
- `marketplace/repository/uninstall` and `marketplace/repositories/remove` for the preview, `marketplace/repositories/add`
  with this repository (category `integration`), `marketplace/repository/install` with `v1.0.7`: each answered success.
  Config check valid. 00:19 restart, 00:20 running; the flow handler present.
- 00:21 config flow: `find` menu -> `manual` -> host, port 502, unit 1 -> `create_entry`, no entity-id question.
- **285 of 286 unique ids got their old entity id back**, none changed. The one not back,
  `binary_sensor.heizungsraum_sh10rt_20_pv_power_limitation`, was unavailable on 0.1.88 and 1.0.7 does not create it
  there; new is the global MPP scan button, already with the area in its id. **Both devices got the area back.**
- The diagnosis mode select came back as `extended_auto_repeat` (its last state).
- The options flow form refused a submission without every section (400, "required key not provided" for polling,
  permissions, external, advanced, capability_test). Submitted with its defaults and the seven stored diagnosis answers:
  the old answers all back; the defaults written (permissions admins, every test step on) equal the code's defaults for
  a missing key.
- After: no unavailable Sungrow entity, no Sungrow repair; the 5-minute statistics of total PV generation and total
  imported energy run on without a step, only the slot of the restart missing.

At fwitten the same was stopped before any change: its three entries (master, slave, Site) had been disabled by a user
since the evening's update, and adding them again would switch them back on. Its diagnostics download answered 500 on
0.1.88.
