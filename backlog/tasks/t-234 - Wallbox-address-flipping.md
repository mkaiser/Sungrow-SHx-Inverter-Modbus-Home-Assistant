---
id: T-234
title: Wallbox address flipping
status: Verify
assignee: []
created_date: '2026-12-21T11:12:28Z'
updated_date: '2026-12-22T14:25:05Z'
field_updated_at:
  status: '2026-12-21T12:00:11.095Z'
  labels: '2026-12-21T11:17:09.610Z'
  content: '2026-12-22T14:25:05.219Z'
labels:
  - wallbox
  - agent
milestone: m-0
dependencies: []
priority: high
ordinal: 97000
workflow_history:
  - at: '2026-12-21T11:12:29Z'
    status: Ready
  - at: '2026-12-21T12:00:11Z'
    from: Ready
    status: Verify
requires:
  - "event: Omar's wallbox entry, its address not typed, stays available on the release that carries this"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
A wallbox on LAN and WLAN announces two addresses for one serial. Where its owner did not type the address, async_step_zeroconf (config_flow.py) moves the entry to whichever was announced last and reloads it, even while it works.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-21 CET: found in Omar's second AC22E-01 reading (.wiki/wiki/sources/ac22e01-omar-anon-81163592049-wallbox-tls-2-summary.md): two mDNS records, info ending ;1; and ;2;; readable in 55 % of the minutes, the inverter 99.8 %. Reproduced with a loaded entry: LAN, WLAN, LAN announced gives three moves and three reloads. Proposed: follow an announcement only while the entry does not work (not LOADED, or its last poll failed), so a wallbox with a new address is still followed; test both in tests/test_wallbox_by_address.py. Workaround for owners: Reconfigure and type the address.

2026-12-21 12:19 CET: no code changed yet; the maintainer has been asked whether to build the fix before the push, no answer so far.

2026-12-21 13:00 CET: built, the maintainer's go. wallbox_address.py remembers an announced address; the entry moves there after UNSETTLED_POLLS silent polls or a failed setup, and back the same way; a typed address never moves. Tests: tests/test_wallbox_two_addresses.py. Seen on mocks only. Verify: Omar's wallbox on the release that carries it, without a typed address, stays available. Not pushed, not released.

2026-12-21 13:44 CET: committed (90becbe), pushed, in 0.1.84. Omar's screenshot shows the entry unloaded for stretches of up to 42 minutes. The reply asks whether the wallbox stays available.

2026-12-21 15:14 CET (close): the question to Omar is posted on #786; no answer yet.

2026-12-21 15:35 CET: Omar on #786 (14:18 UTC): on 0.1.85 it looks like it is working, but only for a short time so far. Stays in Verify until it held for some days.

2026-12-22 10:00 CET: not verified. Omar (#786, comment 7944112113, 2026-12-22 08:51 UTC), after 12 hours on 0.1.85 or later: the AC22E-01 still drops out, in stretches of roughly 40 minutes available and 40 not overnight, and flaps within minutes in the morning (unavailable 09:40:52, back 09:41:02, unavailable 09:45:00, back 09:45:31, unavailable 09:46:43). Suspect the fix itself where one address never answers (Omar's LAN): three silent polls on the WLAN address move the entry to the LAN one and reload it; that setup fails, so async_setup_wallbox moves it back; Home Assistant's retry then reconnects within seconds, which the TLS port refuses for 10 s to 2 min, so the setup fails and moves it to the LAN again. And an announcement of the LAN address while the entry waits moves it there too (async_announced). Not proven: no log. Asked of the owner (tmp/replies.md): type the WLAN address in Reconfigure, which rules out every move; logger custom_components.sungrow_modbus at info for the move lines; whether evcc or the iHomeManager reads the wallbox. A fix in waiting: move only to an address that has answered the serial once, and not on a failed setup alone.

2026-12-22 15:35 CET: Omar (#786, comment 7946627266, 10:09 UTC): evcc does not read the wallbox; Jam3s97's sungrow_ihomemanager integration reads some wallbox registers through a modbus-proxy, and the YAML package (inverter only, no wallbox in modbus_sungrow.yaml) runs through it too. A second client opening connections to the TLS port would lock the integration out for 10 s to 2 min (.wiki/wiki/entities/device-wallbox.md, Reading rules): a candidate cause besides the moves. Draft in tmp/replies.md asks what the proxy connects to, to disable that integration for a night, and to type the address. T-245 (Wallbox moves on proof) still waits on that run.
<!-- SECTION:NOTES:END -->
