"""Which readings must agree, and why: the relations `plausibility.checks` tests.

Pure functions of one poll's readings, or of two polls; the checks that need a
clock or a direction of their own are here too.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from ..hybrid_inverter.registers import HISTORY_FIRST_YEAR, HISTORY_YEARS
from .plausibility_checks import (
    MAX_FAILURES,
    MAX_GAP_S,
    EventCheck,
    Values,
    reading,
    readings,
)

# -- the relations -------------------------------------------------------------


def balance(values: Values) -> tuple[float, float] | None:
    """Load against what feeds it: PV, plus the battery, less the export."""
    found = readings(
        values, "load_power", "total_dc_power", "battery_power", "export_power_raw"
    )
    if found is None:
        return None
    load, pv, battery, export = found
    return load, pv + battery - export


def battery_vi(values: Values) -> tuple[float, float] | None:
    """Multiply battery voltage by current, against its power."""
    found = readings(values, "battery_voltage", "battery_current", "battery_power")
    if found is None:
        return None
    volts, amps, power = found
    return volts * amps, power


def mppt_vi(values: Values) -> tuple[float, float] | None:
    """Add up the trackers' voltage times current, against the DC power."""
    total = reading(values, "total_dc_power")
    if total is None:
        return None
    product = 0.0
    for number in (1, 2, 3, 4):
        pair = readings(values, f"mppt{number}_voltage", f"mppt{number}_current")
        if pair is not None:
            product += pair[0] * pair[1]
        elif number <= 2:
            return None
    return product, total


def ac_vi(values: Values) -> tuple[float, float] | None:
    """Add up the phases' voltage times current, against the active power."""
    total = reading(values, "total_active_power")
    if total is None:
        return None
    product = 0.0
    phases = 0
    for phase in ("a", "b", "c"):
        pair = readings(values, f"phase_{phase}_voltage", f"phase_{phase}_current")
        if pair is not None:
            product += pair[0] * abs(pair[1])
            phases += 1
    if not phases:
        return None
    return product, total


def meter_phases(values: Values) -> tuple[float, float] | None:
    """Add up the meter's phases, against its total."""
    found = readings(
        values,
        "meter_phase_a_active_power",
        "meter_phase_b_active_power",
        "meter_phase_c_active_power",
        "meter_active_power",
    )
    if found is None:
        return None
    a, b, c, total = found
    return a + b + c, total


def meter_export(values: Values) -> tuple[float, float] | None:
    """Return the meter's power, against the inverter's export power."""
    found = readings(values, "meter_active_power", "export_power_raw")
    if found is None:
        return None
    return found[0], found[1]


def power_rate(name: str, sign: float = 1.0) -> Callable[[Values], float | None]:
    """Return how fast a power field fills its counter: one direction only."""

    def rate(values: Values) -> float | None:
        value = reading(values, name)
        return None if value is None else max(sign * value, 0.0)

    return rate


def counter_rate(name: str) -> Callable[[Values], float | None]:
    """Return a reader of a counter that another one follows."""

    def rate(values: Values) -> float | None:
        return reading(values, name)

    return rate


#: (daily counter, total counter): the same energy at two resolutions.
COUNTER_PAIRS: tuple[tuple[str, str], ...] = (
    ("daily_pv_generation", "total_pv_generation"),
    ("daily_imported_energy", "total_imported_energy"),
    ("daily_exported_energy", "total_exported_energy"),
    ("daily_battery_charge", "total_battery_charge"),
    ("daily_battery_discharge", "total_battery_discharge"),
    ("daily_exported_energy_from_pv", "total_exported_energy_from_pv"),
    ("daily_battery_charge_from_pv", "total_battery_charge_from_pv"),
    ("daily_direct_energy_consumption", "total_direct_energy_consumption"),
)

#: (daily counter, power field, sign that makes the power positive into it).
COUNTER_POWERS: tuple[tuple[str, str, float], ...] = (
    ("daily_pv_generation", "total_dc_power", 1.0),
    ("daily_imported_energy", "export_power_raw", -1.0),
    ("daily_exported_energy", "export_power_raw", 1.0),
    ("daily_battery_charge", "battery_power", -1.0),
    ("daily_battery_discharge", "battery_power", 1.0),
)

#: The inverter's own history -> the daily counter that fills it.
HISTORY_QUANTITIES: dict[str, str] = {
    "pv_generation": "daily_pv_generation",
    "direct_consumption": "daily_direct_energy_consumption",
    "export_from_pv": "daily_exported_energy_from_pv",
}
HISTORY_CLOCK = ("system_clock_year", "system_clock_month")


def history_fields(quantity: str) -> tuple[str, ...]:
    """Return the field names of a quantity's twelve months."""
    return tuple(f"{quantity}_month_{month:02d}" for month in range(1, 13))


def history_years(quantity: str) -> tuple[str, ...]:
    """Return the field names of a quantity's years."""
    return tuple(
        f"{quantity}_year_{HISTORY_FIRST_YEAR + i}" for i in range(HISTORY_YEARS)
    )


def this_month(quantity: str) -> Callable[[Values], float | None]:
    """Return a reader of the inverter's own total for the current month."""

    def rate(values: Values) -> float | None:
        month = reading(values, "system_clock_month")
        if month is None or not 1 <= int(month) <= 12:
            return None
        return reading(values, f"{quantity}_month_{int(month):02d}")

    return rate


def year_contains_month(
    _previous: Values, current: Values, _at: datetime
) -> tuple[bool, str] | None:
    """Judge that this year's PV total is no less than this month's.

    Not that it is the sum of its months: at gerd's it stands 1610 kWh above
    them, unexplained (wiki: energy-history). Not on 1 January, when the month
    may still be last January's beside a year of 0: one failure is for good.
    """
    if (
        reading(current, "system_clock_month") == 1
        and reading(current, "system_clock_day") == 1
    ):
        return None
    year = reading(current, "system_clock_year")
    month = this_month("pv_generation")(current)
    if year is None or month is None:
        return None
    total = reading(current, f"pv_generation_year_{int(year)}")
    if total is None:
        return None
    if month > total:
        return False, f"{month:g} kWh this month, {total:g} kWh this year"
    return True, ""


DAILY = tuple(daily for daily, _total in COUNTER_PAIRS)
TOTALS = tuple(total for _daily, total in COUNTER_PAIRS)


def totals_rise(
    previous: Values, current: Values, _at: datetime
) -> tuple[bool, str] | None:
    """Judge that no lifetime counter fell."""
    judged = False
    for name in TOTALS:
        before, now = reading(previous, name), reading(current, name)
        if before is None or now is None:
            continue
        judged = True
        if now < before:
            return False, f"{name} fell from {before:g} to {now:g}"
    return (True, "") if judged else None


#: Lifetime counters that cannot honestly pass each other, with why not.
#:
#: `(whole, part, why)`: the energy in `part` has already been counted in
#: `whole`, so a reading where the part stands above the whole is not an
#: unusual house, it is a register that is not holding what it says.
#:
#: This is the one check that costs no Modbus read at all and still finds a
#: broken word, which is why it is here: a counter whose **high** word is a
#: wrap short reads a number that is perfectly plausible on its own --
#: 14,844.2 kWh at bigz2012's -- and only standing it beside the discharge
#: total it has to contain says so (wiki: a-million-kwh-is-not-a-reading).
COUNTER_CONTAINMENTS: tuple[tuple[str, str, str], ...] = (
    (
        "total_battery_charge",
        "total_battery_charge_from_pv",
        "charging from PV is a part of charging",
    ),
    (
        "total_battery_charge",
        "total_battery_discharge",
        "a battery cannot give out more than it took in",
    ),
)

#: How far the part may stand above the whole before it is a finding, as a
#: fraction of the whole.
#:
#: Measured over the diagnosis corpus, not chosen. Four machines cross the
#: line honestly and all of them by a little: anonymous-33472554127 by 0.03 %,
#: sisu70 by 0.70 %, icefest by 2.06 %, and biergitkraft by 4.17 % of a
#: counter that has barely started. The two SH-RS on
#: SUNSTONE-H_B000.V002.P067 whose high word is a wrap short are out by
#: 32.4 % and 40.6 % (bigz2012) and 97.3 % and 99.4 % (brendan). Ten per cent
#: sits five times above the worst honest reading and three times below the
#: smallest broken one, which is as much room as eighty-nine inverter
#: documents can buy.
CONTAINMENT_MARGIN = 0.10

#: How far the counters must have run before the pair is judged, in kWh.
#: A house in its first weeks reads 4.8 kWh charged against 5.0 kWh
#: discharged (biergitkraft's), where a tenth of a kilowatt-hour of
#: bookkeeping is a percentage that means nothing.
COUNTER_FLOOR_KWH = 100.0


def counters_contain(
    _previous: Values, current: Values, _at: datetime
) -> tuple[bool, str] | None:
    """Judge that no lifetime counter stands above one that contains it.

    Judged on one poll: the previous reading is not used, because this is an
    arithmetic relation between registers read in the same block and not an
    event between two moments. That is what lets a diagnosis settle it from
    one run, where every other check here needs days.
    """
    judged = False
    for whole, part, why in COUNTER_CONTAINMENTS:
        big, small = reading(current, whole), reading(current, part)
        if big is None or small is None or small < COUNTER_FLOOR_KWH:
            continue
        judged = True
        if small > big * (1 + CONTAINMENT_MARGIN):
            return False, (
                f"{part} reads {small:g} kWh and {whole} only {big:g}: {why}, "
                f"so one of the two is holding a broken word"
            )
    return (True, "") if judged else None


#: The inverter's own clock, holding 5000-5005, as `observe` receives it.
#: Year, month, day, hour, minute, second, in the inverter's local time.
CLOCK_FIELDS: tuple[str, ...] = (
    "system_clock_year",
    "system_clock_month",
    "system_clock_day",
    "system_clock_hour",
    "system_clock_minute",
    "system_clock_second",
)

#: How far apart the two clocks must read before a sentence names both.
#: Below this they are the same clock seen a moment apart, and saying so
#: every night would be noise.
CLOCK_DIFFERS_S = 120.0


def _inverter_time(values: Values) -> datetime | None:
    """Return what the inverter's own clock last read, or None.

    Naive, because it is the inverter's local time and the inverter does not
    say which zone that is -- which is the whole point: it is the only clock
    its daily counters answer to.

    **Up to one poll of the clock component old**, 600 s by default, because
    `observe` is fed whatever the last poll of each component left.
    `DailyResets` advances it to the poll it judges.
    """
    found = readings(values, *CLOCK_FIELDS)
    if found is None:
        return None
    year, month, day, hour, minute, second = (int(part) for part in found)
    try:
        return datetime(year, month, day, hour, minute, second)  # noqa: DTZ001
    except ValueError:
        return None


def _clock_said(clock: datetime | None, at: datetime) -> tuple[datetime, str]:
    """Return the time to judge by, and how to name the clock it came from.

    A **measured** sentence rather than a derived one: where the two clocks
    disagree it prints both readings and leaves the arithmetic to the reader.
    A difference is not a fault -- nothing requires a Home Assistant to share
    its inverter's timezone -- so naming it is all this does. `clock` is the
    inverter's time **at this poll** (`DailyResets`), not its last reading:
    a reading 600 s old printed beside Home Assistant's time read as an
    eleven-minute offset at Omar's SH10T that was only the clock block's poll
    (`.wiki/wiki/sources/sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-winet-lan-summary.md`).
    """
    if clock is None:
        return at, f"{at:%H:%M} by Home Assistant's clock, the inverter's unread"
    here = at.replace(tzinfo=None)
    if abs((clock - here).total_seconds()) < CLOCK_DIFFERS_S:
        return clock, f"{clock:%H:%M}"
    return (
        clock,
        f"{clock:%H:%M} by the inverter's clock, where Home Assistant read {at:%H:%M}",
    )


def _near_midnight(at: datetime) -> bool:
    minutes = at.hour * 60 + at.minute
    return minutes >= 23 * 60 + 30 or minutes <= 30


#: What a counter may read and still have just reset, before the house has had
#: time to move anything, and the most a house moves per hour after that: about
#: what a 3 x 35 A connection carries. Measured: 0.7 kWh imported at 00:08 at
#: Mike Grant's SH15T, behind a counter that had fallen from 90.8.
_RESET_KWH = 0.5
_HOUSE_KW = 25.0


def _left_by_a_reset(when: datetime) -> float:
    """Return the most a counter that reset at the last midnight can read."""
    hours = when.hour + when.minute / 60
    # Just before midnight by a clock that runs behind: nothing has flowed yet.
    return _RESET_KWH + (_HOUSE_KW * hours if hours < 12 else 0.0)


def _short(name: str) -> str:
    """Drop the prefix every daily counter shares: eight in one sentence."""
    return name.removeprefix("daily_")


def daily_resets(
    previous: Values, current: Values, at: datetime, clock: datetime | None
) -> tuple[bool, str] | None:
    """Judge that a daily counter falls only at midnight, to what came since.

    The sentence names **every** counter that fell in this poll, and every
    one that is still standing, because it is also the measurement of
    whether the device resets them together. It matters beyond this check:
    `daily_consumed_energy` adds five of these counters up, so a poll that
    catches some reset and some not reads a day's energy as a deep negative
    (YAML package #708, #797). Whether such a poll exists is a property of
    the device, and this is where it is observed: a sentence naming one
    counter cannot tell an atomic reset from a staggered one, because the
    first counter to fall reads the same either way.

    **Judged on the inverter's clock, not on Home Assistant's.** A daily
    counter resets on the inverter's own midnight, and nothing requires a
    Home Assistant to share its inverter's timezone. Judged by the wrong one,
    a correct reset an hour away from the observer's midnight is reported as
    a counter falling at 23:04 -- which is what happened at the maintainer's
    house on two nights running, the readings checks' first failure anywhere
    and the inverter blameless
    (`.wiki/wiki/sources/mkaiser-midnight-reset-2026-11-17-summary.md`).
    Where the inverter's clock did not read, Home Assistant's is used and the
    sentence says so, because a window judged by an unnamed clock is worth
    less than one that names it. `clock` is the inverter's time at this poll,
    or None (`DailyResets`).
    """
    fell: list[str] = []
    missed: list[str] = []
    standing: list[str] = []
    when, said = _clock_said(clock, at)
    most = _left_by_a_reset(when)
    for name in DAILY:
        before, now = reading(previous, name), reading(current, name)
        if before is None or now is None:
            continue
        if now < before:
            fell.append(f"{_short(name)} {before:g}->{now:g}")
            if now > most:
                missed.append(_short(name))
        elif now > _RESET_KWH:
            standing.append(f"{_short(name)} {now:g}")
    if not fell:
        return None
    moved = ", ".join(fell)
    if not _near_midnight(when):
        return False, f"{moved} fell at {said}"
    if missed:
        return False, f"{moved} reset at {said}, {', '.join(missed)} not to zero"
    if standing:
        return True, f"{moved} reset at {said}, {', '.join(standing)} did not"
    return True, f"{moved} reset at {said}, the rest at zero"


@dataclass
class DailyResets(EventCheck):
    """`daily_resets`, judged on the inverter's clock as it reads at the poll.

    The clock block is polled every 600 s by default and the counters every
    10 s, so its last reading is up to ten minutes behind the counters it is
    judged with. Each new reading is noted with the time it was first seen,
    which is within one observation of the time it was read, and advanced
    from there. A clock read that fails keeps its last reading, and advancing
    it stays right.
    """

    _clock: datetime | None = None
    _clock_seen: datetime | None = None

    def __post_init__(self) -> None:
        """Judge with this check's own clock."""
        self.judge = self._judge

    def observe(self, values: Values, at: datetime) -> None:
        """Note a new clock reading, then judge the step."""
        clock = _inverter_time(values)
        if clock != self._clock:
            self._clock, self._clock_seen = clock, at
        super().observe(values, at)

    def _judge(
        self, previous: Values, current: Values, at: datetime
    ) -> tuple[bool, str] | None:
        clock = None
        if self._clock is not None and self._clock_seen is not None:
            clock = self._clock + (at - self._clock_seen)
        return daily_resets(previous, current, at, clock)


@dataclass
class SocDirection(EventCheck):
    """The state of charge moves the way the battery's power says.

    The battery's energy is integrated from its power (positive while
    discharging). Once a kilowatt-hour has moved one way and the level has
    moved a whole percent, the level must have gone the other way.

    At 100 % and at the minimum level the level cannot follow: what trickles
    in or out there is not integrated, or the next percent moved would be
    judged against energy that never could move it. The minimum level is
    read where the device has one, which is why it is not in `fields`.
    """

    _energy: float = 0.0
    _soc: float | None = None
    _at: float | None = None
    _power: float | None = None

    def interrupt(self) -> None:
        """Integrate nothing across what was not seen."""
        super().interrupt()
        self._at = None

    def observe(self, values: Values, at: datetime) -> None:
        """Integrate, and judge when enough has moved."""
        now = at.timestamp()
        soc = reading(values, "battery_level")
        power = reading(values, "battery_power")
        if (
            soc is None
            or power is None
            or self._at is None
            or self._power is None
            or self._soc is None
            or now - self._at > MAX_GAP_S
        ):
            self._energy, self._soc, self._at, self._power = 0.0, soc, now, power
            return
        floor = reading(values, "battery_min_soc")
        if soc >= 100.0 or (floor is not None and soc <= floor):
            self._energy, self._soc, self._at, self._power = 0.0, soc, now, power
            return
        self._energy += (power + self._power) / 2 * (now - self._at) / 3600.0 / 1000.0
        self._at, self._power = now, power
        moved = soc - self._soc
        if abs(self._energy) < 1.0 or abs(moved) < 1.0:
            return
        if (self._energy > 0) == (moved < 0):
            self.passes += 1
        else:
            sentence = (
                f"{abs(self._energy):.1f} kWh "
                f"{'out of' if self._energy > 0 else 'into'} the battery, "
                f"and the level went from {self._soc:g} to {soc:g} %"
            )
            if sentence not in self.failures:
                self.failures.append(sentence)
                del self.failures[:-MAX_FAILURES]
        self._energy, self._soc = 0.0, soc
