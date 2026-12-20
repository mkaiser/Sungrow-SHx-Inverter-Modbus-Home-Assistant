# Microinverter registers: a forum thread and openWB

Read on 2026-12-20, in this project's words; nothing is copied, no reading, address or serial is repeated. Register
numbers below; the sources' protocol addresses are one lower.

## The photovoltaikforum thread on the S450S, S800S and S1600S

https://www.photovoltaikforum.com/thread/236114-sungrow-sammelthread-mikrowechselrichter-s450s-s800s-s1600s/ , 25 pages,
2024-10 to 2026-03, all read. Post numbers in brackets.

| Finding | Device | Posts |
| --- | --- | --- |
| Input 5333-5336: voltage and current of PV1 and PV2, 0.1 V and 0.1 A. Port 502, unit 1 | S800S, three owners | 4342248, 4517526, 4517651 |
| Input 5644 and 5646: power of MPPT1 and MPPT2 | S800S, one owner | 4342248 |
| Holding 32214: AC power. Another owner compared it with the app: it is the apparent power | S800S | 4342248, 4581753 |
| Holding 32230: temperature | S800S, one owner | 4342248 |
| Holding 32223: insulation resistance. One owner reads the app's value there, another does not | S800S | 4342248, 4581767, 4581787 |
| Input 5801: a device name as text; input 5811: text beginning "V01", taken for the firmware | S1600S | 4612901, 4617947 |
| No daily yield found after days of trying | S1600S | 4617851 |

The first list (4342248) gives 5338 for the current of PV2; the other two owners read it at 5336.

- **No official list.** Owners asked Sungrow's product team in the thread on 2025-11-08; it asked its headquarters on 2025-11-10
  whether the string inverters' protocol applies (4529049). No answer is in the thread; the question was repeated on 2026-02-25.
- **Port 502** is a switch in the app's local access (4480551, 4516330). On a "Balcony" S800S the parameter page showed no
  values (4517428); another owner's S800S seemed to ignore the setting (4620452).
- **Mesh.** With firmware PEARL-S_03001.02.02 only one of three S800S stayed on the WLAN, and only that one answered Modbus;
  the cloud showed all three (4516330). Two S1600S came and went on the WLAN until a repeater improved the signal (4612901).
- **At night** the reads fail, and Home Assistant shows no value (4518893).
- Firmware names seen: PEARL-S_03001.02.02 (S800S), SPINEL-S_B000.V002.P003-20260114 (S1600S, 4668421).

No post gives a MAC address prefix, a host name, an mDNS record, a type code at 5000 or a serial at 4990.

## openWB

openWB (GPL-3.0; read for facts, no code used) has a module `sungrow_micro`, port 502, unit 1, that reads one value: holding
32214 as a U16 power, since https://github.com/openWB/core/pull/3759 (merged 2026-08-26). Before that it read the same number
as an input U32, from https://github.com/openWB/core/pull/3118 (2026-03-19), which says that the micros gave it only the
apparent power. Its source is the thread above, and it knows of no documentation.

## Searched without a hit

Web searches in German, English and Chinese, GitHub code search for the four models, the SG protocol V1.1.85 (no micro model,
none of these registers), and the forum's threads 166134 (pages 150-180), 236641 and 252372 (first page).
