# The entity names

**573 entities** that modern mode can create (Hybrid inverter 326, Site 16, SBR battery 34, Wallbox 25, EnergyBridge 15, SG string inverter 88, iHomeManager 40, Microinverter 29).

The **entity id**
column is what a dashboard and years of history are keyed to, and a name supplies
it -- but only at creation. Rename later and anybody who already has the entity
keeps the id they were born with; only the label changes. So the cost of a late
rename is **divergence** between houses set up before and after, not lost
history, and where that matters a registry rename moves the early one across.

Each id begins with its **device's name**, which differs between houses; one
real model stands in for each device below. **YAML** and **YAML entity id** are
what the YAML package calls the same entity: a user who migrates keeps that
id, and a fresh install gets the entity id. A **←** marks a YAML name the
**English** one differs from.

**Datasheet** is Sungrow's own name for the register, with its number: the hybrid's
*Communication Protocol of Residential Hybrid Inverter* V1.1.11, the SG's *Modbus
Register Protokoll* V1.1.58 (`scripts/generate/tables/datasheet_names.json`). Empty
for a derived entity and for the battery and wallbox, which have no Sungrow
datasheet here.

**Deutsch** is the German name for each, decided beside the English one and
shipped in `translations/de.json`; entity ids stay English in every
language. The names live in `GERMAN` in
`scripts/generate/tables/naming.py`, with the German word each recurring idea
must use (`GERMAN_TERMS`). Every other text in `strings.json` -- the setup and
options flows, repairs, actions and error messages -- is in
[text_translation_review.md](text_translation_review.md), English above German.

A further 27 entities exist **only in legacy mode** and are listed at the
end. Their ids are the YAML package's, kept so that history keyed to them
carries on, and modern mode replaces each with something better.


## Hybrid inverter (326)

The inverter's own device, named after the model unless the owner named it. Ids shown for `SH10RT`.

### Backup power (12)

| Datasheet | YAML | English | Deutsch | Entity id | YAML entity id | Unit |
| --- | --- | --- | --- | --- | --- | --- |
| Backup Frequency (5734) |  | Backup frequency | Backup Frequenz | `sensor.sh10rt_backup_frequency` |  | Hz |
| Off-grid option (13075) | Backup Mode **←** | Backup mode | Backup-Modus | `switch.sh10rt_backup_mode` | `switch.backup_mode` |  |
| Phase A Backup Current (5720) |  | Backup phase A current | Backup Phase A Strom | `sensor.sh10rt_backup_phase_a_current` |  | A |
| Phase A Backup Power (5723) | Backup phase A power | Backup phase A power | Backup Phase A Leistung | `sensor.sh10rt_backup_phase_a_power` | `sensor.backup_phase_a_power` | W |
| Phase A Backup Voltage (5731) |  | Backup phase A voltage | Backup Phase A Spannung | `sensor.sh10rt_backup_phase_a_voltage` |  | V |
| Phase B Backup Current (5721) |  | Backup phase B current | Backup Phase B Strom | `sensor.sh10rt_backup_phase_b_current` |  | A |
| Phase B Backup Power (5724) | Backup phase B power | Backup phase B power | Backup Phase B Leistung | `sensor.sh10rt_backup_phase_b_power` | `sensor.backup_phase_b_power` | W |
| Phase B Backup Voltage (5732) |  | Backup phase B voltage | Backup Phase B Spannung | `sensor.sh10rt_backup_phase_b_voltage` |  | V |
| Phase C Backup Current (5722) |  | Backup phase C current | Backup Phase C Strom | `sensor.sh10rt_backup_phase_c_current` |  | A |
| Phase C Backup Power (5725) | Backup phase C power | Backup phase C power | Backup Phase C Leistung | `sensor.sh10rt_backup_phase_c_power` | `sensor.backup_phase_c_power` | W |
| Phase C Backup Voltage (5733) |  | Backup phase C voltage | Backup Phase C Spannung | `sensor.sh10rt_backup_phase_c_voltage` |  | V |
| Total Backup Power (5726) | Total backup power | Total backup power | Backup Gesamtleistung | `sensor.sh10rt_total_backup_power` | `sensor.total_backup_power` | W |

### Control (32)

| Datasheet | YAML | English | Deutsch | Entity id | YAML entity id | Unit |
| --- | --- | --- | --- | --- | --- | --- |
|  |  | Active power limitation | Wirkleistungsbegrenzung | `binary_sensor.sh10rt_active_power_limitation` |  |  |
| Active Power Limit Ratio (13090) | Active power limitation ratio raw **←** | Active power limitation ratio | Wirkleistungsbegrenzung prozentual | `sensor.sh10rt_active_power_limitation_ratio` | `sensor.active_power_limitation_ratio_raw` | % |
| EMS mode selection (13050) | EMS mode | EMS mode | EMS-Modus | `select.sh10rt_ems_mode` | `select.ems_mode` |  |
| *not in the datasheet* (13080) |  | External EMS heartbeat | Heartbeat externes EMS | `number.sh10rt_external_ems_heartbeat` |  | s |
| *not in the datasheet* (13080) |  | External EMS heartbeat | Heartbeat externes EMS | `sensor.sh10rt_external_ems_heartbeat` |  | s |
| Feed-in Limitation Ratio (13088) |  | Feed-in limit ratio | Einspeiselimit prozentual | `sensor.sh10rt_feed_in_limit_ratio` |  | % |
| Forced Charging Valid Time (33209) |  | Forced charging days | Zwangsladung Tage | `select.sh10rt_forced_charging_days` |  |  |
|  |  | Forced charging enabled | Zwangsladung aktiv | `binary_sensor.sh10rt_forced_charging_enabled` |  |  |
| Forced Charging End Time 1(h) (33212) |  | Forced charging end 1 | Zwangsladung Ende 1 | `time.sh10rt_forced_charging_end_1` |  |  |
| Forced Charging End Time 2(h) (33217) |  | Forced charging end 2 | Zwangsladung Ende 2 | `time.sh10rt_forced_charging_end_2` |  |  |
|  |  | Forced charging every day | Zwangsladung täglich | `binary_sensor.sh10rt_forced_charging_every_day` |  |  |
| Forced Charging (33208) |  | Forced charging schedule | Zwangsladung Zeitplan | `switch.sh10rt_forced_charging_schedule` |  |  |
| Forced Charging Start Time 1(h) (33210) |  | Forced charging start 1 | Zwangsladung Start 1 | `time.sh10rt_forced_charging_start_1` |  |  |
| Forced Charging Start Time 2(h) (33215) |  | Forced charging start 2 | Zwangsladung Start 2 | `time.sh10rt_forced_charging_start_2` |  |  |
| Forced Charging Target SOC1 (33214) |  | Forced charging target SoC 1 | Zwangsladung Ziel-Ladezustand 1 | `number.sh10rt_forced_charging_target_soc_1` |  | % |
| Forced Charging Target SOC 2 (33219) |  | Forced charging target SoC 2 | Zwangsladung Ziel-Ladezustand 2 | `number.sh10rt_forced_charging_target_soc_2` |  | % |
|  |  | Forced charging window 1 | Zwangsladefenster 1 | `sensor.sh10rt_forced_charging_window_1` |  |  |
|  |  | Forced charging window 1 target | Zwangsladefenster 1 Ziel-Ladezustand | `sensor.sh10rt_forced_charging_window_1_target` |  | % |
|  |  | Forced charging window 2 | Zwangsladefenster 2 | `sensor.sh10rt_forced_charging_window_2` |  |  |
|  |  | Forced charging window 2 target | Zwangsladefenster 2 Ziel-Ladezustand | `sensor.sh10rt_forced_charging_window_2_target` |  | % |
|  |  | Weekday discharge window 1 | Entladefenster Werktag 1 | `sensor.sh10rt_weekday_discharge_window_1` |  |  |
|  |  | Weekday discharge window 2 | Entladefenster Werktag 2 | `sensor.sh10rt_weekday_discharge_window_2` |  |  |
|  |  | Weekend discharge | Entladung am Wochenende | `binary_sensor.sh10rt_weekend_discharge` |  |  |
| *not in the datasheet* (33182) |  | Weekend discharge end 1 | Entladung Wochenende Ende 1 | `time.sh10rt_weekend_discharge_end_1` |  |  |
| *not in the datasheet* (33182) |  | Weekend discharge end 1 all day | Entladung Wochenende Ende 1 ganztägig | `switch.sh10rt_weekend_discharge_end_1_all_day` |  |  |
| *not in the datasheet* (33186) |  | Weekend discharge end 2 | Entladung Wochenende Ende 2 | `time.sh10rt_weekend_discharge_end_2` |  |  |
| *not in the datasheet* (33186) |  | Weekend discharge end 2 all day | Entladung Wochenende Ende 2 ganztägig | `switch.sh10rt_weekend_discharge_end_2_all_day` |  |  |
| *not in the datasheet* (33179) |  | Weekend discharge schedule | Entladung Wochenende Zeitplan | `switch.sh10rt_weekend_discharge_schedule` |  |  |
| *not in the datasheet* (33180) |  | Weekend discharge start 1 | Entladung Wochenende Start 1 | `time.sh10rt_weekend_discharge_start_1` |  |  |
| *not in the datasheet* (33184) |  | Weekend discharge start 2 | Entladung Wochenende Start 2 | `time.sh10rt_weekend_discharge_start_2` |  |  |
|  |  | Weekend discharge window 1 | Entladefenster Wochenende 1 | `sensor.sh10rt_weekend_discharge_window_1` |  |  |
|  |  | Weekend discharge window 2 | Entladefenster Wochenende 2 | `sensor.sh10rt_weekend_discharge_window_2` |  |  |

### Everything else (44)

| Datasheet | YAML | English | Deutsch | Entity id | YAML entity id | Unit |
| --- | --- | --- | --- | --- | --- | --- |
|  |  | Clock | Uhr | `sensor.sh10rt_clock` |  |  |
|  |  | Clock offset to Home Assistant | Uhr, Abweichung von Home Assistant | `sensor.sh10rt_clock_offset_to_home_assistant` |  |  |
|  |  | Connection | Verbindung | `sensor.sh10rt_connection` |  |  |
|  |  | Diagnosis: controls held by test | Diagnose: Steuerung vom Test belegt | `binary_sensor.sh10rt_diagnosis_controls_held_by_test` |  |  |
|  |  | Diagnosis: current step | Diagnose: aktueller Schritt | `sensor.sh10rt_diagnosis_current_step` |  |  |
|  |  | Diagnosis: last finished | Diagnose: zuletzt beendet | `sensor.sh10rt_diagnosis_last_finished` |  |  |
|  |  | Diagnosis: mode | Diagnose: Modus | `select.sh10rt_diagnosis_mode` |  |  |
|  |  | Diagnosis: mode, continuous | Diagnose: Modus, kontinuierlich | `switch.sh10rt_diagnosis_mode_continuous` |  |  |
|  |  | Diagnosis: mode, what follows | Diagnose: Modus, wie es weitergeht | `sensor.sh10rt_diagnosis_mode_what_follows` |  |  |
|  |  | Diagnosis: next attempt | Diagnose: nächster Versuch | `sensor.sh10rt_diagnosis_next_attempt` |  |  |
|  |  | Diagnosis: progress | Diagnose: Fortschritt | `sensor.sh10rt_diagnosis_progress` |  |  |
|  |  | Diagnosis: readings, clear history | Diagnose: Messwertverlauf löschen | `button.sh10rt_diagnosis_readings_clear_history` |  |  |
|  |  | Diagnosis: record | Diagnose: aufzeichnen | `switch.sh10rt_diagnosis_record` |  |  |
|  |  | Diagnosis: recording, clear | Diagnose: Aufzeichnung löschen | `button.sh10rt_diagnosis_recording_clear` |  |  |
|  |  | Diagnosis: skip completed tests | Diagnose: abgeschlossene Tests überspringen | `switch.sh10rt_diagnosis_skip_completed_tests` |  |  |
|  |  | Diagnosis: start | Diagnose: starten | `button.sh10rt_diagnosis_start` |  |  |
|  |  | Diagnosis: stop | Diagnose: stoppen | `button.sh10rt_diagnosis_stop` |  |  |
|  |  | Diagnosis: test runs | Diagnose: Testläufe | `sensor.sh10rt_diagnosis_test_runs` |  |  |
|  |  | Diagnosis: test summary | Diagnose: Testübersicht | `sensor.sh10rt_diagnosis_test_summary` |  |  |
|  |  | Diagnosis: tests failed | Diagnose: Tests fehlgeschlagen | `sensor.sh10rt_diagnosis_tests_failed` |  |  |
|  |  | Diagnosis: tests inconclusive | Diagnose: Tests nicht eindeutig | `sensor.sh10rt_diagnosis_tests_inconclusive` |  |  |
|  |  | Diagnosis: tests not run yet | Diagnose: Tests noch nicht gelaufen | `sensor.sh10rt_diagnosis_tests_not_run_yet` |  |  |
|  |  | Diagnosis: tests not supported | Diagnose: Tests nicht unterstützt | `sensor.sh10rt_diagnosis_tests_not_supported` |  |  |
|  |  | Diagnosis: tests passed | Diagnose: Tests bestanden | `sensor.sh10rt_diagnosis_tests_passed` |  |  |
|  |  | Diagnosis: tests, clear history | Diagnose: Testverlauf löschen | `button.sh10rt_diagnosis_tests_clear_history` |  |  |
|  |  | Look for new devices | Nach neuen Geräten suchen | `button.sh10rt_look_for_new_devices` |  |  |
| Forced Startup Under Low SOC Standby (13017) |  | Low-SoC standby | Standby bei leerem Akku | `switch.sh10rt_low_soc_standby` |  |  |
| Power factor (5035) | Power factor | Power factor | Leistungsfaktor | `sensor.sh10rt_power_factor` | `sensor.power_factor` |  |
| Power Flow Status (13001) | Power Flow Status **←** | Power flow bitmask | Leistungsfluss-Bitmaske | `sensor.sh10rt_power_flow_bitmask` | `sensor.power_flow_status` |  |
|  | Sungrow inverter state **←** | Running state | Betriebszustand | `sensor.sh10rt_running_state` | `sensor.sungrow_inverter_state` |  |
|  |  | Set clock to Home Assistant time | Uhr auf Home-Assistant-Zeit stellen | `button.sh10rt_set_clock_to_home_assistant_time` |  |  |
|  |  | Shutdown inverter when limited to 0 % power | Abschalten bei Begrenzung auf 0 % Leistung | `binary_sensor.sh10rt_shutdown_inverter_when_limited_to_0_power` |  |  |
| *not in the datasheet* (30230) |  | Start global MPP scan | Globalen MPP-Scan starten | `button.sh10rt_start_global_mpp_scan` |  |  |
| *not in the datasheet* (33540) |  | Wallbox charge | Wallbox laden | `switch.sh10rt_wallbox_charge` |  |  |
| *not in the datasheet* (33541) |  | Wallbox charge mode | Wallbox-Lademodus | `select.sh10rt_wallbox_charge_mode` |  |  |
| *not in the datasheet* (33545) |  | Wallbox user-defined current | Wallbox benutzerdefinierter Ladestrom | `number.sh10rt_wallbox_user_defined_current` |  | A |
|  |  | Wallbox window end | Wallbox-Zeitfenster Ende | `time.sh10rt_wallbox_window_end` |  |  |
|  |  | Wallbox window start | Wallbox-Zeitfenster Beginn | `time.sh10rt_wallbox_window_start` |  |  |
| *not in the datasheet* (33153) |  | Weekday discharge end 1 | Entladung Werktag Ende 1 | `time.sh10rt_weekday_discharge_end_1` |  |  |
| *not in the datasheet* (33153) |  | Weekday discharge end 1 all day | Entladung Werktag Ende 1 ganztägig | `switch.sh10rt_weekday_discharge_end_1_all_day` |  |  |
| *not in the datasheet* (33157) |  | Weekday discharge end 2 | Entladung Werktag Ende 2 | `time.sh10rt_weekday_discharge_end_2` |  |  |
| *not in the datasheet* (33157) |  | Weekday discharge end 2 all day | Entladung Werktag Ende 2 ganztägig | `switch.sh10rt_weekday_discharge_end_2_all_day` |  |  |
| *not in the datasheet* (33151) |  | Weekday discharge start 1 | Entladung Werktag Start 1 | `time.sh10rt_weekday_discharge_start_1` |  |  |
| *not in the datasheet* (33155) |  | Weekday discharge start 2 | Entladung Werktag Start 2 | `time.sh10rt_weekday_discharge_start_2` |  |  |

### Faults and alarms (9)

| Datasheet | YAML | English | Deutsch | Entity id | YAML entity id | Unit |
| --- | --- | --- | --- | --- | --- | --- |
| BDC-side fault (13062) |  | Active BDC-side faults | Aktive BDC-seitige Fehler | `sensor.sh10rt_active_bdc_side_faults` |  |  |
| BDC-side permanent fault (13064) |  | Active BDC-side permanent faults | Aktive BDC-seitige permanente Fehler | `sensor.sh10rt_active_bdc_side_permanent_faults` |  |  |
| DC-side fault (13058) |  | Active DC-side faults | Aktive DC-seitige Fehler | `sensor.sh10rt_active_dc_side_faults` |  |  |
| Inverter alarm (13050) |  | Active alarms | Aktive Alarme | `sensor.sh10rt_active_alarms` |  |  |
| Permanent fault (13060) |  | Active permanent faults | Aktive permanente Fehler | `sensor.sh10rt_active_permanent_faults` |  |  |
| System fault 1 (13054) |  | Active system faults 1 | Aktive Systemfehler 1 | `sensor.sh10rt_active_system_faults_1` |  |  |
| System fault 2 (13056) |  | Active system faults 2 | Aktive Systemfehler 2 | `sensor.sh10rt_active_system_faults_2` |  |  |
|  |  | Any alarm | Alarm aktiv | `binary_sensor.sh10rt_any_alarm` |  |  |
|  |  | Fault reported | Fehler gemeldet | `binary_sensor.sh10rt_fault_reported` |  |  |

### Identity and firmware (11)

| Datasheet | YAML | English | Deutsch | Entity id | YAML entity id | Unit |
| --- | --- | --- | --- | --- | --- | --- |
| Certification version of ARM Software (4954) | Sungrow Arm Software **←** | ARM software version | ARM-Software-Version | `sensor.sh10rt_arm_software_version` | `sensor.sungrow_arm_software` |  |
| Communication Module Firmware Information (13265) | Communication Module Firmware Version **←** | Communication module firmware version | Firmware-Version Kommunikationsmodul | `sensor.sh10rt_communication_module_firmware_version` | `sensor.communication_module_firmware_version` |  |
| Certification version of DSP Software (4969) | Sungrow DSP Software **←** | DSP software version | DSP-Software-Version | `sensor.sh10rt_dsp_software_version` | `sensor.sungrow_dsp_software` |  |
|  | Sungrow device type **←** | Device type | Gerätetyp | `sensor.sh10rt_device_type` | `sensor.sungrow_device_type` |  |
| Device type code (5000) | Sungrow device type code **←** | Device type code | Gerätetypcode | `sensor.sh10rt_device_type_code` | `sensor.sungrow_device_type_code` |  |
| Inverter Firmware Information (13250) | Inverter Firmware Version **←** | Firmware version | Firmware-Version | `sensor.sh10rt_firmware_version` | `sensor.inverter_firmware_version` |  |
| *not in the datasheet* (2582) | Sungrow Version 1 **←** | Firmware version part 1 | Firmware-Version Teil 1 | `sensor.sh10rt_firmware_version_part_1` | `sensor.sungrow_version_1` |  |
| *not in the datasheet* (2597) | Sungrow Version 2 **←** | Firmware version part 2 | Firmware-Version Teil 2 | `sensor.sh10rt_firmware_version_part_2` | `sensor.sungrow_version_2` |  |
| *not in the datasheet* (2613) | Sungrow Version 3 **←** | Firmware version part 3 | Firmware-Version Teil 3 | `sensor.sh10rt_firmware_version_part_3` | `sensor.sungrow_version_3` |  |
| Protocol version (4952) | Sungrow Protocol Version **←** | Protocol version | Protokollversion | `sensor.sh10rt_protocol_version` | `sensor.sungrow_protocol_version` |  |
| *not in the datasheet* (4990) | Sungrow inverter serial **←** | Serial number | Seriennummer | `sensor.sh10rt_serial_number` | `sensor.sungrow_inverter_serial` |  |

### Per phase (9)

| Datasheet | YAML | English | Deutsch | Entity id | YAML entity id | Unit |
| --- | --- | --- | --- | --- | --- | --- |
| Phase A current (13031) | Phase A current | Phase A current | Phase A Strom | `sensor.sh10rt_phase_a_current` | `sensor.phase_a_current` | A |
|  | Phase A power | Phase A power | Phase A Leistung | `sensor.sh10rt_phase_a_power` | `sensor.phase_a_power` | W |
| A-B line voltage/phase A voltage (5019) | Phase A voltage | Phase A voltage | Phase A Spannung | `sensor.sh10rt_phase_a_voltage` | `sensor.phase_a_voltage` | V |
| Phase B current (13032) | Phase B current | Phase B current | Phase B Strom | `sensor.sh10rt_phase_b_current` | `sensor.phase_b_current` | A |
|  | Phase B power | Phase B power | Phase B Leistung | `sensor.sh10rt_phase_b_power` | `sensor.phase_b_power` | W |
| B-C line voltage/phase B voltage (5020) | Phase B voltage | Phase B voltage | Phase B Spannung | `sensor.sh10rt_phase_b_voltage` | `sensor.phase_b_voltage` | V |
| Phase C current (13033) | Phase C current | Phase C current | Phase C Strom | `sensor.sh10rt_phase_c_current` | `sensor.phase_c_current` | A |
|  | Phase C power | Phase C power | Phase C Leistung | `sensor.sh10rt_phase_c_power` | `sensor.phase_c_power` | W |
| C-A line voltage/phase voltage (5021) | Phase C voltage | Phase C voltage | Phase C Spannung | `sensor.sh10rt_phase_c_voltage` | `sensor.phase_c_voltage` | V |

### Power (5)

| Datasheet | YAML | English | Deutsch | Entity id | YAML entity id | Unit |
| --- | --- | --- | --- | --- | --- | --- |
| BDC rated power (5628) | BDC rated power | BDC rated power | BDC-Nennleistung | `sensor.sh10rt_bdc_rated_power` | `sensor.bdc_rated_power` | W |
| Nominal output power (5001) | Inverter rated output **←** | Rated output power | Nennausgangsleistung | `sensor.sh10rt_rated_output_power` | `sensor.inverter_rated_output` | W |
| Reactive power (5033) | Reactive power | Reactive power | Blindleistung | `sensor.sh10rt_reactive_power` | `sensor.reactive_power` | W |
| Total DC power (5017) | Total DC power **←** | Total PV input power | Gesamte PV-Eingangsleistung | `sensor.sh10rt_total_pv_input_power` | `sensor.total_dc_power` | W |
| Total active power (13034) | Total active power | Total active power | Gesamte Wirkleistung | `sensor.sh10rt_total_active_power` | `sensor.total_active_power` | W |

### Temperatures (1)

| Datasheet | YAML | English | Deutsch | Entity id | YAML entity id | Unit |
| --- | --- | --- | --- | --- | --- | --- |
| Inside Temperature (5008) | Inverter temperature **←** | Device temperature | Gerätetemperatur | `sensor.sh10rt_device_temperature` | `sensor.inverter_temperature` | °C |

### The PV trackers (84)

| Datasheet | YAML | English | Deutsch | Entity id | YAML entity id | Unit |
| --- | --- | --- | --- | --- | --- | --- |
| *not in the datasheet* (31211) |  | Cut PV generation | PV-Erzeugung abschalten | `switch.sh10rt_cut_pv_generation` |  |  |
| Daily PV Generation (13002) | Daily PV generation | Daily PV generation | Tägliche PV-Erzeugung | `sensor.sh10rt_daily_pv_generation` | `sensor.daily_pv_generation` | kWh |
| Daily export power from PV (13005) | Daily exported energy from PV | Daily exported energy from PV | Täglich aus PV eingespeiste Energie | `sensor.sh10rt_daily_exported_energy_from_pv` | `sensor.daily_exported_energy_from_pv` | kWh |
| *not in the datasheet* (6608) |  | Export from PV 2015 | Einspeisung aus PV 2015 | `sensor.sh10rt_export_from_pv_2015` |  | kWh |
| *not in the datasheet* (6610) |  | Export from PV 2016 | Einspeisung aus PV 2016 | `sensor.sh10rt_export_from_pv_2016` |  | kWh |
| *not in the datasheet* (6612) |  | Export from PV 2017 | Einspeisung aus PV 2017 | `sensor.sh10rt_export_from_pv_2017` |  | kWh |
| *not in the datasheet* (6614) |  | Export from PV 2018 | Einspeisung aus PV 2018 | `sensor.sh10rt_export_from_pv_2018` |  | kWh |
| *not in the datasheet* (6616) | Yearly Export (2019) **←** | Export from PV 2019 | Einspeisung aus PV 2019 | `sensor.sh10rt_export_from_pv_2019` | `sensor.yearly_export_2019` | kWh |
| *not in the datasheet* (6618) | Yearly Export (2020) **←** | Export from PV 2020 | Einspeisung aus PV 2020 | `sensor.sh10rt_export_from_pv_2020` | `sensor.yearly_export_2020` | kWh |
| *not in the datasheet* (6620) | Yearly Export (2021) **←** | Export from PV 2021 | Einspeisung aus PV 2021 | `sensor.sh10rt_export_from_pv_2021` | `sensor.yearly_export_2021` | kWh |
| *not in the datasheet* (6622) | Yearly Export (2022) **←** | Export from PV 2022 | Einspeisung aus PV 2022 | `sensor.sh10rt_export_from_pv_2022` | `sensor.yearly_export_2022` | kWh |
| *not in the datasheet* (6624) | Yearly Export (2023) **←** | Export from PV 2023 | Einspeisung aus PV 2023 | `sensor.sh10rt_export_from_pv_2023` | `sensor.yearly_export_2023` | kWh |
| *not in the datasheet* (6626) | Yearly Export (2024) **←** | Export from PV 2024 | Einspeisung aus PV 2024 | `sensor.sh10rt_export_from_pv_2024` | `sensor.yearly_export_2024` | kWh |
| *not in the datasheet* (6628) | Yearly Export (2025) **←** | Export from PV 2025 | Einspeisung aus PV 2025 | `sensor.sh10rt_export_from_pv_2025` | `sensor.yearly_export_2025` | kWh |
| *not in the datasheet* (6630) | Yearly Export (2026) **←** | Export from PV 2026 | Einspeisung aus PV 2026 | `sensor.sh10rt_export_from_pv_2026` | `sensor.yearly_export_2026` | kWh |
| *not in the datasheet* (6632) | Yearly Export (2027) **←** | Export from PV 2027 | Einspeisung aus PV 2027 | `sensor.sh10rt_export_from_pv_2027` | `sensor.yearly_export_2027` | kWh |
| *not in the datasheet* (6634) | Yearly Export (2028) **←** | Export from PV 2028 | Einspeisung aus PV 2028 | `sensor.sh10rt_export_from_pv_2028` | `sensor.yearly_export_2028` | kWh |
| *not in the datasheet* (6636) |  | Export from PV 2029 | Einspeisung aus PV 2029 | `sensor.sh10rt_export_from_pv_2029` |  | kWh |
| *not in the datasheet* (6599) | Monthly export (04 April) **←** | Export from PV April | Einspeisung aus PV April | `sensor.sh10rt_export_from_pv_april` | `sensor.monthly_export_04_april` | kWh |
| *not in the datasheet* (6603) | Monthly export (08 August) **←** | Export from PV August | Einspeisung aus PV August | `sensor.sh10rt_export_from_pv_august` | `sensor.monthly_export_08_august` | kWh |
| *not in the datasheet* (6607) | Monthly export (12 December) **←** | Export from PV December | Einspeisung aus PV Dezember | `sensor.sh10rt_export_from_pv_december` | `sensor.monthly_export_12_december` | kWh |
| *not in the datasheet* (6597) | Monthly export (02 February) **←** | Export from PV February | Einspeisung aus PV Februar | `sensor.sh10rt_export_from_pv_february` | `sensor.monthly_export_02_february` | kWh |
| *not in the datasheet* (6596) | Monthly export (01 January) **←** | Export from PV January | Einspeisung aus PV Januar | `sensor.sh10rt_export_from_pv_january` | `sensor.monthly_export_01_january` | kWh |
| *not in the datasheet* (6602) | Monthly export (07 July) **←** | Export from PV July | Einspeisung aus PV Juli | `sensor.sh10rt_export_from_pv_july` | `sensor.monthly_export_07_july` | kWh |
| *not in the datasheet* (6601) | Monthly export (06 June) **←** | Export from PV June | Einspeisung aus PV Juni | `sensor.sh10rt_export_from_pv_june` | `sensor.monthly_export_06_june` | kWh |
| *not in the datasheet* (6598) | Monthly export (03 March) **←** | Export from PV March | Einspeisung aus PV März | `sensor.sh10rt_export_from_pv_march` | `sensor.monthly_export_03_march` | kWh |
| *not in the datasheet* (6600) | Monthly export (05 May) **←** | Export from PV May | Einspeisung aus PV Mai | `sensor.sh10rt_export_from_pv_may` | `sensor.monthly_export_05_may` | kWh |
| *not in the datasheet* (6606) | Monthly export (11 November) **←** | Export from PV November | Einspeisung aus PV November | `sensor.sh10rt_export_from_pv_november` | `sensor.monthly_export_11_november` | kWh |
| *not in the datasheet* (6605) | Monthly export (10 October) **←** | Export from PV October | Einspeisung aus PV Oktober | `sensor.sh10rt_export_from_pv_october` | `sensor.monthly_export_10_october` | kWh |
| *not in the datasheet* (6604) | Monthly export (09 September) **←** | Export from PV September | Einspeisung aus PV September | `sensor.sh10rt_export_from_pv_september` | `sensor.monthly_export_09_september` | kWh |
|  |  | Export from PV this month | Einspeisung aus PV diesen Monat | `sensor.sh10rt_export_from_pv_this_month` |  | kWh |
|  |  | Export from PV this year | Einspeisung aus PV dieses Jahr | `sensor.sh10rt_export_from_pv_this_year` |  | kWh |
| MPPT 1 Current (5012) | MPPT1 current | MPPT1 current | MPPT1 Strom | `sensor.sh10rt_mppt1_current` | `sensor.mppt1_current` | A |
|  |  | MPPT1 energy | MPPT1 Energie | `sensor.sh10rt_mppt1_energy` |  | kWh |
|  | MPPT1 power | MPPT1 power | MPPT1 Leistung | `sensor.sh10rt_mppt1_power` | `sensor.mppt1_power` | W |
| MPPT 1 Voltage (5011) | MPPT1 voltage | MPPT1 voltage | MPPT1 Spannung | `sensor.sh10rt_mppt1_voltage` | `sensor.mppt1_voltage` | V |
| MPPT 2 Current (5014) | MPPT2 current | MPPT2 current | MPPT2 Strom | `sensor.sh10rt_mppt2_current` | `sensor.mppt2_current` | A |
|  |  | MPPT2 energy | MPPT2 Energie | `sensor.sh10rt_mppt2_energy` |  | kWh |
|  | MPPT2 power | MPPT2 power | MPPT2 Leistung | `sensor.sh10rt_mppt2_power` | `sensor.mppt2_power` | W |
| MPPT 2 Voltage (5013) | MPPT2 voltage | MPPT2 voltage | MPPT2 Spannung | `sensor.sh10rt_mppt2_voltage` | `sensor.mppt2_voltage` | V |
| MPPT 3 Current (5016) | MPPT3 current | MPPT3 current | MPPT3 Strom | `sensor.sh10rt_mppt3_current` | `sensor.mppt3_current` | A |
|  |  | MPPT3 energy | MPPT3 Energie | `sensor.sh10rt_mppt3_energy` |  | kWh |
|  | MPPT3 power | MPPT3 power | MPPT3 Leistung | `sensor.sh10rt_mppt3_power` | `sensor.mppt3_power` | W |
| MPPT 3 Voltage (5015) | MPPT3 voltage | MPPT3 voltage | MPPT3 Spannung | `sensor.sh10rt_mppt3_voltage` | `sensor.mppt3_voltage` | V |
| MPPT 4 Current (5116) | MPPT4 current | MPPT4 current | MPPT4 Strom | `sensor.sh10rt_mppt4_current` | `sensor.mppt4_current` | A |
|  |  | MPPT4 energy | MPPT4 Energie | `sensor.sh10rt_mppt4_energy` |  | kWh |
|  | MPPT4 power | MPPT4 power | MPPT4 Leistung | `sensor.sh10rt_mppt4_power` | `sensor.mppt4_power` | W |
| MPPT 4 Voltage (5115) | MPPT4 voltage | MPPT4 voltage | MPPT4 Spannung | `sensor.sh10rt_mppt4_voltage` | `sensor.mppt4_voltage` | V |
|  | PV generating | PV generating | PV-Erzeugung | `binary_sensor.sh10rt_pv_generating` | `binary_sensor.pv_generating` |  |
|  | PV generating (delay) **←** | PV generating (delayed) | PV-Erzeugung (verzögert) | `binary_sensor.sh10rt_pv_generating_delayed` | `binary_sensor.pv_generating_delay` |  |
| *not in the datasheet* (6250) |  | PV generation 2015 | PV-Erzeugung 2015 | `sensor.sh10rt_pv_generation_2015` |  | kWh |
| *not in the datasheet* (6252) |  | PV generation 2016 | PV-Erzeugung 2016 | `sensor.sh10rt_pv_generation_2016` |  | kWh |
| *not in the datasheet* (6254) |  | PV generation 2017 | PV-Erzeugung 2017 | `sensor.sh10rt_pv_generation_2017` |  | kWh |
| *not in the datasheet* (6256) |  | PV generation 2018 | PV-Erzeugung 2018 | `sensor.sh10rt_pv_generation_2018` |  | kWh |
| *not in the datasheet* (6258) | Yearly PV generation (2019) **←** | PV generation 2019 | PV-Erzeugung 2019 | `sensor.sh10rt_pv_generation_2019` | `sensor.yearly_pv_generation_2019` | kWh |
| *not in the datasheet* (6260) | Yearly PV generation (2020) **←** | PV generation 2020 | PV-Erzeugung 2020 | `sensor.sh10rt_pv_generation_2020` | `sensor.yearly_pv_generation_2020` | kWh |
| *not in the datasheet* (6262) | Yearly PV generation (2021) **←** | PV generation 2021 | PV-Erzeugung 2021 | `sensor.sh10rt_pv_generation_2021` | `sensor.yearly_pv_generation_2021` | kWh |
| *not in the datasheet* (6264) | Yearly PV generation (2022) **←** | PV generation 2022 | PV-Erzeugung 2022 | `sensor.sh10rt_pv_generation_2022` | `sensor.yearly_pv_generation_2022` | kWh |
| *not in the datasheet* (6266) | Yearly PV generation (2023) **←** | PV generation 2023 | PV-Erzeugung 2023 | `sensor.sh10rt_pv_generation_2023` | `sensor.yearly_pv_generation_2023` | kWh |
| *not in the datasheet* (6268) | Yearly PV generation (2024) **←** | PV generation 2024 | PV-Erzeugung 2024 | `sensor.sh10rt_pv_generation_2024` | `sensor.yearly_pv_generation_2024` | kWh |
| *not in the datasheet* (6270) | Yearly PV generation (2025) **←** | PV generation 2025 | PV-Erzeugung 2025 | `sensor.sh10rt_pv_generation_2025` | `sensor.yearly_pv_generation_2025` | kWh |
| *not in the datasheet* (6272) | Yearly PV generation (2026) **←** | PV generation 2026 | PV-Erzeugung 2026 | `sensor.sh10rt_pv_generation_2026` | `sensor.yearly_pv_generation_2026` | kWh |
| *not in the datasheet* (6274) | Yearly PV generation (2027) **←** | PV generation 2027 | PV-Erzeugung 2027 | `sensor.sh10rt_pv_generation_2027` | `sensor.yearly_pv_generation_2027` | kWh |
| *not in the datasheet* (6276) | Yearly PV generation (2028) **←** | PV generation 2028 | PV-Erzeugung 2028 | `sensor.sh10rt_pv_generation_2028` | `sensor.yearly_pv_generation_2028` | kWh |
| *not in the datasheet* (6278) | Yearly PV generation (2029) **←** | PV generation 2029 | PV-Erzeugung 2029 | `sensor.sh10rt_pv_generation_2029` | `sensor.yearly_pv_generation_2029` | kWh |
| *not in the datasheet* (6230) | Monthly PV generation (04 April) **←** | PV generation April | PV-Erzeugung April | `sensor.sh10rt_pv_generation_april` | `sensor.monthly_pv_generation_04_april` | kWh |
| *not in the datasheet* (6234) | Monthly PV generation (08 August) **←** | PV generation August | PV-Erzeugung August | `sensor.sh10rt_pv_generation_august` | `sensor.monthly_pv_generation_08_august` | kWh |
| *not in the datasheet* (6238) | Monthly PV generation (12 December) **←** | PV generation December | PV-Erzeugung Dezember | `sensor.sh10rt_pv_generation_december` | `sensor.monthly_pv_generation_12_december` | kWh |
| *not in the datasheet* (6228) | Monthly PV generation (02 February) **←** | PV generation February | PV-Erzeugung Februar | `sensor.sh10rt_pv_generation_february` | `sensor.monthly_pv_generation_02_february` | kWh |
| *not in the datasheet* (6227) | Monthly PV generation (01 January) **←** | PV generation January | PV-Erzeugung Januar | `sensor.sh10rt_pv_generation_january` | `sensor.monthly_pv_generation_01_january` | kWh |
| *not in the datasheet* (6233) | Monthly PV generation (07 July) **←** | PV generation July | PV-Erzeugung Juli | `sensor.sh10rt_pv_generation_july` | `sensor.monthly_pv_generation_07_july` | kWh |
| *not in the datasheet* (6232) | Monthly PV generation (06 June) **←** | PV generation June | PV-Erzeugung Juni | `sensor.sh10rt_pv_generation_june` | `sensor.monthly_pv_generation_06_june` | kWh |
| *not in the datasheet* (6229) | Monthly PV generation (03 March) **←** | PV generation March | PV-Erzeugung März | `sensor.sh10rt_pv_generation_march` | `sensor.monthly_pv_generation_03_march` | kWh |
| *not in the datasheet* (6231) | Monthly PV generation (05 May) **←** | PV generation May | PV-Erzeugung Mai | `sensor.sh10rt_pv_generation_may` | `sensor.monthly_pv_generation_05_may` | kWh |
| *not in the datasheet* (6237) | Monthly PV generation (11 November) **←** | PV generation November | PV-Erzeugung November | `sensor.sh10rt_pv_generation_november` | `sensor.monthly_pv_generation_11_november` | kWh |
| *not in the datasheet* (6236) | Monthly PV generation (10 October) **←** | PV generation October | PV-Erzeugung Oktober | `sensor.sh10rt_pv_generation_october` | `sensor.monthly_pv_generation_10_october` | kWh |
| *not in the datasheet* (6235) | Monthly PV generation (09 September) **←** | PV generation September | PV-Erzeugung September | `sensor.sh10rt_pv_generation_september` | `sensor.monthly_pv_generation_09_september` | kWh |
|  |  | PV generation cut | PV-Erzeugung abgeschaltet | `binary_sensor.sh10rt_pv_generation_cut` |  |  |
|  |  | PV generation this month | PV-Erzeugung diesen Monat | `sensor.sh10rt_pv_generation_this_month` |  | kWh |
|  |  | PV generation this year | PV-Erzeugung dieses Jahr | `sensor.sh10rt_pv_generation_this_year` |  | kWh |
|  |  | PV power limitation | PV-Leistungsbegrenzung | `binary_sensor.sh10rt_pv_power_limitation` |  |  |
| Total PV Generation (13003) | Total PV generation | Total PV generation | Gesamte PV-Erzeugung | `sensor.sh10rt_total_pv_generation` | `sensor.total_pv_generation` | kWh |
| Total export energy from PV (13006) | Total exported energy from PV | Total exported energy from PV | Gesamt aus PV eingespeiste Energie | `sensor.sh10rt_total_exported_energy_from_pv` | `sensor.total_exported_energy_from_pv` | kWh |
| Total DC power (5017) |  | Total site PV power | Gesamte PV-Leistung der Anlage | `sensor.sh10rt_total_site_pv_power` |  | W |

### The battery (45)

| Datasheet | YAML | English | Deutsch | Entity id | YAML entity id | Unit |
| --- | --- | --- | --- | --- | --- | --- |
| BMS alarm (13070) |  | Active BMS alarms | Aktive BMS-Alarme | `sensor.sh10rt_active_bms_alarms` |  |  |
| BMS alarm 2 (13078) |  | Active BMS alarms 2 | Aktive BMS-Alarme 2 | `sensor.sh10rt_active_bms_alarms_2` |  |  |
| BMS fault 1 (13074) |  | Active BMS faults 1 | Aktive BMS-Fehler 1 | `sensor.sh10rt_active_bms_faults_1` |  |  |
| BMS fault 2 (13076) |  | Active BMS faults 2 | Aktive BMS-Fehler 2 | `sensor.sh10rt_active_bms_faults_2` |  |  |
| BMS protection (13072) |  | Active BMS protections | Aktive BMS-Schutzfunktionen | `sensor.sh10rt_active_bms_protections` |  |  |
| Battery alarm (13068) |  | Active battery alarms | Aktive Batteriealarme | `sensor.sh10rt_active_battery_alarms` |  |  |
| Battery fault (13066) |  | Active battery faults | Aktive Batteriefehler | `sensor.sh10rt_active_battery_faults` |  |  |
| Max. Charging Current (BMS) (5635) | BMS max. charging current **←** | BMS max charging current | BMS maximaler Ladestrom | `sensor.sh10rt_bms_max_charging_current` | `sensor.bms_max_charging_current` | A |
| Max. Discharging Current (BMS) (5636) | BMS max. discharging current **←** | BMS max discharging current | BMS maximaler Entladestrom | `sensor.sh10rt_bms_max_discharging_current` | `sensor.bms_max_discharging_current` | A |
| Battery Capacity- High precision (5639) | Battery capacity high precision | Battery capacity high precision | Batteriekapazität (hohe Genauigkeit) | `sensor.sh10rt_battery_capacity_high_precision` | `sensor.battery_capacity_high_precision` | kWh |
|  | Battery charge | Battery charge | Gespeicherte Energie | `sensor.sh10rt_battery_charge` | `sensor.battery_charge` | kWh |
|  | Battery charge (health-rated) | Battery charge (health-rated) | Gespeicherte Energie (gesundheitsbereinigt) | `sensor.sh10rt_battery_charge_health_rated` | `sensor.battery_charge_health_rated` | kWh |
|  | Battery charge (nominal) | Battery charge (nominal) | Gespeicherte Energie (nominal) | `sensor.sh10rt_battery_charge_nominal` | `sensor.battery_charge_nominal` | kWh |
|  | Battery charging | Battery charging | Batterie lädt | `binary_sensor.sh10rt_battery_charging` | `binary_sensor.battery_charging` |  |
|  | Battery charging (delay) **←** | Battery charging (delayed) | Batterie lädt (verzögert) | `binary_sensor.sh10rt_battery_charging_delayed` | `binary_sensor.battery_charging_delay` |  |
|  | Battery charging power | Battery charging power | Batterie-Ladeleistung | `sensor.sh10rt_battery_charging_power` | `sensor.battery_charging_power` | W |
| *not in the datasheet* (33149) | Battery charging start power | Battery charging start power | Batterie Ladestartleistung | `number.sh10rt_battery_charging_start_power` | `number.battery_charging_start_power` | W |
| Battery Current (5631) | Battery current | Battery current | Batteriestrom | `sensor.sh10rt_battery_current` | `sensor.battery_current` | A |
|  | Battery discharging | Battery discharging | Batterie entlädt | `binary_sensor.sh10rt_battery_discharging` | `binary_sensor.battery_discharging` |  |
|  | Battery discharging (delay) **←** | Battery discharging (delayed) | Batterie entlädt (verzögert) | `binary_sensor.sh10rt_battery_discharging_delayed` | `binary_sensor.battery_discharging_delay` |  |
|  | Battery discharging power | Battery discharging power | Batterie-Entladeleistung | `sensor.sh10rt_battery_discharging_power` | `sensor.battery_discharging_power` | W |
| *not in the datasheet* (33150) | Battery discharging start power | Battery discharging start power | Batterie Entladestartleistung | `number.sh10rt_battery_discharging_start_power` | `number.battery_discharging_start_power` | W |
| Battery Firmware Information (13280) | Battery Firmware Version **←** | Battery firmware version | Batterie Firmware-Version | `sensor.sh10rt_battery_firmware_version` | `sensor.battery_firmware_version` |  |
| Charge/discharge command (13051) | Battery forced charge discharge **←** | Battery forced charge/discharge | Batterie Zwangsladung/-entladung | `select.sh10rt_battery_forced_charge_discharge` | `select.battery_forced_charge_discharge` |  |
| Charge/discharge power (13052) | Battery forced charge discharge power **←** | Battery forced charge/discharge power | Batterie Zwangsladung/-entladung Leistung | `number.sh10rt_battery_forced_charge_discharge_power` | `number.battery_forced_charge_discharge_power` | W |
| Battery SOC (13023) | Battery level | Battery level | Batterie-Ladestand | `sensor.sh10rt_battery_level` | `sensor.battery_level` | % |
|  | Battery level (nominal) | Battery level (nominal) | Batterie-Ladestand (nominal) | `sensor.sh10rt_battery_level_nominal` | `sensor.battery_level_nominal` | % |
| Max. SOC (13058) | Battery Max Soc **←** | Battery max SoC | Maximaler Batterie-Ladezustand | `number.sh10rt_battery_max_soc` | `number.battery_max_soc` | % |
| Max. Charging Power (33047) | Battery max charge power **←** | Battery max charging power | Maximale Batterie-Ladeleistung | `number.sh10rt_battery_max_charging_power` | `number.battery_max_charge_power` | W |
| Max. Discharging Power (33048) | Battery max discharge power **←** | Battery max discharging power | Maximale Batterie-Entladeleistung | `number.sh10rt_battery_max_discharging_power` | `number.battery_max_discharge_power` | W |
| Min. SOC (13059) | Battery Min Soc **←** | Battery min SoC | Minimaler Batterie-Ladezustand | `number.sh10rt_battery_min_soc` | `number.battery_min_soc` | % |
| Battery power (5214) | Battery power | Battery power | Batterieleistung | `sensor.sh10rt_battery_power` | `sensor.battery_power` | W |
| Reserved SOC for backup (13100) | Battery Reserved SoC for Backup **←** | Battery reserved SoC for backup | Reservierter Batterie-Ladezustand für Backup | `number.sh10rt_battery_reserved_soc_for_backup` | `number.battery_reserved_soc_for_backup` | % |
| Battery SOH (13024) | Battery state of health | Battery state of health | Batterie-Gesundheitszustand | `sensor.sh10rt_battery_state_of_health` | `sensor.battery_state_of_health` | % |
| Battery temperature (13025) | Battery temperature | Battery temperature | Batterietemperatur | `sensor.sh10rt_battery_temperature` | `sensor.battery_temperature` | °C |
| Battery voltage (13020) | Battery voltage | Battery voltage | Batteriespannung | `sensor.sh10rt_battery_voltage` | `sensor.battery_voltage` | V |
| Daily Output Energy (5003) | Daily PV generation & battery discharge | Daily PV generation & battery discharge | Tägliche PV-Erzeugung und Batterieentladung | `sensor.sh10rt_daily_pv_generation_battery_discharge` | `sensor.daily_pv_generation_battery_discharge` | kWh |
| Daily Charge Energy (13040) | Daily battery charge **←** | Daily battery charge energy | Tägliche Batterie-Ladeenergie | `sensor.sh10rt_daily_battery_charge_energy` | `sensor.daily_battery_charge` | kWh |
| Daily battery charge energy from PV (13012) | Daily battery charge from PV **←** | Daily battery charge energy from PV | Tägliche Batterie-Ladeenergie aus PV | `sensor.sh10rt_daily_battery_charge_energy_from_pv` | `sensor.daily_battery_charge_from_pv` | kWh |
| Daily battery discharge energy (13026) | Daily battery discharge **←** | Daily battery discharge energy | Tägliche Batterie-Entladeenergie | `sensor.sh10rt_daily_battery_discharge_energy` | `sensor.daily_battery_discharge` | kWh |
| *not in the datasheet* (2629) | Sungrow Version 4 (Sungrow Battery) **←** | Firmware version part 4 (Sungrow battery) | Firmware-Version Teil 4 (Sungrow-Batterie) | `sensor.sh10rt_firmware_version_part_4_sungrow_battery` | `sensor.sungrow_version_4_sungrow_battery` |  |
| Total Output Energy (5004) | Total PV generation & battery discharge | Total PV generation & battery discharge | Gesamte PV-Erzeugung und Batterieentladung | `sensor.sh10rt_total_pv_generation_battery_discharge` | `sensor.total_pv_generation_battery_discharge` | kWh |
| Total Charge Energy (13041) | Total battery charge **←** | Total battery charge energy | Gesamte Batterie-Ladeenergie | `sensor.sh10rt_total_battery_charge_energy` | `sensor.total_battery_charge` | kWh |
| Total battery charge energy from PV (13013) | Total battery charge from PV **←** | Total battery charge energy from PV | Gesamte Batterie-Ladeenergie aus PV | `sensor.sh10rt_total_battery_charge_energy_from_pv` | `sensor.total_battery_charge_from_pv` | kWh |
| Total battery discharge energy (13027) | Total battery discharge **←** | Total battery discharge energy | Gesamte Batterie-Entladeenergie | `sensor.sh10rt_total_battery_discharge_energy` | `sensor.total_battery_discharge` | kWh |

### The grid (19)

| Datasheet | YAML | English | Deutsch | Entity id | YAML entity id | Unit |
| --- | --- | --- | --- | --- | --- | --- |
| Grid-side fault (13052) |  | Active grid-side faults | Aktive netzseitige Fehler | `sensor.sh10rt_active_grid_side_faults` |  |  |
| Daily export energy (13045) | Daily exported energy | Daily exported energy | Täglich eingespeiste Energie | `sensor.sh10rt_daily_exported_energy` | `sensor.daily_exported_energy` | kWh |
| Daily Import Energy (13036) | Daily imported energy | Daily imported energy | Täglich bezogene Energie | `sensor.sh10rt_daily_imported_energy` | `sensor.daily_imported_energy` | kWh |
|  | Export power | Export power | Einspeiseleistung | `sensor.sh10rt_export_power` | `sensor.export_power` | W |
|  | Exporting Power **←** | Exporting power | Einspeisung | `binary_sensor.sh10rt_exporting_power` | `binary_sensor.exporting_power` |  |
|  | Exporting Power (delay) **←** | Exporting power (delayed) | Einspeisung (verzögert) | `binary_sensor.sh10rt_exporting_power_delayed` | `binary_sensor.exporting_power_delay` |  |
| Feed-in Limitation Value (13074) | Export power limit **←** | Feed-in limit | Einspeiselimit | `number.sh10rt_feed_in_limit` | `number.export_power_limit` | W |
| Max. Feed-in Power Limitation Value (5623) | Export power limit max **←** | Feed-in limit maximum | Einspeiselimit Maximum | `sensor.sh10rt_feed_in_limit_maximum` | `sensor.export_power_limit_max` | W |
| Min. Feed-in Power Limitation Value (5622) | Export power limit min **←** | Feed-in limit minimum | Einspeiselimit Minimum | `sensor.sh10rt_feed_in_limit_minimum` | `sensor.export_power_limit_min` | W |
| Feed-in Limitation (13087) | Export power limit **←** | Feed-in limit mode | Einspeiselimit-Modus | `switch.sh10rt_feed_in_limit_mode` | `switch.export_power_limit` |  |
| Grid Frequency (5242) | Grid frequency | Grid frequency | Netzfrequenz | `sensor.sh10rt_grid_frequency` | `sensor.grid_frequency` | Hz |
| *not in the datasheet* (32998) |  | Grid import limit | Netzbezugslimit | `number.sh10rt_grid_import_limit` |  | W |
| *not in the datasheet* (32998) |  | Grid import limit | Netzbezugslimit | `sensor.sh10rt_grid_import_limit` |  | kW |
|  | Import power | Import power | Bezugsleistung | `sensor.sh10rt_import_power` | `sensor.import_power` | W |
|  | Importing Power **←** | Importing power | Netzbezug | `binary_sensor.sh10rt_importing_power` | `binary_sensor.importing_power` |  |
|  | Importing Power (delay) **←** | Importing power (delayed) | Netzbezug (verzögert) | `binary_sensor.sh10rt_importing_power_delayed` | `binary_sensor.importing_power_delay` |  |
| Total export energy (13046) | Total exported energy | Total exported energy | Gesamt eingespeiste Energie | `sensor.sh10rt_total_exported_energy` | `sensor.total_exported_energy` | kWh |
| Total Import Energy (13037) | Total imported energy | Total imported energy | Gesamt bezogene Energie | `sensor.sh10rt_total_imported_energy` | `sensor.total_imported_energy` | kWh |
| *not in the datasheet* (33550) |  | Wallbox grid purchase | Wallbox Netzbezug | `switch.sh10rt_wallbox_grid_purchase` |  |  |

### The house (41)

| Datasheet | YAML | English | Deutsch | Entity id | YAML entity id | Unit |
| --- | --- | --- | --- | --- | --- | --- |
|  | Daily consumed energy | Daily consumed energy | Tägliche Energieaufnahme Verbraucher | `sensor.sh10rt_daily_consumed_energy` | `sensor.daily_consumed_energy` | kWh |
|  | Daily consumed energy (filtered) **←** | Daily consumed energy (smoothed) | Tägliche Energieaufnahme Verbraucher (geglättet) | `sensor.sh10rt_daily_consumed_energy_smoothed` | `sensor.daily_consumed_energy_filtered` | kWh |
| Daily direct energy consumption (13017) | Daily direct energy consumption | Daily direct energy consumption | Täglicher Direktverbrauch | `sensor.sh10rt_daily_direct_energy_consumption` | `sensor.daily_direct_energy_consumption` | kWh |
| *not in the datasheet* (6429) |  | Direct consumption 2015 | Direktverbrauch 2015 | `sensor.sh10rt_direct_consumption_2015` |  | kWh |
| *not in the datasheet* (6431) |  | Direct consumption 2016 | Direktverbrauch 2016 | `sensor.sh10rt_direct_consumption_2016` |  | kWh |
| *not in the datasheet* (6433) |  | Direct consumption 2017 | Direktverbrauch 2017 | `sensor.sh10rt_direct_consumption_2017` |  | kWh |
| *not in the datasheet* (6435) |  | Direct consumption 2018 | Direktverbrauch 2018 | `sensor.sh10rt_direct_consumption_2018` |  | kWh |
| *not in the datasheet* (6437) |  | Direct consumption 2019 | Direktverbrauch 2019 | `sensor.sh10rt_direct_consumption_2019` |  | kWh |
| *not in the datasheet* (6439) |  | Direct consumption 2020 | Direktverbrauch 2020 | `sensor.sh10rt_direct_consumption_2020` |  | kWh |
| *not in the datasheet* (6441) |  | Direct consumption 2021 | Direktverbrauch 2021 | `sensor.sh10rt_direct_consumption_2021` |  | kWh |
| *not in the datasheet* (6443) |  | Direct consumption 2022 | Direktverbrauch 2022 | `sensor.sh10rt_direct_consumption_2022` |  | kWh |
| *not in the datasheet* (6445) |  | Direct consumption 2023 | Direktverbrauch 2023 | `sensor.sh10rt_direct_consumption_2023` |  | kWh |
| *not in the datasheet* (6447) |  | Direct consumption 2024 | Direktverbrauch 2024 | `sensor.sh10rt_direct_consumption_2024` |  | kWh |
| *not in the datasheet* (6449) |  | Direct consumption 2025 | Direktverbrauch 2025 | `sensor.sh10rt_direct_consumption_2025` |  | kWh |
| *not in the datasheet* (6451) |  | Direct consumption 2026 | Direktverbrauch 2026 | `sensor.sh10rt_direct_consumption_2026` |  | kWh |
| *not in the datasheet* (6453) |  | Direct consumption 2027 | Direktverbrauch 2027 | `sensor.sh10rt_direct_consumption_2027` |  | kWh |
| *not in the datasheet* (6455) |  | Direct consumption 2028 | Direktverbrauch 2028 | `sensor.sh10rt_direct_consumption_2028` |  | kWh |
| *not in the datasheet* (6457) |  | Direct consumption 2029 | Direktverbrauch 2029 | `sensor.sh10rt_direct_consumption_2029` |  | kWh |
| *not in the datasheet* (6420) |  | Direct consumption April | Direktverbrauch April | `sensor.sh10rt_direct_consumption_april` |  | kWh |
| *not in the datasheet* (6424) |  | Direct consumption August | Direktverbrauch August | `sensor.sh10rt_direct_consumption_august` |  | kWh |
| *not in the datasheet* (6428) |  | Direct consumption December | Direktverbrauch Dezember | `sensor.sh10rt_direct_consumption_december` |  | kWh |
| *not in the datasheet* (6418) |  | Direct consumption February | Direktverbrauch Februar | `sensor.sh10rt_direct_consumption_february` |  | kWh |
| *not in the datasheet* (6417) |  | Direct consumption January | Direktverbrauch Januar | `sensor.sh10rt_direct_consumption_january` |  | kWh |
| *not in the datasheet* (6423) |  | Direct consumption July | Direktverbrauch Juli | `sensor.sh10rt_direct_consumption_july` |  | kWh |
| *not in the datasheet* (6422) |  | Direct consumption June | Direktverbrauch Juni | `sensor.sh10rt_direct_consumption_june` |  | kWh |
| *not in the datasheet* (6419) |  | Direct consumption March | Direktverbrauch März | `sensor.sh10rt_direct_consumption_march` |  | kWh |
| *not in the datasheet* (6421) |  | Direct consumption May | Direktverbrauch Mai | `sensor.sh10rt_direct_consumption_may` |  | kWh |
| *not in the datasheet* (6427) |  | Direct consumption November | Direktverbrauch November | `sensor.sh10rt_direct_consumption_november` |  | kWh |
| *not in the datasheet* (6426) |  | Direct consumption October | Direktverbrauch Oktober | `sensor.sh10rt_direct_consumption_october` |  | kWh |
| *not in the datasheet* (6425) |  | Direct consumption September | Direktverbrauch September | `sensor.sh10rt_direct_consumption_september` |  | kWh |
|  |  | Direct consumption this month | Direktverbrauch diesen Monat | `sensor.sh10rt_direct_consumption_this_month` |  | kWh |
|  |  | Direct consumption this year | Direktverbrauch dieses Jahr | `sensor.sh10rt_direct_consumption_this_year` |  | kWh |
|  |  | Inverter self consumption (estimated) | Wechselrichter Eigenbedarf (geschätzt) | `sensor.sh10rt_inverter_self_consumption_estimated` |  | W |
|  |  | Inverter self consumption energy (estimated) | Wechselrichter Eigenbedarf Energie (geschätzt) | `sensor.sh10rt_inverter_self_consumption_energy_estimated` |  | kWh |
| Load ON/OFF mode (13011) | Load adjustment mode **←** | Load control | Laststeuerung | `switch.sh10rt_load_control` | `switch.load_adjustment_mode` |  |
| Load Control Mode (13002) | Load adjustment mode **←** | Load control mode | Laststeuerungsmodus | `select.sh10rt_load_control_mode` | `select.load_adjustment_mode` |  |
| Load power (13008) | Load power | Load power | Leistungsaufnahme Verbraucher | `sensor.sh10rt_load_power` | `sensor.load_power` | W |
| Load power (13008) |  | Load power (corrected) | Leistungsaufnahme Verbraucher (korrigiert) | `sensor.sh10rt_load_power_corrected` |  | W |
| Self-consumption of today (13029) |  | Self-consumption of today | Eigenverbrauch heute | `sensor.sh10rt_self_consumption_of_today` |  | % |
|  | Total consumed energy | Total consumed energy | Gesamte Energieaufnahme Verbraucher | `sensor.sh10rt_total_consumed_energy` | `sensor.total_consumed_energy` | kWh |
| Total direct energy consumption (13018) | Total direct energy consumption | Total direct energy consumption | Gesamter Direktverbrauch | `sensor.sh10rt_total_direct_energy_consumption` | `sensor.total_direct_energy_consumption` | kWh |

### The meter (14)

| Datasheet | YAML | English | Deutsch | Entity id | YAML entity id | Unit |
| --- | --- | --- | --- | --- | --- | --- |
| Meter Active Power (5601) | Meter active power | Meter active power | Zähler Wirkleistung | `sensor.sh10rt_meter_active_power` | `sensor.meter_active_power` | W |
| Channel 2 Phase A Active Power (13202) |  | Meter channel 2 phase A active power | Zähler Kanal 2 Phase A Wirkleistung | `sensor.sh10rt_meter_channel_2_phase_a_active_power` |  | W |
| Channel 2 Phase B Active Power (13204) |  | Meter channel 2 phase B active power | Zähler Kanal 2 Phase B Wirkleistung | `sensor.sh10rt_meter_channel_2_phase_b_active_power` |  | W |
| Channel 2 Phase C Active Power (13206) |  | Meter channel 2 phase C active power | Zähler Kanal 2 Phase C Wirkleistung | `sensor.sh10rt_meter_channel_2_phase_c_active_power` |  | W |
| Channel 2 Total Active Power (13200) |  | Meter channel 2 total active power | Zähler Kanal 2 Gesamtwirkleistung | `sensor.sh10rt_meter_channel_2_total_active_power` |  | W |
| Meter Phase A Active Power (5603) | Meter phase A active power | Meter phase A active power | Zähler Phase A Wirkleistung | `sensor.sh10rt_meter_phase_a_active_power` | `sensor.meter_phase_a_active_power` | W |
| *not in the datasheet* (5744) | Meter phase A current | Meter phase A current | Zähler Phase A Strom | `sensor.sh10rt_meter_phase_a_current` | `sensor.meter_phase_a_current` | A |
| *not in the datasheet* (5741) | Meter phase A voltage | Meter phase A voltage | Zähler Phase A Spannung | `sensor.sh10rt_meter_phase_a_voltage` | `sensor.meter_phase_a_voltage` | V |
| Meter Phase B Active Power (5605) | Meter phase B active power | Meter phase B active power | Zähler Phase B Wirkleistung | `sensor.sh10rt_meter_phase_b_active_power` | `sensor.meter_phase_b_active_power` | W |
| *not in the datasheet* (5745) | Meter phase B current | Meter phase B current | Zähler Phase B Strom | `sensor.sh10rt_meter_phase_b_current` | `sensor.meter_phase_b_current` | A |
| *not in the datasheet* (5742) | Meter phase B voltage | Meter phase B voltage | Zähler Phase B Spannung | `sensor.sh10rt_meter_phase_b_voltage` | `sensor.meter_phase_b_voltage` | V |
| Meter Phase C Active Power (5607) | Meter phase C active power | Meter phase C active power | Zähler Phase C Wirkleistung | `sensor.sh10rt_meter_phase_c_active_power` | `sensor.meter_phase_c_active_power` | W |
| *not in the datasheet* (5746) | Meter phase C current | Meter phase C current | Zähler Phase C Strom | `sensor.sh10rt_meter_phase_c_current` | `sensor.meter_phase_c_current` | A |
| *not in the datasheet* (5743) | Meter phase C voltage | Meter phase C voltage | Zähler Phase C Spannung | `sensor.sh10rt_meter_phase_c_voltage` | `sensor.meter_phase_c_voltage` | V |

## Site (16)

An entry of its own beside a master/slave cluster's inverters: the house's values, added up from every inverter of the cluster. Ids shown for `Site`.

### Everything (16)

| Datasheet | YAML | English | Deutsch | Entity id | YAML entity id | Unit |
| --- | --- | --- | --- | --- | --- | --- |
|  |  | AC output power | AC-Ausgangsleistung | `sensor.site_ac_output_power` |  | W |
|  |  | Battery power | Batterieleistung | `sensor.site_battery_power` |  | W |
|  |  | Daily PV generation | Tägliche PV-Erzeugung | `sensor.site_daily_pv_generation` |  | kWh |
|  |  | Daily consumed energy | Tägliche Energieaufnahme Verbraucher | `sensor.site_daily_consumed_energy` |  | kWh |
|  |  | Diagnosis: current step | Diagnose: aktueller Schritt | `sensor.site_diagnosis_current_step` |  |  |
|  |  | Diagnosis: mode | Diagnose: Modus | `select.site_diagnosis_mode` |  |  |
|  |  | Diagnosis: mode, continuous | Diagnose: Modus, kontinuierlich | `switch.site_diagnosis_mode_continuous` |  |  |
|  |  | Diagnosis: mode, what follows | Diagnose: Modus, wie es weitergeht | `sensor.site_diagnosis_mode_what_follows` |  |  |
|  |  | Diagnosis: start | Diagnose: starten | `button.site_diagnosis_start` |  |  |
|  |  | Diagnosis: stop | Diagnose: stoppen | `button.site_diagnosis_stop` |  |  |
|  |  | Inverters counted | Gezählte Wechselrichter | `sensor.site_inverters_counted` |  |  |
|  |  | Load power | Leistungsaufnahme Verbraucher | `sensor.site_load_power` |  | W |
|  |  | PV power | PV-Leistung | `sensor.site_pv_power` |  | W |
|  |  | Self-consumption of today | Eigenverbrauch heute | `sensor.site_self_consumption_of_today` |  | % |
|  |  | Total PV generation | Gesamte PV-Erzeugung | `sensor.site_total_pv_generation` |  | kWh |
|  |  | Total consumed energy | Gesamte Energieaufnahme Verbraucher | `sensor.site_total_consumed_energy` |  | kWh |

## SBR battery (34)

A device of its own under the inverter, named after the pack its capacity matches, `Battery` where none does. Per-module entities exist for the fitted modules only, where the pack answers them. Ids shown for `SBR096`.

### Everything (34)

| Datasheet | YAML | English | Deutsch | Entity id | YAML entity id | Unit |
| --- | --- | --- | --- | --- | --- | --- |
|  |  | Cell voltage spread | Zellspannungsdifferenz | `sensor.sbr096_cell_voltage_spread` |  | mV |
|  |  | Coolest module | Kühlstes Modul | `sensor.sbr096_coolest_module` |  |  |
|  |  | Coolest module temperature | Temperatur kühlstes Modul | `sensor.sbr096_coolest_module_temperature` |  | °C |
|  |  | Highest cell number | Höchste Zellnummer | `sensor.sbr096_highest_cell_number` |  |  |
|  |  | Highest cell voltage | Höchste Zellspannung | `sensor.sbr096_highest_cell_voltage` |  | V |
|  |  | Lowest cell number | Niedrigste Zellnummer | `sensor.sbr096_lowest_cell_number` |  |  |
|  |  | Lowest cell voltage | Niedrigste Zellspannung | `sensor.sbr096_lowest_cell_voltage` |  | V |
|  |  | Module 1 highest cell voltage | Modul 1 höchste Zellspannung | `sensor.sbr096_module_1_highest_cell_voltage` |  | V |
|  |  | Module 1 lowest cell voltage | Modul 1 niedrigste Zellspannung | `sensor.sbr096_module_1_lowest_cell_voltage` |  | V |
|  |  | Module 2 highest cell voltage | Modul 2 höchste Zellspannung | `sensor.sbr096_module_2_highest_cell_voltage` |  | V |
|  |  | Module 2 lowest cell voltage | Modul 2 niedrigste Zellspannung | `sensor.sbr096_module_2_lowest_cell_voltage` |  | V |
|  |  | Module 3 highest cell voltage | Modul 3 höchste Zellspannung | `sensor.sbr096_module_3_highest_cell_voltage` |  | V |
|  |  | Module 3 lowest cell voltage | Modul 3 niedrigste Zellspannung | `sensor.sbr096_module_3_lowest_cell_voltage` |  | V |
|  |  | Module 4 highest cell voltage | Modul 4 höchste Zellspannung | `sensor.sbr096_module_4_highest_cell_voltage` |  | V |
|  |  | Module 4 lowest cell voltage | Modul 4 niedrigste Zellspannung | `sensor.sbr096_module_4_lowest_cell_voltage` |  | V |
|  |  | Module 5 highest cell voltage | Modul 5 höchste Zellspannung | `sensor.sbr096_module_5_highest_cell_voltage` |  | V |
|  |  | Module 5 lowest cell voltage | Modul 5 niedrigste Zellspannung | `sensor.sbr096_module_5_lowest_cell_voltage` |  | V |
|  |  | Module 6 highest cell voltage | Modul 6 höchste Zellspannung | `sensor.sbr096_module_6_highest_cell_voltage` |  | V |
|  |  | Module 6 lowest cell voltage | Modul 6 niedrigste Zellspannung | `sensor.sbr096_module_6_lowest_cell_voltage` |  | V |
|  |  | Module 7 highest cell voltage | Modul 7 höchste Zellspannung | `sensor.sbr096_module_7_highest_cell_voltage` |  | V |
|  |  | Module 7 lowest cell voltage | Modul 7 niedrigste Zellspannung | `sensor.sbr096_module_7_lowest_cell_voltage` |  | V |
|  |  | Module 8 highest cell voltage | Modul 8 höchste Zellspannung | `sensor.sbr096_module_8_highest_cell_voltage` |  | V |
|  |  | Module 8 lowest cell voltage | Modul 8 niedrigste Zellspannung | `sensor.sbr096_module_8_lowest_cell_voltage` |  | V |
|  |  | Module with highest cell | Modul mit höchster Zelle | `sensor.sbr096_module_with_highest_cell` |  |  |
|  |  | Module with lowest cell | Modul mit niedrigster Zelle | `sensor.sbr096_module_with_lowest_cell` |  |  |
|  |  | Pack current | Packstrom | `sensor.sbr096_pack_current` |  | A |
|  |  | Pack level | Pack-Ladestand | `sensor.sbr096_pack_level` |  | % |
|  |  | Pack state of health | Pack-Gesundheitszustand | `sensor.sbr096_pack_state_of_health` |  | % |
|  |  | Pack temperature | Packtemperatur | `sensor.sbr096_pack_temperature` |  | °C |
|  |  | Pack voltage | Packspannung | `sensor.sbr096_pack_voltage` |  | V |
|  |  | Total pack charge energy | Gesamte Pack-Ladeenergie | `sensor.sbr096_total_pack_charge_energy` |  | kWh |
|  |  | Total pack discharge energy | Gesamte Pack-Entladeenergie | `sensor.sbr096_total_pack_discharge_energy` |  | kWh |
|  |  | Warmest module | Wärmstes Modul | `sensor.sbr096_warmest_module` |  |  |
|  |  | Warmest module temperature | Temperatur wärmstes Modul | `sensor.sbr096_warmest_module_temperature` |  | °C |

## Wallbox (25)

A device of its own under the inverter, named after the model it reports, `Wallbox` where it reports none. Ids shown for `AC22E-01`.

### Everything (25)

| Datasheet | YAML | English | Deutsch | Entity id | YAML entity id | Unit |
| --- | --- | --- | --- | --- | --- | --- |
|  |  | Car connected | Auto angeschlossen | `binary_sensor.ac22e_01_car_connected` |  |  |
|  |  | Charger enabled | Ladestation aktiviert | `binary_sensor.ac22e_01_charger_enabled` |  |  |
|  |  | Charging | Lädt | `binary_sensor.ac22e_01_charging` |  |  |
|  |  | Charging current setpoint | Ladestrom-Sollwert | `sensor.ac22e_01_charging_current_setpoint` |  | A |
|  |  | Charging power | Ladeleistung | `sensor.ac22e_01_charging_power` |  | W |
|  |  | Charging status | Ladestatus | `sensor.ac22e_01_charging_status` |  |  |
|  |  | Control pilot voltage | Control-Pilot-Spannung | `sensor.ac22e_01_control_pilot_voltage` |  | V |
|  |  | Firmware version | Firmware-Version | `sensor.ac22e_01_firmware_version` |  |  |
|  |  | Maximum charging current | Maximaler Ladestrom | `sensor.ac22e_01_maximum_charging_current` |  | A |
|  |  | Maximum charging power | Maximale Ladeleistung | `sensor.ac22e_01_maximum_charging_power` |  | W |
|  |  | Minimum charging power | Minimale Ladeleistung | `sensor.ac22e_01_minimum_charging_power` |  | W |
|  |  | Offered charging current | Freigegebener Ladestrom | `sensor.ac22e_01_offered_charging_current` |  | A |
|  |  | Offline charging current | Offline-Ladestrom | `sensor.ac22e_01_offline_charging_current` |  | A |
|  |  | Phase A charging current | Ladestrom Phase A | `sensor.ac22e_01_phase_a_charging_current` |  | A |
|  |  | Phase A voltage | Phase A Spannung | `sensor.ac22e_01_phase_a_voltage` |  | V |
|  |  | Phase B charging current | Ladestrom Phase B | `sensor.ac22e_01_phase_b_charging_current` |  | A |
|  |  | Phase B voltage | Phase B Spannung | `sensor.ac22e_01_phase_b_voltage` |  | V |
|  |  | Phase C charging current | Ladestrom Phase C | `sensor.ac22e_01_phase_c_charging_current` |  | A |
|  |  | Phase C voltage | Phase C Spannung | `sensor.ac22e_01_phase_c_voltage` |  | V |
|  |  | Phase mode | Phasenmodus | `sensor.ac22e_01_phase_mode` |  |  |
|  |  | Power limit | Leistungsgrenze | `sensor.ac22e_01_power_limit` |  | kW |
|  |  | Session energy | Energie der Ladesitzung | `sensor.ac22e_01_session_energy` |  | Wh |
|  |  | Start charging on plug-in | Automatischer Ladestart | `binary_sensor.ac22e_01_start_charging_on_plug_in` |  |  |
|  |  | Start mode | Startmodus | `sensor.ac22e_01_start_mode` |  |  |
|  |  | Total charged energy | Gesamte Ladeenergie | `sensor.ac22e_01_total_charged_energy` |  | Wh |

## EnergyBridge (15)

A device of its own under the inverter, read only, named after the model it reports, `Energybridge` where it reports none. The second channel's entities exist only where it has counted something. Ids shown for `EB80S`.

### Everything (15)

| Datasheet | YAML | English | Deutsch | Entity id | YAML entity id | Unit |
| --- | --- | --- | --- | --- | --- | --- |
|  |  | Breaker trips | Auslösungen des Schutzschalters | `sensor.eb80s_breaker_trips` |  |  |
|  |  | Channel 1 active power | Kanal 1 Wirkleistung | `sensor.eb80s_channel_1_active_power` |  | W |
|  |  | Channel 1 current | Kanal 1 Strom | `sensor.eb80s_channel_1_current` |  | A |
|  |  | Channel 1 forward energy | Kanal 1 Energie vorwärts | `sensor.eb80s_channel_1_forward_energy` |  | kWh |
|  |  | Channel 1 reactive power | Kanal 1 Blindleistung | `sensor.eb80s_channel_1_reactive_power` |  | var |
|  |  | Channel 1 reverse energy | Kanal 1 Energie rückwärts | `sensor.eb80s_channel_1_reverse_energy` |  | kWh |
|  |  | Channel 1 voltage | Kanal 1 Spannung | `sensor.eb80s_channel_1_voltage` |  | V |
|  |  | Channel 2 active power | Kanal 2 Wirkleistung | `sensor.eb80s_channel_2_active_power` |  | W |
|  |  | Channel 2 current | Kanal 2 Strom | `sensor.eb80s_channel_2_current` |  | A |
|  |  | Channel 2 forward energy | Kanal 2 Energie vorwärts | `sensor.eb80s_channel_2_forward_energy` |  | kWh |
|  |  | Channel 2 reactive power | Kanal 2 Blindleistung | `sensor.eb80s_channel_2_reactive_power` |  | var |
|  |  | Channel 2 reverse energy | Kanal 2 Energie rückwärts | `sensor.eb80s_channel_2_reverse_energy` |  | kWh |
|  |  | Firmware version | Firmware-Version | `sensor.eb80s_firmware_version` |  |  |
|  |  | Grid frequency | Netzfrequenz | `sensor.eb80s_grid_frequency` |  | Hz |
|  |  | Switch status | Schalterstatus | `sensor.eb80s_switch_status` |  |  |

## SG string inverter (88)

An entry of its own, never beside a hybrid. Trackers and phases exist only where the model serves them, so this is every one a model can have. Ids shown for `SG5.0RS`.

### Everything (88)

| Datasheet | YAML | English | Deutsch | Entity id | YAML entity id | Unit |
| --- | --- | --- | --- | --- | --- | --- |
| Bus voltage (5147) |  | Bus voltage | Zwischenkreisspannung | `sensor.sg5_0rs_bus_voltage` |  | V |
|  |  | Clock | Uhr | `sensor.sg5_0rs_clock` |  |  |
|  |  | Clock offset to Home Assistant | Uhr, Abweichung von Home Assistant | `sensor.sg5_0rs_clock_offset_to_home_assistant` |  |  |
| Daily power yields (5003) |  | Daily PV generation | Tägliche PV-Erzeugung | `sensor.sg5_0rs_daily_pv_generation` |  | kWh |
| Daily direct energy consumption (5101) |  | Daily direct energy consumption | Täglicher Direktverbrauch | `sensor.sg5_0rs_daily_direct_energy_consumption` |  | kWh |
| Daily export energy (5093) |  | Daily exported energy | Täglich eingespeiste Energie | `sensor.sg5_0rs_daily_exported_energy` |  | kWh |
| Daily import energy (5097) |  | Daily imported energy | Täglich bezogene Energie | `sensor.sg5_0rs_daily_imported_energy` |  | kWh |
| Daily running time (5113) |  | Daily running time | Tägliche Laufzeit | `sensor.sg5_0rs_daily_running_time` |  | min |
| Internal temperature (5008) |  | Device temperature | Gerätetemperatur | `sensor.sg5_0rs_device_temperature` |  | °C |
|  |  | Diagnosis: start | Diagnose: starten | `button.sg5_0rs_diagnosis_start` |  |  |
|  |  | Diagnosis: stop | Diagnose: stoppen | `button.sg5_0rs_diagnosis_stop` |  |  |
|  |  | Fault reported | Fehler gemeldet | `binary_sensor.sg5_0rs_fault_reported` |  |  |
| Grid frequency (5036) |  | Grid frequency | Netzfrequenz | `sensor.sg5_0rs_grid_frequency` |  | Hz |
| Load power (5091) |  | Load power | Leistungsaufnahme Verbraucher | `sensor.sg5_0rs_load_power` |  | W |
| MPPT 1 current (5012) |  | MPPT1 current | MPPT1 Strom | `sensor.sg5_0rs_mppt1_current` |  | A |
|  |  | MPPT1 energy | MPPT1 Energie | `sensor.sg5_0rs_mppt1_energy` |  | kWh |
|  |  | MPPT1 power | MPPT1 Leistung | `sensor.sg5_0rs_mppt1_power` |  | W |
| MPPT 1 voltage (5011) |  | MPPT1 voltage | MPPT1 Spannung | `sensor.sg5_0rs_mppt1_voltage` |  | V |
| MPPT 10 current (5133) |  | MPPT10 current | MPPT10 Strom | `sensor.sg5_0rs_mppt10_current` |  | A |
|  |  | MPPT10 energy | MPPT10 Energie | `sensor.sg5_0rs_mppt10_energy` |  | kWh |
|  |  | MPPT10 power | MPPT10 Leistung | `sensor.sg5_0rs_mppt10_power` |  | W |
| MPPT 10 voltage (5132) |  | MPPT10 voltage | MPPT10 Spannung | `sensor.sg5_0rs_mppt10_voltage` |  | V |
| MPPT 11 current (5135) |  | MPPT11 current | MPPT11 Strom | `sensor.sg5_0rs_mppt11_current` |  | A |
|  |  | MPPT11 energy | MPPT11 Energie | `sensor.sg5_0rs_mppt11_energy` |  | kWh |
|  |  | MPPT11 power | MPPT11 Leistung | `sensor.sg5_0rs_mppt11_power` |  | W |
| MPPT 11 voltage (5134) |  | MPPT11 voltage | MPPT11 Spannung | `sensor.sg5_0rs_mppt11_voltage` |  | V |
| MPPT 12 current (5137) |  | MPPT12 current | MPPT12 Strom | `sensor.sg5_0rs_mppt12_current` |  | A |
|  |  | MPPT12 energy | MPPT12 Energie | `sensor.sg5_0rs_mppt12_energy` |  | kWh |
|  |  | MPPT12 power | MPPT12 Leistung | `sensor.sg5_0rs_mppt12_power` |  | W |
| MPPT 12 voltage (5136) |  | MPPT12 voltage | MPPT12 Spannung | `sensor.sg5_0rs_mppt12_voltage` |  | V |
| MPPT 2 current (5014) |  | MPPT2 current | MPPT2 Strom | `sensor.sg5_0rs_mppt2_current` |  | A |
|  |  | MPPT2 energy | MPPT2 Energie | `sensor.sg5_0rs_mppt2_energy` |  | kWh |
|  |  | MPPT2 power | MPPT2 Leistung | `sensor.sg5_0rs_mppt2_power` |  | W |
| MPPT 2 voltage (5013) |  | MPPT2 voltage | MPPT2 Spannung | `sensor.sg5_0rs_mppt2_voltage` |  | V |
| MPPT 3 current (5016) |  | MPPT3 current | MPPT3 Strom | `sensor.sg5_0rs_mppt3_current` |  | A |
|  |  | MPPT3 energy | MPPT3 Energie | `sensor.sg5_0rs_mppt3_energy` |  | kWh |
|  |  | MPPT3 power | MPPT3 Leistung | `sensor.sg5_0rs_mppt3_power` |  | W |
| MPPT 3 voltage (5015) |  | MPPT3 voltage | MPPT3 Spannung | `sensor.sg5_0rs_mppt3_voltage` |  | V |
| MPPT 4 current (5116) |  | MPPT4 current | MPPT4 Strom | `sensor.sg5_0rs_mppt4_current` |  | A |
|  |  | MPPT4 energy | MPPT4 Energie | `sensor.sg5_0rs_mppt4_energy` |  | kWh |
|  |  | MPPT4 power | MPPT4 Leistung | `sensor.sg5_0rs_mppt4_power` |  | W |
| MPPT 4 voltage (5115) |  | MPPT4 voltage | MPPT4 Spannung | `sensor.sg5_0rs_mppt4_voltage` |  | V |
| MPPT 5 current (5118) |  | MPPT5 current | MPPT5 Strom | `sensor.sg5_0rs_mppt5_current` |  | A |
|  |  | MPPT5 energy | MPPT5 Energie | `sensor.sg5_0rs_mppt5_energy` |  | kWh |
|  |  | MPPT5 power | MPPT5 Leistung | `sensor.sg5_0rs_mppt5_power` |  | W |
| MPPT 5 voltage (5117) |  | MPPT5 voltage | MPPT5 Spannung | `sensor.sg5_0rs_mppt5_voltage` |  | V |
| MPPT 6 current (5120) |  | MPPT6 current | MPPT6 Strom | `sensor.sg5_0rs_mppt6_current` |  | A |
|  |  | MPPT6 energy | MPPT6 Energie | `sensor.sg5_0rs_mppt6_energy` |  | kWh |
|  |  | MPPT6 power | MPPT6 Leistung | `sensor.sg5_0rs_mppt6_power` |  | W |
| MPPT 6 voltage (5119) |  | MPPT6 voltage | MPPT6 Spannung | `sensor.sg5_0rs_mppt6_voltage` |  | V |
| MPPT 7 current (5122) |  | MPPT7 current | MPPT7 Strom | `sensor.sg5_0rs_mppt7_current` |  | A |
|  |  | MPPT7 energy | MPPT7 Energie | `sensor.sg5_0rs_mppt7_energy` |  | kWh |
|  |  | MPPT7 power | MPPT7 Leistung | `sensor.sg5_0rs_mppt7_power` |  | W |
| MPPT 7 voltage (5121) |  | MPPT7 voltage | MPPT7 Spannung | `sensor.sg5_0rs_mppt7_voltage` |  | V |
| MPPT 8 current (5124) |  | MPPT8 current | MPPT8 Strom | `sensor.sg5_0rs_mppt8_current` |  | A |
|  |  | MPPT8 energy | MPPT8 Energie | `sensor.sg5_0rs_mppt8_energy` |  | kWh |
|  |  | MPPT8 power | MPPT8 Leistung | `sensor.sg5_0rs_mppt8_power` |  | W |
| MPPT 8 voltage (5123) |  | MPPT8 voltage | MPPT8 Spannung | `sensor.sg5_0rs_mppt8_voltage` |  | V |
| MPPT 9 current (5131) |  | MPPT9 current | MPPT9 Strom | `sensor.sg5_0rs_mppt9_current` |  | A |
|  |  | MPPT9 energy | MPPT9 Energie | `sensor.sg5_0rs_mppt9_energy` |  | kWh |
|  |  | MPPT9 power | MPPT9 Leistung | `sensor.sg5_0rs_mppt9_power` |  | W |
| MPPT 9 voltage (5130) |  | MPPT9 voltage | MPPT9 Spannung | `sensor.sg5_0rs_mppt9_voltage` |  | V |
| Meter power (5083) |  | Meter active power | Zähler Wirkleistung | `sensor.sg5_0rs_meter_active_power` |  | W |
| Meter A phase power (5085) |  | Meter phase A power | Zähler Phase A Leistung | `sensor.sg5_0rs_meter_phase_a_power` |  | W |
| Meter B phase power (5087) |  | Meter phase B power | Zähler Phase B Leistung | `sensor.sg5_0rs_meter_phase_b_power` |  | W |
| Meter C phase power (5089) |  | Meter phase C power | Zähler Phase C Leistung | `sensor.sg5_0rs_meter_phase_c_power` |  | W |
| Monthly power yields (5128) |  | Monthly PV generation | Monatliche PV-Erzeugung | `sensor.sg5_0rs_monthly_pv_generation` |  | kWh |
| Negative voltage to the ground (5146) |  | Negative voltage to ground | Negative Spannung gegen Erde | `sensor.sg5_0rs_negative_voltage_to_ground` |  | V |
| Phase A current (5022) |  | Phase A current | Phase A Strom | `sensor.sg5_0rs_phase_a_current` |  | A |
| A-B line voltage/phase A voltage (5019) |  | Phase A voltage | Phase A Spannung | `sensor.sg5_0rs_phase_a_voltage` |  | V |
| Phase B current (5023) |  | Phase B current | Phase B Strom | `sensor.sg5_0rs_phase_b_current` |  | A |
| B-C line Voltage/phase B Voltage (5020) |  | Phase B voltage | Phase B Spannung | `sensor.sg5_0rs_phase_b_voltage` |  | V |
| Phase C current (5024) |  | Phase C current | Phase C Strom | `sensor.sg5_0rs_phase_c_current` |  | A |
| C-A line Voltage/phase C Voltage (5021) |  | Phase C voltage | Phase C Spannung | `sensor.sg5_0rs_phase_c_voltage` |  | V |
| Power factor (5035) |  | Power factor | Leistungsfaktor | `sensor.sg5_0rs_power_factor` |  |  |
| Power limitation setting (5008) |  | Power limit | Leistungsgrenze | `number.sg5_0rs_power_limit` |  | % |
| Power limitation setting (5008) |  | Power limit | Leistungsgrenze | `sensor.sg5_0rs_power_limit` |  | % |
|  |  | Power limit active | Leistungsgrenze aktiv | `sensor.sg5_0rs_power_limit_active` |  |  |
| Total reactive power (5033) |  | Reactive power | Blindleistung | `sensor.sg5_0rs_reactive_power` |  | var |
|  |  | Running state | Betriebszustand | `sensor.sg5_0rs_running_state` |  |  |
| Total power yields (5144) |  | Total PV generation | Gesamte PV-Erzeugung | `sensor.sg5_0rs_total_pv_generation` |  | kWh |
| Total DC power (5017) |  | Total PV input power | Gesamte PV-Eingangsleistung | `sensor.sg5_0rs_total_pv_input_power` |  | W |
| Total active power (5031) |  | Total active power | Gesamte Wirkleistung | `sensor.sg5_0rs_total_active_power` |  | W |
| Total apparent power (5009) |  | Total apparent power | Gesamte Scheinleistung | `sensor.sg5_0rs_total_apparent_power` |  | VA |
| Total direct energy consumption (5103) |  | Total direct energy consumption | Gesamter Direktverbrauch | `sensor.sg5_0rs_total_direct_energy_consumption` |  | kWh |
| Total export energy (5095) |  | Total exported energy | Gesamt eingespeiste Energie | `sensor.sg5_0rs_total_exported_energy` |  | kWh |
| Total import energy (5099) |  | Total imported energy | Gesamt bezogene Energie | `sensor.sg5_0rs_total_imported_energy` |  | kWh |
| Total running time (5006) |  | Total running time | Gesamte Laufzeit | `sensor.sg5_0rs_total_running_time` |  | h |

## iHomeManager (40)

An entry of its own at unit 247, read only. A field that read nothing gets no entity. Ids shown for `iHomeManager`.

### Everything (40)

| Datasheet | YAML | English | Deutsch | Entity id | YAML entity id | Unit |
| --- | --- | --- | --- | --- | --- | --- |
|  |  | Active power of the inverters | Wirkleistung der Wechselrichter | `sensor.ihomemanager_active_power_of_the_inverters` |  | kW |
|  |  | Battery command | Batteriebefehl | `sensor.ihomemanager_battery_command` |  |  |
|  |  | Battery command power | Leistung des Batteriebefehls | `sensor.ihomemanager_battery_command_power` |  | kW |
|  |  | Battery level | Batterie-Ladestand | `sensor.ihomemanager_battery_level` |  | % |
|  |  | Battery power | Batterieleistung | `sensor.ihomemanager_battery_power` |  | kW |
|  |  | Battery power range | Batterieleistungsbereich | `sensor.ihomemanager_battery_power_range` |  | kW |
|  |  | Charger enabled | Ladestation aktiviert | `sensor.ihomemanager_charger_enabled` |  |  |
|  |  | Charger phase A power | Ladestation Phase A Leistung | `sensor.ihomemanager_charger_phase_a_power` |  | W |
|  |  | Charger phase B power | Ladestation Phase B Leistung | `sensor.ihomemanager_charger_phase_b_power` |  | W |
|  |  | Charger phase C power | Ladestation Phase C Leistung | `sensor.ihomemanager_charger_phase_c_power` |  | W |
|  |  | Charger power | Leistung der Ladestation | `sensor.ihomemanager_charger_power` |  | W |
|  |  | Charger status | Status der Ladestation | `sensor.ihomemanager_charger_status` |  |  |
|  |  | Connected devices | Verbundene Geräte | `sensor.ihomemanager_connected_devices` |  |  |
|  |  | Devices in fault | Geräte mit Fehler | `sensor.ihomemanager_devices_in_fault` |  |  |
|  |  | EMS mode | EMS-Modus | `sensor.ihomemanager_ems_mode` |  |  |
|  |  | Exported energy | Eingespeiste Energie | `sensor.ihomemanager_exported_energy` |  | kWh |
|  |  | Feed-in limitation | Einspeisebegrenzung | `sensor.ihomemanager_feed_in_limitation` |  |  |
|  |  | Feed-in limitation ratio | Einspeisebegrenzung prozentual | `sensor.ihomemanager_feed_in_limitation_ratio` |  | % |
|  |  | Grid charging permitted | Laden aus dem Netz erlaubt | `sensor.ihomemanager_grid_charging_permitted` |  |  |
|  |  | Grid frequency | Netzfrequenz | `sensor.ihomemanager_grid_frequency` |  | Hz |
|  |  | Grid power | Netzleistung | `sensor.ihomemanager_grid_power` |  | kW |
|  |  | Grid voltage A | Netzspannung A | `sensor.ihomemanager_grid_voltage_a` |  | V |
|  |  | Grid voltage B | Netzspannung B | `sensor.ihomemanager_grid_voltage_b` |  | V |
|  |  | Grid voltage C | Netzspannung C | `sensor.ihomemanager_grid_voltage_c` |  | V |
|  |  | Imported energy | Bezogene Energie | `sensor.ihomemanager_imported_energy` |  | kWh |
|  |  | Load power | Leistungsaufnahme Verbraucher | `sensor.ihomemanager_load_power` |  | kW |
|  |  | Maximum battery charge power | Maximale Batterie-Ladeleistung | `sensor.ihomemanager_maximum_battery_charge_power` |  | kW |
|  |  | Maximum battery discharge power | Maximale Batterie-Entladeleistung | `sensor.ihomemanager_maximum_battery_discharge_power` |  | kW |
|  |  | Minimum battery charge power | Minimale Batterie-Ladeleistung | `sensor.ihomemanager_minimum_battery_charge_power` |  | kW |
|  |  | Minimum battery discharge power | Minimale Batterie-Entladeleistung | `sensor.ihomemanager_minimum_battery_discharge_power` |  | kW |
|  |  | Phase A power | Phase A Leistung | `sensor.ihomemanager_phase_a_power` |  | W |
|  |  | Phase A voltage | Phase A Spannung | `sensor.ihomemanager_phase_a_voltage` |  | V |
|  |  | Phase B power | Phase B Leistung | `sensor.ihomemanager_phase_b_power` |  | W |
|  |  | Phase B voltage | Phase B Spannung | `sensor.ihomemanager_phase_b_voltage` |  | V |
|  |  | Phase C power | Phase C Leistung | `sensor.ihomemanager_phase_c_power` |  | W |
|  |  | Phase C voltage | Phase C Spannung | `sensor.ihomemanager_phase_c_voltage` |  | V |
|  |  | Protocol version | Protokollversion | `sensor.ihomemanager_protocol_version` |  |  |
|  |  | Total rated active power | Gesamte Nennwirkleistung | `sensor.ihomemanager_total_rated_active_power` |  | kW |
|  |  | Total rated battery capacity | Gesamte Nennkapazität der Batterien | `sensor.ihomemanager_total_rated_battery_capacity` |  | kWh |
|  |  | VPP heartbeat | VPP-Heartbeat | `sensor.ihomemanager_vpp_heartbeat` |  | s |

## Microinverter (29)

An entry of its own, read only. The model decides the PV inputs: one on an S450S, two on an S800S and S1000S, four on an S1600S. Ids shown for `S1600S`.

### Everything (29)

| Datasheet | YAML | English | Deutsch | Entity id | YAML entity id | Unit |
| --- | --- | --- | --- | --- | --- | --- |
|  |  | Active power | Wirkleistung | `sensor.s1600s_active_power` |  | W |
|  |  | Apparent power | Scheinleistung | `sensor.s1600s_apparent_power` |  | VA |
|  |  | Device temperature | Gerätetemperatur | `sensor.s1600s_device_temperature` |  | °C |
|  |  | Grid current | Netzstrom | `sensor.s1600s_grid_current` |  | A |
|  |  | Grid frequency | Netzfrequenz | `sensor.s1600s_grid_frequency` |  | Hz |
|  |  | Grid voltage | Netzspannung | `sensor.s1600s_grid_voltage` |  | V |
|  |  | MPPT1 current | MPPT1 Strom | `sensor.s1600s_mppt1_current` |  | A |
|  |  | MPPT1 energy | MPPT1 Energie | `sensor.s1600s_mppt1_energy` |  | kWh |
|  |  | MPPT1 power | MPPT1 Leistung | `sensor.s1600s_mppt1_power` |  | W |
|  |  | MPPT1 voltage | MPPT1 Spannung | `sensor.s1600s_mppt1_voltage` |  | V |
|  |  | MPPT2 current | MPPT2 Strom | `sensor.s1600s_mppt2_current` |  | A |
|  |  | MPPT2 energy | MPPT2 Energie | `sensor.s1600s_mppt2_energy` |  | kWh |
|  |  | MPPT2 power | MPPT2 Leistung | `sensor.s1600s_mppt2_power` |  | W |
|  |  | MPPT2 voltage | MPPT2 Spannung | `sensor.s1600s_mppt2_voltage` |  | V |
|  |  | MPPT3 current | MPPT3 Strom | `sensor.s1600s_mppt3_current` |  | A |
|  |  | MPPT3 energy | MPPT3 Energie | `sensor.s1600s_mppt3_energy` |  | kWh |
|  |  | MPPT3 power | MPPT3 Leistung | `sensor.s1600s_mppt3_power` |  | W |
|  |  | MPPT3 voltage | MPPT3 Spannung | `sensor.s1600s_mppt3_voltage` |  | V |
|  |  | MPPT4 current | MPPT4 Strom | `sensor.s1600s_mppt4_current` |  | A |
|  |  | MPPT4 energy | MPPT4 Energie | `sensor.s1600s_mppt4_energy` |  | kWh |
|  |  | MPPT4 power | MPPT4 Leistung | `sensor.s1600s_mppt4_power` |  | W |
|  |  | MPPT4 voltage | MPPT4 Spannung | `sensor.s1600s_mppt4_voltage` |  | V |
|  |  | Power factor | Leistungsfaktor | `sensor.s1600s_power_factor` |  |  |
|  |  | Power limit | Leistungsgrenze | `sensor.s1600s_power_limit` |  | W |
|  |  | Power limit active | Leistungsgrenze aktiv | `sensor.s1600s_power_limit_active` |  |  |
|  |  | Rated active power | Nennwirkleistung | `sensor.s1600s_rated_active_power` |  | kW |
|  |  | Running state | Betriebszustand | `sensor.s1600s_running_state` |  |  |
|  |  | Total PV generation | Gesamte PV-Erzeugung | `sensor.s1600s_total_pv_generation` |  | kWh |
|  |  | Total PV input power | Gesamte PV-Eingangsleistung | `sensor.s1600s_total_pv_input_power` |  | W |

## Legacy mode only (27)

Not created in modern mode. Each is a second copy of something a user
already has, so the column on the right is where the reading went instead,
with its modern-mode id.

| Datasheet | YAML | English | Deutsch | YAML entity id | Replaced in modern mode by |
| --- | --- | --- | --- | --- | --- |
| Active Power Limitation (13089) | Active power limitation raw | Active power limitation code | Wirkleistungsbegrenzung Code | `sensor.active_power_limitation_raw` | Active power limitation (`binary_sensor.sh10rt_active_power_limitation`) |
| Off-grid option (13075) | Backup mode raw | Backup mode code | Backup-Modus Code | `sensor.backup_mode_raw` | Backup mode (`switch.sh10rt_backup_mode`) |
| *not in the datasheet* (33149) | Battery charging start power | Battery charging start power | Batterie Ladestartleistung | `sensor.battery_charging_start_power` | Battery charging start power (`number.sh10rt_battery_charging_start_power`) |
| *not in the datasheet* (33150) | Battery discharging start power | Battery discharging start power | Batterie Entladestartleistung | `sensor.battery_discharging_start_power` | Battery discharging start power (`number.sh10rt_battery_discharging_start_power`) |
| Charge/discharge command (13051) | Battery forced charge discharge cmd raw | Battery forced charge/discharge command code | Batterie Zwangsladung/-entladung Befehl Code | `sensor.battery_forced_charge_discharge_cmd_raw` | Battery forced charge/discharge (`select.sh10rt_battery_forced_charge_discharge`) |
| Charge/discharge power (13052) | Battery forced charge discharge power | Battery forced charge/discharge power | Batterie Zwangsladung/-entladung Leistung | `sensor.battery_forced_charge_discharge_power` | Battery forced charge/discharge power (`number.sh10rt_battery_forced_charge_discharge_power`) |
| Max. SOC (13058) | Battery max SoC | Battery max SoC | Maximaler Batterie-Ladezustand | `sensor.battery_max_soc` | Battery max SoC (`number.sh10rt_battery_max_soc`) |
| Max. Charging Power (33047) | Battery max charge power | Battery max charging power | Maximale Batterie-Ladeleistung | `sensor.battery_max_charge_power` | Battery max charging power (`number.sh10rt_battery_max_charging_power`) |
| Max. Discharging Power (33048) | Battery max discharge power | Battery max discharging power | Maximale Batterie-Entladeleistung | `sensor.battery_max_discharge_power` | Battery max discharging power (`number.sh10rt_battery_max_discharging_power`) |
| Min. SOC (13059) | Battery min SoC | Battery min SoC | Minimaler Batterie-Ladezustand | `sensor.battery_min_soc` | Battery min SoC (`number.sh10rt_battery_min_soc`) |
|  | Battery charging power signed | Battery power (charging positive) | Batterieleistung (Laden positiv) | `sensor.battery_charging_power_signed` | Battery power (`sensor.sh10rt_battery_power`) |
|  | Battery discharging power signed | Battery power (discharging positive) | Batterieleistung (Entladen positiv) | `sensor.battery_discharging_power_signed` | Battery power (`sensor.sh10rt_battery_power`) |
| Reserved SOC for backup (13100) | Battery reserved SoC for backup | Battery reserved SoC for backup | Reservierter Batterie-Ladezustand für Backup | `sensor.battery_reserved_soc_for_backup` | Battery reserved SoC for backup (`number.sh10rt_battery_reserved_soc_for_backup`) |
| EMS mode selection (13050) | EMS mode selection raw | EMS mode selection code | EMS-Modus Auswahl Code | `sensor.ems_mode_selection_raw` | EMS mode (`select.sh10rt_ems_mode`) |
| Feed-in Limitation Value (13074) | Export power limit | Feed-in limit | Einspeiselimit | `sensor.export_power_limit` | Feed-in limit (`number.sh10rt_feed_in_limit`) |
| Feed-in Limitation (13087) | Export power limit mode raw | Feed-in limit mode code | Einspeiselimit-Modus Code | `sensor.export_power_limit_mode_raw` | Feed-in limit mode (`switch.sh10rt_feed_in_limit_mode`) |
| Export power (13010) | Export power raw | Grid power (export positive) | Netzleistung (Einspeisung positiv) | `sensor.export_power_raw` | Export power (`sensor.sh10rt_export_power`) |
| Load ON/OFF mode (13011) | Load adjustment mode enable raw | Load control mode enable code | Laststeuerungsmodus Aktivierung Code | `sensor.load_adjustment_mode_enable_raw` | Load control (`switch.sh10rt_load_control`) |
| Load Control Mode (13002) | Load adjustment mode selection raw | Load control mode selection code | Laststeuerungsmodus Auswahl Code | `sensor.load_adjustment_mode_selection_raw` | Load control mode (`select.sh10rt_load_control_mode`) |
|  | Negative Load Power | Load power negative | Leistungsaufnahme Verbraucher negativ | `binary_sensor.negative_load_power` | Load power (`sensor.sh10rt_load_power`) |
|  | Negative Load Power (delay) | Load power negative (delayed) | Leistungsaufnahme Verbraucher negativ (verzögert) | `binary_sensor.negative_load_power_delay` | Load power (`sensor.sh10rt_load_power`) |
|  | Positive Load Power | Load power positive | Leistungsaufnahme Verbraucher positiv | `binary_sensor.positive_load_power` | Load power (`sensor.sh10rt_load_power`) |
|  | Positive Load Power (delay) | Load power positive (delayed) | Leistungsaufnahme Verbraucher positiv (verzögert) | `binary_sensor.positive_load_power_delay` | Load power (`sensor.sh10rt_load_power`) |
| *not in the datasheet* (31211) |  | PV generation cut code | PV-Erzeugung abgeschaltet Code | (not in the YAML) | PV generation cut (`binary_sensor.sh10rt_pv_generation_cut`) |
| PV power limitation (13018) |  | PV power limitation code | PV-Leistungsbegrenzung Code | (not in the YAML) | PV power limitation (`binary_sensor.sh10rt_pv_power_limitation`) |
| Running state (13000) | Running state raw | Running state code | Betriebszustand Code | `sensor.running_state_raw` | Running state (`sensor.sh10rt_running_state`) |
| *not in the datasheet* (31213) | APL shutdown at zero raw | Shutdown inverter when limited to 0 % power code | Abschalten bei Begrenzung auf 0 % Leistung Code | `sensor.apl_shutdown_at_zero_raw` | Shutdown inverter when limited to 0 % power (`binary_sensor.sh10rt_shutdown_inverter_when_limited_to_0_power`) |

## Not ported (3)

Entities of the YAML package that the integration does not create. Why, and
what replaces each, is in [integration_migration.md](integration_migration.md),
which also covers the package's scenes and automations: they are not entities
of the integration, and go when the file goes. [scenes.md](scenes.md) has the
modes that replace the seven scenes.

| Legacy entity id | Legacy name |
| --- | --- |
| `button.start_inverter` | Start inverter |
| `button.stop_inverter` | Stop inverter |
| `switch.sungrow_dashboard_enable_danger_mode` | Sungrow dashboard enable danger mode |
