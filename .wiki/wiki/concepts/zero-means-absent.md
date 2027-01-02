---
type: concept
title: Zero and empty mean absent
tags: [capabilities, winet-s, decoding]
created: '2026-10-29'
---

# Zero and empty mean absent

"The block answered" is not evidence that the thing exists.

- **Numbers.** A [WiNet-S](../entities/device-winet-s.md) answers 0 where the
  inverter answers 0xFFFF, which would invent MPPT3, MPPT4 and a second meter
  channel. `ZERO_MEANS_ABSENT` in `src/sungrow_modbus/hybrid_inverter/capabilities.py`
  is the guard.
- **Strings.** Sungrow fills a UTF-8 field it cannot answer with 0x00, which
  decodes to `""`. `present()` in `model.py` maps that to None. Otherwise an
  absent battery's firmware string would count as evidence of a battery.
- **Firmware strings through a dongle.** Inputs 13249, 13264 and 13279 can
  time out on the inverter's own LAN port. The inverter then closes the
  session, so `_async_update_components` retries a lost connection once per
  component. Through the dongle, the same inputs answer with every character
  0x00.
- **A capacity of 0.** Register 5639 is the inverter's report of its pack's
  size. Every house with a pack reads non-zero there, every SBR and SBH and
  two BYD packs (1110 and 1020); 0 comes only from inverters without one and
  from the [maintainer's](../entities/installation-mkaiser.md) Pylontech
  Force H1, whose capacity the inverter does not report
  ([seventh reading](../sources/sh10rt-b001v000p020-3p-mkaiser-anon-373233-battery-thirdparty-meter-direct-lan-6-summary.md)).
  So 5639 declares 0 as no reading (`NAN_BEYOND_YAML`). Nothing on Modbus can
  set it, being an input register, so the owner can enter one in the options.
  The sensor then reads *unknown*, and Home Assistant 2026.12's Energy
  dashboard, given it as the battery's capacity sensor, takes no capacity
  rather than 0 and validates clean (the simulator with 5639 at 0; what the
  owner types instead: `doc/energy_dashboard.md`).
- **Sentinels.** An SH10RT returns 0xFFFF for MPPT3/4, and battery blocks are
  absent without storage. A poll losing one block is normal; that is what
  `UpdateReport` is for.
- **Sentinels nobody documented.** Models answer "not available" in registers
  the document gives no such value for: 13089 and 13090 (active power limit)
  read 0xFFFF on every SH-RS, the meter's phase voltages and currents
  (5741-5746) 0xFFFF or 0x7FFF on an inverter without a meter, and 5723-5725
  (backup power) 0x7FFF for the phases a single-phase inverter lacks.
  `NAN_BEYOND_YAML` in `src/sungrow_modbus/hybrid_inverter/registers.py`
  declares them. An SH6.0RS answers its second meter channel with all ones, -1 W,
  so for `ZERO_MEANS_ABSENT` a -1 is as little evidence as a 0. An SH5K answers all ones where it has no
  battery power, meter power or battery current, and there they read as no value (`ALL_ONES_ON_K`); 0xFFFF at
  5242, the grid frequency, is no value on every model.

Capabilities are re-probed every poll, and the entry reloads when they
**grow**, since nothing ever removes an entity.

- **But a real third tracker reads 0 V and 0 A every night.** An update after dark reloaded an
  SH15T's and an SH20T's entries, and MPPT3 stayed unavailable until the first daylight poll
  (#831; [one of them, read after dark](../sources/sh15t-b000v000p069-3p-anonymous-anon-820508-battery-sbh150-winet-lan-summary.md): four trackers at 0 V and 0 A, no `mppt3` among the entry's
  capabilities, and a string on tracker 3 by day). So a tracker the probe has once granted is kept in the entry
  (`custom_components/sungrow_modbus/seen_trackers.py`, `KEPT_ONCE_SEEN` in `capabilities.py`):
  from then on its zeros are a night, and only the sentinel is absence. So does one whose saved
  daylight readings show it carrying current (the *carries a string* check, `TrackerCheck`), or an update from a release
  before that list, installed after dark, would hide it for one more night (two owners in #831, 1.0.8 to 1.0.11). Not the battery or the
  second meter channel, which do not go to zero on a schedule.
