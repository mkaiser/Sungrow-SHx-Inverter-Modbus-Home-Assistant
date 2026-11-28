# The documented controls of the SG, the iHomeManager and the Logger

Notes taken on 2026-11-28 from three of Sungrow's protocol documents, for the
capability tests planned as T119-T121. **The documents are not in this
repository and are not to be distributed**; this records the holding
registers each one documents as writable, their ranges and the statements a
test depends on. Register numbers throughout, as the documents print them;
the protocol address is one lower.

## The documents

| Document | Version |
| --- | --- |
| Modbus Register Protokoll SG 5.0 - 110 (string inverters) | V1.1.58 |
| Communication Protocol of Residential and Commercial PV Grid-Connected Inverter | V1.1.53 (TI_20230117), beside it |
| Communication Protocol of iHomeManager | V1.0.2 (2026-01-21) |
| Logger Communication Protocol AW0 | 1.0.2.9, with 1.0.2.5 beside it |

## SG, V1.1.58 section 3.2 a), "Parameter setting address definition (holding register, Address type: 4X)"

Function codes: 0x03 to read, 0x06 and 0x10 to write; 0x06 and 0x10 accept
the broadcast address. Error codes 02 (address error) and 04 (setting
failure).

| Register | Name | Type | Range | Unit | Note |
| --- | --- | --- | --- | --- | --- |
| 5000-5005 | System clock: year, month, day, hour, minute, second | U16 | | | "Receive time synchronization setting of the monitoring system" |
| 5006 | Start/Stop | U16 | 0xCF (Start), 0xCE (Stop) | | |
| 5007 | Power limitation switch | U16 | 0xAA enable, 0x55 disable | | |
| 5008 | Power limitation setting | U16 | see Appendix 5 | 0.1 % | "Available when the power limitation switch (5007) is enabled" |
| 5009 | Reserved | | | | |
| 5010 | Export power limitation | U16 | 0xAA enable, 0x55 disable | | valid for the SG5KTL-MT to SG20KTL-M list |
| 5011 | Export power limitation value | U16 | 0 - rated active power | | |
| 5012-5014 | Current transformer output current, range, internal/external | U16 | | A | |
| 5015 | Export power limitation percentage | U16 | 0-1000 | 0.1 % | "Country set to Europe Area", except the SG-RS list, which uses 5012-5014 |
| 5016 | Installed PV power | U16 | 0-30000 | 0.01 kW | |
| 5019 | Power factor setting | S16 | -1000 to -800, 800 to 1000 | 0.001 | valid when 5036 is 0xA1; CX/HX models |
| 5020 | Active power overload | U16 | 0xAA enable, 0x55 disable | | "RT Series" among those valid; enabled, the output is the command value times the overload rate |
| 5021-5033 | Local / remote control | U16 | 0 invalid, 1 valid | | |
| 5035 | Night SVG switch | U16 | 0xAA enable, 0x55 disable | | RT series among those valid |
| 5036 | Reactive power adjustment mode | U16 | 0x55 off, 0xA1 power factor, 0xA2 reactive percentage, 0xA3 Q(P), 0xA4 Q(U) | | |
| 5037 | Reactive power percentage setting | S16 | -1000 to 1000 | 0.1 % | valid when 5036 is 0xA2 |
| 5038 | Reserved | | | | |
| 5039 | Power limitation adjustment | U16 | see Appendix 5 | 0.1 kW | "Available when the power limitation switch (5007) is enabled" |
| 5040 | Reactive power adjustment | S16 | see Appendix 5 | 0.1 kVar | |

The document's example writes 5000-5009 in one 0x10 command: a date, "stop,
power limitation on, power limitation value is 50 %".

**Appendix 1, device work state, input 5038**: Run 0x0, Stop 0x8000, Key stop
0x1300 ("manually stop via app ... To restart the inverter, manually start via
app"), Emergency stop 0x1500, Standby 0x1400, Initial standby 0x1200, Starting
0x1600, Alarm run 0x9100, Derating run 0x8100, Dispatch run 0x8200, Fault
0x5500, Communicate fault 0x2500, Uninitialized 0x1111. **Appendix 2** mirrors
it as bits in input 5081-5082: bit 17 total run, bit 18 total fault.

## iHomeManager, V1.0.2 table 4, "RW (Read-Write) Register, Support Modbus Command 0x03/0x06/0x10"

| Register | Name | Type | Range | Unit |
| --- | --- | --- | --- | --- |
| 8024 | Energy management mode | U16 | 1 self-consumption (default), 4 VPP, 5 compulsory mode | |
| 8025 | Charging/discharging command | U16 | 0xAA charge, 0xBB discharge, 0xCC stop | |
| 8026 | Charging/discharging power | U32 | 0 - the battery's charging/discharging upper limit (8149-8150) | 0.1 kW |
| 8028 | Feed-in limitation | U16 | 1 on, 0 off | |
| 8031 | Feed-in limitation ratio | S16 | 0-1000 | 0.1 % |
| 8033 | External VPP heartbeat | U16 | 0-1000 | 1 s |
| 8047 | Start/Stop | U16 | 0xCF boot, 0xCE shutdown | |
| 8048 | Charger charging mode | U16 | 0xA0 fast, 0xA1 eco | |
| 8049 | Charger enable/disable | U16 | 0xAA enable, 0x55 disable | |
| 8050 | Grid power draw permission | U16 | 0xAA enable, 0x55 disable; "setting is allowed when the charging mode is Eco" | |
| 8051 | Active power limitation | U16 | 0xAA on, 0x55 off | |
| 8052 | Active power limit ratio | U16 | 0-1000 | 0.1 % |

Section 3.1: the feed-in limitation (8028, 8031) acts at the grid connection
point, the active power limitation (8051, 8052) at the inverter's AC port;
with both set, "the system will ultimately implement the stricter". To
disable: 8028 to 0 (or its ratio to 1000), 8051 to 0x55 (or its ratio to
1000). Section 3.2: 8024, 8025 and 8026 are the charge and discharge
control; 8149-8154 (read only) give the battery's limits.

## Logger, 1.0.2.9 section 4.2, "Holding register (address type: 4X)"

"The holding register is set to support a single function only. All commands
from broadcast address 0 are directly transparently transmitted to the
inverter."

| Register | Name | Type | Unit | Remarks |
| --- | --- | --- | --- | --- |
| 8002 | Set the sub-array inverter on and off | U16 | | 0 off, 1 on |
| 8003 | Setting active power of sub-array inverter | U32 | 0.1 kW | |
| 8005 | Setting active power ratio of sub-array inverter | U32 | 0.1 % | |
| 8007 | Setting reactive power of sub-array inverter | S32 | 0.1 kVar | |
| 8009 | Setting reactive power ratio of sub-array inverter | S32 | 0.1 % | |
| 8011 | Set the power factor of sub-array inverter | S32 | 0.001 | |
| 8013-8016 | DO1-DO4 | U16 | | Logger3000/Logger4000; 0 common and NC closed, 1 common and NO closed |
| 8017 | Active power gradient control switch of array | U16 | | 0xAA enable, 0x55 disable |
| 8018 | Active power decline gradient of array | U16 | 1 %/min | only when 8017 is enabled |
| 8019 | Active power rising gradient of array | U16 | 1 %/min | only when 8017 is enabled |
| 8020 | WiFi hotspot switch | U16 | | 0xAA enable, 0x55 disable; Logger1000 only |

The examples write 8002 = 1 with 0x06 ("set boot"), and 8003 and 8005 with
0x10, two registers each. Whether the Logger reads a command register back
is not said.
