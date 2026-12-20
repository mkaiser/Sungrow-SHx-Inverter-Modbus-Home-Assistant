# Sungrow's microinverter datasheet and user manual

What the *S450S/S800S/S1000S/S1600S Microinverter* datasheet Version 10 (2025, EUR) and the user manual
S450_800_1000_1600S-UEN-Ver15-202511 (90 pages) say that bears on reading one, looked through on 2026-12-20. Facts in
this project's words; the PDFs stay outside the repository. Neither names a register, a unit id or a device code.

## Network ports (manual, 3.6)

| Port | For |
| --- | --- |
| 502 | Modbus TCP, for a Sungrow device or a third-party management system; **disabled by default**. The manual does not say where it is enabled |
| 443 | the iSolarCloud app's local access, HTTPS, TLS 1.2 or later |
| 5353 | device identification when the devices network themselves |
| 6363-6366, 10000, 10001 | the mesh between the microinverters, and their updates |

## The rest

- Communication is WLAN only. Units form a mesh; the iHomeManager is optional.
- Going offline at night is normal (manual, 6.3); below 50 mW at night (datasheet).
- The limits the manual sets (feed-in, ripple control) are set at an iHomeManager, not at the microinverter.

| | S450S | S800S | S1000S | S1600S |
| --- | --- | --- | --- | --- |
| Independent MPP inputs | 1 | 2 | 2 | 4 |
| Rated AC power | 450 W | 800 W | 1000 W | 1600 W |
| Rated AC current at 230 V | 2.0 A | 3.5 A | 4.4 A | 7.0 A |

All: single phase, 16-60 V at the MPPT, 16 A per input, IP67.
