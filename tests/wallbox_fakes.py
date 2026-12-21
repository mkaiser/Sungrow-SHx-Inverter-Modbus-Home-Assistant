"""Fake wallboxes and houses, shared by the engine tests and the CLI tests.

`FakeWallbox` is a wallbox with a car on it, which can be wrong where the
wallbox capability test looks (`test_wallbox_capability_test.py` says how).
`FakeHouse` is an SH8.0RT managing an AC22E-01 with a car on it, as gerd's did,
and `WallboxSide` the wallbox's own registers beside it
(`test_wallbox_managed_test.py` says how).
"""

from __future__ import annotations

from modbus_connection import ModbusExceptionError, ServerDeviceFailureError

from sungrow_modbus.hybrid_inverter import ev_charger as ev
from sungrow_modbus.wallbox import capability_test as wct
from sungrow_modbus.wallbox.discovery import MODEL_NAME

from .conftest import FakeClock, encode_string

STALE_JUNK = 4242


class FakeWallbox:
    """An AC22E-01 with a car, as a `WallboxPort`."""

    def __init__(
        self,
        *,
        scale: float = 0.1,
        charging: bool = True,
        car_max_a: float = 13.0,
        setting: int = 160,
        rated: int = 320,
        name: str = "AC22E-01",
        start_stop: int = 0,
        fresh: bool = True,
        stale: bool = True,
        refuse: set[int] | None = None,
        drop_writes_after: int | None = None,
        restore_fails: bool = False,
        until_first_write_reads_as: float | None = None,
        enabled: int = 1,
        phase: int = 0,
        phase_follows: bool = True,
        ignores_start_stop: bool = False,
        ignores_enable: bool = False,
        refuse_below_a: float | None = None,
        clamp_to_rating: bool = True,
        available_offset_a: float = 0.0,
        stays_on_after_stop: bool = False,
        driven: bool = False,
        stop_status: int = 4,
        car_stops_at_a: float | None = None,
        car_stop_status: int = 6,
        resumes_after_starts: int = 0,
        unplugs_on_stop: bool = False,
        clock: FakeClock | None = None,
        resumes_after_s: float = 0.0,
        started_by_itself: bool = False,
        stop_needs_a_change: bool = False,
        start_zeroes_current: bool = False,
        restore_lands_after_s: float | None = None,
    ) -> None:
        """Set the wallbox up; every argument is a way for it to be different.

        `stop_status` is what an offer under the pilot minimum leaves the
        wallbox in; `car_stops_at_a` is an offer, once something was written,
        at which the car ends its own session, leaving `car_stop_status`.
        `resumes_after_starts` is how many starts after a stop the car sleeps
        through, `resumes_after_s` how long it takes after the one it follows.
        `started_by_itself` is a car charging with the start/stop register at
        stop, which `stop_needs_a_change` then ignores a second stop on, and
        `start_zeroes_current` a wallbox whose start sets the current to 0.
        `restore_lands_after_s` is how long after its first write the house's
        own current reads back; until then the last offer does. Needs `clock`.
        """
        if started_by_itself:
            start_stop = wct.STOP_WORD
        self.running = started_by_itself
        self.restore_lands_after_s = restore_lands_after_s
        self._lands_at: float | None = None
        self.stop_needs_a_change = stop_needs_a_change
        self.start_zeroes_current = start_zeroes_current
        self.scale = scale
        self.stop_status = stop_status
        self.car_stops_at_a = car_stops_at_a
        self.car_stop_status = car_stop_status
        self.charging = charging
        self.car_max_a = car_max_a
        self.name = name
        self.fresh = fresh
        self.stale = stale
        self.refuse = refuse or set()
        self.drop_writes_after = drop_writes_after
        self.restore_fails = restore_fails
        self.rated = rated
        self.until_first_write_reads_as = until_first_write_reads_as
        self.holding = {
            wct.OUTPUT_CURRENT: setting,
            wct.START_STOP: start_stop,
            wct.ENABLED: enabled,
            wct.PHASE_SETPOINT: phase,
        }
        self.phase_follows = phase_follows
        self.ignores_start_stop = ignores_start_stop
        self.ignores_enable = ignores_enable
        self.refuse_below_a = refuse_below_a
        self.clamp_to_rating = clamp_to_rating
        self.available_offset_a = available_offset_a
        self.stays_on_after_stop = stays_on_after_stop
        self.driven = driven
        self.fixed_phase = phase
        self.original = dict(self.holding)
        self.writes: list[tuple[int, int]] = []
        self._just_wrote = False
        self.resumes_after_starts = resumes_after_starts
        self.unplugs_on_stop = unplugs_on_stop
        self.clock = clock
        self.resumes_after_s = resumes_after_s
        self._sleeps_through = 0
        self._awake_at = 0.0
        self.plugged = True

    # -- the car -----------------------------------------------------------

    def _live(self) -> tuple[int, float]:
        """Return (status, amps the car draws) from what is set."""
        if self.holding[wct.ENABLED] == wct.DISABLED_WORD and not self.ignores_enable:
            return wct.DISABLED_STATUS, 0.0
        if not self.charging:
            return 1, 0.0
        if (
            self.holding[wct.START_STOP] == wct.STOP_WORD
            and not self.ignores_start_stop
            and not self.running
        ):
            return 5, 0.0
        if self._sleeps_through > 0 or (
            self.clock is not None and self.clock.now < self._awake_at
        ):
            return 5, 0.0
        scale = self.scale
        if self.until_first_write_reads_as is not None and not self.writes:
            scale = self.until_first_write_reads_as
        offered = self.holding[wct.OUTPUT_CURRENT] * scale
        if offered < wct.MIN_CURRENT_A:
            return self.stop_status, 0.0
        if (
            self.car_stops_at_a is not None
            and self.writes
            and offered >= self.car_stops_at_a
        ):
            return self.car_stop_status, 0.0
        return 3, min(offered, self.car_max_a)

    # -- the port ----------------------------------------------------------

    async def read(self, space: str, address: int, count: int) -> list[int]:
        """Read on the open session, stale straight after a write."""
        words = self._words(space, address, count)
        if space == "holding" and self.stale and self._just_wrote:
            self._just_wrote = False
            return [STALE_JUNK] * count
        return words

    async def read_fresh(self, space: str, address: int, count: int) -> list[int]:
        """Read on a new session, which is never stale."""
        return self._words(space, address, count)

    def _words(self, space: str, address: int, count: int) -> list[int]:
        if (
            self._lands_at is not None
            and self.clock is not None
            and self.clock.now >= self._lands_at
        ):
            self.holding[wct.OUTPUT_CURRENT] = self.original[wct.OUTPUT_CURRENT]
        if self.driven and space == "holding" and address == wct.OUTPUT_CURRENT:
            # An inverter's energy management ramps the setting while a car
            # charges, about 0.7 A at a time (gerd, 2026-11-14).
            self.holding[address] += 7
        if space == "holding":
            return [self.holding.get(address + i, 0) for i in range(count)]
        if address == MODEL_NAME.address:
            return encode_string(self.name, MODEL_NAME.length)
        status, amps = self._live()
        counts = round(amps / wct.SCALE_THIS_PROJECT)
        single = self.holding[wct.PHASE_SETPOINT] == 1 and self.phase_follows
        other = 0 if single else counts
        word = self.holding[wct.OUTPUT_CURRENT]
        if self.clamp_to_rating:
            word = min(word, self.rated)
        available = word + round(self.available_offset_a / wct.SCALE_THIS_PROJECT)
        table: dict[int, int] = {
            wct.RATED_CURRENT: self.rated,
            wct.PHASE_ACTUAL: (
                self.holding[wct.PHASE_SETPOINT]
                if self.phase_follows
                else self.fixed_phase
            ),
            wct.PHASE_A_CURRENT: counts,
            wct.PHASE_B_CURRENT: other,
            wct.PHASE_C_CURRENT: other,
            wct.CHARGING_POWER: round(amps * 230 * 3) & 0xFFFF,
            wct.CHARGING_POWER + 1: round(amps * 230 * 3) >> 16,
            wct.CHARGING_STATUS_ADDRESS: status,
            wct.AVAILABLE_CURRENT: available,
            wct.PILOT: 594 if self.plugged else 1190,
        }
        return [table.get(address + i, 0) for i in range(count)]

    async def write(self, address: int, word: int) -> None:
        """Write a word, or refuse, or lose the link."""
        if address in self.refuse:
            raise ModbusExceptionError(4, "illegal data value")
        if (
            address == wct.OUTPUT_CURRENT
            and self.refuse_below_a is not None
            and word * wct.SCALE_THIS_PROJECT < self.refuse_below_a
        ):
            raise ModbusExceptionError(3, "illegal data value")
        if self.drop_writes_after is not None and len(self.writes) >= (
            self.drop_writes_after
        ):
            raise TimeoutError("the link dropped")
        if self.restore_fails and word == self.original[address]:
            raise TimeoutError("the link dropped")
        self.writes.append((address, word))
        if (
            self.restore_lands_after_s is not None
            and self.clock is not None
            and address == wct.OUTPUT_CURRENT
            and word == self.original[address]
        ):
            if self._lands_at is None:
                self._lands_at = self.clock.now + self.restore_lands_after_s
            return
        changed = self.holding[address] != word
        self.holding[address] = word
        self._just_wrote = True
        if address == wct.START_STOP and self.stop_needs_a_change and not changed:
            return
        if address == wct.START_STOP and not self.ignores_start_stop:
            self._start_or_stop(word)

    def _start_or_stop(self, word: int) -> None:
        """Let the car sleep, resume or leave, as it was set up to."""
        self.running = False
        if word == wct.START_WORD and self.start_zeroes_current:
            self.holding[wct.OUTPUT_CURRENT] = 0
        if word == wct.STOP_WORD:
            self._sleeps_through = self.resumes_after_starts + 1
            if self.unplugs_on_stop:
                self.plugged = self.charging = False
            return
        self._sleeps_through = max(0, self._sleeps_through - 1)
        if self.clock is not None:
            self._awake_at = self.clock.now + self.resumes_after_s


class FakeHouse:
    """The inverter's block at unit 1 and the wallbox's live registers."""

    def __init__(
        self,
        *,
        mode: int = ev.FAST,
        user_current: int = 160,
        charging: bool = True,
        car_max_a: float = 16.0,
        rated: int = 320,
        floor_refused: bool = True,
        sleeps_after_stop: bool = False,
        restore_refused: bool = False,
        lose_inverter_after: int | None = None,
        off_delay: float | None = None,
        clock: FakeClock | None = None,
    ) -> None:
        """Set the house up; every argument is a way for it to be different."""
        self.block = {
            ev.CHARGING: ev.ON if charging else ev.OFF,
            ev.MODE: mode,
            ev.USER_CURRENT: user_current,
            ev.GRID_SURPLUS: ev.OFF,
        }
        self.original = dict(self.block)
        self.session = charging
        self.car_max_a = car_max_a
        self.rated = rated
        self.floor_refused = floor_refused
        self.sleeps_after_stop = sleeps_after_stop
        self.asleep = False
        self.restore_refused = restore_refused
        self.lose_inverter_after = lose_inverter_after
        self.writes: list[tuple[int, int]] = []
        self.off_delay = off_delay
        self.clock = clock or FakeClock()
        self.pending_off: float | None = None

    def _settle(self) -> None:
        if self.pending_off is not None and self.clock.now >= self.pending_off:
            self.pending_off = None
            self.block[ev.CHARGING] = ev.OFF
            self.session = False

    # -- the car -------------------------------------------------------------

    def _offer_a(self) -> float:
        if self.block[ev.MODE] == ev.USER_DEFINED:
            return self.block[ev.USER_CURRENT] * ev.AMPS_PER_COUNT
        return self.rated * 0.1

    def _live(self) -> tuple[int, float]:
        self._settle()
        if not self.session:
            return (5 if self.asleep else 6), 0.0
        return 3, max(0.0, min(self._offer_a(), self.car_max_a) - 0.5)

    # -- the inverter, unit 1 -------------------------------------------------

    async def read(self, address: int, count: int) -> list[int]:
        """Read the inverter's holding block."""
        self._settle()
        return [self.block.get(address + i, 0) for i in range(count)]

    async def write(self, address: int, word: int) -> None:
        """Write as gerd's inverter answered."""
        if self.lose_inverter_after is not None and len(self.writes) >= (
            self.lose_inverter_after
        ):
            raise TimeoutError("the link dropped")
        if self.restore_refused and word == self.original.get(address) and self.writes:
            raise ServerDeviceFailureError(4, "server device failure")
        if address == ev.USER_CURRENT:
            if self.block[ev.MODE] != ev.USER_DEFINED:
                raise ServerDeviceFailureError(4, "server device failure")
            if word < 60 and self.floor_refused:
                raise ServerDeviceFailureError(4, "server device failure")
        self.writes.append((address, word))
        old = self.block.get(address)
        self.block[address] = word
        if address == ev.MODE:
            if word == ev.USER_DEFINED:
                self._on()
            elif (old, word) in ((ev.USER_DEFINED, ev.FAST), (ev.FAST, ev.PV_SURPLUS)):
                if self.off_delay is None:
                    self.block[ev.CHARGING] = ev.OFF
                    self.session = False
                else:
                    self.pending_off = self.clock.now + self.off_delay
        elif address == ev.CHARGING:
            if word == ev.ON:
                self._on()
            else:
                self.session = False
                self.asleep = self.sleeps_after_stop

    def _on(self) -> None:
        self.block[ev.CHARGING] = ev.ON
        if not self.asleep:
            self.session = True


class WallboxSide:
    """The wallbox, read only."""

    def __init__(self, house: FakeHouse) -> None:
        """Read what the house's car is doing."""
        self.house = house

    async def read(self, space: str, address: int, count: int) -> list[int]:
        """Answer the model name, the rating, the status and the phase currents."""
        if address == MODEL_NAME.address:
            return encode_string("AC22E-01", MODEL_NAME.length)
        status, amps = self.house._live()
        table = {
            wct.RATED_CURRENT: self.house.rated,
            wct.CHARGING_STATUS_ADDRESS: status,
            wct.PHASE_A_CURRENT: round(amps * 10),
            wct.PHASE_B_CURRENT: round(amps * 10),
            wct.PHASE_C_CURRENT: round(amps * 10),
        }
        return [table.get(address + i, 0) for i in range(count)]
