"""The Sungrow EnergyBridge's registers: the meter block on a unit of its own.

An EB80S EnergyBridge (whole-home backup: changeover, breaker, meter, bypass
and CT in one unit) answers behind a WiNet-S at unit 3, or 4 after two packs
(#839), as the standard Sungrow meter block from 4096, the window the
inverter itself polls and serves. **Mapped from the dongle's point table for
the bridge**, as its owner quoted it with readings in #806 -- the project's
rule is a map from the manufacturer's document, confirmed by diagnoses
(`diagnosis_document.meter_from_dump` reads the whole window raw); the
first, an EB80S's in #786, decodes every field here as the table says.
Register numbers here are the table's, 1-based; `reg()` makes them protocol
addresses.

The rows the table gives a type and a scale are fields, and so are those a
diagnosis decoded: each channel's phase A current and its reactive power,
which add up with its active power and voltage. The rest of the 46 -- the
per-phase powers, which repeat the channel totals on a single-phase bridge,
phases B and C, the grid phase and amplitude differences, four unnamed
words -- are in the diagnosis's dump until a reading says how to decode
them; a three-phase bridge will need phases B and C.

**It is dead while the house islands**: its electronics are fed from the grid
side, so every register stops answering within seconds of an outage and
comes back about a minute after the grid. Its entities go unavailable then,
never 0 (`SungrowDeviceEntity.available`).

**Its energy counters are its own and reset** when the bridge is energised:
commissioning counters, not lifetime meters, so they are `total_increasing`
and never folded into the inverter's totals.

From github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant (MIT),
where `doc/architecture.md` records which document or measurement each
register comes from. Keep this line with any copy -- `doc/attribution.md`.
"""

from __future__ import annotations

from modbus_connection.model import Component, gauge, int32, integer

from ..addresses import reg
from ..model import RegisterValue, energy_counter, string

#: What register 4161, the switch status, means. The table's two values;
#: 1 read as the bridge powered up after an outage, 2 once it had closed.
SWITCH_STATUS: dict[int, str] = {1: "open", 2: "closed"}

#: Which bridge a device code names. 4212 is the one an EB80S answered (#806).
MODELS: dict[int, str] = {4212: "EB80S"}

#: The meter's serial, input 4097-4106: twenty characters. Deliberately not
#: a field, as the wallbox's is not: shown on the device page from
#: `SungrowEnergyBridge.async_read_serial`, masked in every document
#: (`dump.METER_MASKED`).
SERIAL_START = reg(4097)
SERIAL_COUNT = 10


class EnergyBridgeIdentity(Component):
    """What the bridge is: protocol, model, maker, device code, firmware.

    The block the inverter reads as 4096 x 42. The serial at 4097-4106 sits
    inside it and is read with it, never published as a field.
    """

    register_space = "input"

    protocol_version = integer(reg(4096), signed=False)
    """Protocol version. 368 in #806."""

    model_name = string(reg(4107), 10)
    """Model as text, eight characters by the table."""

    manufacturer = string(reg(4117), 10)
    """Manufacturer as text, ten characters by the table: `LAZZEN` on an EB80S."""

    device_code = integer(reg(4127), signed=False)
    """Device code: 4212 on an EB80S. Not the dongle's device type (92)."""

    firmware_version = string(reg(4128), 10)
    """Firmware as text: `B2F100E_74013.S2.11` in #806."""

    @property
    def model(self) -> str | None:
        """Name the model from its text, falling back to the device code."""
        text = self.model_name
        if text:
            return str(text)
        code = self.device_code
        return None if code is None else MODELS.get(int(code))


class EnergyBridgeLive(Component):
    """What it measures now: switch, voltage, frequency, both channels' power.

    Within the block the inverter reads as 4161 x 32. Channel 1 is the grid
    port; channel 2 is a second CT, carrying whatever that site wired to it
    (an AC-coupled array in #806), so its power is named by channel, not by
    what one house measures with it.
    """

    register_space = "input"

    switch_status_raw = integer(reg(4161), signed=False)
    """1 open, 2 closed (`SWITCH_STATUS`)."""

    channel_1_voltage = gauge(reg(4163), 0.1, signed=False, nan=0xFFFF, unit="V")
    """Channel 1 (phase A) voltage. 230.0 V in #806."""

    frequency = gauge(reg(4170), 0.01, signed=False, nan=0xFFFF, unit="Hz")
    """Grid frequency. 49.97 Hz in #806, agreeing with the inverter."""

    channel_1_power = int32(reg(4171), word_order="little", nan=0x7FFFFFFF, unit="W")
    """Channel 1 active power, S32 low word first.

    The table says 0.001 kW, which is the same integer as watts; 9,047 W in
    #806 against the inverter's meter power of 9,188 W in the same minute.
    """

    channel_2_power = int32(reg(4182), word_order="little", nan=0x7FFFFFFF, unit="W")
    """Channel 2 active power, S32 low word first. -816 W in #806."""

    channel_1_current = gauge(reg(4179), 0.01, signed=False, nan=0xFFFF, unit="A")
    """Channel 1 phase A current, 0.01 A.

    Not scaled in the table; decoded from an EB80S's diagnosis (#786): 584,
    5.84 A beside -9 W of active power and 1267 var of reactive power at
    240.9 V, which make 5.26 A.
    """

    channel_2_current = gauge(reg(4190), 0.01, signed=False, nan=0xFFFF, unit="A")
    """Channel 2 phase A current, 0.01 A.

    2068, 20.68 A in the same reading, against 20.6 A from its -4566 W and
    1933 var at 240.9 V.
    """

    @property
    def switch_status(self) -> str | None:
        """Whether the bridge's switch is open or closed."""
        code: RegisterValue = self.switch_status_raw
        return None if code is None else SWITCH_STATUS.get(int(code))


class EnergyBridgeCounters(Component):
    """Its own energy counters and breaker trips, which reset on energising.

    Within the block the inverter reads as 4193 x 26, which starts with the
    table's eight reactive-power registers: each channel's total, then its
    three phases. All four counters are 32-bit, low word first, 0.01 kWh. On
    channel 1 forward is energy into the house and reverse out to the grid;
    on channel 2 they are only directions through that CT.
    """

    register_space = "input"

    channel_1_reactive_power = int32(
        reg(4193), word_order="little", nan=0x7FFFFFFF, unit="var"
    )
    """Channel 1 reactive power, S32 low word first, as the active power is.

    Not scaled in the table, which lists it among the reactive-power
    registers; read as var, the same integer as 0.001 kvar, from one EB80S's
    diagnosis (#786): 1267 beside 5.84 A at -9 W. One reading.
    """

    channel_2_reactive_power = int32(
        reg(4201), word_order="little", nan=0x7FFFFFFF, unit="var"
    )
    """Channel 2 reactive power, S32 low word first: 1933 in the same reading."""

    channel_1_forward_energy = energy_counter(
        reg(4209), scale=0.01, word_order="little"
    )
    """Channel 1 forward: into the house. 45.56 kWh in #806."""

    channel_1_reverse_energy = energy_counter(
        reg(4211), scale=0.01, word_order="little"
    )
    """Channel 1 reverse: out to the grid. 0.31 kWh in #806."""

    channel_2_forward_energy = energy_counter(
        reg(4213), scale=0.01, word_order="little"
    )
    """Channel 2 forward. 0.04 kWh in #806."""

    channel_2_reverse_energy = energy_counter(
        reg(4215), scale=0.01, word_order="little"
    )
    """Channel 2 reverse. 95.92 kWh in #806, an array's output."""

    breaker_trips = integer(reg(4217), signed=False, nan=0xFFFF)
    """How often the breaker has tripped; only ever goes up. 13 in #806."""


COMPONENTS: dict[str, type[Component]] = {
    "energybridge_identity": EnergyBridgeIdentity,
    "energybridge_live": EnergyBridgeLive,
    "energybridge_counters": EnergyBridgeCounters,
}
