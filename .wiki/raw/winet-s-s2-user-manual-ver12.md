# Sungrow's WiNet-S/S2 user manual, Ver12

What *WiNet-S/S2 Communication Module User Manual*, WiNet-S/S2-UEN-Ver12-202512
(53 pages), says that bears on reading an inverter through the module, read whole
on 2026-12-18. Facts in this project's words: the manual forbids reproduction, so
the PDF stays outside the repository.

## What it does not say

No register, no Modbus, no port 502 or 516, no forwarding address and no unit id.
The *User Safety Operation Manual* Ver11-202506 is the one with the port matrix.

## Which module fits which inverter (tables 7-1 to 7-3)

| Model | WiNet-S | WiNet-S2 |
| --- | --- | --- |
| SG2.0/2.5/3.0RS-S | yes | yes |
| SG3.0 to SG10RS | yes | yes |
| SG3.0/4.0/5.0/7.0/12/15/17/20RT | yes | - |
| SG5.0 to SG20RT-P2 | - | yes |
| SG6.0/8.0/10RT | yes | yes |
| SG25RT-P2S-CN | yes | - |
| SG15/25/30/33/36/40/75/110CX-P2 | yes | - |
| SG50CX-P2 | yes | yes |
| SG20/25CX-P2-LV | yes | - |
| SG5.0RS-ADA | - | yes |
| SG75CX-LV | - | yes |
| SH3.0/3.6/4.0/5.0/6.0RS | yes | yes |
| SH8.0/10RS | - | yes |
| SH5.0/6.0RS-20 | - | yes |
| SH5.0/6.0/8.0/10RT and -20 | yes | - |
| SH5T/10T/12T/15T/20T/25T | - | yes |
| WiMeter | - | yes |

The manual says the list may change, and that firmware compatibility is to be
confirmed first. Optimizers too need the WiNet-S2 (section 2.1).

## Network

- With WiFi and LAN both enabled, the module uses LAN. The two cannot both be
  disabled (chapter 4).
- WiFi is 2.4 GHz. Signal above -70 dBm is asked for, -60 dBm or better
  recommended; below -85 dBm is "poor".
- LAN: shielded cable is mandatory, CAT 5E or CAT 6 recommended.
- A static address is set in the module's own web page or the app.

## The button

| Press | Effect |
| --- | --- |
| once | SmartConfig mode, the module's own hotspot off |
| twice | hotspot off; not possible in networking mode or with a WiMeter connected |
| three times | leaves SmartConfig, hotspot on |
| 5-10 s | network connection mode |
| over 30 s | factory defaults: the module's parameters and its login password |

## The cloud switches (section 4.4)

On the European server, after a local login: System > Communication settings in
the web page, More > Communication settings in the app. From
`WINET-SV200.001.00.P038` (WiNet-S) and `WINET-SV300.001.03.P025` (WiNet-S2).

- iSolarCloud master switch, on by default; off disconnects the module from it.
- Cloud-to-device, on by default; off stops everything downlink: settings, live
  data, firmware update, log export. Each also has a switch of its own.
- Third-party cloud, a separate switch, on by default.

The cloud connection uses port 19999 or 16668 outbound (chapter 6).

## Updates

Connecting to the module's WiFi with the app checks for a firmware package and, if
there is one, the update is **mandatory** before login, online or offline
(section 4.2.1.3).
