# bar12 and gerd: the first beta, 1.0.13b1, installed through the Marketplace, 2026-12-29

Raw note. The maintainer asked for it, after installing the beta on their own Home Assistant. Over each site's WireGuard
tunnel from the devcontainer, one at a time; gerd's host proven by its SSH key first. Times are CET.

- Before: bar12 on v1.0.8 (Home Assistant 2026.12.3, one entry, diagnosis mode `extended_auto_repeat`), gerd on v1.0.11
  (2026.11.3, inverter and wallbox entries, both `read_only` with the continuous switch on). No test running, no control
  held by a test, at either.
- The Marketplace's *Pre-release* switch (`switch.sungrow_modbus_vorabversion` on these German installs, translation key
  `pre-release`) was disabled by the integration, as expected. Enabled through the entity registry, turned on 45 s later.
- **With the switch on, the update entity still offered v1.0.12 as latest**, at bar12 also after a reload of the
  Marketplace entry. `update.install` with `version: v1.0.13b1` installed the beta anyway (bar12 18:19, gerd 18:23);
  afterwards installed and latest both read v1.0.13b1. So a tester may have to wait for the Marketplace's next refresh,
  or pick the version by hand (*Settings > Updates*, or the repository's *Redownload*).
- Config check valid, restart, running within two minutes at both.
- After: every entry loaded, **no unique id gone and no entity id changed**, no Sungrow entity unavailable.
  New at bar12: the clock, its offset to Home Assistant, the diagnosis mode's *what follows* sensor and the continuous
  switch; bar12's `extended_auto_repeat` became mode `extended` with the continuous switch on. New at gerd: the clock and
  its offset (it already had the other two from v1.0.11). bar12's clock offset read -1.
- gerd's `ids_changed` repair (39 pairs) is the one from 2026-12-26, not raised by this update.
