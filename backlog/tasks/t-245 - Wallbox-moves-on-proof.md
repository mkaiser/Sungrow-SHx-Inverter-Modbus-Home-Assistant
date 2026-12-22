---
id: T-245
title: Wallbox moves on proof
status: Event
assignee: []
created_date: '2026-12-22T09:15:45Z'
labels:
  - wallbox
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 108000
workflow_history:
  - at: '2026-12-22T09:15:45Z'
    status: Ready
requires:
  - "event: Omar reports how the wallbox behaves with its address typed in Reconfigure"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
A wallbox entry moves to its other announced address only once that address has answered with this wallbox's serial, and only after an outage longer than the TLS port's reconnect cool-down.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Why: T-234 (Wallbox address flipping) moves after 3 silent polls (~30 s) or any failed setup (_async_wallbox_silent and the ConfigEntryNotReady handler in custom_components/sungrow_modbus/entry_kinds.py). Where one address never answers (Omar's LAN), a WLAN blip moves the entry to the dead address; that setup fails and moves it back; Home Assistant's retry reconnects within seconds, which the TLS port refuses for 10 s to 2 min (.wiki/wiki/entities/device-wallbox.md, Reading rules), so it fails and moves again. Inferred from the code; Omar's drop-outs persist after 0.1.85 (#786, comment 7944112113), no log yet.
Options, to build together:
1. Proof before a move: open a short connection to the other address and read the serial (async_read_serial); move only if this wallbox's serial answers, else stay and let Home Assistant retry here.
2. A real outage only: consider a move after silence longer than the cool-down (3-5 min), not UNSETTLED_POLLS; until then polling continues and recovers by itself.
3. A failed setup alone moves nothing: the setup path takes rule 1 too.
4. An announcement while the entry waits for a retry (wallbox_address.async_announced) is remembered and goes through rule 1.
5. No instant serial retry after a lost link during setup (SungrowWallboxCoordinator._async_setup): it lands in the cool-down; wait it out or leave it to Home Assistant's back-off.
6. Log a move as a warning, so an owner sees it without a logger setting.
Kept: a wallbox that got a new address is still followed (the old stays dead, the new answers the serial); a typed address never moves (CONF_HOST_TYPED).
Risk: the proof is itself a TLS connection to the same wallbox; run it only after rule 2's threshold, so it cannot lengthen a short drop-out.
Tests, tests/test_wallbox_two_addresses.py: LAN dead and WLAN blips: no move, no reload; WLAN dead long and LAN answers: one move; a new DHCP address: followed; the existing cases stay green.
Deferred by the maintainer (2026-12-22) until Omar's run with a typed address says whether the moves cause his drop-outs; worth building either way.
<!-- SECTION:PLAN:END -->
