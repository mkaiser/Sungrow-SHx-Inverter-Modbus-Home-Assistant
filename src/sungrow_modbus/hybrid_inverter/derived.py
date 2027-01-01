"""Values the YAML package computed with templates, computed here instead.

The YAML has no arithmetic of its own, so anything beyond a raw register — a
power that is voltage times current, a battery flow split into charge and
discharge, a running state decoded to text — is a `template:` sensor built on
top of the modbus ones. Those entities are user-facing and their ids have to
be reproduced, but the arithmetic belongs here rather than in Home Assistant:
it is testable without a running instance, and it is the same in every
language.

Every value returns ``None`` when an input it needs is missing, so a
derived entity goes unavailable exactly when its source does — which on an
SH10RT is what MPPT3 and MPPT4 do, permanently.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..const import MODE_DISABLED, MODE_ENABLED, model_for
from .faults import FAULT_WORDS, Kind, reported
from .registers import HISTORY_FIRST_YEAR, HISTORY_YEARS

if TYPE_CHECKING:
    from .device import SungrowInverter

#: Register 13000's value to the state the YAML package showed for it. Some
#: codes repeat a label, and that is no mistake here: a WiNet-S re-encodes this
#: register, so an SH-RT's 0x0040 arrives as 0x0000 and its 0x0080 as 0x8100,
#: and an SH-T sends 0x8100 itself. A code seen only through a dongle says
#: nothing about what the inverter sends.
RUNNING_STATES: dict[int, str] = {
    0x0000: "Running",
    0x0001: "Stop",
    0x0002: "Key stop",
    0x0004: "Emergency Stop",
    0x0008: "Standby",
    0x0010: "Initial standby",
    0x0014: "Microgrid Operation",
    0x0020: "Starting",
    0x0040: "Running",
    0x0041: "Off-grid Charge",
    0x0080: "Derating Running",
    0x0100: "Fault",
    0x0200: "Update Failed",
    0x0400: "Running in maintain mode",
    0x0800: "Running in compulsory (forced) mode",
    0x1000: "Running (off-grid)",
    0x1111: "Uninitialized",
    0x1200: "Initial standby",
    0x1300: "Key stop",
    0x1400: "Standby",
    0x1500: "Emergency Stop",
    0x1600: "Starting",
    0x1700: "AFCI self-test shutdown",
    0x1800: "Intelligent Station Building Status",
    0x1900: "Safe Mode",
    0x2000: "Open loop",
    0x2500: "Communicate fault",
    0x2501: "Restarting",
    0x4000: "Running in External EMS mode",
    0x4001: "Emergency Charging Operation",
    0x5500: "Fault",
    0x8000: "Stop",
    0x8100: "Derating Running",
    0x8200: "Dispatch Running",
    0x9100: "Warn Running",
}

#: Words in a running-state label that mean the inverter is working.
RUNNING_WORDS = ("running", "off-grid charge")


def is_running(word: int | None) -> bool:
    """Whether this running-state word means the inverter is working.

    Strict on purpose: an unknown code is not running, because a procedure that
    writes to an inverter should not proceed on a state nobody has a name for.
    """
    if word is None:
        return False
    label = RUNNING_STATES.get(int(word))
    if label is None:
        return False
    return any(part in label.lower() for part in RUNNING_WORDS)


#: Firmware whose 13022 is two's complement, not a magnitude: 62365 beside
#: 5214's -3171 at swo14's (wiki: is-battery-power-firmware-dependent). The
#: map keeps it unsigned: every other firmware measured reads a magnitude.
SIGNED_13022_FIRMWARE: frozenset[str] = frozenset({"SAPPHIRE-H_01011.95.03"})

#: PV, battery and AC output each at or below this, in W: nothing was
#: measured. Every Standby diagnosed read 0 to 6 W; most inverters Running
#: with nothing to convert draw 22 to 81 W, and 13034 reports that (wiki:
#: `concepts/inverter-self-consumption.md`).
IDLE_W = 10

#: 13050's External EMS mode: an energy manager drives the inverter.
EXTERNAL_EMS = 3

#: 13050's VPP mode: a virtual power plant does. Both modes run on the
#: heartbeat (13080).
VPP = 4

#: What the inverter reads of the grid and the house, by field: its meter,
#: the load (13008) and the flows computed from them. Under an energy manager
#: whose meter is not on this inverter they all read 0, which is no
#: reading of a house (`Derived.grid_unmeasured`; wiki: the anonymous
#: SH10RT-20 under an external EMS, 2026-12-12). The lifetime totals stay:
#: they held still there, as counters do while nothing is counted.
UNMEASURED_UNDER_EMS: frozenset[str] = frozenset(
    {
        "load_power",
        "meter_active_power",
        *(
            f"meter_phase_{p}_{q}"
            for p in "abc"
            for q in ("active_power", "voltage", "current")
        ),
        "export_power_raw",
        "export_power",
        "import_power",
        "daily_imported_energy",
        "daily_exported_energy",
        # Computed from the zeros above.
        "daily_consumed_energy",
        "total_consumed_energy",
        "positive_load_power",
        "negative_load_power",
        "exporting_power",
        "importing_power",
    }
)

#: The fields `Derived.grid_unmeasured` reads: an entity it can take away
#: has to hear about each of them, whichever tier polls it.
GRID_VERDICT_FIELDS: tuple[str, ...] = (
    "ems_mode_selection_raw",
    "load_power",
    "meter_active_power",
    "export_power_raw",
)

#: Bits of the power flow status register, which the YAML tested one at a time
#: to produce seven binary sensors.
POWER_FLOW_BITS: dict[str, int] = {
    "pv_generating": 0x01,
    "battery_charging": 0x02,
    "battery_discharging": 0x04,
    "positive_load_power": 0x08,
    "exporting_power": 0x10,
    "importing_power": 0x20,
    "negative_load_power": 0x80,
}


class Derived:
    """Computed values, read like any other component's fields."""

    def __init__(self, inverter: SungrowInverter) -> None:
        """Bind to the inverter whose registers these are computed from."""
        self._inverter = inverter
        self.capacity_override_kwh: float | None = None
        """A capacity the owner entered, in kWh, for the battery charge values.

        For a pack whose capacity the inverter does not report (register 5639
        reads 0 beside a Pylontech Force H1), or to use a usable capacity in
        place of the rated one. It feeds the three battery charge values and
        nothing else: identifying a Sungrow pack, and the ceiling that follows
        from it, read the register alone, so a typo never moves a write bound.
        """

    # -- plumbing ---------------------------------------------------------

    def _value(self, field: str) -> float | int | str | None:
        """Return one register's decoded value, wherever it lives."""
        return self._inverter.field(field)

    def _product(self, left: str, right: str) -> int | None:
        """Return the product of two readings, or None if either is missing."""
        a, b = self._value(left), self._value(right)
        if a is None or b is None:
            return None
        return int(float(a) * float(b))

    def _bit(self, name: str) -> bool | None:
        """Return one bit of the power flow status register."""
        raw = self._value("power_flow_status")
        if raw is None:
            return None
        return bool(int(raw) & POWER_FLOW_BITS[name])

    def _mode_flag(self, field: str) -> bool | None:
        """Return a Sungrow on/off mode register as a boolean, or None.

        `0xAA` is enabled and `0x55` disabled -- the same pair every writable
        mode register in this map uses, and what `scripts/generate/tables/writes.py`
        sends. Anything else, including the `0xFFFF` an SH-series inverter answers
        for a mode only SHT hardware supports, is **None** rather than False:
        "we do not know" and "limiting is off" are different claims, and a
        False here would be the second one made up out of the first.
        """
        raw = self._value(field)
        if raw is None:
            return None
        code = int(raw)
        if code == MODE_ENABLED:
            return True
        if code == MODE_DISABLED:
            return False
        return None

    # -- the mode registers, as flags -------------------------------------

    @property
    def active_power_limitation_enabled(self) -> bool | None:
        """Whether the inverter's AC output is being limited (reg 13089).

        Measured `0xAA` on one house and `0x55` on another, so both halves of
        the pair are observed rather than assumed. The percentage it is
        limited *to* is a separate register, 13090.
        """
        return self._mode_flag("active_power_limitation_raw")

    @property
    def pv_power_limitation_enabled(self) -> bool | None:
        """Whether PV generation itself is being limited (reg 13018).

        Documented in Sungrow's protocol V1.1.10 as a mode and not a power --
        `0xAA` limit, `0x55` allow -- and "Only SHT are supported", which is
        why every SH-RS and SH-RT diagnosed answers `0xFFFF` and this reads
        None there, where every SH-T read `0x55`.
        """
        return self._mode_flag("pv_power_limitation_raw")

    @property
    def pv_generation_cut(self) -> bool | None:
        """Whether PV generation is cut (reg 31211), or None.

        Outside Sungrow's protocol document; the owner of an SH10RT observed
        both codes by their effect (#738), `0xAA` with DC power at 0 W and
        `0x55` with it back. Read wherever it answers; written only where
        `Capability.PV_GENERATION_CUT_CONTROL` is granted.
        """
        return self._mode_flag("pv_generation_cut_raw")

    @property
    def apl_shutdown_at_zero(self) -> bool | None:
        """Whether a 0 % active power limit stops the inverter (reg 31213).

        Outside Sungrow's protocol document; iSolarCloud writes it as
        "Shutdown at active power limit ratio of 0%" (#554), `0xAA` stopping
        the inverter and `0x55` holding it at 0 W. The diagnoses read both.
        """
        return self._mode_flag("apl_shutdown_at_zero_raw")

    # -- the discharge schedules (#785) -----------------------------------

    def _clock(self, prefix: str) -> str | None:
        """Return one hour/minute register pair as `HH:MM`, or None.

        Hours run 0-24 because 24:00 is how these registers end a window at
        midnight, which a `datetime.time` cannot hold -- so this is text, not
        a time. Anything outside that, 24 with minutes included, is None
        rather than a time made up from a word nobody has seen.
        """
        hour, minute = self._value(f"{prefix}_hour"), self._value(f"{prefix}_minute")
        if hour is None or minute is None:
            return None
        h, m = int(hour), int(minute)
        if not (0 <= h <= 24 and 0 <= m <= 59) or (h == 24 and m):
            return None
        return f"{h:02d}:{m:02d}"

    def _window(self, day: str, number: int) -> str | None:
        """Return one discharge window as `HH:MM-HH:MM`, or None."""
        start = self._clock(f"{day}_discharge_start_{number}")
        end = self._clock(f"{day}_discharge_end_{number}")
        if start is None or end is None:
            return None
        return f"{start}-{end}"

    @property
    def weekday_discharge_window_1(self) -> str | None:
        """The first weekday discharge window (regs 33151-33154)."""
        return self._window("weekday", 1)

    @property
    def weekday_discharge_window_2(self) -> str | None:
        """The second weekday discharge window (regs 33155-33158)."""
        return self._window("weekday", 2)

    @property
    def weekend_discharge(self) -> bool | None:
        """Whether the weekend discharge schedule is on (reg 33179), or None."""
        return self._mode_flag("weekend_discharge_raw")

    @property
    def weekend_discharge_window_1(self) -> str | None:
        """The first weekend discharge window (regs 33180-33183)."""
        return self._window("weekend", 1)

    @property
    def weekend_discharge_window_2(self) -> str | None:
        """The second weekend discharge window (regs 33184-33187)."""
        return self._window("weekend", 2)

    # -- the forced-charging schedule (33208-33219), read only ------------

    @property
    def forced_charging_enabled(self) -> bool | None:
        """Whether the forced-charging schedule is on (reg 33208), or None."""
        return self._mode_flag("forced_charging_raw")

    @property
    def forced_charging_every_day(self) -> bool | None:
        """Whether the schedule applies every day (reg 33209), or None.

        V1.1.16: 0 weekdays, 1 every day. Anything else is None, not a guess.
        """
        raw = self._value("forced_charging_days_raw")
        return {0: False, 1: True}.get(int(raw)) if isinstance(raw, int) else None

    def _charge_window(self, number: int) -> str | None:
        """Return one forced-charging window as `HH:MM-HH:MM`, or None."""
        start = self._clock(f"forced_charging_start_{number}")
        end = self._clock(f"forced_charging_end_{number}")
        if start is None or end is None:
            return None
        return f"{start}-{end}"

    def _charge_target(self, number: int) -> int | None:
        """Return one window's target state of charge, 0-100 %, or None."""
        raw = self._value(f"forced_charging_target_soc_{number}")
        if not isinstance(raw, int | float) or not 0 <= raw <= 100:
            return None
        return int(raw)

    @property
    def forced_charging_window_1(self) -> str | None:
        """The first forced-charging window (regs 33210-33213)."""
        return self._charge_window(1)

    @property
    def forced_charging_window_1_target(self) -> int | None:
        """The first window's target state of charge (reg 33214)."""
        return self._charge_target(1)

    @property
    def forced_charging_window_2(self) -> str | None:
        """The second forced-charging window (regs 33215-33218)."""
        return self._charge_window(2)

    @property
    def forced_charging_window_2_target(self) -> int | None:
        """The second window's target state of charge (reg 33219)."""
        return self._charge_target(2)

    # -- the energy history (6227-6637) -----------------------------------

    def _inverter_month(self) -> tuple[int, int] | None:
        """Return the inverter clock's year and month, or None.

        The inverter's calendar decides which monthly register is filling,
        so it is the one asked; a clock outside V1.1.16's ranges is None
        rather than a month guessed from it.
        """
        year = self._value("system_clock_year")
        month = self._value("system_clock_month")
        if year is None or month is None:
            return None
        y, m = int(year), int(month)
        if not (2000 <= y <= 2099 and 1 <= m <= 12):
            return None
        return y, m

    def _this_month(self, quantity: str) -> float | None:
        """Return this month's total so far, by the inverter's calendar."""
        now = self._inverter_month()
        if now is None:
            return None
        value = self._value(f"{quantity}_month_{now[1]:02d}")
        if value is None:
            return None
        if now[1] == 1 and (year := self._this_year(quantity)) is not None:
            # January is the whole year so far. A month above it is last
            # January's, not cleared or not read again yet, and the statistics
            # would count it as energy made this month.
            return min(float(value), year)
        return float(value)

    def _this_year(self, quantity: str) -> float | None:
        """Return this year's total so far, or None past the fifteenth year."""
        now = self._inverter_month()
        if now is None or not 0 <= now[0] - HISTORY_FIRST_YEAR < HISTORY_YEARS:
            return None
        value = self._value(f"{quantity}_year_{now[0]}")
        return None if value is None else float(value)

    def _months(self, quantity: str) -> dict[str, float]:
        """Return this year's months up to the current one, as `YYYY-MM`.

        The registers after the current month are not history: the inverter
        cleared them at the new year, so they would read as months of 0 kWh.
        """
        now = self._inverter_month()
        if now is None:
            return {}
        year, current = now
        months: dict[str, float] = {}
        for month in range(1, current + 1):
            value = self._value(f"{quantity}_month_{month:02d}")
            if value is not None:
                months[f"{year}-{month:02d}"] = float(value)
        return months

    def _years(self, quantity: str) -> dict[str, float]:
        """Return every year with a total, up to the current one.

        A year at 0 kWh is before the installation, not a year without sun.
        """
        now = self._inverter_month()
        if now is None:
            return {}
        years: dict[str, float] = {}
        for i in range(HISTORY_YEARS):
            year = HISTORY_FIRST_YEAR + i
            value = self._value(f"{quantity}_year_{year}")
            if year <= now[0] and value is not None and float(value) > 0:
                years[str(year)] = float(value)
        return years

    @property
    def pv_generation_this_month(self) -> float | None:
        """PV generation this month, by the inverter's clock (6227-6238)."""
        return self._this_month("pv_generation")

    @property
    def pv_generation_this_year(self) -> float | None:
        """PV generation this year (6250-6279)."""
        return self._this_year("pv_generation")

    @property
    def direct_consumption_this_month(self) -> float | None:
        """Direct consumption from PV this month (6417-6428)."""
        return self._this_month("direct_consumption")

    @property
    def direct_consumption_this_year(self) -> float | None:
        """Direct consumption from PV this year (6429-6458)."""
        return self._this_year("direct_consumption")

    @property
    def export_from_pv_this_month(self) -> float | None:
        """Export from PV this month (6596-6607)."""
        return self._this_month("export_from_pv")

    @property
    def export_from_pv_this_year(self) -> float | None:
        """Export from PV this year (6608-6637)."""
        return self._this_year("export_from_pv")

    def history(self, key: str) -> dict[str, float]:
        """Return the history behind one of the six sensors above.

        `pv_generation_this_month` gives this year's months, and
        `pv_generation_this_year` the years before and including this one.
        Empty, never None, so an attribute keeps one shape.
        """
        quantity, _, period = key.rpartition("_this_")
        return self._months(quantity) if period == "month" else self._years(quantity)

    def _floats(self, *fields: str) -> tuple[float, ...] | None:
        """Return several readings as floats, or None if any is missing."""
        values = [self._value(f) for f in fields]
        if any(v is None for v in values):
            return None
        return tuple(float(v) for v in values)  # type: ignore[arg-type]

    # -- MPPT and phase power ---------------------------------------------

    @property
    def mppt1_power(self) -> int | None:
        """MPPT1 voltage times its current."""
        return self._product("mppt1_voltage", "mppt1_current")

    @property
    def mppt2_power(self) -> int | None:
        """MPPT2 voltage times its current."""
        return self._product("mppt2_voltage", "mppt2_current")

    @property
    def mppt3_power(self) -> int | None:
        """MPPT3 voltage times its current, absent on a two-tracker inverter."""
        return self._product("mppt3_voltage", "mppt3_current")

    @property
    def mppt4_power(self) -> int | None:
        """MPPT4 voltage times its current, absent on most models."""
        return self._product("mppt4_voltage", "mppt4_current")

    @property
    def pv_power(self) -> float | int | None:
        """PV input power: register 5017, or the tracker sum where that reads 0.

        An SH-RT on firmware P023 reads 0 W at 5017 while its strings carry
        up to about 200 W: every poll below about 100 W, and every few polls
        from there up, the others carrying the real figure (wiki:
        `entities/register-5017.md`). The trackers' voltage times current is
        there all the while, so it stands in for that 0, and only for it:
        the currents come in steps of 0.1 A, about 50 W a tracker, which is
        too coarse to replace a register that answers.

        By behaviour, not by firmware: a 5017 that reports low power never
        reads 0 beside a tracker carrying current, so no other firmware takes
        this path. Only while the inverter runs, since a stopped one converts
        nothing whatever its inputs read.

        For whatever shows PV or computes with it. What judges the register
        itself -- the plausibility checks -- reads `total_dc_power`.
        """
        reported = self._value("total_dc_power")
        if reported != 0:
            return reported  # type: ignore[return-value]
        state = self._value("running_state_raw")
        if state is None or not is_running(int(state)):
            return reported
        trackers = [
            power
            for power in (
                self.mppt1_power,
                self.mppt2_power,
                self.mppt3_power,
                self.mppt4_power,
            )
            if power is not None
        ]
        return sum(trackers) or reported

    @property
    def phase_a_power(self) -> int | None:
        """Phase A voltage times its current."""
        return self._product("phase_a_voltage", "phase_a_current")

    @property
    def phase_b_power(self) -> int | None:
        """Phase B voltage times its current, absent on a single-phase unit."""
        return self._product("phase_b_voltage", "phase_b_current")

    @property
    def phase_c_power(self) -> int | None:
        """Phase C voltage times its current, absent on a single-phase unit."""
        return self._product("phase_c_voltage", "phase_c_current")

    # -- the fault and alarm words ----------------------------------------

    def _reported(self, kind: Kind) -> bool | None:
        values: dict[str, int | None] = {}
        for word in FAULT_WORDS:
            value = self._value(word.field)
            values[word.field] = int(value) if isinstance(value, (int, float)) else None
        return reported(kind, values)

    @property
    def fault_reported(self) -> bool | None:
        """Whether a fault word has a named flag set, or the inverter is in Fault.

        The running state counts on its own: an MG6RL sat in Fault through a
        grid overvoltage while every fault word stayed 0 (#840). A state that
        is not Fault clears nothing, so where no word could be read this is
        still None.
        """
        state = self._value("running_state_raw")
        if state is not None and RUNNING_STATES.get(int(state)) == "Fault":
            return True
        return self._reported("fault")

    @property
    def alarm_reported(self) -> bool | None:
        """Whether any alarm word has a named flag set."""
        return self._reported("alarm")

    # -- power flow flags -------------------------------------------------

    @property
    def pv_generating(self) -> bool | None:
        """Bit 0x01 of the power flow status register."""
        return self._bit("pv_generating")

    @property
    def battery_charging(self) -> bool | None:
        """Bit 0x02 of the power flow status register."""
        return self._bit("battery_charging")

    @property
    def battery_discharging(self) -> bool | None:
        """Bit 0x04 of the power flow status register."""
        return self._bit("battery_discharging")

    @property
    def positive_load_power(self) -> bool | None:
        """Bit 0x08 of the power flow status register."""
        return self._bit("positive_load_power")

    @property
    def exporting_power(self) -> bool | None:
        """Bit 0x10 of the power flow status register."""
        return self._bit("exporting_power")

    @property
    def importing_power(self) -> bool | None:
        """Bit 0x20 of the power flow status register."""
        return self._bit("importing_power")

    @property
    def negative_load_power(self) -> bool | None:
        """Bit 0x80 of the power flow status register."""
        return self._bit("negative_load_power")

    # -- decoded state ----------------------------------------------------

    @property
    def inverter_state(self) -> str | None:
        """The running state as text, or the raw code if it is unrecognised.

        An unknown code is reported rather than hidden: it is the only way a
        state Sungrow has added since this table was written gets noticed.
        """
        raw = self._value("running_state_raw")
        if raw is None:
            return None
        return RUNNING_STATES.get(int(raw), f"Unknown (0x{int(raw):04X})")

    @property
    def sungrow_device_type(self) -> str | None:
        """The model name for the device type code, as the YAML showed it."""
        raw = self._value("sungrow_device_type_code")
        return None if raw is None else model_for(int(raw))

    # -- battery and grid flow --------------------------------------------

    @property
    def battery_charging_power_signed(self) -> int | None:
        """Battery power, positive when charging."""
        raw = self._value("battery_power")
        return None if raw is None else -int(raw)

    @property
    def battery_discharging_power_signed(self) -> int | None:
        """Battery power, positive when discharging."""
        raw = self._value("battery_power")
        return None if raw is None else int(raw)

    @property
    def battery_charging_power(self) -> int | None:
        """Charging power, or zero when discharging."""
        signed = self.battery_charging_power_signed
        return None if signed is None else max(signed, 0)

    @property
    def battery_discharging_power(self) -> int | None:
        """Discharging power, or zero when charging."""
        signed = self.battery_discharging_power_signed
        return None if signed is None else max(signed, 0)

    @property
    def export_power(self) -> int | None:
        """Power leaving the house, or zero while importing."""
        raw = self._value("export_power_raw")
        return None if raw is None else max(int(raw), 0)

    @property
    def import_power(self) -> int | None:
        """Power entering the house, or zero while exporting."""
        raw = self._value("export_power_raw")
        return None if raw is None else max(-int(raw), 0)

    @property
    def grid_unmeasured(self) -> bool:
        """Whether an energy manager drives the inverter and its meter is elsewhere.

        13050 in External EMS, and the load, the meter's power and the export
        each reading exactly 0: a house with its meter on this inverter draws
        something, so all three at 0 together is a meter that is not here.
        The grid and the load are then the energy manager's to measure, and
        `UNMEASURED_UNDER_EMS` is no reading rather than 0 W.
        """
        if self._value("ems_mode_selection_raw") != EXTERNAL_EMS:
            return False
        readings = [self._value(field) for field in GRID_VERDICT_FIELDS[1:]]
        return all(value is not None and float(value) == 0 for value in readings)

    # -- energy balance ---------------------------------------------------

    def _battery_discharge_w(self) -> float | None:
        """Battery power, positive while discharging, or None.

        5214 (`battery_power`) where it answers. Where it is refused, as
        through an SH8.0RS's WiNet-S (#655), 13022's magnitude signed by
        13001's charging and discharging bits, as evcc does -- or 13022 alone
        on `SIGNED_13022_FIRMWARE`, where it carries its own sign. Neither bit set
        reads as idle only if the magnitude is 0 too, and both set, or a
        magnitude with no bit, is None: a direction made up is a wrong sign.
        """
        signed = self._value("battery_power")
        if signed is not None:
            return float(signed)
        magnitude, flow = (
            self._value("battery_power_unsigned"),
            self._value("power_flow_status"),
        )
        if magnitude is None or flow is None:
            return None
        if self._inverter.firmware in SIGNED_13022_FIRMWARE:
            word = int(magnitude)
            return float(word - 0x10000 if word & 0x8000 else word)
        bits = int(flow)
        charging = bool(bits & POWER_FLOW_BITS["battery_charging"])
        discharging = bool(bits & POWER_FLOW_BITS["battery_discharging"])
        if charging and not discharging:
            return -float(magnitude)
        if discharging and not charging:
            return float(magnitude)
        if not charging and not discharging and float(magnitude) == 0:
            return 0.0
        return None

    @property
    def inverter_self_consumption(self) -> int | None:
        """What the inverter itself uses and loses in conversion, in W.

        By energy balance: what the DC side delivers (PV, battery discharge)
        less what the AC side gives out (13034, negative while the battery
        charges from the grid). With the battery positive while discharging
        (`_battery_discharge_w`), that is PV + battery - AC output.

        **Not from the meter and the load.** An inverter without a meter of
        its own reads 0 for both, and PV + battery - export - load is then
        the whole PV power (#820). Where the meter is there the two agree
        (wiki: `concepts/inverter-self-consumption.md`).

        Signed, and not clamped at zero: the inputs are read in different
        blocks at different moments, so one reading can come out negative,
        and the sensor shows a fifteen-minute mean and a signed energy
        integral, both of which clamping would bias upwards. YAML package
        #626 tried it as a template and never shipped it, so there is no
        entity id to adopt.

        **None while the inverter is idle.** In Standby PV, battery and AC
        output all read about 0 (`IDLE_W`) and the inverter's own draw is
        counted in the house load, so the balance would say 0 W for a draw
        it cannot see; an owner took that for a measurement (#843).
        """
        pv, output = self.pv_power, self._value("total_active_power")
        battery = self._battery_discharge_w()
        if pv is None or output is None or battery is None:
            return None
        if max(abs(float(pv)), abs(battery), abs(float(output))) <= IDLE_W:
            return None
        return round(float(pv) + battery - float(output))

    # -- battery capacity -------------------------------------------------

    @property
    def battery_level_nominal(self) -> float | None:
        """The reported level mapped onto the usable range between the SoC limits.

        A battery held between 10% and 90% reports 100% when it is full *of
        its usable range*; this says what fraction of the whole pack that is.
        """
        values = self._floats("battery_min_soc", "battery_max_soc", "battery_level")
        if values is None:
            return None
        soc_min, soc_max, soc_now = values
        return round(soc_min + (soc_max - soc_min) * (soc_now / 100), 1)

    def _capacity_kwh(self) -> float | None:
        """Return the owner's capacity where they entered one, else register 5639's."""
        if self.capacity_override_kwh:
            return float(self.capacity_override_kwh)
        capacity = self._value("battery_capacity_high_precision")
        return None if capacity is None else float(capacity)

    @property
    def battery_charge_nominal(self) -> float | None:
        """Energy in the pack, against its nominal capacity."""
        level = self.battery_level_nominal
        capacity = self._capacity_kwh()
        if level is None or capacity is None:
            return None
        return round(capacity * level / 100, 1)

    @property
    def battery_charge(self) -> float | None:
        """Usable energy in the pack now: the range between the SoC limits x level.

        The battery level (13023) runs 0-100 % across that usable range, so
        this is what the battery can still give before it stops at its minimum.
        The YAML package's `sg_battery_charge`, whose id and history this takes
        over, to its rounding. Without the level it would be the range's size,
        a constant (#822).
        """
        capacity = self._capacity_kwh()
        values = self._floats("battery_max_soc", "battery_min_soc", "battery_level")
        if capacity is None or values is None:
            return None
        soc_max, soc_min, level = values
        return round(capacity * (soc_max - soc_min) / 100 * level / 100, 2)

    @property
    def battery_charge_health_rated(self) -> float | None:
        """Usable energy, discounted by the pack's state of health."""
        charge = self.battery_charge
        health = self._value("battery_state_of_health")
        if charge is None or health is None:
            return None
        return round(charge * float(health) / 100, 2)

    # -- consumption ------------------------------------------------------

    @property
    def daily_consumed_energy(self) -> float | None:
        """What the house used today, from what it made, stored and traded."""
        return self._consumed("daily")

    @property
    def total_consumed_energy(self) -> float | None:
        """What the house has used in total."""
        return self._consumed("total")

    def _consumed(self, period: str) -> float | None:
        """Return generation, less what left, plus what arrived, less storage.

        **Clamped at zero**, which the YAML package's template was not. A
        house cannot consume a negative amount of energy, so a negative is
        always an artefact of the five counters disagreeing, and the one
        moment they disagree is the midnight reset: the inverter zeroes them
        over a short span, and a poll landing inside it reads some of today
        against some of yesterday. The YAML package showed that as a spike
        to about minus a day's export (#708, #797), on a sensor whose true
        value at that moment is a few minutes of consumption -- so zero is
        not only the floor here, it is the better answer.

        This hides nothing: whether a device resets its counters together is
        measured where it belongs, by `daily counters reset at midnight` in
        the capability test's plausibility checks, which names every counter
        that fell in a poll and every one that had not yet.

        `inverter_self_consumption` stays signed on purpose, and the two do
        not contradict each other: that one is an instantaneous balance of
        fields read in different blocks, whose mean clamping would bias
        upwards. This is a counter that cannot be negative at all.
        """
        values = [
            self._inverter.shown(f"{period}_{counter}")
            for counter in (
                "pv_generation",
                "exported_energy",
                "imported_energy",
                "battery_charge",
                "battery_discharge",
            )
        ]
        if any(value is None for value in values):
            return None
        generated, exported, imported, stored, released = (
            float(value)  # type: ignore[arg-type]
            for value in values
        )
        return max(generated - exported + imported - stored + released, 0.0)
