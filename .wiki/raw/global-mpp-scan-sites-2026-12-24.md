# Global MPP scan (holding 30230) on bar12's, fwitten's and gerd's inverters, 2026-12-24

Raw note. For #819 and T-255 (Global MPP scan rollout). The maintainer asked for it; each owner allows any test,
writes included. A WireGuard tunnel from the devcontainer, one site at a time, the site's LAN only. Each inverter was
proven by its stand-in before the write. A hand script, not the capability test: read the serial, the ARM, DSP and
inverter firmware strings (4954, 4969, 13250), state 13000 and holding 30230; sample the trackers (input 5011-5018,
MPPT1, MPPT2, MPPT3, total DC power) every 0.2 s for 2 s; write single register (function 6) 30230 = 0x00AA; sample
10 s; read 30230 and 13000 again. Each owner's Home Assistant kept polling. Times are CET. Register numbers; the
protocol address is one lower. Midday, overcast winter light, 500-650 W of PV on each.

| Inverter | Path | Firmware | 30230 before | Trackers before | After the write | Back at full PV | 30230 after |
| --- | --- | --- | --- | --- | --- | --- | --- |
| bar12, SH10RT-20, `anon-81257679535` | cable, 192.168.22.33:502 unit 1 | `SAPPHIRE-H_B001.V000.P023` | 0x0055 | MPPT1 470-478 V, MPPT2 450-459 V, DC 510-529 W | MPPT1 381-535 V, MPPT2 283-538 V, DC 0 W three times | about 1.4 s | 0x0055 |
| bar12, the same inverter | WiNet-S, 192.168.22.34:502 unit 1 | P023 | 0x0055 | MPPT1 464-467 V, MPPT2 474-488 V, DC 522 W | MPPT1 298-506 V, MPPT2 476-538 V, DC 0 W for about 0.7 s | about 1.9 s | 0x0055 |
| fwitten master, SH10RT-V112, `anon-86493117545` | cable, 192.168.205.247:502 unit 1 | P023 | 0x0055 | MPPT1 551-563 V, MPPT2 427-436 V, DC 625-641 W | MPPT1 406-636 V, MPPT2 416-498 V, DC 0 W once | about 1.9 s | 0x0055 |
| fwitten slave, SH10RT-V112, `anon-33442450531` | cable, 192.168.205.140:502 unit 2 | P023 | 0x0055 | MPPT1 547-558 V, MPPT2 347-350 V, DC 562-583 W | MPPT1 560-636 V, MPPT2 338-391 V, DC 0 W twice | about 1.7 s | 0x0055 |
| gerd, SH8.0RT-V112, `anon-00267885816` | cable, through the modbus-proxy on the owner's Home Assistant host, unit 1 | `SAPPHIRE-H_B001.V000.P022` | 0x0055 | MPPT1 569-579 V, MPPT2 437-444 V, DC 591-607 W | MPPT1 466-652 V, MPPT2 398-511 V, DC 0 W twice | about 2.2 s | 0x0055 |

- Every write was taken (no exception response). Every inverter's state 13000 read 0x0040 (Running) before and after;
  through the WiNet-S it read 0x0000, the dongle's re-encoding.
- All five ARM strings `ARM_SAPPHIRE-H_V11_V01_B`, DSP `MDSP_SAPPHIRE-H_V11_V01_B`.
- **Through the WiNet-S, 30230 reads the mode code 0x0055**, and a write there starts the scan as on the cable; the
  dongle's cached input words refreshed within about 0.25-0.5 s, fast enough to show the sweep.
- The fwitten slave's scan, written at the slave, swept the slave's own trackers; the master was not watched during it.
- No session dropped during a write window. One read before bar12's first write lost its connection
  (`ModbusConnectionError`) with the owner's Home Assistant polling, and the next read answered.

Not looked at: the master's trackers during the slave's scan; a scan through gerd's or fwitten's WiNet-S; a scan with
the battery charging or discharging hard; whether a scan moves the daily yield counters; the capability test's own
check on these firmware (only the hand script ran).
