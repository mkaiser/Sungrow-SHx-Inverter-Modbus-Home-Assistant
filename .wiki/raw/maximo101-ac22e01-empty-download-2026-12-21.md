# Maximo101's AC22E-01: a wallbox download with nothing in it, 2026-12-21

From the wallbox entry's diagnostics download posted to issue #786 on 2026-12-21 (integration 0.1.75, schema 33,
`home assistant diagnosis`, read at 03:23:59 UTC, reporter Maximo101). The document is not in
`device-diagnosis/results/wallbox/`: it holds no reading. No serials or stand-ins are copied here.

- Entry: port 516, unit 248, model AC22E-01, no leave for the capability test.
- `readings` is empty. Every address in `register_dump` is null.
- `no_answer`: `holding 21200-21320`, `input 21201-21377`. Protocol addresses. Input 21200 is null and is **not** listed.
- `wallbox_plausibility`: 24 observations, first 2026-11-19 13:18 and last 2026-12-21 14:23:14 (+11:00), 45 s before the
  document's time. *Control pilot against status* matched over 21 events. Input 21313 with the status, as noted there:
  530 (status 3) and 0 (status 1) on 2026-11-19; 98 (status 5, 14:21:14) and 0 (status 6, 14:23:14) on 2026-12-21.
- mDNS, 2 s: five services heard, four of them Sungrow's:
  - the wallbox, port 516, `info=16256;516;1;`
  - the WiNet-S2, port 80, naming an SH20T and two SBR224 (units 2/200 and 3/201)
  - `iHomeManager-WebServer`, port 502, `board=SUNGROW;8;iHomeManager;<serial>;`
  - `PowerCore-instance`, port 80, `board=SUNGROW;2;PowerCore;<serial>;`, `devicename=powercore`, `version=bridge-1.0.0`,
    with the iHomeManager's serial
- The reverse-DNS label is `espressif`, the MAC prefix `2C:BC:BB`.

The owner's words (issue #786, 2026-12-21): the SH10RS was replaced by an SH20T, now connected to an iHomeManager, with the
AC22 charger and two SBR224.
