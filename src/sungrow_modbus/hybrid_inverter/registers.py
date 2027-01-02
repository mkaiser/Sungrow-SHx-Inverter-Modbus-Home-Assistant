"""Sungrow inverter registers.

**Source, edited by hand**, and reviewed against Sungrow's document or a
measurement: no test holds a field's address, type, scale, word order or poll
interval to the YAML package, so a scale off by ten is caught by reading it.
A field that differs from the YAML says so -- `layout.COUNTS` for a string
length, `export_scale` for 13074's write scale -- never silently.
Other register knowledge lives beside it: the start/stop block in
`components.py` (the identity block is `sungrow_modbus/identity.py`),
decoded enumerations and derived values in `derived.py`,
the fault bits in `faults.py`; why some fields sit in components of their own
is recorded in `layout.py`.

Registers are declared by the number Sungrow's documentation and the YAML's
comments give them; `reg()` turns that into the protocol address, one below,
which is what goes on the wire. Sungrow sends 32-bit
values low word first, which the YAML spells `swap: word` and this spells
`word_order="little"`.

Each class is one poll interval in one register space, because a Component
reads a single space and the integration gives each interval its own
coordinator.

From github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant (MIT),
where `doc/architecture.md` records which document or measurement each
register comes from. Keep this line with any copy -- `doc/attribution.md`.
"""

from __future__ import annotations

from typing import Any

from modbus_connection.model import Component, gauge, int32, integer, uint32

from ..addresses import reg
from ..clock import SystemClock
from ..model import energy_counter, string
from . import ev_charger

#: Unavailable sentinels the YAML package does not declare, by field name.
#:
#: Declared here rather than on the field, so a sentinel the YAML lacks is a
#: stated difference rather than a silent one. Each is a value no real reading
#: can take.
#:
#: `battery_level`: a cluster slave without a battery, on SAPPHIRE-H
#: B001.V000.P023, answers 0xFFFF at 13023 beside battery voltage 0 (fwitten's,
#: 2026-10-29). Without the sentinel that decodes to 6553.5 %, which counts as
#: a value, so the probe granted BATTERY and the slave got a battery block.
#: A pack reads at most 1000 (100.0 %).
#:
#: `battery_capacity_high_precision`: the same slave answers 0xFFFF at 5639,
#: which decoded to 655.35 kWh and fed `battery_charge`. The largest pack in
#: the diagnoses reads 4055 (40.55 kWh). **0 is no reading either**: every
#: house with a pack reads non-zero (every SBR and SBH, and two BYD packs at
#: 1110 and 1020), and 0 comes only from inverters without one and from a
#: Pylontech Force H1 whose capacity the inverter does not report (mkaiser's
#: SH10RT on P020, every one of its seven diagnoses).
#: Read as 0 it showed a 0.0 kWh pack and three charge sensors at 0.0.
#:
#: `battery_power`: a second cluster slave, swo14's on SAPPHIRE-H
#: 01011.95.03, answers 0x7FFFFFFF at 5214 -- the specification's unavailable
#: value for an S32 -- which decoded to 2147483647 W, a battery sensor
#: reporting 2.1 GW on an inverter with no battery. `battery_power_unsigned`
#: beside it declares 65535 and was correctly unavailable, so the two
#: registers agree about absence and only this one said so.
#:   sh10rt-20-3p-sw14-anon-256171-battery-none-direct-lan.json
#: No real reading reaches it: the largest in the corpus is five figures.
#:
#: `active_power_limitation_raw` and its ratio: every SH-RS diagnosed, and the
#: SH-RT on 01011.95.03, answer 0xFFFF at 13089 and 13090 alike. Undeclared,
#: that granted ACTIVE_POWER_LIMIT and showed a limit of 6553.5 %.
#:
#: The meter's phase voltages and currents (undocumented): without a meter
#: the inverter answers 0xFFFF for the voltages and 0x7FFF for the currents,
#: the other way round than the YAML's two types have it. Undeclared, that was
#: -0.1 V, which granted METER_PHASE_MEASUREMENTS, and 327.67 A. Both words
#: are declared for both: no grid reads -0.1 V, no house 327.67 A.
#:
#: The backup phases' power: an SH-RS answers 0x7FFF for phases B and C
#: (icefest's SH6.0RS), shown as 32767 W.
#:
#: The battery's limits (33047, 33048, 5628, 5635, 5636): an SH5K-30 with a
#: battery answers 0xFFFF at all five (ScotchlineHome's, twice), which would
#: be limits of 655 kW, 6.5 MW and 65535 A.
#:
#: `grid_frequency`: the same SH5K-30 answers 0xFFFF at 5242 (#844), shown as
#: 655.35 Hz. Declared for every model: no grid runs there.
#:   sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-3.json
NAN_BEYOND_YAML: dict[str, int | tuple[int, ...]] = {
    "battery_level": 65535,
    "battery_capacity_high_precision": (0, 65535),
    "battery_power": 2147483647,
    "active_power_limitation_raw": 65535,
    "active_power_limitation_ratio_raw": 65535,
    "meter_phase_voltage": (32767, 65535),
    "meter_phase_current": (32767, 65535),
    "backup_phase_power": 32767,
    "battery_power_limit": 65535,
    "grid_frequency": 65535,
}


#: Fields an SH5K (`Family.K`) answers with all ones where it has no value, by
#: what the all-ones word decodes to. ScotchlineHome's SH5K-30 with a battery
#: and no meter answers 0xFFFF at 5214, at 5601-5608 and at 5631, in all three
#: of its diagnoses (#844): shown as -1 W of battery power, -1 W on the meter,
#: which granted `METER_DIRECT`, and -0.1 A. Only on that family, because
#: elsewhere -1 W is a reading (`capabilities.ALL_ONES`); read through
#: `SungrowInverter.field` as None, so the battery power falls back to 13022
#: and 13001. The SH5K-V13's zeros are readings and stay so.
#:   sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan.json
#:   sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-2.json
#:   sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-3.json
ALL_ONES_ON_K: dict[str, float] = {
    "battery_power": -1,
    "meter_active_power": -1,
    "meter_phase_a_active_power": -1,
    "meter_phase_b_active_power": -1,
    "meter_phase_c_active_power": -1,
    "battery_current": -0.1,
}


class InverterRealtimeInput(Component):
    """3 input fields, polled every 5s."""

    register_space = "input"

    running_state_raw = integer(reg(13000), signed=False)
    """Running state raw."""
    power_flow_status = integer(reg(13001), signed=False)
    """Power Flow Status."""
    load_power = int32(reg(13008), word_order="little", nan=2147483647, unit="W")
    """Load power.

    YAML package: read 0x7FFFFFFF while the meter was disconnected, and the
    totals derived from it were wrong for good (#692); hence nan.
    """


class InverterFastInput(Component):
    """23 input fields, polled every 10s."""

    register_space = "input"

    mppt1_voltage = gauge(reg(5011), 0.1, signed=False, unit="V")
    """MPPT1 voltage."""
    mppt1_current = gauge(reg(5012), 0.1, signed=False, unit="A")
    """MPPT1 current."""
    mppt2_voltage = gauge(reg(5013), 0.1, signed=False, unit="V")
    """MPPT2 voltage."""
    mppt2_current = gauge(reg(5014), 0.1, signed=False, unit="A")
    """MPPT2 current."""
    mppt3_voltage = gauge(reg(5015), 0.1, signed=False, nan=65535, unit="V")
    """MPPT3 voltage."""
    mppt3_current = gauge(reg(5016), 0.1, signed=False, nan=65535, unit="A")
    """MPPT3 current."""
    total_dc_power = uint32(reg(5017), word_order="little", unit="W")
    """Total DC power."""
    phase_a_voltage = gauge(reg(5019), 0.1, signed=False, unit="V")
    """Phase A voltage."""
    phase_b_voltage = gauge(reg(5020), 0.1, signed=False, unit="V")
    """Phase B voltage."""
    phase_c_voltage = gauge(reg(5021), 0.1, signed=False, unit="V")
    """Phase C voltage."""
    reactive_power = int32(reg(5033), word_order="little", unit="W")
    """Reactive power."""
    power_factor = gauge(reg(5035), 0.001, signed=True)
    """Power factor."""
    meter_active_power = int32(reg(5601), word_order="little", nan=2147483647, unit="W")
    """Meter active power.

    YAML package: read 0x7FFFFFFF while the meter was disconnected, and the
    totals derived from it were wrong for good (#692); hence nan.
    """
    meter_phase_a_active_power = int32(
        reg(5603), word_order="little", nan=2147483647, unit="W"
    )
    """Meter phase A active power."""
    meter_phase_b_active_power = int32(
        reg(5605), word_order="little", nan=2147483647, unit="W"
    )
    """Meter phase B active power."""
    meter_phase_c_active_power = int32(
        reg(5607), word_order="little", nan=2147483647, unit="W"
    )
    """Meter phase C active power."""
    export_power_raw = int32(reg(13010), word_order="little", nan=2147483647, unit="W")
    """Export power raw.

    YAML package: read 0x7FFFFFFF while the meter was disconnected, and the
    totals derived from it were wrong for good (#692); hence nan.
    """
    battery_voltage = gauge(reg(13020), 0.1, signed=False, unit="V")
    """Battery voltage."""
    battery_power_unsigned = gauge(reg(13022), 1, signed=False, nan=65535, unit="W")
    """Battery power, without a direction (V1.1.11: U16, W).

    Not an entity: `battery_power` (5214) is the signed one. Read so the
    inverter's self consumption has a battery term where 5214 is refused,
    signed by 13001's charging and discharging bits, as evcc does. Inside
    the 13010-13035 block already read, so it costs no request. Matched 5214
    at gerd's on the cable (3800 W both, same document). 65535 is what an
    inverter with no battery answers (fwitten's slave).
    """
    phase_a_current = gauge(reg(13031), 0.1, signed=True, unit="A")
    """Phase A current."""
    phase_b_current = gauge(reg(13032), 0.1, signed=True, unit="A")
    """Phase B current."""
    phase_c_current = gauge(reg(13033), 0.1, signed=True, unit="A")
    """Phase C current."""
    total_active_power = int32(reg(13034), word_order="little", unit="W")
    """Total active power."""


class InverterMppt4(Component):
    """2 input fields, polled every 10s.

    The fourth tracker, apart from the other three because one WiNet-S refuses
    it: in the fast component that cost the trackers, the phases, the grid
    power and the battery voltage too, and with that the battery
    (`layout.ISOLATE`). It was a request of its own before.
    """

    register_space = "input"

    mppt4_voltage = gauge(reg(5115), 0.1, signed=False, nan=65535, unit="V")
    """MPPT4 voltage."""
    mppt4_current = gauge(reg(5116), 0.1, signed=False, nan=65535, unit="A")
    """MPPT4 current."""


class InverterGridFrequency(Component):
    """1 input field, polled every 10s: apart for the reason `InverterMppt4` gives."""

    register_space = "input"

    grid_frequency = gauge(
        reg(5242), 0.01, signed=False, nan=NAN_BEYOND_YAML["grid_frequency"], unit="Hz"
    )
    """Grid frequency."""


class InverterBatteryCurrent(Component):
    """1 input field, polled every 10s: apart for the reason `InverterMppt4` gives."""

    register_space = "input"

    battery_current = gauge(reg(5631), 0.1, signed=True, unit="A")
    """Battery current."""


class InverterBackupAndMeterPhases(Component):
    """17 input fields, polled every 10s.

    The backup output (5720-5734) and the meter's phases (5741-5746), one
    27-register read, of its own because an SH5K-30 never answers it
    (`layout.ISOLATE`): in the fast component its silence emptied the
    trackers, the phases and the battery voltage too. No other machine
    measured fails it, and it was a request of its own before.
    """

    register_space = "input"

    backup_phase_a_current = gauge(reg(5720), 0.1, signed=True, nan=32767, unit="A")
    """Backup phase A current."""
    backup_phase_b_current = gauge(reg(5721), 0.1, signed=True, nan=32767, unit="A")
    """Backup phase B current."""
    backup_phase_c_current = gauge(reg(5722), 0.1, signed=True, nan=32767, unit="A")
    """Backup phase C current."""
    backup_phase_a_power = integer(
        reg(5723), signed=True, nan=NAN_BEYOND_YAML["backup_phase_power"], unit="W"
    )
    """Backup phase A power."""
    backup_phase_b_power = integer(
        reg(5724), signed=True, nan=NAN_BEYOND_YAML["backup_phase_power"], unit="W"
    )
    """Backup phase B power."""
    backup_phase_c_power = integer(
        reg(5725), signed=True, nan=NAN_BEYOND_YAML["backup_phase_power"], unit="W"
    )
    """Backup phase C power."""
    total_backup_power = int32(reg(5726), word_order="little", unit="W")
    """Total backup power."""
    backup_phase_a_voltage = gauge(reg(5731), 0.1, signed=False, nan=65535, unit="V")
    """Backup phase A voltage."""
    backup_phase_b_voltage = gauge(reg(5732), 0.1, signed=False, nan=65535, unit="V")
    """Backup phase B voltage."""
    backup_phase_c_voltage = gauge(reg(5733), 0.1, signed=False, nan=65535, unit="V")
    """Backup phase C voltage."""
    backup_frequency = gauge(reg(5734), 0.01, signed=False, nan=65535, unit="Hz")
    """Backup frequency."""
    meter_phase_a_voltage = gauge(
        reg(5741),
        0.1,
        signed=True,
        nan=NAN_BEYOND_YAML["meter_phase_voltage"],
        unit="V",
    )
    """Meter phase A voltage.

    YAML package: refused on every poll for many users (#655, #660, #678,
    #756), including over the LAN port of an SH10RT-20 on 95.14 (#756).
    Measured: answers over every cable with a meter, bar12's SH10RT-20 on 95.14
    included; through every WiNet-S it is refused alone and answers zero in a
    block. Gated by METER_PHASE_MEASUREMENTS.
    """
    meter_phase_b_voltage = gauge(
        reg(5742),
        0.1,
        signed=True,
        nan=NAN_BEYOND_YAML["meter_phase_voltage"],
        unit="V",
    )
    """Meter phase B voltage.

    YAML package: refused on every poll for many users (#655, #660, #678,
    #756), including over the LAN port of an SH10RT-20 on 95.14 (#756).
    Measured: answers over every cable with a meter, bar12's SH10RT-20 on 95.14
    included; through every WiNet-S it is refused alone and answers zero in a
    block. Gated by METER_PHASE_MEASUREMENTS.
    """
    meter_phase_c_voltage = gauge(
        reg(5743),
        0.1,
        signed=True,
        nan=NAN_BEYOND_YAML["meter_phase_voltage"],
        unit="V",
    )
    """Meter phase C voltage.

    YAML package: refused on every poll for many users (#655, #660, #678,
    #756), including over the LAN port of an SH10RT-20 on 95.14 (#756).
    Measured: answers over every cable with a meter, bar12's SH10RT-20 on 95.14
    included; through every WiNet-S it is refused alone and answers zero in a
    block. Gated by METER_PHASE_MEASUREMENTS.
    """
    meter_phase_a_current = gauge(
        reg(5744),
        0.01,
        signed=False,
        nan=NAN_BEYOND_YAML["meter_phase_current"],
        unit="A",
    )
    """Meter phase A current.

    YAML package: refused on every poll for many users (#655, #660, #678,
    #756), including over the LAN port of an SH10RT-20 on 95.14 (#756).
    Measured: answers over every cable with a meter, bar12's SH10RT-20 on 95.14
    included; through every WiNet-S it is refused alone and answers zero in a
    block. Gated by METER_PHASE_MEASUREMENTS.
    """
    meter_phase_b_current = gauge(
        reg(5745),
        0.01,
        signed=False,
        nan=NAN_BEYOND_YAML["meter_phase_current"],
        unit="A",
    )
    """Meter phase B current.

    YAML package: refused on every poll for many users (#655, #660, #678,
    #756), including over the LAN port of an SH10RT-20 on 95.14 (#756).
    Measured: answers over every cable with a meter, bar12's SH10RT-20 on 95.14
    included; through every WiNet-S it is refused alone and answers zero in a
    block. Gated by METER_PHASE_MEASUREMENTS.
    """
    meter_phase_c_current = gauge(
        reg(5746),
        0.01,
        signed=False,
        nan=NAN_BEYOND_YAML["meter_phase_current"],
        unit="A",
    )
    """Meter phase C current.

    YAML package: refused on every poll for many users (#655, #660, #678,
    #756), including over the LAN port of an SH10RT-20 on 95.14 (#756).
    Measured: answers over every cable with a meter, bar12's SH10RT-20 on 95.14
    included; through every WiNet-S it is refused alone and answers zero in a
    block. Gated by METER_PHASE_MEASUREMENTS.
    """


class InverterBatteryPower(Component):
    """1 input field, polled every 10s.

    Battery power at register 5214, which one measured firmware refuses on
    the inverter's own LAN port while serving it through a WiNet-S.
    """

    register_space = "input"

    battery_power = int32(reg(5214), word_order="little", nan=2147483647, unit="W")
    """Battery power.

    YAML package: refused on an SH8.0RS through a WiNet-S (#655), reported.
    Measured refused over gerd's cable, so read on its own.

    0x7FFFFFFF is what a cluster slave with no battery answers (swo14's, on
    01011.95.03), which the YAML does not declare -- see `NAN_BEYOND_YAML`.
    """


class InverterMeterChannel2(Component):
    """4 input fields, polled every 10s.

    A second metering channel, which most installations do not have and
    some firmware answers by closing the connection.
    """

    register_space = "input"

    meter_channel_2_total_active_power = int32(
        reg(13200), word_order="little", nan=2147483647, unit="W"
    )
    """Meter channel 2 total active power."""
    meter_channel_2_phase_a_active_power = int32(
        reg(13202), word_order="little", nan=2147483647, unit="W"
    )
    """Meter channel 2 phase A active power."""
    meter_channel_2_phase_b_active_power = int32(
        reg(13204), word_order="little", nan=2147483647, unit="W"
    )
    """Meter channel 2 phase B active power."""
    meter_channel_2_phase_c_active_power = int32(
        reg(13206), word_order="little", nan=2147483647, unit="W"
    )
    """Meter channel 2 phase C active power."""


class InverterFaults(Component):
    """15 input fields, polled every 10s: the fault and alarm words.

    Fifteen U32 bit fields from Appendix 4. Read as numbers here and decoded
    by `faults.active`, which knows which bits are named. Answered on every
    inverter diagnosed, over a cable and through a dongle alike.
    """

    register_space = "input"

    inverter_alarm = uint32(reg(13050), word_order="little", nan=0xFFFFFFFF)
    """Inverter alarm: alarm flags, named in `faults.FAULT_WORDS`."""
    grid_side_fault = uint32(reg(13052), word_order="little", nan=0xFFFFFFFF)
    """Grid-side fault: fault flags, named in `faults.FAULT_WORDS`."""
    system_fault_1 = uint32(reg(13054), word_order="little", nan=0xFFFFFFFF)
    """System fault 1: fault flags, named in `faults.FAULT_WORDS`."""
    system_fault_2 = uint32(reg(13056), word_order="little", nan=0xFFFFFFFF)
    """System fault 2: fault flags, named in `faults.FAULT_WORDS`."""
    dc_side_fault = uint32(reg(13058), word_order="little", nan=0xFFFFFFFF)
    """DC-side fault: fault flags, named in `faults.FAULT_WORDS`."""
    permanent_fault = uint32(reg(13060), word_order="little", nan=0xFFFFFFFF)
    """Permanent fault: fault flags, named in `faults.FAULT_WORDS`."""
    bdc_side_fault = uint32(reg(13062), word_order="little", nan=0xFFFFFFFF)
    """BDC-side fault: fault flags, named in `faults.FAULT_WORDS`."""
    bdc_side_permanent_fault = uint32(reg(13064), word_order="little", nan=0xFFFFFFFF)
    """BDC-side permanent fault: fault flags, named in `faults.FAULT_WORDS`."""
    battery_fault = uint32(reg(13066), word_order="little", nan=0xFFFFFFFF)
    """Battery fault: fault flags, named in `faults.FAULT_WORDS`."""
    battery_alarm = uint32(reg(13068), word_order="little", nan=0xFFFFFFFF)
    """Battery alarm: alarm flags, named in `faults.FAULT_WORDS`."""
    bms_alarm = uint32(reg(13070), word_order="little", nan=0xFFFFFFFF)
    """BMS alarm: alarm flags, named in `faults.FAULT_WORDS`."""
    bms_protection = uint32(reg(13072), word_order="little", nan=0xFFFFFFFF)
    """BMS protection: fault flags, named in `faults.FAULT_WORDS`."""
    bms_fault_1 = uint32(reg(13074), word_order="little", nan=0xFFFFFFFF)
    """BMS fault 1: fault flags, named in `faults.FAULT_WORDS`."""
    bms_fault_2 = uint32(reg(13076), word_order="little", nan=0xFFFFFFFF)
    """BMS fault 2: fault flags, named in `faults.FAULT_WORDS`."""
    bms_alarm_2 = uint32(reg(13078), word_order="little", nan=0xFFFFFFFF)
    """BMS alarm 2: alarm flags, named in `faults.FAULT_WORDS`."""


class InverterFastHolding(Component):
    """17 holding fields, polled every 10s."""

    register_space = "holding"

    load_adjustment_mode_selection_raw = integer(
        reg(13002), signed=False, writable=True
    )
    """Load adjustment mode selection raw."""
    load_adjustment_mode_enable_raw = integer(reg(13011), signed=False, writable=True)
    """Load adjustment mode enable raw."""
    forced_startup_under_low_soc_raw = integer(
        reg(13017), signed=False, nan=65535, writable=True
    )
    """Forced startup under low SoC raw.

    A switch, watched on P023: 0xAA wakes an inverter in low-SoC standby and
    keeps it running, 0x55 returns it to standby, and each reads back as
    written. Every other word is refused with 0x04, so the factory 0 cannot
    be written back. Written only by the *Low-SoC standby* switch, which is
    on for 0x55 and the factory 0 and off for 0xAA, where
    `Capability.FORCED_STARTUP_CONTROL` is granted.
    """
    pv_power_limitation_raw = integer(reg(13018), signed=False, nan=65535)
    """PV power limitation raw."""
    ems_mode_selection_raw = integer(reg(13050), signed=False, writable=True)
    """EMS mode selection raw.

    YAML package: External EMS (3) reverts to self-consumption within about 20
    s, for want of a heartbeat Sungrow does not document (#721).
    """
    battery_forced_charge_discharge_cmd_raw = integer(
        reg(13051), signed=False, writable=True
    )
    """Battery forced charge discharge cmd raw."""
    battery_forced_charge_discharge_power = integer(
        reg(13052), signed=False, unit="W", writable=True
    )
    """Battery forced charge discharge power."""
    battery_max_soc = gauge(reg(13058), 0.1, signed=False, unit="%", writable=True)
    """Battery max SoC."""
    battery_min_soc = gauge(reg(13059), 0.1, signed=False, unit="%", writable=True)
    """Battery min SoC."""
    export_power_limit = integer(reg(13074), signed=False, unit="W", writable=True)
    """Export power limit, in watts as it reads.

    **Not written through this field**: SH-RT B001 firmware multiplies a
    written word by ten before storing it and other firmware stores it as
    handed, so the integration and the capability test write the raw word at
    the factor `export_scale` measured on the device. This field's own write
    sends the watts as handed.

    YAML package: off by ten in one direction or the other since 2026-02 -- a
    divide by ten added for SHxRS and reverted (#666, #677), added for SHxRT
    and removed (#707), then 700 setting 7000 W on SH10RT-20 95.14 (#734,
    #763).
    """
    backup_mode_raw = integer(reg(13075), signed=False, writable=True)
    """Backup mode raw."""
    ems_heartbeat = integer(reg(13080), signed=False, unit="s", writable=True)
    """External EMS heartbeat: the seconds left before External EMS falls back.

    V1.1.17 only: "External EMS heartbeat, 0-1000 s, default 20 s". Measured
    on the maintainer's SH10RT (P020), 2026-12-08: entering EMS mode 3 starts
    it at 20, a written word restarts it from that word, it counts down once
    a second, and at 0 the inverter sets 13050 back to 0 itself. In any other
    mode it reads 0 and does not hold a word written to it
    (.wiki/raw/mkaiser-ems-heartbeat-2026-12-08.md). Written by the
    integration only where `Capability.EMS_HEARTBEAT_CONTROL` is granted.
    """
    export_power_limit_mode_raw = integer(reg(13087), signed=False, writable=True)
    """Export power limit mode raw.

    YAML package: switching limitation off did not stick on an SH8.0RT 95.13
    while a direct write did (#746). Confirm by reading it back.
    """
    feed_in_limitation_ratio = gauge(reg(13088), 0.1, signed=False, nan=65535, unit="%")
    """Feed-in limitation ratio.

    YAML package: not read (#768). Overrides 13074 when both are set, and an
    installer may have set it (60 % seen), which makes a limit in watts look
    like it does nothing (#763, #768).
    """
    active_power_limitation_raw = integer(
        reg(13089), signed=False, nan=NAN_BEYOND_YAML["active_power_limitation_raw"]
    )
    """Active power limitation raw."""
    active_power_limitation_ratio_raw = gauge(
        reg(13090),
        0.1,
        signed=False,
        nan=NAN_BEYOND_YAML["active_power_limitation_ratio_raw"],
        unit="%",
    )
    """Active power limitation ratio raw."""
    battery_reserved_soc_for_backup = integer(
        reg(13100), signed=False, unit="%", writable=True
    )
    """Battery reserved SoC for backup."""


class InverterBatteryPowerLimits(Component):
    """2 holding fields, polled every 10s.

    The battery's maximum charge and discharge power. Apart from the other
    settings because an SH5K-V13 without a battery never answers them, which
    took the EMS mode and the feed-in limit with them (`layout.ISOLATE`).
    """

    register_space = "holding"

    battery_max_charge_power = gauge(
        reg(33047),
        10,
        signed=False,
        nan=NAN_BEYOND_YAML["battery_power_limit"],
        unit="W",
        writable=True,
    )
    """Battery max charge power.

    YAML package: an SH10RS refuses more than 10600 W with exception 0x04 while
    its BDC rated power (5628) reads 0 (#705); a wallbox managing the battery
    can overwrite it (#654).
    """
    battery_max_discharge_power = gauge(
        reg(33048),
        10,
        signed=False,
        nan=NAN_BEYOND_YAML["battery_power_limit"],
        unit="W",
        writable=True,
    )
    """Battery max discharge power.

    YAML package: an SH10RS refuses more than 10600 W with exception 0x04 while
    its BDC rated power (5628) reads 0 (#705); a wallbox managing the battery
    can overwrite it (#654).
    """


class InverterBatteryStartPower(Component):
    """2 holding fields, polled every 10s.

    The power the battery starts to charge and to discharge at, apart from the
    other settings for the reason `InverterBatteryPowerLimits` gives.
    """

    register_space = "holding"

    battery_charging_start_power = gauge(
        reg(33149), 10, signed=False, nan=65535, unit="W", writable=True
    )
    """Battery charging start power.

    YAML package: 0xFFFF on SHxRS and SHxT, shown as 655350 W, and never takes
    a write (#654, #743). Gated by BATTERY_START_POWER.
    """
    battery_discharging_start_power = gauge(
        reg(33150), 10, signed=False, nan=65535, unit="W", writable=True
    )
    """Battery discharging start power.

    YAML package: 0xFFFF on SHxRS and SHxT, shown as 655350 W, and never takes
    a write (#654, #743). Gated by BATTERY_START_POWER.
    """


class InverterAplShutdownAtZero(Component):
    """1 holding field, polled every 10s.

    The active-power-limit shutdown flag at register 31213, refused by one
    measured firmware on the inverter's own LAN port. Not in Sungrow's
    protocol document: found by watching what iSolarCloud writes, in issue
    #554 ("Shutdown at active power limit ratio of 0%"). On (`0xAA`), a limit
    ratio of 0 % stops the inverter instead of holding it at 0 W. The diagnoses
    read `0x55` on most inverters and `0xAA` on some SH-RS and SH-T, so it is a
    configured value; nobody here has written it.
    """

    register_space = "holding"

    apl_shutdown_at_zero_raw = integer(reg(31213), signed=False)
    """APL shutdown at zero raw."""


class InverterPvGenerationCut(Component):
    """1 holding field, polled every 60s.

    Register 31211, which stops PV generation: `0xAA` cut, `0x55` allowed.
    **Not in Sungrow's protocol document.** theunknown86 found it in #554 by
    watching what iSolarCloud writes, and the owner of an SH10RT confirmed
    both values by their effect (#738). Whether it exists depends on the
    firmware, not the model: every committed diagnosis on
    `SAPPHIRE-H_B001.V000.P020` or `01011.95.03` reads 0xFFFF, every one on
    P022, P023 and `PEARL-H_B000.V000.P071` reads 0x55. Its own component
    because nothing else is near it, and so that an inverter without it costs
    one refused read rather than a pooled block.
    """

    register_space = "holding"

    pv_generation_cut_raw = integer(reg(31211), signed=False, nan=65535, writable=True)
    """PV generation cut raw."""


class InverterGlobalMppScan(Component):
    """1 holding field, polled every 600s.

    Register 30230, which starts one global MPP scan: `0xAA` starts it, and
    the inverter writes `0x55` back by itself. **Not in Sungrow's protocol
    document** (V1.1.2 to V1.1.17); owners found it by what iSolarCloud
    writes (discussion #261, #819). Watched on the maintainer's SH10RT on
    P020: both trackers swept their voltage within 1.6 s of the write, and
    the register read 0x55 again by the next read. Polled only so that
    `Capability.GLOBAL_MPP_SCAN` can be probed: it holds no state worth
    showing. Its own component, as 31211 is, so a firmware without it costs
    one refused read.
    """

    register_space = "holding"

    global_mpp_scan_raw = integer(reg(30230), signed=False, nan=65535, writable=True)
    """Global MPP scan raw."""


class InverterSiteImportLimit(Component):
    """1 holding field, polled every 60s.

    Register 32998, the site import power limit iSolarCloud offers: a cap on
    grid import in 0.01 kW. **Not in Sungrow's protocol document.** Owners
    found it (discussion #546); on an SH10RS it holds a meter-measured cap
    and refuses a word above 5000, and on an SH10RT on P020 a watched write
    held import under a forced charge by cutting the charge, and refused 0
    and 5001. Its own component, as 31211 is, so a firmware without it costs
    one refused read. Writable, and written by the integration only where
    `Capability.SITE_IMPORT_LIMIT_CONTROL` is granted per watched firmware.
    """

    register_space = "holding"

    site_import_power_limit = gauge(
        reg(32998), 0.01, signed=False, nan=65535, unit="kW", writable=True
    )
    """Site import power limit."""


class InverterClusterMode(Component):
    """2 holding fields, polled every 600s.

    Register 33500: 0xAA on both members of a master/slave cluster, 0x55 on a
    lone inverter. **Not in Sungrow's protocol document**; read alike over a
    cable and through a WiNet-S (wiki: register-33500). 33501 is the role, and
    means nothing on a lone inverter, which answers 160 as a master does. Its
    own component, as 31211 is, so a firmware without it costs one refused read.
    """

    register_space = "holding"

    cluster_mode_raw = integer(reg(33500), signed=False, nan=65535)
    """Cluster mode raw: 0xAA cluster member, 0x55 lone inverter."""
    cluster_role_raw = integer(reg(33501), signed=False, nan=65535)
    """Cluster role raw: 160 master, 161-164 slave 1-4."""


class InverterForcedCharging(Component):
    """13 holding fields, polled every 60s.

    The forced-charging schedule, registers 33208-33219 in V1.1.16: on or off,
    weekdays or every day, and two windows of a start and an end time with a
    target state of charge each. "MG5-12RL and SH3-10RL are not supported.
    SH50~125CX are not supported." Its own component, as 31211 is, so an
    inverter without it costs one refused read rather than a pooled block.

    Each time is two registers, an hour (0-23) and a minute (0-59); the
    integration shows each pair as one `time` entity. V1.1.16's appendix
    table shifts these names against their registers by one; the main table,
    used here, is the one that agrees with what an SH10RT answers (#785).

    Read from 33207, one register early: a WiNet-S answers a read by its
    first register, and one starting at 33208 or later got the dongle's own
    stale copy at bar12, zeros for a window the inverter held (wiki:
    dongle-read-framing-2026-12-19). Every diagnosis that answers 33208
    answers 33207.
    """

    register_space = "holding"

    forced_charging_block_start = integer(reg(33207), signed=False, nan=65535)
    """Undocumented, 65535 wherever read; here only to start the read early."""
    forced_charging_raw = integer(reg(33208), signed=False, nan=65535, writable=True)
    """Forced charging raw: 0xAA enabled, 0x55 disabled."""
    forced_charging_days_raw = integer(
        reg(33209), signed=False, nan=65535, writable=True
    )
    """Forced charging valid time: 0 weekdays, 1 every day."""
    forced_charging_start_1_hour = integer(
        reg(33210), signed=False, nan=65535, writable=True
    )
    """Forced charging start time 1, hour."""
    forced_charging_start_1_minute = integer(
        reg(33211), signed=False, nan=65535, writable=True
    )
    """Forced charging start time 1, minute."""
    forced_charging_end_1_hour = integer(
        reg(33212), signed=False, nan=65535, writable=True
    )
    """Forced charging end time 1, hour."""
    forced_charging_end_1_minute = integer(
        reg(33213), signed=False, nan=65535, writable=True
    )
    """Forced charging end time 1, minute."""
    forced_charging_target_soc_1 = integer(
        reg(33214), signed=False, nan=65535, unit="%", writable=True
    )
    """Forced charging target SoC 1."""
    forced_charging_start_2_hour = integer(
        reg(33215), signed=False, nan=65535, writable=True
    )
    """Forced charging start time 2, hour."""
    forced_charging_start_2_minute = integer(
        reg(33216), signed=False, nan=65535, writable=True
    )
    """Forced charging start time 2, minute."""
    forced_charging_end_2_hour = integer(
        reg(33217), signed=False, nan=65535, writable=True
    )
    """Forced charging end time 2, hour."""
    forced_charging_end_2_minute = integer(
        reg(33218), signed=False, nan=65535, writable=True
    )
    """Forced charging end time 2, minute."""
    forced_charging_target_soc_2 = integer(
        reg(33219), signed=False, nan=65535, unit="%", writable=True
    )
    """Forced charging target SoC 2."""


class InverterDischargeWeekday(Component):
    """8 holding fields, polled every 60s.

    The weekday discharge schedule, registers 33151-33158: two windows of a
    start and an end time, each time an hour and a minute. **Not in Sungrow's
    protocol document.** Korsberg has used them for years (#785), and two
    houses on P023 answer the same layout over the cable, with hours 0-24 --
    24:00 is the end of the day. Its own component, apart from the weekend
    block, so the twenty unknown registers between them are never read.

    **Writable, and only where a write was watched**: moving every window
    away from now stopped a discharge and the restore brought it back, on
    the firmware `capabilities.CONFIRMED_ON_FIRMWARE` lists for
    `Capability.DISCHARGE_SCHEDULE_CONTROL`. The
    entities are gated on that capability, not on these fields answering.

    **Hour 24 is why the end of a window is not a `time` entity alone.** A
    Home Assistant `time` holds 00:00 to 23:59, and nearly every house reads
    `00:00` to `24:00` (two SH-T houses read `23:59`), so each window carries
    an "all day" switch that writes hour 24 beside the two times. iSolarCloud
    writes its one discharge window into both this block and the weekend
    one, and zeroes window 2 (an SH15T on P067).
    """

    register_space = "holding"

    weekday_discharge_start_1_hour = integer(
        reg(33151), signed=False, nan=65535, writable=True
    )
    """Weekday discharge start time 1, hour."""
    weekday_discharge_start_1_minute = integer(
        reg(33152), signed=False, nan=65535, writable=True
    )
    """Weekday discharge start time 1, minute."""
    weekday_discharge_end_1_hour = integer(
        reg(33153), signed=False, nan=65535, writable=True
    )
    """Weekday discharge end time 1, hour."""
    weekday_discharge_end_1_minute = integer(
        reg(33154), signed=False, nan=65535, writable=True
    )
    """Weekday discharge end time 1, minute."""
    weekday_discharge_start_2_hour = integer(
        reg(33155), signed=False, nan=65535, writable=True
    )
    """Weekday discharge start time 2, hour."""
    weekday_discharge_start_2_minute = integer(
        reg(33156), signed=False, nan=65535, writable=True
    )
    """Weekday discharge start time 2, minute."""
    weekday_discharge_end_2_hour = integer(
        reg(33157), signed=False, nan=65535, writable=True
    )
    """Weekday discharge end time 2, hour."""
    weekday_discharge_end_2_minute = integer(
        reg(33158), signed=False, nan=65535, writable=True
    )
    """Weekday discharge end time 2, minute."""


class InverterDischargeWeekend(Component):
    """9 holding fields, polled every 60s.

    The weekend discharge schedule, registers 33179-33187: an enable flag
    (`0xAA` on, `0x55` off) and two windows laid out as on weekdays. Not in
    Sungrow's protocol document either; see `InverterDischargeWeekday`, which
    carries why these are writable and what hour 24 costs.
    """

    register_space = "holding"

    weekend_discharge_raw = integer(reg(33179), signed=False, nan=65535, writable=True)
    """Weekend discharge raw: 0xAA enabled, 0x55 disabled."""
    weekend_discharge_start_1_hour = integer(
        reg(33180), signed=False, nan=65535, writable=True
    )
    """Weekend discharge start time 1, hour."""
    weekend_discharge_start_1_minute = integer(
        reg(33181), signed=False, nan=65535, writable=True
    )
    """Weekend discharge start time 1, minute."""
    weekend_discharge_end_1_hour = integer(
        reg(33182), signed=False, nan=65535, writable=True
    )
    """Weekend discharge end time 1, hour."""
    weekend_discharge_end_1_minute = integer(
        reg(33183), signed=False, nan=65535, writable=True
    )
    """Weekend discharge end time 1, minute."""
    weekend_discharge_start_2_hour = integer(
        reg(33184), signed=False, nan=65535, writable=True
    )
    """Weekend discharge start time 2, hour."""
    weekend_discharge_start_2_minute = integer(
        reg(33185), signed=False, nan=65535, writable=True
    )
    """Weekend discharge start time 2, minute."""
    weekend_discharge_end_2_hour = integer(
        reg(33186), signed=False, nan=65535, writable=True
    )
    """Weekend discharge end time 2, hour."""
    weekend_discharge_end_2_minute = integer(
        reg(33187), signed=False, nan=65535, writable=True
    )
    """Weekend discharge end time 2, minute."""


class InverterMediumInput(Component):
    """4 input fields, polled every 60s."""

    register_space = "input"

    inverter_temperature = gauge(reg(5008), 0.1, signed=True, unit="°C")
    """Inverter temperature."""
    battery_level = gauge(
        reg(13023), 0.1, signed=False, nan=NAN_BEYOND_YAML["battery_level"], unit="%"
    )
    """Battery level."""
    battery_state_of_health = gauge(reg(13024), 0.1, signed=False, unit="%")
    """Battery state of health."""
    battery_temperature = gauge(reg(13025), 0.1, signed=True, unit="°C")
    """Battery temperature."""


class InverterEnergyInput(Component):
    """17 input fields, polled every 60s: the energy counters, 13002-13046.

    On the medium tier together, though import and export are the two an owner
    watches: consumption is computed from all of them, and counters read ten
    minutes apart would make it fall and rise. They are one pooled read
    either way. Not part of `medium_input`, so that a register refused here
    does not cost the battery level (`diagnosis.async_read_field_by_field`).
    """

    register_space = "input"

    daily_pv_generation = gauge(reg(13002), 0.1, signed=False, unit="kWh")
    """Daily PV generation."""
    total_pv_generation = energy_counter(
        reg(13003), scale=0.1, word_order="little", unit="kWh"
    )
    """Total PV generation."""
    daily_exported_energy_from_pv = gauge(reg(13005), 0.1, signed=False, unit="kWh")
    """Daily exported energy from PV."""
    total_exported_energy_from_pv = energy_counter(
        reg(13006), scale=0.1, word_order="little", unit="kWh"
    )
    """Total exported energy from PV."""
    daily_battery_charge_from_pv = gauge(reg(13012), 0.1, signed=False, unit="kWh")
    """Daily battery charge from PV."""
    total_battery_charge_from_pv = energy_counter(
        reg(13013), scale=0.1, word_order="little", unit="kWh"
    )
    """Total battery charge from PV."""
    daily_direct_energy_consumption = gauge(reg(13017), 0.1, signed=False, unit="kWh")
    """Daily direct energy consumption."""
    total_direct_energy_consumption = energy_counter(
        reg(13018), scale=0.1, word_order="little", unit="kWh"
    )
    """Total direct energy consumption."""
    daily_battery_discharge = gauge(reg(13026), 0.1, signed=False, unit="kWh")
    """Daily battery discharge."""
    total_battery_discharge = energy_counter(
        reg(13027), scale=0.1, word_order="little", unit="kWh"
    )
    """Total battery discharge."""
    self_consumption_of_today = gauge(
        reg(13029), 0.1, signed=False, nan=65535, unit="%"
    )
    """Self-consumption of today."""
    daily_imported_energy = gauge(reg(13036), 0.1, signed=False, unit="kWh")
    """Daily imported energy."""
    total_imported_energy = energy_counter(
        reg(13037), scale=0.1, word_order="little", unit="kWh"
    )
    """Total imported energy."""
    daily_battery_charge = gauge(reg(13040), 0.1, signed=False, unit="kWh")
    """Daily battery charge."""
    total_battery_charge = energy_counter(
        reg(13041), scale=0.1, word_order="little", unit="kWh"
    )
    """Total battery charge."""
    daily_exported_energy = gauge(reg(13045), 0.1, signed=False, unit="kWh")
    """Daily exported energy."""
    total_exported_energy = energy_counter(
        reg(13046), scale=0.1, word_order="little", unit="kWh"
    )
    """Total exported energy."""


class InverterSlowestInput(Component):
    """16 input fields, polled every 600s."""

    register_space = "input"

    sungrow_version_1 = string(reg(2582), 11)
    """Sungrow Version 1."""
    sungrow_version_2 = string(reg(2597), 11)
    """Sungrow Version 2.

    YAML package: refused on SHxRS and through some WiNet-S (#654, #674, #678).
    Reported, not measured: every diagnosis so far reads it.
    """
    sungrow_protocol_version = uint32(reg(4952), word_order="little")
    """Sungrow Protocol Version."""
    sungrow_arm_software = string(reg(4954), 15)
    """Sungrow Arm Software."""
    sungrow_dsp_software = string(reg(4969), 15)
    """Sungrow DSP Software."""
    sungrow_inverter_serial = string(reg(4990), 10)
    """Sungrow inverter serial."""
    sungrow_device_type_code = integer(reg(5000), signed=False)
    """Sungrow device type code."""
    inverter_rated_output = gauge(reg(5001), 100, signed=False, unit="W")
    """Inverter rated output."""
    daily_pv_generation_battery_discharge = gauge(
        reg(5003), 0.1, signed=False, unit="kWh"
    )
    """Daily PV generation & battery discharge."""
    total_pv_generation_battery_discharge = energy_counter(
        reg(5004), scale=0.1, word_order="little", unit="kWh"
    )
    """Total PV generation & battery discharge."""
    export_power_limit_min = gauge(reg(5622), 10, signed=False, nan=65535, unit="W")
    """Export power limit min."""
    export_power_limit_max = gauge(reg(5623), 10, signed=False, nan=65535, unit="W")
    """Export power limit max."""
    bdc_rated_power = gauge(
        reg(5628),
        100,
        signed=False,
        nan=NAN_BEYOND_YAML["battery_power_limit"],
        unit="W",
    )
    """BDC rated power."""
    bms_max_charging_current = integer(
        reg(5635), signed=False, nan=NAN_BEYOND_YAML["battery_power_limit"], unit="A"
    )
    """BMS max. charging current."""
    bms_max_discharging_current = integer(
        reg(5636), signed=False, nan=NAN_BEYOND_YAML["battery_power_limit"], unit="A"
    )
    """BMS max. discharging current."""
    battery_capacity_high_precision = gauge(
        reg(5639),
        0.01,
        signed=False,
        nan=NAN_BEYOND_YAML["battery_capacity_high_precision"],
        unit="kWh",
    )
    """Battery capacity high precision."""


class InverterBatteryFirmware(Component):
    """1 input field, polled every 600s.

    The battery firmware string, which the YAML package documents as being
    for Sungrow batteries only.
    """

    register_space = "input"

    sungrow_version_4_sungrow_battery = string(reg(2629), 15)
    """Sungrow Version 4 (Sungrow Battery).

    YAML package: refused on SHxRS (#674, #678). Measured: refused through
    every WiNet-S, read over every cable.
    """


class InverterFirmwareBlockBattery(Component):
    """1 input field, polled every 600s.

    The battery firmware string at register 13280, which some firmware
    answers by closing the connection.
    """

    register_space = "input"

    battery_firmware_version = string(reg(13280), 15)
    """Battery Firmware Version.

    YAML package: timed out on old firmware (51.0x reported, #660, #673) and on
    SHxRS, and the retries slowed every other sensor to a five minute cadence
    (#664) and HA's start-up (#742). Measured: closes the connection on some
    firmware, which does not read it at all (capabilities.ABSENT_ON_FIRMWARE).
    """


class InverterFirmwareBlockCommunicationModule(Component):
    """1 input field, polled every 600s.

    The communication module's firmware string at register 13265, read on
    its own because some firmware answers it by closing the connection. It
    names the module *fitted*, not the one in the path, so it says nothing
    about the transport.
    """

    register_space = "input"

    communication_module_firmware_version = string(reg(13265), 15)
    """Communication Module Firmware Version.

    YAML package: timed out on old firmware (51.0x reported, #660, #673) and on
    SHxRS, and the retries slowed every other sensor to a five minute cadence
    (#664) and HA's start-up (#742). Measured: closes the connection on some
    firmware, which does not read it at all (capabilities.ABSENT_ON_FIRMWARE).
    """


class InverterFirmwareBlockInverter(Component):
    """1 input field, polled every 600s.

    The inverter firmware string at register 13250, which some firmware
    answers by closing the connection.
    """

    register_space = "input"

    inverter_firmware_version = string(reg(13250), 15)
    """Inverter Firmware Version.

    YAML package: timed out on old firmware (51.0x reported, #660, #673) and on
    SHxRS, and the retries slowed every other sensor to a five minute cadence
    (#664) and HA's start-up (#742). Measured: closes the connection on some
    firmware, which does not read it at all (capabilities.ABSENT_ON_FIRMWARE).
    """


class InverterSubControllerFirmware(Component):
    """1 input field, polled every 600s.

    The sub-controller firmware string, which some firmware versions do not
    publish at all.
    """

    register_space = "input"

    sungrow_version_3 = string(reg(2613), 15)
    """Sungrow Version 3.

    YAML package: refused on SHxRS (#674, #678). Measured: refused through
    every WiNet-S, read over every cable.
    """


#: The first year the yearly history registers hold, and how many they hold.
#: V1.1.16 gives twenty U32 slots and says "valid for 15 years"; which year
#: the first is, it does not say. peter-sm's dump (2026-10-31) settles it: the
#: slot at 6272 holds exactly the sum of 2026's monthly values, so 6250 is
#: 2015, and the five slots after 2029 read 0xFFFF.
HISTORY_FIRST_YEAR = 2015
HISTORY_YEARS = 15


def _energy_history(
    name: str, doc: str, quantity: str, monthly: int, yearly: int
) -> type[Component]:
    """Return one quantity's history: twelve months, then fifteen years.

    V1.1.16, "Applicable types: SH5.0-10.0RT", and "WiNet-S/S2 and Logger is
    not supported" -- measured: refused through every dongle, answered whole
    over the cable. The months are this calendar year's; the inverter clears
    them at the new year (peter-sm reads 0 for November and December while
    the year before holds 8541.9 kWh). Each month is U16 and each year U32,
    low word first, both 0.1 kWh.

    `monthly` and `yearly` are register numbers, as `reg()` takes them.
    Built rather than written out because the three quantities differ only
    in their addresses, and twenty-seven hand-typed fields each is where an
    address typo would hide.
    """
    fields: dict[str, Any] = {
        f"{quantity}_month_{month:02d}": gauge(
            reg(monthly + month - 1), 0.1, signed=False, nan=65535, unit="kWh"
        )
        for month in range(1, 13)
    }
    fields |= {
        f"{quantity}_year_{HISTORY_FIRST_YEAR + i}": energy_counter(
            reg(yearly + 2 * i),
            scale=0.1,
            word_order="little",
            nan=0xFFFFFFFF,
            unit="kWh",
        )
        for i in range(HISTORY_YEARS)
    }
    namespace = {"__doc__": doc, "register_space": "input", **fields}
    return type(name, (Component,), namespace)


InverterPvGenerationHistory = _energy_history(
    "InverterPvGenerationHistory",
    "PV generation per month (6227-6238) and per year (6250-6279).",
    "pv_generation",
    6227,
    6250,
)
InverterDirectConsumptionHistory = _energy_history(
    "InverterDirectConsumptionHistory",
    "Direct consumption from PV per month (6417-6428) and per year (6429-6458).",
    "direct_consumption",
    6417,
    6429,
)
InverterExportFromPvHistory = _energy_history(
    "InverterExportFromPvHistory",
    "Export from PV per month (6596-6607) and per year (6608-6637).",
    "export_from_pv",
    6596,
    6608,
)


#: Attribute name on the device to the Component it holds.
COMPONENTS: dict[str, type[Component]] = {
    "realtime_input": InverterRealtimeInput,
    "fast_input": InverterFastInput,
    "mppt4": InverterMppt4,
    "grid_frequency": InverterGridFrequency,
    "battery_current": InverterBatteryCurrent,
    "backup_and_meter_phases": InverterBackupAndMeterPhases,
    "battery_power": InverterBatteryPower,
    "meter_channel_2": InverterMeterChannel2,
    "faults": InverterFaults,
    "fast_holding": InverterFastHolding,
    "battery_power_limits": InverterBatteryPowerLimits,
    "battery_start_power": InverterBatteryStartPower,
    "apl_shutdown_at_zero": InverterAplShutdownAtZero,
    "medium_input": InverterMediumInput,
    "energy_input": InverterEnergyInput,
    "pv_generation_cut": InverterPvGenerationCut,
    "forced_charging": InverterForcedCharging,
    "site_import_limit": InverterSiteImportLimit,
    "global_mpp_scan": InverterGlobalMppScan,
    # The wallbox the inverter manages: its own module, with its evidence.
    "ev_charger": ev_charger.EvChargerControl,
    "discharge_weekday": InverterDischargeWeekday,
    "discharge_weekend": InverterDischargeWeekend,
    "slowest_input": InverterSlowestInput,
    "battery_firmware": InverterBatteryFirmware,
    "firmware_block_battery": InverterFirmwareBlockBattery,
    "firmware_block_communication_module": InverterFirmwareBlockCommunicationModule,
    "firmware_block_inverter": InverterFirmwareBlockInverter,
    "sub_controller_firmware": InverterSubControllerFirmware,
    "clock": SystemClock,
    "cluster_mode": InverterClusterMode,
    "pv_generation_history": InverterPvGenerationHistory,
    "direct_consumption_history": InverterDirectConsumptionHistory,
    "export_from_pv_history": InverterExportFromPvHistory,
}

#: Tier name to the components read at its interval.
TIER_COMPONENTS: dict[str, tuple[str, ...]] = {
    "realtime": ("realtime_input",),
    "fast": (
        "fast_input",
        "mppt4",
        "grid_frequency",
        "battery_current",
        "backup_and_meter_phases",
        "battery_power",
        "meter_channel_2",
        "faults",
        "fast_holding",
        "battery_power_limits",
        "battery_start_power",
        "apl_shutdown_at_zero",
    ),
    "medium": (
        "medium_input",
        "energy_input",
        "pv_generation_cut",
        "forced_charging",
        "site_import_limit",
        "ev_charger",
        "discharge_weekday",
        "discharge_weekend",
    ),
    "slowest": (
        "slowest_input",
        "battery_firmware",
        "firmware_block_battery",
        "firmware_block_communication_module",
        "firmware_block_inverter",
        "sub_controller_firmware",
        "clock",
        "cluster_mode",
        "global_mpp_scan",
        "pv_generation_history",
        "direct_consumption_history",
        "export_from_pv_history",
    ),
}

#: How often each tier is polled unless the user says otherwise.
DEFAULT_INTERVALS: dict[str, int] = {
    "realtime": 5,
    "fast": 10,
    "medium": 60,
    "slowest": 600,
}
