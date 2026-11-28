# T072 - Daily import (13036) stuck at 0 at night on an SH6.0RS

[#797](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/797) (its "13035" is the
protocol address): with the battery empty and the house on the grid, the daily import did not count, so the daily
consumption stalled. Its midnight spike is already clamped (`src/sungrow_modbus/hybrid_inverter/derived.py`).

The readings check *daily counters keep up with the totals* names exactly this (a total rising 1 kWh with its
daily counter unmoved), so a morning diagnosis download from an RS that ran the integration overnight answers it,
with no writes and no capability test.

Needs: that download from an RS house, the reporter's or icefest's, on a build with the check. The reporter
(Diegocampy) offered on #797 to test once the fix is out.

## Status

- 2026-11-28: moved here from `Todo.md`'s entry; nothing started.
