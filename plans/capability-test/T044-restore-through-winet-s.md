# T044 - The capability test's restore through a WiNet-S, on hardware

Two dongle-only runs reported all 46 settings written back, but the battery was at 2-3 % (SoC checks skipped) and
no cable read followed. At ra1k_0's SH20T the restore of 33209 was refused five times with 0x04, and that model has
no LAN port.

Wanted: a dongle-only run at gerd's with the battery above 30 % and no car charging, then a cable read of every
snapshot register; and ra1k_0 checking the forced-charging schedule's days in iSolarCloud.

## Status

- 2026-11-28: moved here from `Todo.md`'s entry; nothing started.
