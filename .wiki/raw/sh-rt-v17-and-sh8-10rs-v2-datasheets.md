# Sungrow's SH5.0-10RT datasheet V17 and SH8.0/10RS datasheet V2

What the *SH5.0/6.0/8.0/10RT* datasheet Version 17 (2022) and the *SH8.0/10RS*
datasheet Version 2 (2023-08-24, Australia) say that bears on reading or limiting the
inverter, both read whole on 2026-12-18. Facts in this project's words; the PDFs stay
outside the repository. Neither names a register.

## SH5.0-10RT

| | SH5.0RT | SH6.0RT | SH8.0RT | SH10RT |
| --- | --- | --- | --- | --- |
| Rated AC output | 5000 W | 6000 W | 8000 W | 10000 W |
| **Battery, charge** | 7500 W | 9000 W | 10600 W | 10600 W |
| **Battery, discharge** | 6000 W | 7200 W | 10600 W | 10600 W |
| AC input from the grid | 12500 W | 15000 W | 18600 W | 20600 W |
| PV, recommended | 7500 W | 9000 W | 12000 W | 15000 W |
| PV current, MPPT1 / MPPT2 | 12.5 / 12.5 A | 12.5 / 12.5 A | 12.5 / 12.5 A | 12.5 / 25 A |
| Backup, 5 min | 6000 W | 7200 W | 12000 W | 12000 W |
| Backup, 10 s | 10000 W | 10000 W | - | - |

All: battery 150-600 V and 30 A each way, depending on the battery; 2 MPPTs, up to
1000 V; grid 45-55 Hz; backup within 20 ms; 4 DI and 1 DO; RS485, WLAN, Ethernet, CAN.
Up to 5 in parallel, master and slaves, **of the same type**; in Germany 2 without
ripple control.

## SH8.0/10RS

| | SH8.0RS | SH10RS |
| --- | --- | --- |
| Rated AC output | 8000 W | 9999 W |
| Backup, rated | 8000 W | 10000 W |
| PV, recommended | 16000 W | 20000 W |

Both: battery 80-460 V, 50 A and 10000 W each way, depending on the battery; 4 MPPTs at
16 A, 40-560 V, starting at 50 V; 14500 VA from the grid; backup 13680 VA for 10 s,
within 10 ms; 4 DI, 2 DO and DRM0; RS485, WLAN, Ethernet, CAN.
