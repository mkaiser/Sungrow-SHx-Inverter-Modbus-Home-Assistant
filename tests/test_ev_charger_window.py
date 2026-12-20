"""The managed wallbox's user-defined window, as two time entities.

Registers 33546-33549: the window's start and end, each a 32-bit time, low
word first, the local wall-clock time as if UTC. Watched at gerd's on P022
(wiki: gerd-wallbox-2026-11-20-user-window, -test4): its start switches
charging on, its end ends the session and moves it a day on, and it takes a
write only in mode 163 and only as one four-word write.

Granted on the firmware where the integration's own write was read back
(gerd's P022, 2026-12-13), and nowhere else.
"""

from __future__ import annotations

from datetime import UTC, datetime

from modbus_connection.mock import MockModbusUnit, WriteEvent
import pytest

from homeassistant.components.time import (
    ATTR_TIME,
    DOMAIN as TIME_DOMAIN,
    SERVICE_SET_VALUE,
)
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from sungrow_modbus.hybrid_inverter import capabilities, ev_charger as ev
from sungrow_modbus.hybrid_inverter.capabilities import Capability

from .test_ev_charger_entities import UNWATCHED, WATCHED, _entity_id, _setup


def _words(start: str, end: str) -> list[int]:
    """Return the four words of a window on 2026-11-20, as the app wrote one."""
    words: list[int] = []
    for text in (start, end):
        minutes = ev.window_minutes(text)
        at = datetime(2026, 11, 20, tzinfo=UTC).timestamp() + minutes * 60
        words += [int(at) & 0xFFFF, int(at) >> 16]
    return words


def _decoded(words: list[int]) -> tuple[str, str] | None:
    return ev.window_times(words[0] | words[1] << 16, words[2] | words[3] << 16)


def test_the_app_s_save_is_what_a_write_from_here_sends() -> None:
    """The app's 16:30..17:30, saved at 16:25:34 on 2026-11-20 (gerd's)."""
    now = datetime(2026, 11, 20, 16, 25, 34, tzinfo=UTC)
    assert ev.window_words(16 * 60 + 30, 17 * 60 + 30, now) == _words("16:30", "17:30")
    # The restore at 18:40: a whole day, today's midnight to tomorrow's.
    later = datetime(2026, 11, 20, 18, 40, 18, tzinfo=UTC)
    assert ev.window_words(0, ev.DAY, later) == _words("00:00", "24:00")


def test_a_window_whose_end_has_passed_is_written_for_tomorrow() -> None:
    words = ev.window_words(10 * 60, 11 * 60, datetime(2026, 11, 20, 12, 0, tzinfo=UTC))
    start = datetime.fromtimestamp(words[0] | words[1] << 16, UTC)
    assert start == datetime(2026, 11, 21, 10, 0, tzinfo=UTC)


@pytest.mark.parametrize(
    ("start", "end", "problem"),
    [
        (600, 660, None),
        (0, ev.DAY, None),
        (660, 600, "order"),
        (600, ev.DAY + 10, "order"),
        (605, 700, "step"),
        (600, 650, "short"),
    ],
)
def test_only_what_the_app_s_dial_sets(start: int, end: int, problem: str) -> None:
    assert ev.window_problem(start, end) == problem


@pytest.fixture
def granted() -> None:
    """Check the tests run on the firmware the write was read back on."""
    assert capabilities.CONFIRMED_ON_FIRMWARE[
        Capability.EV_CHARGER_WINDOW_CONTROL
    ] == frozenset({WATCHED})


def _hold(unit: MockModbusUnit, start: str, end: str) -> None:
    for offset, word in enumerate(_words(start, end)):
        unit.holding[ev.WINDOW + offset] = word


async def _set(hass: HomeAssistant, key: str, value: str) -> None:
    await hass.services.async_call(
        TIME_DOMAIN,
        SERVICE_SET_VALUE,
        {ATTR_ENTITY_ID: _entity_id(hass, "time", key), ATTR_TIME: value},
        blocking=True,
    )


async def test_firmware_nobody_watched_has_none(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    _hold(sungrow_unit, "16:30", "17:30")
    await _setup(hass, sungrow_unit, mode=ev.USER_DEFINED, firmware=UNWATCHED)
    assert _entity_id(hass, "time", "ev_charger_window_start") is None


async def test_the_window_reads_as_two_times_and_a_whole_day_ends_at_midnight(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit, granted: None
) -> None:
    _hold(sungrow_unit, "16:30", "17:30")
    await _setup(hass, sungrow_unit, mode=ev.USER_DEFINED)
    start = hass.states.get(_entity_id(hass, "time", "ev_charger_window_start"))
    end = hass.states.get(_entity_id(hass, "time", "ev_charger_window_end"))
    assert (start.state, end.state) == ("16:30:00", "17:30:00")


async def test_one_end_moves_in_one_four_word_write(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit, granted: None
) -> None:
    _hold(sungrow_unit, "16:30", "17:30")
    await _setup(hass, sungrow_unit, mode=ev.USER_DEFINED)
    writes: list[WriteEvent] = []
    sungrow_unit.on_write(writes.append)

    await _set(hass, "ev_charger_window_end", "00:00:00")

    (write,) = writes
    assert (write.address, write.function_code, len(write.values)) == (
        ev.WINDOW,
        0x10,
        4,
    )
    assert _decoded(write.values) == ("16:30", "24:00")


async def test_refused_before_writing_outside_user_defined(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit, granted: None
) -> None:
    _hold(sungrow_unit, "16:30", "17:30")
    await _setup(hass, sungrow_unit, mode=ev.FAST)
    writes: list[WriteEvent] = []
    sungrow_unit.on_write(writes.append)

    with pytest.raises(ServiceValidationError) as raised:
        await _set(hass, "ev_charger_window_start", "08:00:00")

    assert raised.value.translation_key == "ev_charger_window_mode"
    assert raised.value.translation_placeholders["mode_entity"] == _entity_id(
        hass, "select", "ev_charger_mode"
    )
    assert writes == []


@pytest.mark.parametrize("value", ["17:00:00", "16:35:00"])
async def test_a_window_the_app_cannot_set_is_refused(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit, granted: None, value: str
) -> None:
    """Under an hour, or off the 10-minute dial: nothing like it was watched."""
    _hold(sungrow_unit, "16:30", "17:30")
    await _setup(hass, sungrow_unit, mode=ev.USER_DEFINED)
    writes: list[WriteEvent] = []
    sungrow_unit.on_write(writes.append)

    with pytest.raises(ServiceValidationError) as raised:
        await _set(hass, "ev_charger_window_start", value)

    assert raised.value.translation_key == "ev_charger_window_invalid"
    assert writes == []


async def test_the_other_end_goes_out_as_the_app_last_set_it(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit, granted: None
) -> None:
    """Both ends are one write, so a stale one would undo the app's."""
    _hold(sungrow_unit, "16:30", "17:30")
    await _setup(hass, sungrow_unit, mode=ev.USER_DEFINED)
    _hold(sungrow_unit, "14:00", "17:30")
    writes: list[WriteEvent] = []
    sungrow_unit.on_write(writes.append)

    await _set(hass, "ev_charger_window_end", "20:00:00")

    (write,) = writes
    assert _decoded(write.values) == ("14:00", "20:00")
