"""The inverter's EV charger block, held to what gerd's inverter did on 2026-11-14."""

from __future__ import annotations

import asyncio

from modbus_connection.mock import MockModbusConnection
import pytest

from sungrow_modbus.hybrid_inverter import ev_charger as ev


def test_the_protocol_addresses_are_the_ones_written_on_site() -> None:
    """The writes that worked went to protocol 33539, 33540, 33544 and 33549."""
    assert (ev.CHARGING, ev.MODE, ev.USER_CURRENT, ev.GRID_SURPLUS) == (
        33539,
        33540,
        33544,
        33549,
    )
    fields = ev.EvChargerControl.declared_fields
    assert fields["ev_charger_charging_raw"].address == ev.CHARGING
    assert fields["ev_charger_mode_raw"].address == ev.MODE
    assert fields["ev_charger_user_current"].address == ev.USER_CURRENT
    assert fields["ev_charger_grid_purchase_raw"].address == ev.GRID_SURPLUS


def test_the_block_decodes_what_was_read() -> None:
    """13:17, user defined at 10 A, charging: 170, 163, 0, 0, 0, 100 ... 85."""
    words = [170, 163, 0, 0, 0, 100, 0, 0, 0, 0, 85]
    unit = MockModbusConnection().for_unit(1)
    unit.holding = {ev.CHARGING + i: word for i, word in enumerate(words)}
    block = ev.EvChargerControl(unit)
    asyncio.run(block.async_update())

    assert block.ev_charger_charging is True
    assert block.ev_charger_mode == "user_defined"
    assert block.ev_charger_user_current == pytest.approx(10.0)
    assert block.ev_charger_grid_purchase_raw == ev.OFF


def test_the_user_defined_window_is_read_as_wall_clock_times() -> None:
    """Gerd's at 22:40 on 2026-11-20: the app's whole-day window, as left at 18:40.

    33538-33550 read 85, 161, 170, 160, 19, 29188, 27392, 160, 36224, 27391,
    57088, 27392, 85: 2026-11-20 00:00 to 2026-11-21 00:00, local time stored
    as if it were UTC.
    """
    words = [170, 160, 19, 29188, 27392, 160, 36224, 27391, 57088, 27392, 85]
    unit = MockModbusConnection().for_unit(1)
    unit.holding = {ev.CHARGING + i: word for i, word in enumerate(words)}
    block = ev.EvChargerControl(unit)
    asyncio.run(block.async_update())

    assert block.ev_charger_window == ("00:00", "24:00")
    assert block.ev_charger_user_current == pytest.approx(16.0)


#: 2026-11-20 00:00, as the inverter stores it.
MIDNIGHT = 1795132800


@pytest.mark.parametrize(
    ("start", "end", "times"),
    [
        (MIDNIGHT + 18 * 3600 + 1800, MIDNIGHT + 22 * 3600, ("18:30", "22:00")),
        (MIDNIGHT + 22 * 3600, MIDNIGHT + 30 * 3600, ("22:00", "06:00")),
        (MIDNIGHT, MIDNIGHT + 86400, ("00:00", "24:00")),
    ],
)
def test_a_window_is_its_two_times(start: int, end: int, times: tuple) -> None:
    assert ev.window_times(start, end) == times


@pytest.mark.parametrize(
    ("start", "end"),
    [
        (0, 0),
        (None, None),
        (MIDNIGHT, MIDNIGHT),
        (MIDNIGHT + 3600, MIDNIGHT),
        (MIDNIGHT, MIDNIGHT + 2 * 86400),
    ],
)
def test_no_window_anybody_set_is_none(start: int | None, end: int | None) -> None:
    """A dongle's 0, an end not after the start, or longer than a day."""
    assert ev.window_times(start, end) is None


@pytest.mark.parametrize(
    ("amps", "word"), [(6.0, 60), (8.0, 80), (10.0, 100), (12.0, 120), (32.0, 320)]
)
def test_a_current_inside_the_range_is_written_at_a_tenth_of_an_ampere(
    amps: float, word: int
) -> None:
    assert ev.user_current_word(amps, 32.0) == word


@pytest.mark.parametrize("amps", [5.0, 0.0, 33.0])
def test_a_current_outside_six_amperes_to_the_rating_is_never_written(
    amps: float,
) -> None:
    """5 A was refused by the inverter; 33 A it took, so the cap is ours."""
    with pytest.raises(ValueError):
        ev.user_current_word(amps, 32.0)


def test_a_mode_that_ends_the_session_is_followed_by_charging_on() -> None:
    """User defined to fast charge ended the session; charging on started it again."""
    assert ev.mode_writes(ev.FAST, charge=True) == [
        (ev.MODE, ev.FAST),
        (ev.CHARGING, ev.ON),
    ]
    assert ev.mode_writes(ev.PV_SURPLUS, charge=True)[-1] == (ev.CHARGING, ev.ON)
    assert ev.mode_writes(ev.FAST, charge=False) == [(ev.MODE, ev.FAST)]


def test_user_defined_mode_switches_charging_on_by_itself() -> None:
    assert ev.mode_writes(ev.USER_DEFINED, charge=True) == [(ev.MODE, ev.USER_DEFINED)]


def test_charging_that_was_off_stays_off_after_user_defined() -> None:
    """To user defined switched charging on even from off: it is put back."""
    assert ev.mode_writes(ev.USER_DEFINED, charge=False) == [
        (ev.MODE, ev.USER_DEFINED),
        (ev.CHARGING, ev.OFF),
    ]


def test_an_unknown_mode_is_never_written() -> None:
    with pytest.raises(ValueError):
        ev.mode_writes(164, charge=True)


@pytest.mark.parametrize(
    ("mode", "managed"),
    [(160, True), (161, True), (163, True), (0, None), (None, None), (9999, None)],
)
def test_a_managed_wallbox_is_told_only_by_a_named_mode(
    mode: int | None, managed: bool | None
) -> None:
    """With the access port unread, a named mode is the only sign left."""
    assert ev.manages_a_wallbox(mode) is managed


def test_the_charger_access_port_sits_just_below_the_block() -> None:
    """Register 33539, read with the block, never written."""
    field = ev.EvChargerControl.declared_fields["ev_charger_access_port_raw"]
    assert field.address == ev.ACCESS_PORT == ev.CHARGING - 1


@pytest.mark.parametrize(
    ("port", "on_port"),
    [(0xA1, True), (0xA2, True), (0x55, False), (0, None), (None, None), (7, None)],
)
def test_only_a_port_couples_a_wallbox(port: int | None, on_port: bool | None) -> None:
    """gerd's, 2026-11-29: 161 RS485-1, 162 RS485-2, 85 Off; 0 says nothing."""
    assert ev.wallbox_on_port(port) is on_port


@pytest.mark.parametrize(
    ("mode", "port", "managed"),
    [
        (ev.PV_SURPLUS, 0x55, False),
        (ev.FAST, 0xA1, True),
        (ev.FAST, 0xA2, True),
        (ev.FAST, 0, True),
        (9999, 0xA1, None),
        (None, 0xA1, None),
    ],
)
def test_the_access_port_outranks_the_mode(
    mode: int | None, port: int, managed: bool | None
) -> None:
    """Off is no wallbox, though the mode reads its factory PV surplus."""
    assert ev.manages_a_wallbox(mode, port) is managed
