"""The iHomeManager registers, from Sungrow's own protocol document.

Sungrow's *Communication Protocol of iHomeManager* **V1.0.2** is the source,
with V1.0.1 beside it; both ship in TCzerny/ha-modbus-manager's `docs/`, and
`.wiki/raw/cross-reference-modbus-manager.md` compares that project's MIT template
with them. **iHomeManagers have been measured here**
(`device-diagnosis/results/ihomemanager/`, every field answered); users of
other projects have read a few registers on theirs
(`.wiki/raw/cross-reference-evcc.md`). Where a reading
contradicts the document, the reading wins. `CONFIDENCE` names the source of each field:

* **spec V1.0.2** -- in V1.0.2's register tables.
* **spec V1.0.1** -- in V1.0.1 only: channel 2's phase voltages, which
  V1.0.2's table skips.
* **template** -- in the MIT template only, source unstated.
* **field** -- read on a real unit elsewhere: ha-modbus-manager's issue #86,
  evcc's #33775 and #34169.

What the document fixes, and this map follows:

* **Unit 247**, and Modbus TCP on **502, 503 or 504, one connection each**
  (V1.0.2, table 2). So a diagnosis that holds one port shuts out any other
  client on it until it closes.
* **A U32 sends its low word first** ("little-endian for double-word data"),
  as the inverter does. The protocol version's example -- V1.0.2 sent as
  `0x02000100` -- only decodes to 1.0.2 that way.
* **Unavailable** is 0xFFFF / 0xFFFFFFFF unsigned and 0x7FFF / 0x7FFFFFFF
  signed.
* **No serial number.** Neither revision lists one, nor does the template.
  What the device says about itself is a type code (`0x072A`), the protocol
  number ("AW0"), the protocol version and the application software version.
  An undocumented register could still hold one, which is why
  `ihomemanager.document` masks text it finds outside the documented strings.

**Read only.** The holding registers are its controls, and the diagnosis reads
them with function code 3 to record their settings. This map writes
nothing; the capability test beside it does, with leave (`capability_test`).

From github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant (MIT),
where `doc/architecture.md` records which document or measurement each
register comes from. Keep this line with any copy -- `doc/attribution.md`.
"""

from __future__ import annotations

from modbus_connection.model import Component, gauge, int32, integer, uint32

from ..addresses import reg
from ..model import RegisterValue, energy_counter, string

#: The unit an iHomeManager answers on, fixed by Sungrow ("changes are not
#: supported").
UNIT = 247

#: What input 8000 answers on every iHomeManager, by the document.
TYPE_CODE = 0x072A

#: Its Modbus TCP ports. **Each takes one connection**, so a port that does
#: not open may only be busy.
PORTS: tuple[int, ...] = (502, 503, 504)

#: Register 8024. 1, 4 and 5 are V1.0.2's; 0 and 2 are the template's.
EMS_MODE: dict[int, str] = {
    0: "AI (template only)",
    1: "self-consumption",
    2: "time plan (template only)",
    4: "VPP",
    5: "compulsory",
}

#: Register 8025.
CHARGE_COMMAND: dict[int, str] = {0xAA: "charge", 0xBB: "discharge", 0xCC: "stop"}

#: Register 8028, feed-in limitation. A unit on firmware SV930.001.00.P015
#: reads 0xAA on and 0x55 off, and cut its feed-in at 0xAA (evcc #33775);
#: V1.0.2 says 1 and 0, kept so that a firmware which follows it still
#: decodes.
FEED_IN_LIMITATION: dict[int, str] = {
    0xAA: "on",
    0x55: "off",
    1: "on (V1.0.2's code)",
    0: "off (V1.0.2's code)",
}

#: The 0xAA/0x55 pair the other switches use: 8049, 8050 and 8051.
ENABLED: dict[int, str] = {0xAA: "on", 0x55: "off"}

#: Register 8047.
START_STOP: dict[int, str] = {0xCF: "boot", 0xCE: "shutdown"}

#: Register 8048. The template adds 0xA2/0xA3 and an Australian set.
CHARGER_MODE: dict[int, str] = {0xA0: "fast charging", 0xA1: "eco charging"}

#: Register 8552.
CHARGER_STATUS: dict[int, str] = {
    1: "idle (unplugged)",
    2: "standby (plugged)",
    3: "charging",
    6: "charging completed",
}

#: Register 8554, the same encoding as the inverter's 5002.
OUTPUT_TYPE: dict[int, str] = {
    0: "single phase",
    1: "three phase, four wire",
    2: "three phase, three wire",
}


def _meaning(table: dict[int, str], code: RegisterValue) -> str | None:
    """Return what a code means, or None for an unknown one, never a made-up label."""
    if code is None:
        return None
    return table.get(int(code))


def protocol_version(value: int | None) -> str | None:
    """Render register 8003-8004 as a version: `0x01000200` is `V1.0.2`.

    The bytes, highest first, are major, minor and patch; the lowest is not
    used by the document's one example, and is shown only when it is not 0.
    """
    if value is None:
        return None
    parts = [(int(value) >> shift) & 0xFF for shift in (24, 16, 8, 0)]
    if parts[3] == 0:
        parts = parts[:3]
    return "V" + ".".join(str(part) for part in parts)


class IHomeManagerIdentity(Component):
    """What it is, and how many devices it manages. V1.0.2 table 3, rows 1-5."""

    register_space = "input"

    device_type_code = integer(reg(8000), signed=False)
    """0x072A on every unit, by the document."""

    protocol_number = string(reg(8001), 2, word_order="little")
    """Text: "AW0", low word first like the U32s: the unit measured sends
    `0x3000 0x4157` (SV930.001.00.P020, 2026-11-10)."""

    protocol_version_raw = uint32(reg(8003), word_order="little", nan=0xFFFFFFFF)
    """See `protocol_version`."""

    connected_devices = integer(reg(8005), signed=False, nan=0xFFFF)
    """Devices on RS485, WiFi or Ethernet; not those on a DO."""

    devices_in_fault = integer(reg(8006), signed=False, nan=0xFFFF)

    @property
    def protocol_version(self) -> str | None:
        """The protocol version as `V1.0.1`."""
        raw = self.protocol_version_raw
        return protocol_version(None if raw is None else int(raw))


class IHomeManagerSystem(Component):
    """The totals it dispatches by. V1.0.2 table 3, rows 6-17."""

    register_space = "input"

    total_rated_active_power = uint32(
        reg(8145), scale=0.1, word_order="little", nan=0xFFFFFFFF, unit="kW"
    )
    total_rated_battery_capacity = energy_counter(
        reg(8147), scale=0.1, word_order="little", nan=0xFFFFFFFF, unit="kWh"
    )
    battery_power_range = uint32(
        reg(8149), scale=0.1, word_order="little", nan=0xFFFFFFFF, unit="kW"
    )
    """The upper limit a charge or discharge command may ask for (8026)."""

    max_battery_charge_power = gauge(
        reg(8151), 0.1, signed=False, nan=0xFFFF, unit="kW"
    )
    min_battery_charge_power = gauge(
        reg(8152), 0.1, signed=False, nan=0xFFFF, unit="kW"
    )
    max_battery_discharge_power = gauge(
        reg(8153), 0.1, signed=False, nan=0xFFFF, unit="kW"
    )
    min_battery_discharge_power = gauge(
        reg(8154), 0.1, signed=False, nan=0xFFFF, unit="kW"
    )
    inverter_active_power = int32(
        reg(8155), scale=0.01, word_order="little", nan=0x7FFFFFFF, unit="kW"
    )
    """Summed over the connected inverters."""

    grid_active_power = int32(
        reg(8157), scale=0.01, word_order="little", nan=0x7FFFFFFF, unit="kW"
    )
    """At the grid connection point, from GRID.CT. Positive on import, as read on
    P023; the document gives no sign."""

    load_active_power = int32(
        reg(8159), scale=0.01, word_order="little", nan=0x7FFFFFFF, unit="kW"
    )
    battery_power = int32(
        reg(8161), scale=0.01, word_order="little", nan=0x7FFFFFFF, unit="kW"
    )
    battery_level = gauge(reg(8163), 0.1, signed=False, nan=0xFFFF, unit="%")


class IHomeManagerEnergy(Component):
    """The grid connection point's counters, from GRID.CT. V1.0.2 rows 18-19."""

    register_space = "input"

    grid_import_energy = energy_counter(
        reg(8176), scale=0.1, word_order="little", nan=0xFFFFFFFF, unit="kWh"
    )
    grid_export_energy = energy_counter(
        reg(8178), scale=0.1, word_order="little", nan=0xFFFFFFFF, unit="kWh"
    )


class IHomeManagerSoftware(Component):
    """Its application software version, 30 characters. V1.0.2 row 20."""

    register_space = "input"

    application_software_version = string(reg(8318), 15)


class IHomeManagerMeters(Component):
    """The charger's status and the two CT channels. V1.0.2 rows 21-33.

    Channel 1 is GRID.CT, channel 2 PROD.CT. Row 21 and 22 give the unit
    "0.1 V" for a status and an output type, which is a copying slip in the
    document: both are codes.
    """

    register_space = "input"

    charger_status_raw = integer(reg(8552), signed=False, nan=0xFFFF)
    output_type_raw = integer(reg(8554), signed=False, nan=0xFFFF)
    voltage_a = gauge(reg(8555), 0.1, signed=False, nan=0xFFFF, unit="V")
    """A-B line voltage or A phase voltage, by the output type.

    Line to line on a three-phase site (evcc #27985); the phase voltages are
    `IHomeManagerPhaseVoltages`.
    """

    voltage_b = gauge(reg(8556), 0.1, signed=False, nan=0xFFFF, unit="V")
    voltage_c = gauge(reg(8557), 0.1, signed=False, nan=0xFFFF, unit="V")
    grid_frequency = gauge(reg(8558), 0.1, signed=False, nan=0xFFFF, unit="Hz")
    phase_a_power = int32(reg(8559), word_order="little", nan=0x7FFFFFFF, unit="W")
    phase_b_power = int32(reg(8561), word_order="little", nan=0x7FFFFFFF, unit="W")
    phase_c_power = int32(reg(8563), word_order="little", nan=0x7FFFFFFF, unit="W")
    channel_2_voltage_a = gauge(reg(8565), 0.1, signed=False, nan=0xFFFF, unit="V")
    channel_2_voltage_b = gauge(reg(8566), 0.1, signed=False, nan=0xFFFF, unit="V")
    channel_2_voltage_c = gauge(reg(8567), 0.1, signed=False, nan=0xFFFF, unit="V")
    channel_2_frequency = gauge(reg(8568), 0.1, signed=False, nan=0xFFFF, unit="Hz")
    channel_2_phase_a_power = int32(
        reg(8569), word_order="little", nan=0x7FFFFFFF, unit="W"
    )
    channel_2_phase_b_power = int32(
        reg(8571), word_order="little", nan=0x7FFFFFFF, unit="W"
    )
    channel_2_phase_c_power = int32(
        reg(8573), word_order="little", nan=0x7FFFFFFF, unit="W"
    )

    @property
    def charger_status(self) -> str | None:
        """What the charger is doing, in words."""
        return _meaning(CHARGER_STATUS, self.charger_status_raw)


class IHomeManagerCharger(Component):
    """The charger's power, total and per phase. Field only: issue #86 there."""

    register_space = "input"

    charger_power = int32(reg(8594), word_order="little", nan=0x7FFFFFFF, unit="W")
    charger_phase_a_power = int32(
        reg(8596), word_order="little", nan=0x7FFFFFFF, unit="W"
    )
    charger_phase_b_power = int32(
        reg(8598), word_order="little", nan=0x7FFFFFFF, unit="W"
    )
    charger_phase_c_power = int32(
        reg(8600), word_order="little", nan=0x7FFFFFFF, unit="W"
    )


class IHomeManagerPhaseVoltages(Component):
    """Phase to neutral, which no document lists. Field only: evcc #34169.

    Both units read 0 at 4357, 4359 and 4361 and the voltages between them,
    the shape of a U32 sent low word first; read as the one word that holds
    a value, which a voltage never outgrows.
    """

    register_space = "input"

    phase_a_voltage = gauge(reg(4358), 0.1, signed=False, nan=0xFFFF, unit="V")
    phase_b_voltage = gauge(reg(4360), 0.1, signed=False, nan=0xFFFF, unit="V")
    phase_c_voltage = gauge(reg(4362), 0.1, signed=False, nan=0xFFFF, unit="V")


class IHomeManagerSettings(Component):
    """Its controls, written only by its capability test. V1.0.2 table 4.

    8031's type is S16 in table 4 and S32 in table 7 and in V1.0.1; it is
    read as one word here, and the dump keeps 8032 beside it.
    """

    register_space = "holding"

    ems_mode_raw = integer(reg(8024), signed=False, nan=0xFFFF)
    charge_command_raw = integer(reg(8025), signed=False, nan=0xFFFF)
    charge_power = uint32(
        reg(8026), scale=0.1, word_order="little", nan=0xFFFFFFFF, unit="kW"
    )
    feed_in_limitation_raw = integer(reg(8028), signed=False, nan=0xFFFF)
    feed_in_limit = uint32(
        reg(8029), scale=0.1, word_order="little", nan=0xFFFFFFFF, unit="kW"
    )
    """Template only: an absolute feed-in limit."""

    feed_in_limitation_ratio = gauge(reg(8031), 0.1, nan=0x7FFF, unit="%")
    vpp_heartbeat = integer(reg(8033), signed=False, nan=0xFFFF, unit="s")
    start_stop_raw = integer(reg(8047), signed=False, nan=0xFFFF)
    charger_mode_raw = integer(reg(8048), signed=False, nan=0xFFFF)
    charger_enabled_raw = integer(reg(8049), signed=False, nan=0xFFFF)
    grid_draw_permitted_raw = integer(reg(8050), signed=False, nan=0xFFFF)
    active_power_limitation_raw = integer(reg(8051), signed=False, nan=0xFFFF)
    active_power_limit_ratio = gauge(
        reg(8052), 0.1, signed=False, nan=(0x7FFF, 0xFFFF), unit="%"
    )
    """Read 0x7FFF where no limit was ever set, on three units of three."""

    @property
    def ems_mode(self) -> str | None:
        """The EMS mode, in words."""
        return _meaning(EMS_MODE, self.ems_mode_raw)

    @property
    def charge_command(self) -> str | None:
        """The battery command the EMS mode carries out, in words."""
        return _meaning(CHARGE_COMMAND, self.charge_command_raw)

    @property
    def feed_in_limitation(self) -> str | None:
        """Whether feed-in is limited."""
        return _meaning(FEED_IN_LIMITATION, self.feed_in_limitation_raw)

    @property
    def charger_enabled(self) -> str | None:
        """Whether the charger is enabled."""
        return _meaning(ENABLED, self.charger_enabled_raw)

    @property
    def grid_draw_permitted(self) -> str | None:
        """Whether charging the battery from the grid is permitted."""
        return _meaning(ENABLED, self.grid_draw_permitted_raw)


#: The components, by the name a document groups them under.
COMPONENTS: dict[str, type[Component]] = {
    "identity": IHomeManagerIdentity,
    "system": IHomeManagerSystem,
    "energy": IHomeManagerEnergy,
    "software": IHomeManagerSoftware,
    "meters": IHomeManagerMeters,
    "charger": IHomeManagerCharger,
    "phase_voltages": IHomeManagerPhaseVoltages,
    "settings": IHomeManagerSettings,
}

_V101 = "spec V1.0.1"
_V102 = "spec V1.0.2"

#: Which source each published field rests on, by its published name (a
#: coded field without `_raw`). Travels with every value, as the wallbox's
#: marks do.
CONFIDENCE: dict[str, str] = {
    **{
        name.removesuffix("_raw"): _V102
        for component in COMPONENTS.values()
        for name in component.declared_fields
    },
    "channel_2_voltage_a": _V101,
    "channel_2_voltage_b": _V101,
    "channel_2_voltage_c": _V101,
    "feed_in_limit": "template",
    "charger_power": "field",
    "charger_phase_a_power": "field",
    "charger_phase_b_power": "field",
    "charger_phase_c_power": "field",
    "phase_a_voltage": "field",
    "phase_b_voltage": "field",
    "phase_c_voltage": "field",
    "feed_in_limitation": "spec V1.0.2, codes field",
}

#: What each coded field's number means, by its published name.
CODES: dict[str, dict[int, str]] = {
    "ems_mode": EMS_MODE,
    "charge_command": CHARGE_COMMAND,
    "feed_in_limitation": FEED_IN_LIMITATION,
    "start_stop": START_STOP,
    "charger_mode": CHARGER_MODE,
    "charger_enabled": ENABLED,
    "grid_draw_permitted": ENABLED,
    "active_power_limitation": ENABLED,
    "charger_status": CHARGER_STATUS,
    "output_type": OUTPUT_TYPE,
}
