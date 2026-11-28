---
type: source
title: sg15rt-3p-nicklas-la-anon-40465845536.json
source_path: ../device-diagnosis/results/string_inverter/sg15rt-3p-nicklas-la-anon-40465845536.json
ingested: '2026-11-28'
created: '2026-11-28'
tags: [diagnosis, string-inverter, sg15rt, beryl-s, nicklas-la, winet]
---

# SG15RT, nicklas-la, through its WiNet-S, at night under snow

Read 2026-11-27 at 19:59 UTC from Home Assistant's diagnosis entry (read only, schema 29), posted
to issue #786 by nicklas-la, whose reporter field it carries. The owner reports no battery and
panels covered in snow. Committed unchanged. Source:
`device-diagnosis/results/string_inverter/sg15rt-3p-nicklas-la-anon-40465845536.json`.

| | |
| --- | --- |
| Model | [SG15RT](../entities/device-sg-rt.md), type code `0x2435`, three phase 3P4L |
| Stand-in serial | `anon-40465845536` |
| ARM / DSP firmware | `LCD_BERYL-S_V11_V01_A` / `MDSP_BERYL-S_V11_V01_A`, the SG10RT's; no inverter firmware string read |
| Transport | Modbus TCP, port 502, unit 1, at the address of its [WiNet-S](../entities/device-winet-s.md) (below) |
| Other clients | none, by the owner |
| At the time | night: work state 5120 (`0x1400`, standby), every power, voltage, current and the grid frequency 0 |

## What answered

- **The whole read block**, as on the [SG10RT](sg10rt-3p-anonymous-anon-05631532143-summary.md):
  input 4950-5229 and 7013-7032 (300 words), holding 5000-5049. Only input 4990-4999, the serial,
  is blanked, and holding 5020 read nothing.
- **Counters**: lifetime PV 37637.6 kWh (5144), 108.8 kWh this month (5128), 10957 h running;
  daily PV 0.
- **Holding 5007 reads 170 (`0xAA`, power limitation on) and 5008 1100 (110.0 %)**, where the
  SG10RT and both [SG5.0RS](../entities/device-sg-rs.md) read 100.0 %. 110 % is the value the
  inverter is said to reset 5008 to while the switch is off; here the switch reads on.
- **MPPT1 to MPPT12 and the meter block (input 5083-5104) read 0.** At night that says nothing
  about trackers or a meter ([zero means absent](../concepts/zero-means-absent.md)), so the
  tracker count the integration holds for the SG15RT, 2 (`MPPT_COUNTS`,
  `src/sungrow_modbus/string_inverter/registers.py`), is neither confirmed nor contradicted.

## The link

The owner answered *direct LAN*. The mDNS browse heard one `_http._tcp` service, `WiNet-WebServer`,
marked as the device read (`this_device`, kind `dongle`), with gerd's TXT layout: `board` names a
WiNet-S, and `inverter` is `1;9269;<serial>;1;516;SG15RT;1;2;`, where 9269 is `0x2435`. So the
address read is the WiNet-S's, on its LAN port, and the reading is a dongle reading. The
`inverter` field ends `1;2`, where the SH-RTs end `1;4` and bigz2012's SH10RS `1;3`
([does a WiNet-S advertise over mDNS?](../queries/does-a-winet-s-advertise-over-mdns.md)). The MAC
prefix is `7C:87:CE`, and Home Assistant's DHCP did not know the address
(`dhcp_knows_address` false).
