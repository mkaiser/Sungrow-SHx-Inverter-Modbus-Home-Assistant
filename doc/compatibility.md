# Compatibility

**Generated — do not edit.** `scripts/generate/generate_compatibility.py` builds
this from the diagnoses in
[device-diagnosis/results/](../device-diagnosis/results/), and CI checks that it
matches.

Which parts of the register map a device answers varies by model, phase
count, wiring, transport and firmware. The specification says what
*exists*, not what a particular machine does with it — so every row
below comes from a diagnosis taken off real hardware, and a model with
no diagnosis is listed as **untested** rather than assumed to work.

## Reported setups

| Setup | By | Model | Connection | Battery (as reported) | ARM firmware | Phases | MPPT3 | MPPT4 | Battery | Sungrow battery | Meter direct | Firmware block | PV power limit |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `mg6rl-1p-anonymous-anon-618028-battery-none-winet-lan` | anonymous | MG6RL (`0x0D28`) | WiNet-S, wired (reported) | — | `BARITE-H_B001.V001.P021` | single phase | yes?[^dongle] | yes?[^dongle] | no | — | — | yes | no |
| `mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-2` | anonymous | MG6RL (`0x0D28`) | WiNet-S, wired (reported) | 48 V, about 60 Ah, rebuilt with cells of unknown type, no BMS communication | `BARITE-H_B001.V001.P021` | single phase | yes?[^dongle] | yes?[^dongle] | yes | — | — | yes | no |
| `mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-3` | anonymous | MG6RL (`0x0D28`) | WiNet-S, wired (reported) | 48 V, about 60 Ah, rebuilt with cells of unknown type, no BMS communication | `BARITE-H_B001.V001.P021` | single phase | yes?[^dongle] | yes?[^dongle] | yes | — | — | yes | no |
| `mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-4` | anonymous | MG6RL (`0x0D28`) | WiNet-S, wired (reported) | 48 V, about 60 Ah, rebuilt with cells of unknown type, no BMS communication | `BARITE-H_B001.V001.P021` | single phase | yes?[^dongle] | yes?[^dongle] | yes | — | — | yes | no |
| `mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-5` | anonymous | MG6RL (`0x0D28`) | WiNet-S, wired (reported) | 48 V, about 60 Ah, rebuilt with cells of unknown type, no BMS communication | `BARITE-H_B001.V001.P021` | single phase | yes?[^dongle] | yes?[^dongle] | yes | — | — | yes | no |
| `mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan` | anonymous | MG6RL (`0x0D28`) | WiNet-S, wired (reported) | — | `BARITE-H_B001.V001.P021` | single phase | yes?[^dongle] | yes?[^dongle] | yes | — | — | yes | no |
| `sh10rs-b000v002p057-1p-bleughb-anon-921005-battery-sungrow-winet-wlan` | bleughb | SH10RS (`0x0D1B`) | WiNet-S, WiFi (reported) | SBH25- Sungrow | `ARM_SUNSTONE-H_V11_V01_A` | single phase | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | no |
| `sh10rs-b000v002p059-1p-anonymous-anon-272416-battery-sungrow-winet-lan` | anonymous | SH10RS (`0x0D1B`) | WiNet-S, wired (reported) | — | `ARM_SUNSTONE-H_V11_V01_A` | single phase | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | no |
| `sh10rs-b000v002p065-1p-jam3s97-anon-351225-battery-sbh300-winet-lan` | Jam3s97 | SH10RS (`0x0D1B`) | WiNet-S, wired (reported) | — | `ARM_SUNSTONE-H_V11_V01_A` | single phase | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | no |
| `sh10rs-b000v002p067-1p-bigz2012-anon-100029-battery-sungrow-winet-lan` | bigz2012 | SH10RS (`0x0D1B`) | WiNet-S, wired (reported) | 2 x Sungrow SBR224 (44.8 kWh total) | `ARM_SUNSTONE-H_V11_V01_A` | single phase | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | no |
| `sh10rs-b000v002p067-1p-brendan-anon-013621-battery-sungrow-winet-lan` | brendan | SH10RS (`0x0D1B`) | WiNet-S, wired (reported) | — | `ARM_SUNSTONE-H_V11_V01_A` | single phase | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | no |
| `sh10rs-b000v002p067-1p-maximo101-anon-096514-battery-sungrow-direct-lan-2` | Maximo101 | SH10RS (`0x0D1B`) | direct LAN port (reported); measured: WiNet-S / Logger, **via a Modbus proxy** | SBR192 x 2 | `ARM_SUNSTONE-H_V11_V01_A` | single phase | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | no |
| `sh10rs-b000v002p067-1p-maximo101-anon-096514-battery-sungrow-direct-lan` | Maximo101 | SH10RS (`0x0D1B`) | direct LAN port (reported); measured: WiNet-S / Logger, **via a Modbus proxy** | SBR192 x 2 | `ARM_SUNSTONE-H_V11_V01_A` | single phase | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | no |
| `sh10rs-b000v002p073-1p-bigz2012-anon-100029-battery-sungrow-winet-lan-2` | bigz2012 | SH10RS (`0x0D1B`) | WiNet-S, wired (reported) | 2 x Sungrow SBR224 (44.8 kWh total) | `ARM_SUNSTONE-H_V11_V01_A` | single phase | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | no |
| `sh10rs-b000v002p073-1p-bigz2012-anon-100029-battery-sungrow-winet-lan` | bigz2012 | SH10RS (`0x0D1B`) | WiNet-S, wired (reported) | 2 x Sungrow SBR224 (44.8 kWh total) | `ARM_SUNSTONE-H_V11_V01_A` | single phase | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | no |
| `sh10rs-b000v002p073-1p-kuzoncode-anon-290017-battery-sbh300-winet-wlan` | KuzonCode | SH10RS (`0x0D1B`) | WiNet-S, WiFi (reported) | — | `ARM_SUNSTONE-H_V11_V01_A` | single phase | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | no |
| `sh10rt-20-3p-anonymous-anon-357466-battery-unknown-winet-wlan` | anonymous | SH10RT-20 (`0x0E13`) | WiNet-S, WiFi (reported) | Sungrow | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | — | — | yes | no |
| `sh10rt-20-3p-sw14-anon-256171-battery-none-direct-lan` | sw14 | SH10RT-20 (`0x0E13`) | direct LAN port (reported), **via a Modbus proxy** | none at this inverter (connected to host inverter) | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | no | — | no | — | no |
| `sh10rt-20-3p-swo14-anon-005410-battery-thirdparty-meter-direct-lan-2` | swo14 | SH10RT-20 (`0x0E13`) | direct LAN port (reported), **via a Modbus proxy** | BYD HVM 11kWh | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | — | yes | — | no |
| `sh10rt-20-3p-swo14-anon-005410-battery-thirdparty-meter-direct-lan-3` | swo14 | SH10RT-20 (`0x0E13`) | direct LAN port (reported), **via a Modbus proxy** | BYD HVM 11kWh | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | — | yes | — | no |
| `sh10rt-20-3p-swo14-anon-005410-battery-thirdparty-meter-direct-lan-4` | swo14 | SH10RT-20 (`0x0E13`) | direct LAN port (reported), **via a Modbus proxy** | BYD HVM 11kWh | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | — | yes | — | no |
| `sh10rt-20-3p-swo14-anon-005410-battery-thirdparty-meter-direct-lan` | swo14 | SH10RT-20 (`0x0E13`) | direct LAN port (reported), **via a Modbus proxy** | BYD HVM 11kWh | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | — | yes | — | no |
| `sh10rt-20-3p-swo14-anon-256171-battery-none-direct-lan-2` | swo14 | SH10RT-20 (`0x0E13`) | direct LAN port (reported), **via a Modbus proxy** | none | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | no | — | no | — | no |
| `sh10rt-20-3p-swo14-anon-256171-battery-none-direct-lan` | swo14 | SH10RT-20 (`0x0E13`) | direct LAN port (reported), **via a Modbus proxy** | none | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | no | — | no | — | no |
| `sh10rt-20-b001v000p020-3p-bar12-anon-812576-battery-sbr096-winet-lan` | bar12 | SH10RT-20 (`0x0E13`) | WiNet-S, wired (reported) | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | no |
| `sh10rt-20-b001v000p020-3p-bar12-anon-812576-battery-sbr096-winet-wlan` | bar12 | SH10RT-20 (`0x0E13`) | WiNet-S, WiFi (reported) | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | no |
| `sh10rt-20-b001v000p023-3p-anonymous-anon-819738-battery-unknown-module` | anonymous | SH10RT-20 (`0x0E13`) | WiNet-S / Logger | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | — | — | yes | no |
| `sh10rt-20-b001v000p023-3p-bar12-anon-812576-battery-sbr096-meter-direct-lan-2` | bar12 | SH10RT-20 (`0x0E13`) | direct LAN port (reported) | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-20-b001v000p023-3p-bar12-anon-812576-battery-sbr096-meter-direct-lan-3` | Bar12 | SH10RT-20 (`0x0E13`) | direct LAN port (reported) | Sungrow SBH096 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-20-b001v000p023-3p-bar12-anon-812576-battery-sbr096-meter-direct-lan` | bar12 | SH10RT-20 (`0x0E13`) | direct LAN port (reported) | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-20-b001v000p023-3p-bar12-anon-812576-battery-sbr096-winet-wlan-2` | bar12 | SH10RT-20 (`0x0E13`) | WiNet-S, WiFi (reported) | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | no |
| `sh10rt-20-b001v000p023-3p-bar12-anon-812576-battery-sbr096-winet-wlan-3` | bar12 | SH10RT-20 (`0x0E13`) | WiNet-S, WiFi (reported) | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | no |
| `sh10rt-20-b001v000p023-3p-bar12-anon-812576-battery-sbr096-winet-wlan` | bar12 | SH10RT-20 (`0x0E13`) | WiNet-S, WiFi (reported) | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | no |
| `sh10rt-20-b001v000p023-3p-sisu70-anon-201014-battery-sbr128-meter-direct-lan` | sisu70 | SH10RT-20 (`0x0E13`) | direct LAN port (reported) | Sungrow SBR128 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-20-b001v000p023-3p-sisu70-anon-201014-battery-sbr128-winet-lan` | sisu70 | SH10RT-20 (`0x0E13`) | WiNet-S, wired (reported) | Sungrow SBR128 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | no |
| `sh10rt-20-b001v000p023-3p-sisu70-anon-201014-battery-sbr128-winet-wlan` | sisu70 | SH10RT-20 (`0x0E13`) | WiNet-S, WiFi (reported) | Sungrow SBR128 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | no |
| `sh10rt-b001v000p019-3p-st-anon-824353-battery-unknown-meter-direct-lan` | ST | SH10RT (`0x0E03`) | direct LAN port (reported), **via a Modbus proxy** | Sungrow SBR096 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | — | yes | yes | no |
| `sh10rt-b001v000p020-3p-anonymous-anon-373233-battery-unknown-meter` | anonymous | SH10RT (`0x0E03`) | not determined | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | — | yes | yes | no |
| `sh10rt-b001v000p020-3p-mkaiser-anon-373233-battery-thirdparty-meter-direct-lan-2` | mkaiser | SH10RT (`0x0E03`) | direct LAN port (reported) | Pylontech Force H1, 14.4kWh | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | — | yes | yes | no |
| `sh10rt-b001v000p020-3p-mkaiser-anon-373233-battery-thirdparty-meter-direct-lan-3` | mkaiser | SH10RT (`0x0E03`) | direct LAN port (reported) | Pylontech Force H1 14.4kwh | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | — | yes | yes | no |
| `sh10rt-b001v000p020-3p-mkaiser-anon-373233-battery-thirdparty-meter-direct-lan-4` | mkaiser | SH10RT (`0x0E03`) | direct LAN port (reported) | Pylontech Force H1 14,4 kWh | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | — | yes | yes | no |
| `sh10rt-b001v000p020-3p-mkaiser-anon-373233-battery-thirdparty-meter-direct-lan-5` | mkaiser | SH10RT (`0x0E03`) | direct LAN port (reported) | Pylontech Force H1 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | — | yes | yes | no |
| `sh10rt-b001v000p020-3p-mkaiser-anon-373233-battery-thirdparty-meter-direct-lan-6` | mkaiser | SH10RT (`0x0E03`) | direct LAN port (reported), **via a Modbus proxy** | Pylontech Force H1 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | — | yes | yes | no |
| `sh10rt-b001v000p020-3p-mkaiser-anon-373233-battery-thirdparty-meter-direct-lan` | mkaiser | SH10RT (`0x0E03`) | direct LAN port (reported) | Pylontech Force H1, 14.4kWh | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | — | yes | yes | no |
| `sh10rt-b001v000p020-3p-robbensonmio-anon-210041-battery-sbr256-direct-lan` | robbensonmio | SH10RT (`0x0E03`) | direct LAN port (reported) | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | no | yes | no |
| `sh10rt-b001v000p023-3p-anonymous-anon-725337-battery-unknown-meter-direct-lan` | anonymous | SH10RT (`0x0E03`) | direct LAN port (reported) | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | — | yes | yes | no |
| `sh10rt-v112-3p-anonymous-anon-013954-battery-sbr128-meter-direct-lan` | anonymous | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | Sungrow SBR128 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | — | no |
| `sh10rt-v112-3p-anonymous-anon-927333-battery-sbr096-winet-wlan` | anonymous | SH10RT-V112 (`0x0E0F`) | WiNet-S, WiFi (reported) | Sungrow SBR096 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | — | no |
| `sh10rt-v112-3p-fwitten-anon-334424-battery-none-direct-lan` | fwitten | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | no | — | no | — | no |
| `sh10rt-v112-3p-fwitten-anon-334424-battery-none-winet` | fwitten | SH10RT-V112 (`0x0E0F`) | WiNet-S (reported) | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | no | — | — | yes | no |
| `sh10rt-v112-3p-fwitten-anon-864931-battery-sbr096-meter-direct-lan` | fwitten | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | — | no |
| `sh10rt-v112-3p-fwitten-anon-864931-battery-sbr096-winet` | fwitten | SH10RT-V112 (`0x0E0F`) | WiNet-S (reported) | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | no |
| `sh10rt-v112-3p-jp-anon-035020-battery-sbr128-meter-winet-lan-2` | JP | SH10RT-V112 (`0x0E0F`) | WiNet-S, wired (reported); measured: direct LAN port, **via a Modbus proxy** | SBR128 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | — | no |
| `sh10rt-v112-3p-jp-anon-035020-battery-sbr128-meter-winet-lan` | JP | SH10RT-V112 (`0x0E0F`) | WiNet-S, wired (reported), **via a Modbus proxy** | SBR128 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes?[^dongle] | — | — |
| `sh10rt-v112-3p-thesimplez-anon-558035-battery-sbr128-meter-direct-lan` | TheSimpleZ | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported), **via a Modbus proxy** | Sungrow | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | — | no |
| `sh10rt-v112-b001v000p020-3p-anonymous-anon-334725-battery-thirdparty-meter-direct-lan-2` | anonymous | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | BYD Battery-Box Premium HVS 10.2 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | — | yes | yes | no |
| `sh10rt-v112-b001v000p020-3p-anonymous-anon-334725-battery-thirdparty-meter-direct-lan` | anonymous | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported), **via a Modbus proxy** | BYD Battery-Box Premium HVS 10.2 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | — | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-anonymous-anon-140762-battery-unknown-winet` | anonymous | SH10RT-V112 (`0x0E0F`) | WiNet-S / Logger | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | — | — | yes | no |
| `sh10rt-v112-b001v000p023-3p-anonymous-anon-334551-battery-sbr128-meter-direct-lan` | anonymous | SH10RT-V112 (`0x0E0F`) | direct LAN port, **via a Modbus proxy** | Sungrow SBR128 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-anonymous-anon-376457-battery-sbr128-meter-direct-lan` | anonymous | SH10RT-V112 (`0x0E0F`) | direct LAN port | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-anonymous-anon-403155-battery-sbr224-meter-direct-lan` | anonymous | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | Sungrow SBR224 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-anonymous-anon-914778-battery-sbr160-meter-direct-lan-2` | anonymous | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | SBR160 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-anonymous-anon-914778-battery-sbr160-meter-direct-lan-3` | anonymous | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | SBR160 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-anonymous-anon-914778-battery-sbr160-meter-direct-lan-4` | anonymous | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | SBR160 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-anonymous-anon-914778-battery-sbr160-meter-direct-lan` | anonymous | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-fwitten-anon-334424-battery-none-direct-lan` | fwitten | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | no | — | no | yes | no |
| `sh10rt-v112-b001v000p023-3p-fwitten-anon-334424-battery-none-winet` | fwitten | SH10RT-V112 (`0x0E0F`) | WiNet-S (reported) | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | no | — | — | yes | no |
| `sh10rt-v112-b001v000p023-3p-fwitten-anon-864931-battery-sbr096-meter-direct-lan-2` | fwitten | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-fwitten-anon-864931-battery-sbr096-meter-direct-lan` | fwitten | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-fwitten-anon-864931-battery-sbr096-winet` | fwitten | SH10RT-V112 (`0x0E0F`) | WiNet-S (reported) | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | no |
| `sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-10` | peter_sm | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | SBR160 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-11` | peter_sm | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | SBR160 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-12` | peter_sm | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | SBR160 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-13` | peter_sm | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | SBR160 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-14` | peter_sm | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | SBR160 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-15` | peter_sm | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | SBR160 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-16` | peter_sm | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | SBR160 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-17` | peter_sm | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | SBR160 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-18` | peter_sm | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | SBR160 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-19` | peter_sm | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | SBR160 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-2` | peter_sm | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | SBR160 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-20` | peter_sm | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | SBR160 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-21` | peter_sm | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | SBR160 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | — | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-22` | peter_sm | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | SBR160 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-23` | peter_sm | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | SBR160 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-24` | peter_sm | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | SBR160 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-25` | peter_sm | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | SBR160 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-26` | peter_sm | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | SBR160 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-27` | peter_sm | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | SBR160 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | — | yes | no |
| `sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-3` | peter_sm | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | SBR160 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-4` | peter_sm | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | SBR160 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-5` | peter_sm | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | SBR160 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-6` | peter_sm | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | SBR160 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-7` | peter_sm | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | SBR160 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-8` | peter_sm | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | SBR160 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-9` | peter_sm | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | SBR160 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan` | peter_sm | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | SBR160 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-thirdparty-meter-direct-lan` | peter_sm | SH10RT-V112 (`0x0E0F`) | direct LAN port (reported) | SBR160 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | — | yes | yes | no |
| `sh10rt-v112-b001v000p023-3p-ulfben-anon-357035-battery-sbr256-meter-direct-lan` | ulfben | SH10RT-V112 (`0x0E0F`) | direct LAN port | Sungrow SBR256 25.6 kWh | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh10t-b001v001p038-3p-biergitkraft-anon-384313-battery-sbh100-winet-lan-2` | BiergitKraft | SH10T (`0x0E23`) | WiNet-S, wired (reported) | Sungrow SBH100 | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | yes |
| `sh10t-b001v001p038-3p-biergitkraft-anon-384313-battery-sbh100-winet-lan` | BiergitKraft | SH10T (`0x0E23`) | WiNet-S, wired (reported) | — | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | yes |
| `sh10t-b001v001p041-3p-omar-anon-609050-battery-sbh100-direct-lan` | Omar | SH10T (`0x0E23`) | direct LAN port (reported); measured: WiNet-S / Logger, **via a Modbus proxy** | SHB100 v11 | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | yes |
| `sh10t-b001v001p041-3p-omar-anon-609050-battery-sbh100-winet-lan-2` | omar | SH10T (`0x0E23`) | WiNet-S, wired (reported), **via a Modbus proxy** | SBH100 V11 | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | yes |
| `sh10t-b001v001p041-3p-omar-anon-609050-battery-sbh100-winet-lan` | omar | SH10T (`0x0E23`) | WiNet-S, wired (reported), **via a Modbus proxy** | SBH100 v11 | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | yes |
| `sh15t-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan` | anonymous | SH15T (`0x0E25`) | direct LAN port, **via a Modbus proxy** | SBH100 | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes | no | yes | yes | yes | — | no |
| `sh15t-3p-brucesm-anon-307672-battery-sbh400-winet-wlan` | brucesm | SH15T (`0x0E25`) | WiNet-S, WiFi (reported) | Sungrow SBH400 | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | — | no |
| `sh15t-b000v000p067-3p-code-imstillalive-anon-072415-battery-unknown-meter-logger` | code-imstillalive | SH15T (`0x0E25`) | Logger (reported) | — | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | — | yes?[^dongle] | yes | — |
| `sh15t-b000v000p067-3p-mike-grant-anon-880830-battery-sbh200-winet-lan-2` | Mike Grant | SH15T (`0x0E25`) | WiNet-S, wired (reported) | Sungrow SBH200-V11 | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | yes |
| `sh15t-b000v000p067-3p-mike-grant-anon-880830-battery-sbh200-winet-lan-3` | Mike Grant | SH15T (`0x0E25`) | WiNet-S, wired (reported) | Sungrow SBH200-V11 | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | yes |
| `sh15t-b000v000p067-3p-mike-grant-anon-880830-battery-sbh200-winet-lan-4` | Mike Grant | SH15T (`0x0E25`) | WiNet-S, wired (reported) | Sungrow SBH200-V11 | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | yes |
| `sh15t-b000v000p067-3p-mike-grant-anon-880830-battery-sbh200-winet-lan-5` | Mike Grant | SH15T (`0x0E25`) | WiNet-S, wired (reported) | Sungrow SBH200-V11 | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | yes |
| `sh15t-b000v000p067-3p-mike-grant-anon-880830-battery-sbh200-winet-lan-6` | Mike Grant | SH15T (`0x0E25`) | WiNet-S, wired (reported) | Sungrow SBH200-V11 | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | yes |
| `sh15t-b000v000p067-3p-mike-grant-anon-880830-battery-sbh200-winet-lan` | Mike Grant | SH15T (`0x0E25`) | WiNet-S, wired (reported) | Sungrow SBH200-V11 | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | yes |
| `sh15t-b000v000p069-3p-anonymous-anon-820508-battery-sbh150-winet-lan` | anonymous | SH15T (`0x0E25`) | WiNet-S, wired (reported) | — | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | yes |
| `sh15t-b000v000p069-3p-jusmop-anon-401780-battery-sbr224-winet-wlan-2` | jusmop | SH15T (`0x0E25`) | WiNet-S, WiFi (reported) | Sungrow SBR 224 | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | yes |
| `sh15t-b000v000p069-3p-jusmop-anon-401780-battery-sbr224-winet-wlan` | jusmop | SH15T (`0x0E25`) | WiNet-S, WiFi (reported) | Sungrow SBR 224 | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | yes |
| `sh15t-b000v000p071-3p-fullhd23-anon-084843-battery-unknown-winet-lan` | FullHD23 | SH15T (`0x0E25`) | WiNet-S, wired (reported), **via a Modbus proxy** | Sungrow SBR128 | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | — | — | yes | yes |
| `sh15t-b000v000p071-3p-galkar-anon-301953-battery-sbh150-winet-lan-2` | GalKar | SH15T (`0x0E25`) | WiNet-S, wired (reported) | SBH150-V11 | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | yes |
| `sh15t-b000v000p071-3p-galkar-anon-301953-battery-sbh150-winet-lan` | GalKar | SH15T (`0x0E25`) | WiNet-S, wired (reported) | — | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | yes |
| `sh15t-b000v000p071-3p-jm493-anon-005782-battery-sbh200-winet-lan` | jm493 | SH15T (`0x0E25`) | WiNet-S, wired (reported) | — | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | yes |
| `sh15t-b000v000p073-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan` | anonymous | SH15T (`0x0E25`) | direct LAN port, **via a Modbus proxy** | SBH100 | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes | no | yes | yes | yes | yes | yes |
| `sh15t-b000v000p073-3p-anonymous-anon-150953-battery-sbh100-meter-rs485` | anonymous | SH15T (`0x0E25`) | RS485 (reported), **via a Modbus proxy** | SBH100 | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes | no | yes | yes | yes | yes | yes |
| `sh15t-b000v000p073-3p-anonymous-anon-400533-battery-sbh200-winet-lan` | anonymous | SH15T (`0x0E25`) | WiNet-S, wired (reported) | Sungrow SBH200, 20kWh | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | yes |
| `sh15t-b000v000p073-3p-tobi-anon-386851-battery-sbh100-winet-lan` | Tobi | SH15T (`0x0E25`) | WiNet-S, wired (reported), **via a Modbus proxy** | — | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | yes |
| `sh20t-b000v000p071-3p-anonymous-anon-313924-battery-sbh100-winet-lan` | anonymous | SH20T (`0x0E26`) | WiNet-S, wired (reported) | SBH100-V11 | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | yes |
| `sh20t-b000v000p071-3p-ra1k-0-anon-941258-battery-sbh400-winet-wlan-004-005` | ra1k_0 | SH20T (`0x0E26`) | WiNet-S, WiFi (reported) | SBH400-V11 | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | yes |
| `sh20t-b000v000p071-3p-ra1k-0-anon-941258-battery-sbh400-winet-wlan-2` | ra1k_0 | SH20T (`0x0E26`) | WiNet-S, WiFi (reported) | SBH400-V11 | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | yes |
| `sh20t-b000v000p071-3p-ra1k-0-anon-941258-battery-sbh400-winet-wlan-3` | ra1k_0 | SH20T (`0x0E26`) | WiNet-S, WiFi (reported) | SBH400-V11 | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | yes |
| `sh20t-b000v000p071-3p-ra1k-0-anon-941258-battery-sbh400-winet-wlan` | ra1k_0 | SH20T (`0x0E26`) | WiNet-S, WiFi (reported) | SBH400-V11 | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | yes |
| `sh20t-b000v000p073-3p-anonymous-anon-502300-battery-sungrow-module-2` | anonymous | SH20T (`0x0E26`) | WiNet-S / Logger | — | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | yes |
| `sh20t-b000v000p073-3p-anonymous-anon-502300-battery-sungrow-module` | anonymous | SH20T (`0x0E26`) | WiNet-S / Logger | — | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | — |
| `sh20t-b000v000p073-3p-maximo101-anon-502300-battery-sungrow-winet-lan-2` | Maximo101 | SH20T (`0x0E26`) | WiNet-S, wired (reported) | SBR224 x 2 | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | yes |
| `sh20t-b000v000p073-3p-maximo101-anon-502300-battery-sungrow-winet-lan` | Maximo101 | SH20T (`0x0E26`) | WiNet-S, wired (reported) | SBR224 x 2 | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | yes |
| `sh25t-b000v000p067-3p-code-imstillalive-anon-928537-battery-unknown-meter-logger` | code-imstillalive | SH25T (`0x0E28`) | Logger (reported) | — | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | — | yes?[^dongle] | yes | yes |
| `sh25t-b000v000p071-3p-adam-grieger-anon-542140-battery-sungrow-winet-lan-2` | Adam Grieger | SH25T (`0x0E28`) | WiNet-S, wired (reported) | 2x Sungrow SBR192 | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | yes |
| `sh25t-b000v000p071-3p-adam-grieger-anon-542140-battery-sungrow-winet-lan-3` | Adam Grieger | SH25T (`0x0E28`) | WiNet-S, wired (reported) | 2x Sungrow SBR192 | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | yes |
| `sh25t-b000v000p071-3p-adam-grieger-anon-542140-battery-sungrow-winet-lan` | Adam Grieger | SH25T (`0x0E28`) | WiNet-S, wired (reported) | 2x Sungrow SBR192 | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | yes |
| `sh25t-b000v000p071-3p-oliver-graf-anon-112917-battery-sbh400-meter-direct-lan-2` | Oliver Graf | SH25T (`0x0E28`) | direct LAN port, **via a Modbus proxy** | Sungrow SBH400 | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes | no | yes | yes | yes | yes | yes |
| `sh25t-b000v000p071-3p-oliver-graf-anon-112917-battery-sbh400-meter-direct-lan` | Oliver Graf | SH25T (`0x0E28`) | direct LAN port, **via a Modbus proxy** | Sungrow SBH400 | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes | no | yes | yes | yes | yes | yes |
| `sh25t-b000v000p071-3p-oliver-graf-anon-112917-battery-sbh400-meter-rs485` | Oliver Graf | SH25T (`0x0E28`) | RS485 (reported), **via a Modbus proxy** | Sungrow SBH 400 | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes | no | yes | yes | yes | yes | yes |
| `sh25t-b000v000p073-3p-ws-anon-059902-battery-sungrow-winet-lan` | WS | SH25T (`0x0E28`) | WiNet-S, wired (reported) | SBH250 | `ARM_PEARL-H_V11_V01_A` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | yes |
| `sh50rt-v112-b001v000p023-3p-mahagon-anon-111870-battery-sbr096-meter-direct-lan-2` | Mahagon | SH5.0RT-V112 (`0x0E0C`) | direct LAN port (reported) | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh50rt-v112-b001v000p023-3p-mahagon-anon-111870-battery-sbr096-meter-direct-lan` | Mahagon | SH5.0RT-V112 (`0x0E0C`) | direct LAN port (reported) | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh50rt-v112-b001v000p023-3p-mahagon-anon-111870-battery-sbr096-winet-wlan` | Mahagon | SH5.0RT-V112 (`0x0E0C`) | WiNet-S, WiFi (reported) | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | no |
| `sh5k-30-1p-anonymous-anon-246263-battery-unknown-direct-lan` | anonymous | SH5K-30 (`0x0D0C`) | direct LAN port (reported) | BYD | `—` | single phase | yes | no | yes | — | — | — | yes |
| `sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-2` | ScotchlineHome | SH5K-30 (`0x0D0C`) | direct LAN port (reported) | Troppo batteries, approximately 20kwh, 5 modules | `—` | single phase | yes | no | yes | — | — | — | yes |
| `sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-3` | ScotchlineHome | SH5K-30 (`0x0D0C`) | direct LAN port (reported) | Troppo batteries, approximately 20kwh, 5 modules | `—` | single phase | yes | no | yes | — | — | — | yes |
| `sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan` | ScotchlineHome | SH5K-30 (`0x0D0C`) | direct LAN port (reported) | Troppo batteries, approximately 20kwh, 5 modules | `—` | single phase | yes | no | yes | — | — | — | yes |
| `sh5k-v13-1p-wayne-anon-159613-battery-none-direct-lan` | Wayne | SH5K-V13 (`0x0D03`) | direct LAN port (reported), **via a Modbus proxy** | No battery connected to sungrow | `—` | single phase | yes | yes | no | — | — | — | yes |
| `sh60rs-b000v001p066-1p-icefest-anon-857531-battery-sbr192-meter-direct-lan-2` | icefest | SH6.0RS (`0x0D10`) | direct LAN port (reported) | SBR192 | `ARM_SUNSTONE-H_V11_V01_A` | single phase | no | no | yes | yes | yes | yes | no |
| `sh60rs-b000v001p066-1p-icefest-anon-857531-battery-sbr192-meter-direct-lan` | icefest | SH6.0RS (`0x0D10`) | direct LAN port | SBR192 | `ARM_SUNSTONE-H_V11_V01_A` | single phase | no | no | yes | yes | yes | yes | no |
| `sh60rs-b000v001p066-1p-icefest-anon-857531-battery-sbr192-winet-lan` | icefest | SH6.0RS (`0x0D10`) | WiNet-S, wired (reported) | SBR192 | `ARM_SUNSTONE-H_V11_V01_A` | single phase | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | — |
| `sh60rs-b000v001p068-1p-anonymous-anon-175792-battery-sbr192-winet` | anonymous | SH6.0RS (`0x0D10`) | WiNet-S (reported) | — | `ARM_SUNSTONE-H_V11_V01_A` | single phase | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | no |
| `sh60rs-b000v001p070-1p-adelin-anon-524876-battery-sungrow-winet-lan` | adelin | SH6.0RS (`0x0D10`) | WiNet-S, wired (reported), **via a Modbus proxy** | SBS050 x3 | `ARM_SUNSTONE-H_V11_V01_A` | single phase | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | no |
| `sh60rs-b000v001p070-1p-adelin-anon-713131-battery-sungrow-winet-lan` | Adelin | SH6.0RS (`0x0D10`) | WiNet-S, wired (reported), **via a Modbus proxy** | SBS050 x3 | `ARM_SUNSTONE-H_V11_V01_A` | single phase | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | no |
| `sh60rt-20-b001v000p022-3p-anonymous-anon-451320-battery-sbr128-meter-direct-lan` | anonymous | SH6.0RT-20 (`0x0E11`) | direct LAN port | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh60rt-20-b001v000p023-3p-anonymous-anon-430531-battery-sbr064-meter-direct-lan-2` | anonymous | SH6.0RT-20 (`0x0E11`) | direct LAN port (reported), **via a Modbus proxy** | SBR064 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh60rt-20-b001v000p023-3p-anonymous-anon-430531-battery-sbr064-meter-direct-lan` | anonymous | SH6.0RT-20 (`0x0E11`) | direct LAN port (reported), **via a Modbus proxy** | SBR064 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh60rt-v112-3p-stefan-anon-722345-battery-sbr128-meter-direct-lan` | Stefan | SH6.0RT-V112 (`0x0E0D`) | direct LAN port (reported), **via a Modbus proxy** | Sungrow SBR128 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | — | no |
| `sh60rt-v112-3p-wr1-anon-722345-battery-sbr128-meter-direct-lan` | WR1 | SH6.0RT-V112 (`0x0E0D`) | direct LAN port (reported), **via a Modbus proxy** | Sungrow SBR128 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | — | no |
| `sh60rt-v112-3p-wr2-anon-616712-battery-none-direct-lan-2` | WR2 | SH6.0RT-V112 (`0x0E0D`) | direct LAN port (reported), **via a Modbus proxy** | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | no | — | no | — | no |
| `sh60rt-v112-3p-wr2-anon-616712-battery-none-direct-lan` | WR2 | SH6.0RT-V112 (`0x0E0D`) | direct LAN port (reported), **via a Modbus proxy** | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | no | — | no | — | no |
| `sh60rt-v112-b001v000p023-3p-firetribe-anon-563360-battery-sbr096-meter-direct-lan-2` | Firetribe | SH6.0RT-V112 (`0x0E0D`) | direct LAN port (reported), **via a Modbus proxy** | Sungrow SB096 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh60rt-v112-b001v000p023-3p-firetribe-anon-563360-battery-sbr096-meter-direct-lan-3` | Firetribe | SH6.0RT-V112 (`0x0E0D`) | direct LAN port (reported), **via a Modbus proxy** | Sungrow SBR096 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh60rt-v112-b001v000p023-3p-firetribe-anon-563360-battery-sbr096-meter-direct-lan` | Firetribe | SH6.0RT-V112 (`0x0E0D`) | direct LAN port (reported) | SB096 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh60rt-v112-b001v000p023-3p-firetribe-anon-563360-battery-sbr096-winet-lan` | Firetribe | SH6.0RT-V112 (`0x0E0D`) | WiNet-S, wired (reported) | SBR096 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | — |
| `sh60rt-v112-b001v000p023-3p-josch-anon-120547-battery-sbr096-winet-lan` | Josch | SH6.0RT-V112 (`0x0E0D`) | WiNet-S, wired (reported) | Sungrow SBR096 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | no |
| `sh80rt-20-3p-anderas00001-anon-733159-battery-sungrow-winet-lan` | Anderas00001 | SH8.0RT-20 (`0x0E12`) | WiNet-S, wired (reported) | Sungrow SBR096 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | — | — | yes | yes | — | — | no |
| `sh80rt-20-3p-anonymous-anon-733159-battery-sungrow-direct-lan-2` | anonymous | SH8.0RT-20 (`0x0E12`) | direct LAN port (reported); measured: WiNet-S / Logger | Sungrow SBR096 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | — | — | yes | yes | — | — | no |
| `sh80rt-20-3p-anonymous-anon-733159-battery-sungrow-direct-lan` | anonymous | SH8.0RT-20 (`0x0E12`) | direct LAN port (reported); measured: WiNet-S / Logger | Sungrow SBR096 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | — | — | yes | yes | — | — | no |
| `sh80rt-3p-oliver-schlecht-anon-121076-battery-sbr096-meter-direct-lan` | Oliver Schlecht | SH8.0RT (`0x0E02`) | direct LAN port (reported) | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | — | no |
| `sh80rt-v112-3p-rittek-anon-763725-battery-sbr096-meter-direct-lan` | Rittek | SH8.0RT-V112 (`0x0E0E`) | direct LAN port (reported) | Sungrow SBR096 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | — | no |
| `sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-meter-direct-lan-2` | gerd | SH8.0RT-V112 (`0x0E0E`) | direct LAN port (reported) | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-meter-direct-lan-3` | gerd | SH8.0RT-V112 (`0x0E0E`) | direct LAN port (reported) | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-meter-direct-lan-4` | gerd | SH8.0RT-V112 (`0x0E0E`) | direct LAN port (reported), **via a Modbus proxy** | SBR 096 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-meter-direct-lan-5` | gerd | SH8.0RT-V112 (`0x0E0E`) | direct LAN port (reported), **via a Modbus proxy** | SBR 096 | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-meter-direct-lan` | gerd | SH8.0RT-V112 (`0x0E0E`) | direct LAN port (reported) | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-wallbox-winet-wlan-2` | gerd | SH8.0RT-V112 (`0x0E0E`) | WiNet-S, WiFi (reported) | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | no |
| `sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-wallbox-winet-wlan-3` | gerd | SH8.0RT-V112 (`0x0E0E`) | WiNet-S, WiFi (reported) | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | no |
| `sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-wallbox-winet-wlan-4` | gerd | SH8.0RT-V112 (`0x0E0E`) | WiNet-S, WiFi (reported) | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | no |
| `sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-wallbox-winet-wlan` | gerd | SH8.0RT-V112 (`0x0E0E`) | WiNet-S, WiFi (reported) | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | yes?[^dongle] | yes?[^dongle] | yes | yes | — | yes | no |
| `sh80rt-v112-b001v000p023-3p-tristangrichard-anon-044771-battery-sbr096-meter-direct-lan` | tristangrichard | SH8.0RT-V112 (`0x0E0E`) | direct LAN port (reported) | — | `ARM_SAPPHIRE-H_V11_V01_B` | three phase 3P4L | no | no | yes | yes | yes | yes | no |
| `unknown-1p-anonymous-anon-223557-battery-sbh150-direct-lan` | anonymous | unknown (`0xFFFF`) | direct LAN port, **via a Modbus proxy** | Sungrow SBH150 | `—` | single phase | yes | no | yes | yes | no | — | no |

[^dongle]: Read through a WiNet-S or Logger, which answers **0**
    where the inverter answers the specification's "unavailable"
    — so a yes here may be a capability the machine does not
    have. Measured on one SH8.0RT-V112 read both ways four
    minutes apart: its own LAN port called MPPT3, MPPT4 and the
    second meter channel unavailable, and its dongle reported
    them as zero. The integration guards this in
    [`capabilities.py`](../src/sungrow_modbus/hybrid_inverter/capabilities.py);
    the table cannot, so it says so.

**Battery (as reported)** is free text, because no register
reports a battery's brand. What Modbus can establish is whether
the pack is a Sungrow one — the SBR/SBH per-module block answers
at unit 200 on the inverter's own port, or at unit 2 through a
WiNet-S, or it does not — and, when it is, *which* model: the
capacity it reports matches one entry in the datasheet table, and
the filename carries that model. For a third-party pack the make
is whatever the person who sent the diagnosis wrote down.

**By** is whoever provided it, and defaults to anonymous: a
diagnosis is worth having either way, and nobody should have to
attach their name to contribute one.

Firmware is in the table because it decides more than the model
does: which registers a device answers moves between versions, so
two diagnoses are only comparable if both say which firmware
they were taken on.

**Connection** is marked _(reported)_ where the contributor told
us. Registers 6100-6195 are documented as not forwarded by a
WiNet-S/S2 or Logger, so their answering proves a direct path;
register 13265 names the communication module when there is one,
and only corroborates, because two measured dongles returned it
empty. What no register reaches is the **medium**: a WiNet-S
answers identically wired and over WiFi. One dongle read on both
of its addresses returned identical documents — every probe, every
field, even the TLS certificate — so only the person who plugged
the cable in can say which was which, and that is what _(reported)_
carries.
**WiFi versus Ethernet on a WiNet-S is not determinable over
Modbus** — nothing in the protocol reports it — so the diagnosis
records what the contributor said and draws no conclusion.

## What can be attributed to firmware

The question these diagnoses exist to answer: **which**
capabilities move between firmware versions, as opposed to between
models or between transports? Sungrow publishes no release notes, so
the only way to know is to compare two readings that agree on model
and transport and differ only in firmware.

[firmware_support.md](firmware_support.md) asks the same question
entity by entity, from each diagnosis's raw register dump, and pools
every model on one firmware to ask whether they agree.

### SH10RS, winet_lan

Same model, same transport, different firmware — so a difference
here is the firmware's. Every reading of a firmware is merged, and
a probe compares only where both firmwares answered it: a read
that got no answer is the link, not the firmware. What a house has
fitted (battery, meter, wallbox) is left out.

**No capability differs.** Every curated probe answered the
same way on B000.V002.P059 and B000.V002.P065 and B000.V002.P067 and B000.V002.P073, which is a result worth having: it says this firmware
change moved nothing this project reads.

### SH10RS, winet_wlan

Same model, same transport, different firmware — so a difference
here is the firmware's. Every reading of a firmware is merged, and
a probe compares only where both firmwares answered it: a read
that got no answer is the link, not the firmware. What a house has
fitted (battery, meter, wallbox) is left out.

**No capability differs.** Every curated probe answered the
same way on B000.V002.P057 and B000.V002.P073, which is a result worth having: it says this firmware
change moved nothing this project reads.

### SH10RT, direct_lan

Same model, same transport, different firmware — so a difference
here is the firmware's. Every reading of a firmware is merged, and
a probe compares only where both firmwares answered it: a read
that got no answer is the link, not the firmware. What a house has
fitted (battery, meter, wallbox) is left out.

**No capability differs.** Every curated probe answered the
same way on B001.V000.P019 and B001.V000.P020 and B001.V000.P023, which is a result worth having: it says this firmware
change moved nothing this project reads.

### SH10RT-20, winet_lan

Same model, same transport, different firmware — so a difference
here is the firmware's. Every reading of a firmware is merged, and
a probe compares only where both firmwares answered it: a read
that got no answer is the link, not the firmware. What a house has
fitted (battery, meter, wallbox) is left out.

**No capability differs.** Every curated probe answered the
same way on B001.V000.P020 and B001.V000.P023, which is a result worth having: it says this firmware
change moved nothing this project reads.

### SH10RT-20, winet_wlan

Same model, same transport, different firmware — so a difference
here is the firmware's. Every reading of a firmware is merged, and
a probe compares only where both firmwares answered it: a read
that got no answer is the link, not the firmware. What a house has
fitted (battery, meter, wallbox) is left out.

**No capability differs.** Every curated probe answered the
same way on B001.V000.P020 and B001.V000.P023, which is a result worth having: it says this firmware
change moved nothing this project reads.

### SH10RT-V112, direct_lan

Same model, same transport, different firmware — so a difference
here is the firmware's. Every reading of a firmware is merged, and
a probe compares only where both firmwares answered it: a read
that got no answer is the link, not the firmware. What a house has
fitted (battery, meter, wallbox) is left out.

**No capability differs.** Every curated probe answered the
same way on B001.V000.P020 and B001.V000.P023, which is a result worth having: it says this firmware
change moved nothing this project reads.

### SH10T, winet_lan

Same model, same transport, different firmware — so a difference
here is the firmware's. Every reading of a firmware is merged, and
a probe compares only where both firmwares answered it: a read
that got no answer is the link, not the firmware. What a house has
fitted (battery, meter, wallbox) is left out.

**No capability differs.** Every curated probe answered the
same way on B001.V001.P038 and B001.V001.P041, which is a result worth having: it says this firmware
change moved nothing this project reads.

### SH15T, winet_lan

Same model, same transport, different firmware — so a difference
here is the firmware's. Every reading of a firmware is merged, and
a probe compares only where both firmwares answered it: a read
that got no answer is the link, not the firmware. What a house has
fitted (battery, meter, wallbox) is left out.

**No capability differs.** Every curated probe answered the
same way on B000.V000.P067 and B000.V000.P069 and B000.V000.P071 and B000.V000.P073, which is a result worth having: it says this firmware
change moved nothing this project reads.

### SH20T, winet_lan

Same model, same transport, different firmware — so a difference
here is the firmware's. Every reading of a firmware is merged, and
a probe compares only where both firmwares answered it: a read
that got no answer is the link, not the firmware. What a house has
fitted (battery, meter, wallbox) is left out.

**No capability differs.** Every curated probe answered the
same way on B000.V000.P071 and B000.V000.P073, which is a result worth having: it says this firmware
change moved nothing this project reads.

### SH25T, winet_lan

Same model, same transport, different firmware — so a difference
here is the firmware's. Every reading of a firmware is merged, and
a probe compares only where both firmwares answered it: a read
that got no answer is the link, not the firmware. What a house has
fitted (battery, meter, wallbox) is left out.

**No capability differs.** Every curated probe answered the
same way on B000.V000.P071 and B000.V000.P073, which is a result worth having: it says this firmware
change moved nothing this project reads.

### SH6.0RS, winet_lan

Same model, same transport, different firmware — so a difference
here is the firmware's. Every reading of a firmware is merged, and
a probe compares only where both firmwares answered it: a read
that got no answer is the link, not the firmware. What a house has
fitted (battery, meter, wallbox) is left out.

**No capability differs.** Every curated probe answered the
same way on B000.V001.P066 and B000.V001.P070, which is a result worth having: it says this firmware
change moved nothing this project reads.

### SH8.0RT-V112, direct_lan

Same model, same transport, different firmware — so a difference
here is the firmware's. Every reading of a firmware is merged, and
a probe compares only where both firmwares answered it: a read
that got no answer is the link, not the firmware. What a house has
fitted (battery, meter, wallbox) is left out.

**No capability differs.** Every curated probe answered the
same way on B001.V000.P022 and B001.V000.P023, which is a result worth having: it says this firmware
change moved nothing this project reads.

### Everything else

Every reading by model and transport. A second firmware in any row
that has only one would make the next pair.

| Model | Transport | Inverter firmware |
| --- | --- | --- |
| MG6RL | winet_lan | unknown (6 readings) |
| SH10RS | module (measured) | B000.V002.P067 (2 readings) |
| SH10RS | winet_lan | B000.V002.P059 (1 reading) |
| SH10RS | winet_lan | B000.V002.P065 (1 reading) |
| SH10RS | winet_lan | B000.V002.P067 (2 readings) |
| SH10RS | winet_lan | B000.V002.P073 (2 readings) |
| SH10RS | winet_wlan | B000.V002.P057 (1 reading) |
| SH10RS | winet_wlan | B000.V002.P073 (1 reading) |
| SH10RT | direct_lan | B001.V000.P019 (1 reading) |
| SH10RT | direct_lan | B001.V000.P020 (7 readings) |
| SH10RT | direct_lan | B001.V000.P023 (1 reading) |
| SH10RT | unstated | B001.V000.P020 (1 reading) |
| SH10RT-20 | direct_lan | B001.V000.P023 (4 readings) |
| SH10RT-20 | direct_lan | unknown (7 readings) |
| SH10RT-20 | module (measured) | B001.V000.P023 (1 reading) |
| SH10RT-20 | winet_lan | B001.V000.P020 (1 reading) |
| SH10RT-20 | winet_lan | B001.V000.P023 (1 reading) |
| SH10RT-20 | winet_wlan | B001.V000.P020 (1 reading) |
| SH10RT-20 | winet_wlan | B001.V000.P023 (4 readings) |
| SH10RT-20 | winet_wlan | unknown (1 reading) |
| SH10RT-V112 | direct (measured) | B001.V000.P023 (3 readings) |
| SH10RT-V112 | direct (measured) | unknown (1 reading) |
| SH10RT-V112 | direct_lan | B001.V000.P020 (2 readings) |
| SH10RT-V112 | direct_lan | B001.V000.P023 (36 readings) |
| SH10RT-V112 | direct_lan | unknown (4 readings) |
| SH10RT-V112 | module (measured) | B001.V000.P023 (1 reading) |
| SH10RT-V112 | winet | B001.V000.P023 (2 readings) |
| SH10RT-V112 | winet | unknown (2 readings) |
| SH10RT-V112 | winet_lan | unknown (1 reading) |
| SH10RT-V112 | winet_wlan | unknown (1 reading) |
| SH10T | module (measured) | B001.V001.P041 (1 reading) |
| SH10T | winet_lan | B001.V001.P038 (2 readings) |
| SH10T | winet_lan | B001.V001.P041 (2 readings) |
| SH15T | direct (measured) | B000.V000.P073 (1 reading) |
| SH15T | direct (measured) | unknown (1 reading) |
| SH15T | logger | B000.V000.P067 (1 reading) |
| SH15T | rs485 | B000.V000.P073 (1 reading) |
| SH15T | winet_lan | B000.V000.P067 (6 readings) |
| SH15T | winet_lan | B000.V000.P069 (1 reading) |
| SH15T | winet_lan | B000.V000.P071 (4 readings) |
| SH15T | winet_lan | B000.V000.P073 (2 readings) |
| SH15T | winet_wlan | B000.V000.P069 (2 readings) |
| SH15T | winet_wlan | unknown (1 reading) |
| SH20T | module (measured) | B000.V000.P073 (2 readings) |
| SH20T | winet_lan | B000.V000.P071 (1 reading) |
| SH20T | winet_lan | B000.V000.P073 (2 readings) |
| SH20T | winet_wlan | B000.V000.P071 (4 readings) |
| SH25T | direct (measured) | B000.V000.P071 (2 readings) |
| SH25T | logger | B000.V000.P067 (1 reading) |
| SH25T | rs485 | B000.V000.P071 (1 reading) |
| SH25T | winet_lan | B000.V000.P071 (3 readings) |
| SH25T | winet_lan | B000.V000.P073 (1 reading) |
| SH5.0RT-V112 | direct_lan | B001.V000.P023 (2 readings) |
| SH5.0RT-V112 | winet_wlan | B001.V000.P023 (1 reading) |
| SH5K-30 | direct_lan | unknown (4 readings) |
| SH5K-V13 | direct_lan | unknown (1 reading) |
| SH6.0RS | direct (measured) | B000.V001.P066 (1 reading) |
| SH6.0RS | direct_lan | B000.V001.P066 (1 reading) |
| SH6.0RS | winet | B000.V001.P068 (1 reading) |
| SH6.0RS | winet_lan | B000.V001.P066 (1 reading) |
| SH6.0RS | winet_lan | B000.V001.P070 (2 readings) |
| SH6.0RT-20 | direct (measured) | B001.V000.P022 (1 reading) |
| SH6.0RT-20 | direct_lan | B001.V000.P023 (2 readings) |
| SH6.0RT-V112 | direct_lan | B001.V000.P023 (3 readings) |
| SH6.0RT-V112 | direct_lan | unknown (4 readings) |
| SH6.0RT-V112 | winet_lan | B001.V000.P023 (2 readings) |
| SH8.0RT | direct_lan | unknown (1 reading) |
| SH8.0RT-20 | module (measured) | unknown (2 readings) |
| SH8.0RT-20 | winet_lan | unknown (1 reading) |
| SH8.0RT-V112 | direct_lan | B001.V000.P022 (5 readings) |
| SH8.0RT-V112 | direct_lan | B001.V000.P023 (1 reading) |
| SH8.0RT-V112 | direct_lan | unknown (1 reading) |
| SH8.0RT-V112 | winet_wlan | B001.V000.P022 (4 readings) |
| unknown | direct (measured) | unknown (1 reading) |

## Models this library knows, and whether anybody has tested one

Every model in Appendix 1 of the protocol document. **Untested** means
nobody has sent a diagnosis — not that it does not work. What the
library offers on any model is decided by what the device answers; the
last column is what Sungrow's document and the YAML package's reports
say the family lacks, so a device that answers for one of them is a
finding, not a reason to hide it.

| Code | Model | Family | Tested | Known absent |
| --- | --- | --- | --- | --- |
| `0x0D03` | SH5K-V13 | K | **yes** | mppt3, mppt4, pv_power_limitation, three_phase |
| `0x0D06` | SH3K6 | K | untested | mppt3, mppt4, pv_power_limitation, three_phase |
| `0x0D07` | SH4K6 | K | untested | mppt3, mppt4, pv_power_limitation, three_phase |
| `0x0D09` | SH5K-20 | K | untested | mppt3, mppt4, pv_power_limitation, three_phase |
| `0x0D0A` | SH3K6-30 | K | untested | mppt3, mppt4, pv_power_limitation, three_phase |
| `0x0D0B` | SH4K6-30 | K | untested | mppt3, mppt4, pv_power_limitation, three_phase |
| `0x0D0C` | SH5K-30 | K | **yes** | mppt3, mppt4, pv_power_limitation, three_phase |
| `0x0D0D` | SH3.6RS | RS | untested | battery_start_power, firmware_versions, meter_channel_2, mppt3, pv_power_limitation, three_phase |
| `0x0D0F` | SH5.0RS | RS | untested | battery_start_power, firmware_versions, meter_channel_2, mppt3, pv_power_limitation, three_phase |
| `0x0D10` | SH6.0RS | RS | **yes** | battery_start_power, firmware_versions, meter_channel_2, mppt3, pv_power_limitation, three_phase |
| `0x0D17` | SH3.0RS | RS | untested | battery_start_power, firmware_versions, meter_channel_2, mppt3, pv_power_limitation, three_phase |
| `0x0D18` | SH4.0RS | RS | untested | battery_start_power, firmware_versions, meter_channel_2, mppt3, pv_power_limitation, three_phase |
| `0x0D1A` | SH8.0RS | RS | untested | battery_start_power, firmware_versions, meter_channel_2, mppt3, pv_power_limitation, three_phase |
| `0x0D1B` | SH10RS | RS | **yes** | battery_start_power, firmware_versions, meter_channel_2, mppt3, pv_power_limitation, three_phase |
| `0x0D27` | MG5RL | MG | untested | active_power_limit, feed_in_limitation_ratio, firmware_versions, forced_charging, meter_channel_2, mppt4, pv_power_limitation, three_phase |
| `0x0D28` | MG6RL | MG | **yes** | active_power_limit, feed_in_limitation_ratio, firmware_versions, forced_charging, meter_channel_2, mppt4, pv_power_limitation, three_phase |
| `0x0D29` | MG8RL | MG | untested | active_power_limit, feed_in_limitation_ratio, firmware_versions, forced_charging, meter_channel_2, mppt4, pv_power_limitation, three_phase |
| `0x0D2A` | MG10RL | MG | untested | active_power_limit, feed_in_limitation_ratio, firmware_versions, forced_charging, meter_channel_2, mppt4, pv_power_limitation, three_phase |
| `0x0D2B` | SH5RL | RL | untested | active_power_limit, feed_in_limitation_ratio, firmware_versions, forced_charging, meter_channel_2, pv_power_limitation, three_phase |
| `0x0D2C` | SH6RL | RL | untested | active_power_limit, feed_in_limitation_ratio, firmware_versions, forced_charging, meter_channel_2, pv_power_limitation, three_phase |
| `0x0D2D` | SH8RL | RL | untested | active_power_limit, feed_in_limitation_ratio, firmware_versions, forced_charging, meter_channel_2, pv_power_limitation, three_phase |
| `0x0D2E` | SH10RL | RL | untested | active_power_limit, feed_in_limitation_ratio, firmware_versions, forced_charging, meter_channel_2, pv_power_limitation, three_phase |
| `0x0D2F` | MG12RL | MG | untested | active_power_limit, feed_in_limitation_ratio, firmware_versions, forced_charging, meter_channel_2, mppt4, pv_power_limitation, three_phase |
| `0x0D31` | MG7.5RL | MG | untested | active_power_limit, feed_in_limitation_ratio, firmware_versions, forced_charging, meter_channel_2, mppt4, pv_power_limitation, three_phase |
| `0x0D41` | SH3RL | RL | untested | active_power_limit, feed_in_limitation_ratio, firmware_versions, forced_charging, meter_channel_2, pv_power_limitation, three_phase |
| `0x0D42` | SH3.6RL | RL | untested | active_power_limit, feed_in_limitation_ratio, firmware_versions, forced_charging, meter_channel_2, pv_power_limitation, three_phase |
| `0x0D43` | SH4RL | RL | untested | active_power_limit, feed_in_limitation_ratio, firmware_versions, forced_charging, meter_channel_2, pv_power_limitation, three_phase |
| `0x0E00` | SH5.0RT | RT | untested | mppt3, mppt4, pv_power_limitation |
| `0x0E01` | SH6.0RT | RT | untested | mppt3, mppt4, pv_power_limitation |
| `0x0E02` | SH8.0RT | RT | **yes** | mppt3, mppt4, pv_power_limitation |
| `0x0E03` | SH10RT | RT | **yes** | mppt3, mppt4, pv_power_limitation |
| `0x0E08` | SH5.0RT-V122 | RT | untested | mppt3, mppt4, pv_power_limitation |
| `0x0E09` | SH6.0RT-V122 | RT | untested | mppt3, mppt4, pv_power_limitation |
| `0x0E0A` | SH8.0RT-V122 | RT | untested | mppt3, mppt4, pv_power_limitation |
| `0x0E0B` | SH10RT-V122 | RT | untested | mppt3, mppt4, pv_power_limitation |
| `0x0E0C` | SH5.0RT-V112 | RT | **yes** | mppt3, mppt4, pv_power_limitation |
| `0x0E0D` | SH6.0RT-V112 | RT | **yes** | mppt3, mppt4, pv_power_limitation |
| `0x0E0E` | SH8.0RT-V112 | RT | **yes** | mppt3, mppt4, pv_power_limitation |
| `0x0E0F` | SH10RT-V112 | RT | **yes** | mppt3, mppt4, pv_power_limitation |
| `0x0E10` | SH5.0RT-20 | RT | untested | mppt3, mppt4, pv_power_limitation |
| `0x0E11` | SH6.0RT-20 | RT | **yes** | mppt3, mppt4, pv_power_limitation |
| `0x0E12` | SH8.0RT-20 | RT | **yes** | mppt3, mppt4, pv_power_limitation |
| `0x0E13` | SH10RT-20 | RT | **yes** | mppt3, mppt4, pv_power_limitation |
| `0x0E20` | SH5T | T | untested | battery_start_power, mppt4 |
| `0x0E21` | SH6T | T | untested | battery_start_power, mppt4 |
| `0x0E22` | SH8T | T | untested | battery_start_power, mppt4 |
| `0x0E23` | SH10T | T | **yes** | battery_start_power, mppt4 |
| `0x0E24` | SH12T | T | untested | battery_start_power, mppt4 |
| `0x0E25` | SH15T | T | **yes** | battery_start_power, mppt4 |
| `0x0E26` | SH20T | T | **yes** | battery_start_power, mppt4 |
| `0x0E28` | SH25T | T | **yes** | battery_start_power, mppt4 |
| `0x0E39` | SH100CX | CX | untested | active_power_limit, feed_in_limitation_ratio, firmware_versions, forced_charging, forced_startup, meter_channel_2, pv_power_limitation |
| `0x0E3A` | SH110CX | CX | untested | active_power_limit, feed_in_limitation_ratio, firmware_versions, forced_charging, forced_startup, meter_channel_2, pv_power_limitation |
| `0x0E3D` | SH125CX | CX | untested | active_power_limit, feed_in_limitation_ratio, firmware_versions, forced_charging, forced_startup, meter_channel_2, pv_power_limitation |
| `0x0E51` | SH50CX | CX | untested | active_power_limit, feed_in_limitation_ratio, firmware_versions, forced_charging, forced_startup, meter_channel_2, pv_power_limitation |
| `0x0E52` | SH80CX | CX | untested | active_power_limit, feed_in_limitation_ratio, firmware_versions, forced_charging, forced_startup, meter_channel_2, pv_power_limitation |
| `0x0E53` | MG10TL | TL | untested | firmware_versions, forced_charging, meter_channel_2, mppt4, pv_power_limitation |
| `0x0E54` | MG12TL | TL | untested | firmware_versions, forced_charging, meter_channel_2, mppt4, pv_power_limitation |
| `0x0E55` | MG15TL | TL | untested | firmware_versions, forced_charging, meter_channel_2, mppt4, pv_power_limitation |
| `0x0E56` | MG20TL | TL | untested | firmware_versions, forced_charging, meter_channel_2, mppt4, pv_power_limitation |
| `0x0E57` | MG25TL | TL | untested | firmware_versions, forced_charging, meter_channel_2, mppt4, pv_power_limitation |

## String inverters (SG)

An SG has a map of its own (`src/sungrow_modbus/string_inverter/`),
read only. **0 only** means the block answered with nothing but zeros:
an SG answers 0 where the source promises the unavailable value, so
that is not evidence the machine has it.

| Setup | By | Model | Connection | ARM firmware | Phases | PV and AC | Meter block | MPPT4 and up | Precise totals | Power limitation (read) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `sg10rt-3p-anonymous-anon-056315` | anonymous | SG10RT (`0x2433`) | — | `LCD_BERYL-S_V11_V01_A` | three phase 3P4L | yes | 0 only | 0 only | yes | yes |
| `sg15rt-3p-nicklas-la-anon-404658-2` | nicklas-la | SG15RT (`0x2435`) | WiNet-S, wired (reported) | `LCD_BERYL-S_V11_V01_A` | three phase 3P4L | yes | 0 only | 0 only | yes | yes |
| `sg15rt-3p-nicklas-la-anon-404658-3` | nicklas-la | SG15RT (`0x2435`) | WiNet-S, wired (reported) | `LCD_BERYL-S_V11_V01_A` | three phase 3P4L | yes | 0 only | 0 only | yes | yes |
| `sg15rt-3p-nicklas-la-anon-404658-4` | nicklas-la | SG15RT (`0x2435`) | WiNet-S, wired (reported) | `LCD_BERYL-S_V11_V01_A` | three phase 3P4L | yes | 0 only | 0 only | yes | yes |
| `sg15rt-3p-nicklas-la-anon-404658-5` | nicklas-la | SG15RT (`0x2435`) | WiNet-S, wired (reported) | `LCD_BERYL-S_V11_V01_A` | three phase 3P4L | yes | 0 only | 0 only | yes | yes |
| `sg15rt-3p-nicklas-la-anon-404658-6` | nicklas-la | SG15RT (`0x2435`) | WiNet-S, wired (reported) | `LCD_BERYL-S_V11_V01_A` | three phase 3P4L | yes | 0 only | 0 only | yes | yes |
| `sg15rt-3p-nicklas-la-anon-404658` | nicklas-la | SG15RT (`0x2435`) | direct LAN port (reported) | `LCD_BERYL-S_V11_V01_A` | three phase 3P4L | yes | 0 only | 0 only | yes | yes |
| `sg15rt-p2-3p-kev-wegn-anon-535678` | kev-wegn | SG15RT-P2 (`0x2445`) | WiNet-S, wired (reported) | `LCD_BERYL-S_V11_V01_A` | three phase 3P4L | yes | 0 only | 0 only | yes | no answer |
| `sg5-0rs-1p-bleughb-anon-855412-2` | bleughb | SG5.0RS (`0x2606`) | WiNet-S, WiFi (reported) | `ARM_SUNSTONE-S_V11_V01_A` | single phase | yes | 0 only | 0 only | yes | yes |
| `sg5-0rs-1p-bleughb-anon-855412` | bleughb | SG5.0RS (`0x2606`) | WiNet-S, WiFi (reported) | `ARM_SUNSTONE-S_V11_V01_A` | single phase | yes | 0 only | 0 only | yes | yes |
| `sg5-0rs-1p-bleughb-anon-916278-2` | bleughb | SG5.0RS (`0x2606`) | WiNet-S, WiFi (reported) | `ARM_SUNSTONE-S_V11_V01_A` | single phase | yes | 0 only | 0 only | yes | yes |
| `sg5-0rs-1p-bleughb-anon-916278` | bleughb | SG5.0RS (`0x2606`) | WiNet-S, WiFi (reported) | `ARM_SUNSTONE-S_V11_V01_A` | single phase | yes | 0 only | 0 only | yes | yes |

Every SG model the source names, and whether anybody has tested one:

| Code | Model | Tested |
| --- | --- | --- |
| `0x0026` | SG10KTL | untested |
| `0x0027` | SG30KTL | untested |
| `0x0028` | SG15KTL | untested |
| `0x0029` | SG12KTL | untested |
| `0x002A` | SG20KTL | untested |
| `0x002C` | SG30KU | untested |
| `0x002D` | SG36KTL | untested |
| `0x002E` | SG36KU | untested |
| `0x002F` | SG40KTL | untested |
| `0x0070` | SG30KTL-M-V31 | untested |
| `0x0072` | SG34KJ | untested |
| `0x0073` | LP_P34KSG | untested |
| `0x0074` | SG36KTL-M | untested |
| `0x010F` | SG60KTL | untested |
| `0x0116` | SG50KTL | untested |
| `0x011B` | SG50KTL-M | untested |
| `0x0131` | SG60KTL-M | untested |
| `0x0132` | SG60KU-M | untested |
| `0x0134` | SG33KTL-M | untested |
| `0x0135` | SG40KTL-M | untested |
| `0x0136` | SG60KU | untested |
| `0x0137` | SG49K5J | untested |
| `0x0138` | SG80KTL | untested |
| `0x0139` | SG80KTL-M | untested |
| `0x013B` | SG125HV | untested |
| `0x013C` | SG12KTL-M | untested |
| `0x013D` | SG33K3J | untested |
| `0x013E` | SG10KTL-M | untested |
| `0x013F` | SG8KTL-M | untested |
| `0x0141` | SG30KTL-M | untested |
| `0x0142` | SG15KTL-M | untested |
| `0x0143` | SG20KTL-M | untested |
| `0x0147` | SG5KTL-MT | untested |
| `0x0148` | SG6KTL-MT | untested |
| `0x0149` | SG17KTL-M | untested |
| `0x014C` | SG111HV | untested |
| `0x2430` | SG5.0RT | untested |
| `0x2431` | SG6.0RT | untested |
| `0x2432` | SG8.0RT | untested |
| `0x2433` | SG10RT | **yes** |
| `0x2434` | SG12RT | untested |
| `0x2435` | SG15RT | **yes** |
| `0x2436` | SG17RT | untested |
| `0x2437` | SG20RT | untested |
| `0x2438` | SG22RT | untested |
| `0x2439` | SG25RT | untested |
| `0x243A` | SG11RT-20 | untested |
| `0x243B` | SG23RT | untested |
| `0x243C` | SG7.0RT | untested |
| `0x243D` | SG3.0RT | untested |
| `0x243E` | SG4.0RT | untested |
| `0x2440` | SG5.0RT-P2 | untested |
| `0x2441` | SG6.0RT-P2 | untested |
| `0x2442` | SG8.0RT-P2 | untested |
| `0x2443` | SG10RT-P2 | untested |
| `0x2444` | SG12RT-P2 | untested |
| `0x2445` | SG15RT-P2 | **yes** |
| `0x2446` | SG17RT-P2 | untested |
| `0x2447` | SG20RT-P2 | untested |
| `0x2449` | SG25RT-P2 | untested |
| `0x244B` | SG23RT-P2 | untested |
| `0x244C` | SG7.0RT-P2 | untested |
| `0x244D` | SG3.0RT-P2 | untested |
| `0x244E` | SG4.0RT-P2 | untested |
| `0x2473` | SG10T-CN | untested |
| `0x2474` | SG12T-CN | untested |
| `0x2475` | SG15T-CN | untested |
| `0x2476` | SG17T-CN | untested |
| `0x2477` | SG20T-CN | untested |
| `0x2479` | SG25T-CN | untested |
| `0x247B` | SG23T-CN | untested |
| `0x247C` | SG30T-CN | untested |
| `0x247D` | SG5.0RT (AU) | untested |
| `0x247E` | SG6.0RT (AU) | untested |
| `0x247F` | SG8.0RT (AU) | untested |
| `0x2480` | SG10RT (AU) | untested |
| `0x2481` | SG12RT (AU) | untested |
| `0x2482` | SG15RT (AU) | untested |
| `0x2483` | SG17RT (AU) | untested |
| `0x2484` | SG20RT (AU) | untested |
| `0x2485` | SG25RT (AU) | untested |
| `0x2486` | SG23RT (AU) | untested |
| `0x2487` | SG7.0RT (AU) | untested |
| `0x2488` | SG3.0RT (AU) | untested |
| `0x2489` | SG4.0RT (AU) | untested |
| `0x2497` | SG20T-P2-CN | untested |
| `0x2498` | SG23T-P2-CN | untested |
| `0x2499` | SG25T-P2-CN | untested |
| `0x249A` | SG30T-P2-CN | untested |
| `0x249B` | SG33T-P2-CN | untested |
| `0x249C` | SG36CX-P3-CN | untested |
| `0x249D` | SG40CX-P3-CN | untested |
| `0x249E` | SG50CX-P3-CN | untested |
| `0x2600` | SG2.0RS-S | untested |
| `0x2601` | SG2.5RS-S | untested |
| `0x2602` | SG3.0RS-S | untested |
| `0x2603` | SG3.0RS | untested |
| `0x2604` | SG3.6RS | untested |
| `0x2605` | SG4.0RS | untested |
| `0x2606` | SG5.0RS | **yes** |
| `0x2607` | SG6.0RS | untested |
| `0x2608` | SG8.0RS | untested |
| `0x2609` | SG10RS | untested |
| `0x260D` | SG5.5RS-JP | untested |
| `0x260E` | SG9.0RS | untested |
| `0x260F` | SG5.0RS-ADA | untested |
| `0x2611` | SG8.0RS-L | untested |
| `0x2612` | SG3.0RS-L | untested |
| `0x2613` | SG4.0RS-L | untested |
| `0x2614` | SG5.0RS-L | untested |
| `0x2615` | SG6.0RS-L | untested |
| `0x2616` | SG9.0RS-L | untested |
| `0x2617` | SG10RS-L | untested |
| `0x2618` | SG3.3RS-L | untested |
| `0x2619` | SG4.6RS-L | untested |
| `0x261A` | SG7.5RS-L | untested |
| `0x2622` | SG3.0RS-L2 | untested |
| `0x2623` | SG4.0RS-L2 | untested |
| `0x2624` | SG5.0RS-L2 | untested |
| `0x2625` | SG6.0RS-L2 | untested |
| `0x2626` | SG7.5RS-L2 | untested |
| `0x2627` | SG8.0RS-L2 | untested |
| `0x2628` | SG10RS-L2 | untested |
| `0x2629` | SG3.0RS-L2-IN | untested |
| `0x262A` | SG3.3RS-L2-IN | untested |
| `0x262C` | SG3.0RS-L2-S | untested |
| `0x262D` | SG3.3RS-L2-S | untested |
| `0x262E` | SG4.0RS-L2-S | untested |
| `0x2C00` | SG33CX | untested |
| `0x2C01` | SG40CX | untested |
| `0x2C02` | SG50CX | untested |
| `0x2C03` | SG125HV-20 | untested |
| `0x2C05` | SG100CX | untested |
| `0x2C06` | SG110CX | untested |
| `0x2C08` | SG136TX | untested |
| `0x2C0A` | SG36CX-US | untested |
| `0x2C0B` | SG60CX-US | untested |
| `0x2C0C` | SG250HX | untested |
| `0x2C0F` | SG10KTL-MT | untested |
| `0x2C10` | SG30CX | untested |
| `0x2C11` | SG250HX-US | untested |
| `0x2C12` | SG100CX-JP | untested |
| `0x2C13` | SG250HX-IN | untested |
| `0x2C15` | SG25CX-SA | untested |
| `0x2C1C` | SG125HX | untested |
| `0x2C21` | SG49.5CX-JP | untested |
| `0x2C22` | SG75CX | untested |
| `0x2C23` | SG30CX-P2-CN | untested |
| `0x2C24` | SG40CX-P2-CN | untested |
| `0x2C25` | SG125HX-JP | untested |
| `0x2C26` | SG320HX | untested |
| `0x2C27` | SG350HX | untested |
| `0x2C2C` | SG110CX-P2-CN | untested |
| `0x2C2D` | SG125CX-P2 | untested |
| `0x2C2F` | SG33CX-P2-CN | untested |
| `0x2C30` | SG36CX-P2-CN | untested |
| `0x2C31` | SG50CX-P2-CN | untested |
| `0x2C32` | SG50CX-P2 | untested |
| `0x2C33` | SG25CX-P2 | untested |
| `0x2C34` | SG30CX-P2 | untested |
| `0x2C35` | SG33CX-P2 | untested |
| `0x2C36` | SG36CX-P2 | untested |
| `0x2C37` | SG40CX-P2 | untested |
| `0x2C3F` | SG75CX-P2 | untested |
| `0x2C40` | SG110CX-P2 | untested |
| `0x2C43` | SG285HX | untested |
| `0x2C46` | SG333HX | untested |
| `0x2C4A` | SG36CX-P2H-CN | untested |
| `0x2C4B` | SG40CX-P2H-CN | untested |
| `0x2C4C` | SG50CX-P2H-CN | untested |
| `0x2C4D` | SG110CX-P2H-CN | untested |
| `0x2C4F` | SG350HX-US | untested |
| `0x2C50` | SG320HX-20 | untested |
| `0x2C51` | SG350HX-20 | untested |
| `0x2C53` | SG15CX-P2-LV | untested |
| `0x2C54` | SG20CX-P2-LV | untested |
| `0x2C55` | SG25CX-P2-LV | untested |
| `0x2C56` | SG200HX-US | untested |
| `0x2C57` | SG150CX | untested |
| `0x2C58` | SG150CX-CN-V12 | untested |
| `0x2C59` | SG150CX-CN-V11 | untested |
| `0x2C60` | SG50CX-P2-JP | untested |
| `0x2C72` | SG40TX | untested |
| `0x2C73` | SG50TX | untested |
| `0x2C74` | SG60TX | untested |
| `0x2C75` | SG75CX-LV | untested |
| `0x2C7C` | SG125CX-P3 | untested |
| `0x2C7D` | SG110CX-P3-CN A | untested |
| `0x2C7E` | SG110CX-P3-CN | untested |
| `0x2C7F` | SG100CX-P2 | untested |
| `0x2C80` | SG50CX-P2-LV | untested |
| `0x2C82` | SG100CX-P2-CN | untested |
| `0x2C85` | SG100CX-P3-CN A | untested |
| `0x2C86` | SG100CX-P3-CN | untested |
| `0x2C89` | SG80CX-P3 | untested |
| `0x2C8A` | SG110CX-P3 | untested |

## Wallboxes, iHomeManagers and Loggers

Not in a table here: each is read by a map of its own, and what its
diagnoses found is on its wiki page. The documents are in
`device-diagnosis/results/`: 7 wallbox, 8 iHomeManager and Logger.

## Sending one

### First, get the file

Either way produces a file with **no serial number** (a stand-in
starting `anon-` instead) and **no address**, unless it is a
home-network one (such as `192.168.1.20`), which says nothing about
where you live. It does carry when it was read. That is
deliberate: it is what lets you post it in public without any private
channel needing to exist.

1. **From the integration** — the Sungrow dashboard's **Diagnosis**
   view, *Download the last diagnosis*
   ([step by step](dashboard_diagnosis.md)).
2. **Before installing anything** —
   [`device-diagnosis/scripts/python/sungrow_diagnosis.py`](../device-diagnosis/scripts/python/sungrow_diagnosis.py),
   run from that folder, which needs nothing but Python.

### Then send it

- **[A diagnosis issue](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/new?template=1-diagnosis.yml)**:
  one for each installation; attach the file there, and a later one as a
  comment.
- **A pull request** adding your file to
  [device-diagnosis/results/](../device-diagnosis/results/), if you are comfortable
  with git. This is the format the capability model already reads, so
  it is the shortest path from your hardware to working code.

The capability model in
[`capabilities.py`](../src/sungrow_modbus/hybrid_inverter/capabilities.py)
is built from these, so a diagnosis from an untested model is the
single most useful thing anybody can contribute — including one that
says everything works.

