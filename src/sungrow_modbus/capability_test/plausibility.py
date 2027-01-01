"""Readings checked against each other and against physics, over days.

The capability test's leg B catches a wrong scale on a register the run
writes. Most registers are only read, and a sensor whose scale is a decade off
reads a plausible number every time: 4.2 kWh instead of 42, 23 V instead of
230. Nothing in a single reading can tell. Two readings that must agree can:
a power that is its voltage times its current, a daily counter that rises by
what its power integrated to, a meter whose phases add up to its total.

This module holds those relations. It is fed one poll's readings at a time
(`Plausibility.observe`), keeps what each check saw, and says per check what
the collection has established so far, in the capability test's own verdict
words, so the ledger's counters and summary count it with the writes:

- `MATCH` once enough observations agree;
- `SCALED` when their median is a clean decade off, `SIGN_INVERTED` when it is
  minus one: the findings this exists for;
- `INCONCLUSIVE` when the median is neither. Losses, reactive power and
  polling skew move these ratios by percents, so a ratio that is merely off
  is a question for a person, never a failure;
- `OFF_BY` when a rule is broken rather than a ratio: a lifetime counter
  that falls, a daily counter that sticks, a running state not in the table;
- `NO_EFFECT` for a tracker that reads 0 V in full daylight.

Each check names what it needs (`Check.needs`) and counts only the moments
that meet it, so a collection over days answers what one reading cannot: the
battery check needs a battery moving, the energy checks a kilowatt-hour of
flow, the reset check a midnight.

Read only. Nothing here talks to a device, to Home Assistant or to a file;
the state is a plain mapping (`as_dict`, `from_dict`) for a driver to keep.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from typing import Any, Self

from .plausibility_checks import (
    Check,
    CounterCheck,
    DailyKeepsUp,
    EventCheck,
    RatioCheck,
    RunningStates,
    TrackerCheck,
    Values,
)
from .plausibility_relations import (
    CLOCK_FIELDS,
    COUNTER_PAIRS,
    COUNTER_POWERS,
    DAILY,
    HISTORY_CLOCK,
    HISTORY_QUANTITIES,
    TOTALS,
    DailyResets,
    SocDirection,
    ac_vi,
    balance,
    battery_vi,
    counter_rate,
    counters_contain,
    history_fields,
    history_years,
    meter_export,
    meter_phases,
    mppt_vi,
    power_rate,
    this_month,
    totals_rise,
    year_contains_month,
)

#: Bumped when the shape of `as_dict` changes. A stored state of another
#: schema is dropped, and the collection starts again.
SCHEMA = 1

#: What each check's own logic is on, where it has been corrected since a
#: house may have kept evidence judged by the old one. A check absent here is
#: on revision 1 and has never been corrected.
#:
#: Why per check and not a `SCHEMA` bump: the shape is unchanged, and a bump
#: throws away *every* check's evidence at every house -- days of ratios and
#: trails that are still perfectly good -- to correct one. A stored state
#: under a different revision is dropped for **that check alone**, which is
#: what `CHECK_REVISIONS` does for the write paths (`coverage.py`) and what
#: the write paths' row needs here: a corrected check must forget what it
#: judged by the rule it no longer runs, or its verdict outlives the fix.
#:
#: These are read, not re-asked: a readings check is fed by ordinary polling,
#: so a dropped row fills itself again without anybody pressing anything.
CHECK_REVISIONS: dict[str, int] = {
    # 2 since 2026-11-19: it judged the fall by Home Assistant's clock, and
    # a daily counter resets on the inverter's. A house whose Home Assistant
    # keeps a different timezone recorded a correct reset as a failure, one
    # a night, and a readings check that has failed counts as answered -- so
    # the row would have stayed red behind the fix.
    # 3 since 2026-12-10: a counter that had reset and already counted more
    # than 0.5 kWh by the next poll read as one that did not reach zero.
    "daily counters reset at midnight": 3,
    # 2 since 2026-11-19 for both trackers: a voltage above 50 V was taken as
    # a string, and an unloaded input drifts past that -- *matched* for a
    # floating `mppt4` at Maximo101's SH10RS. The rule now asks for current
    # with the voltage, so what the old one gathered cannot be reused: its
    # polls were never sorted by current.
    "mppt3 carries a string": 2,
    "mppt4 carries a string": 2,
    # 2 since 2026-11-29: the poll before a capability test was compared with
    # the one after it, and the test's own stop and start restarts a session
    # in between, so a session's energy "fell" (gerd's AC22E-01, twice on
    # 2026-11-25). A run now breaks every chain (`Plausibility.interrupt`),
    # and the failure the old feeding recorded has to go with it.
    "wallbox energy counters never fall": 2,
    # 2: the part could stand 10 % above the whole, and ST's honest counters
    # stand 17.0 % apart (`CONTAINMENT_MARGIN`, now 25 %): a failure the old
    # margin recorded would stay red behind the wider one.
    "lifetime battery counters contain each other": 2,
    # 2: energy that trickled in at 100 % or out at the minimum level was
    # integrated, and the next percent moved was judged against it.
    "battery level follows its power": 2,
}


def revision_of(name: str) -> int:
    """Return the revision of check `name` that this library runs."""
    return CHECK_REVISIONS.get(name, 1)


#: How a plausibility row is marked in a folded ledger's summary.
KIND = "plausibility"


def checks() -> list[Check]:
    """Return a fresh set of every check, in the order a person reads them."""
    out: list[Check] = [
        RatioCheck(
            name="power balance",
            needs="a house load of 500 W",
            minimum=30,
            fields=(
                "load_power",
                "total_dc_power",
                "battery_power",
                "export_power_raw",
            ),
            compute=balance,
            floor=500.0,
            tolerance=0.2,
            signed=True,
        ),
        RatioCheck(
            name="battery voltage times current",
            needs="the battery moving 300 W",
            minimum=20,
            fields=("battery_voltage", "battery_current", "battery_power"),
            compute=battery_vi,
        ),
        RatioCheck(
            name="tracker voltage times current",
            needs="PV above 300 W",
            minimum=20,
            fields=("mppt1_voltage", "mppt1_current", "total_dc_power"),
            compute=mppt_vi,
            tolerance=0.1,
        ),
        RatioCheck(
            name="phase voltage times current",
            needs="the inverter delivering 1000 W",
            minimum=20,
            fields=("phase_a_voltage", "phase_a_current", "total_active_power"),
            compute=ac_vi,
            floor=1000.0,
            tolerance=0.25,
        ),
        RatioCheck(
            name="meter phases add up",
            needs="300 W through the meter",
            minimum=20,
            fields=("meter_phase_a_active_power", "meter_active_power"),
            compute=meter_phases,
            tolerance=0.1,
            signed=True,
        ),
        RatioCheck(
            name="meter against export power",
            needs="300 W through the meter",
            minimum=20,
            fields=("meter_active_power", "export_power_raw"),
            compute=meter_export,
            tolerance=0.1,
        ),
    ]
    for daily, power, sign in COUNTER_POWERS:
        out.append(
            CounterCheck(
                name=f"{daily} against power",
                needs="three kilowatt-hours of flow",
                minimum=3,
                fields=(daily, power),
                counter=daily,
                rate=power_rate(power, sign),
            )
        )
    for daily, total in COUNTER_PAIRS:
        out.append(
            CounterCheck(
                name=f"{total} against {daily}",
                needs="2 kWh on the daily counter",
                minimum=2,
                fields=(daily, total),
                counter=daily,
                rate=counter_rate(total),
                integrate=False,
                step=2.0,
                tolerance=0.15,
            )
        )
    for quantity, daily in HISTORY_QUANTITIES.items():
        out.append(
            CounterCheck(
                name=f"{quantity} this month against {daily}",
                needs="10 kWh on the daily counter",
                minimum=2,
                # A month first: a house whose dongle refuses the history
                # has none, and does not wait for this check.
                fields=(*history_fields(quantity), daily, *HISTORY_CLOCK),
                counter=daily,
                rate=this_month(quantity),
                integrate=False,
                # Coarse, because the two are read ten minutes apart.
                step=5.0,
                tolerance=0.25,
            )
        )
    out += [
        EventCheck(
            name="history year contains its month",
            needs="the inverter's energy history",
            minimum=2,
            fields=(
                *history_fields("pv_generation"),
                *history_years("pv_generation"),
                *HISTORY_CLOCK,
            ),
            judge=year_contains_month,
        ),
        EventCheck(
            name="lifetime counters never fall",
            needs="a day of polls",
            minimum=1440,
            fields=TOTALS,
            judge=totals_rise,
        ),
        EventCheck(
            name="lifetime battery counters contain each other",
            needs="100 kWh through the battery",
            # Two polls, where its neighbours want hundreds: a relation
            # between registers read together is settled by reading them,
            # and the second poll is only an echo of the first. A failure
            # needs no minimum at all -- one poll out by a third is not a
            # house the collection has not seen enough of.
            minimum=2,
            # `total_battery_charge` first, so that a machine where it reads
            # past its ceiling (`model.ENERGY_CEILING_KWH`) and decodes as
            # None drops this row rather than waiting on it for ever. There
            # the ceiling has already refused the reading; this check is for
            # the broken word that reads plausibly.
            fields=(
                "total_battery_charge",
                "total_battery_charge_from_pv",
                "total_battery_discharge",
            ),
            judge=counters_contain,
        ),
        DailyResets(
            name="daily counters reset at midnight",
            needs="a midnight",
            minimum=1,
            # The inverter's clock comes with the counters, because it is the
            # clock they answer to. A daily counter stays first, so what
            # decides whether this check applies to a device is unchanged.
            fields=(*DAILY, *CLOCK_FIELDS),
        ),
        DailyKeepsUp(
            name="daily counters keep up with the totals",
            needs="10 kWh through the counters",
            minimum=100,
            # Import first: it is the pair #797 saw stuck, and every hybrid has
            # it, so what decides whether this check applies is the import pair.
            fields=("daily_imported_energy", "total_imported_energy"),
            pairs=tuple(
                sorted(COUNTER_PAIRS, key=lambda p: p[0] != "daily_imported_energy")
            ),
        ),
        SocDirection(
            name="battery level follows its power",
            needs="1 kWh into or out of the battery",
            minimum=2,
            fields=("battery_level", "battery_power"),
        ),
        RunningStates(
            name="running states",
            needs="a day of polls",
            minimum=1440,
            fields=("running_state_raw",),
        ),
    ]
    for tracker in ("mppt3", "mppt4"):
        out.append(
            TrackerCheck(
                name=f"{tracker} carries a string",
                needs="PV above 1000 W",
                minimum=30,
                fields=(f"{tracker}_voltage", "total_dc_power"),
                tracker=tracker,
            )
        )
    return out


#: Every field any check reads: what a driver collects for `observe`.
#:
#: More than the checks' own `fields`, which is the narrower list of what a
#: check *needs* to apply to a device. The names added here are read where
#: they answer and judged where they do not: `mppt3_current` and
#: `mppt4_current` are the tracker checks' discriminator, and a model that
#: reports neither keeps its tracker checks on the voltage rule rather than
#: losing them (`TrackerCheck`).
FIELDS: tuple[str, ...] = tuple(
    sorted(
        {name for check in checks() for name in check.fields}
        | {
            "battery_min_soc",
            "mppt2_voltage",
            "mppt2_current",
            "mppt3_current",
            "mppt4_current",
            "phase_b_voltage",
            "phase_b_current",
            "phase_c_voltage",
            "phase_c_current",
            "meter_phase_c_active_power",
            "meter_phase_b_active_power",
        }
    )
)


class Plausibility:
    """Every check, fed one poll at a time, and kept as a plain mapping."""

    def __init__(self) -> None:
        """Start with nothing seen."""
        self.checks = checks()
        self.observations = 0
        self.first: str | None = None
        self.last: str | None = None
        #: Checks whose first field has been read at least once. A field that
        #: is None at every poll is absent on this model (MPPT3 on an
        #: SH10RT), and a check that needs it is left out of the summary
        #: rather than reported as waiting for something that never comes.
        self._present: set[str] = set()

    def observe(self, values: Values, at: datetime) -> None:
        """Feed one poll to every check."""
        self.observations += 1
        stamp = at.isoformat()
        self.first = self.first or stamp
        self.last = stamp
        for check in self.checks:
            if values.get(check.fields[0]) is not None:
                self._present.add(check.name)
            check.observe(values, at)

    def interrupt(self) -> None:
        """Break every check's chain: the next poll is compared with nothing.

        For a run, which holds polling off and changes on purpose what the
        checks compare -- a wallbox's stop and start restarts its session's
        energy. A run shorter than `MAX_GAP_S` would otherwise have the poll
        after it judged against the one before it.
        """
        for check in self.checks:
            check.interrupt()

    def applies(self, check: Check) -> bool:
        """Whether this device has what `check` reads."""
        return check.name in self._present

    def summary(self) -> dict[str, dict[str, Any]]:
        """Return a row per applicable check, in the ledger's summary shape."""
        rows: dict[str, dict[str, Any]] = {}
        for check in self.checks:
            if not self.applies(check):
                continue
            verdict, detail = check.verdict()
            rows[check.name] = {
                "kind": KIND,
                "verdict": verdict,
                "detail": detail,
                "needs": check.needs,
                "established": verdict is not None,
                "read_at": self.last,
            }
        return rows

    def unsettled(self) -> list[tuple[str, str]]:
        """Return (check, what it needs) for every check still without a verdict."""
        return [
            (name, row["needs"])
            for name, row in self.summary().items()
            if row["verdict"] is None
        ]

    def document(self) -> dict[str, Any]:
        """Return the publishable block: verdicts and counts, no readings."""
        return {
            "schema": SCHEMA,
            "observations": self.observations,
            "first": self.first,
            "last": self.last,
            "checks": {
                name: {k: v for k, v in row.items() if k != "kind"}
                for name, row in self.summary().items()
            },
        }

    def as_dict(self) -> dict[str, Any]:
        """Return everything to keep across a restart.

        Each check's state carries the revision of the logic that produced
        it, so a later library can tell evidence it still stands behind from
        evidence it does not (`CHECK_REVISIONS`).
        """
        return {
            "schema": SCHEMA,
            "observations": self.observations,
            "first": self.first,
            "last": self.last,
            "present": sorted(self._present),
            "checks": {
                check.name: {**check.state(), "revision": revision_of(check.name)}
                for check in self.checks
            },
        }

    @classmethod
    def from_dict(cls, state: Mapping[str, Any] | None) -> Self:
        """Return a collection from `as_dict`, or a fresh one if it does not fit."""
        out = cls()
        if not state or state.get("schema") != SCHEMA:
            return out
        out.observations = int(state.get("observations") or 0)
        out.first = state.get("first")
        out.last = state.get("last")
        out._present = set(state.get("present") or [])
        kept = state.get("checks") or {}
        for check in out.checks:
            held = kept.get(check.name)
            if held is None:
                continue
            # Judged by logic this library no longer runs: dropped, and this
            # check alone starts again. A state written before revisions
            # existed reads as revision 1, which is what it was.
            if int(held.get("revision", 1)) != revision_of(check.name):
                continue
            check.load(held)
        return out
