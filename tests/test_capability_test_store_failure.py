"""A snapshot store that fails is reported as itself, never as a lost link.

A full disk raises `OSError`, as a lost connection does. Caught as a lost
link, the run said "the run ended on a lost link" and sent its owner to debug
the network instead of the disk. The store's failure is told apart by where it
came from (`SnapshotNotSaved`), so a store raising a `ConnectionError` is
still the store's, and a link raising an `OSError` still the link's.
"""

from __future__ import annotations

import errno
import logging
from typing import Any

from modbus_connection.mock import MockModbusUnit
import pytest

from sungrow_modbus import SungrowInverter
from sungrow_modbus.capability_test import CapabilityTest, Options, Snapshot

from .conftest import FakeClock

LOST_LINK = "no restart: the run ended on a lost link"
START_STOP = 12999


def _writes(unit: MockModbusUnit) -> list[tuple[int, int]]:
    """Record every word the run sends, as (address, word)."""
    sent: list[tuple[int, int]] = []

    def note(event: Any) -> None:
        sent.extend(
            (event.address + offset, word) for offset, word in enumerate(event.values)
        )

    unit.on_write(note)
    return sent


@pytest.mark.parametrize(
    "error",
    [
        OSError(errno.ENOSPC, "No space left on device", "/home/someone/snap.json"),
        # A store on a network share: an `OSError` a link would raise too.
        ConnectionResetError(errno.ECONNRESET, "Connection reset by peer"),
    ],
    ids=["disk-full", "connection-error"],
)
async def test_a_store_failing_mid_run_is_reported_and_everything_goes_back(
    full_unit: MockModbusUnit, error: OSError, caplog: pytest.LogCaptureFixture
) -> None:
    """The run stops, restores, exits 1, and says the snapshot was not saved."""
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    before = dict(full_unit.holding)
    sent = _writes(full_unit)

    async def fills_up(snapshot: Snapshot) -> None:
        # The save before the second control the run moves: one has been
        # written by then, and must go back.
        if len(snapshot.moved or ()) >= 2:
            raise error

    run = CapabilityTest(
        inverter,
        options=Options(restart=True),
        clock=FakeClock(),
        on_snapshot=fills_up,
    )

    with caplog.at_level(logging.WARNING):
        outcome = await run.async_run()

    assert any(before.get(address) != word for address, word in sent), (
        "the store failed before any write changed the house"
    )
    assert outcome.code == 1
    assert outcome.conditions["snapshot_not_saved"] == (
        f"{type(error).__name__}: {error.strerror}"
    )
    assert "failed" not in outcome.conditions
    assert LOST_LINK not in outcome.unestablished
    assert any("snapshot could not be saved" in line for line in outcome.unestablished)
    assert "no restart: the snapshot could not be saved" in " ".join(
        outcome.unestablished
    )
    assert outcome.restores
    assert not outcome.not_restored
    assert all(word != 0xCE for address, word in sent if address == START_STOP), (
        "no stop went out"
    )
    # A register the mock was never given reads 0, and the restore writes that.
    assert [
        address
        for address in {*before, *full_unit.holding} - {START_STOP}
        if full_unit.holding.get(address, 0) != before.get(address, 0)
    ] == []
    # The path is for the person at the terminal, not for the published block.
    if error.filename:
        assert error.filename not in str(outcome.conditions)
        assert any(error.filename in record.getMessage() for record in caplog.records)


async def test_a_store_failing_at_the_first_save_means_no_write(
    full_unit: MockModbusUnit,
) -> None:
    """No snapshot on disk, no write: the before-state's save failed."""
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    sent = _writes(full_unit)

    async def full(_snapshot: Snapshot) -> None:
        raise OSError(errno.ENOSPC, "No space left on device")

    run = CapabilityTest(
        inverter,
        options=Options(restart=True),
        clock=FakeClock(),
        on_snapshot=full,
    )

    outcome = await run.async_run()

    assert sent == []
    assert outcome.code == 1
    assert "snapshot_not_saved" in outcome.conditions
    assert "failed" not in outcome.conditions
    assert LOST_LINK not in outcome.unestablished


async def test_a_lost_link_raising_an_os_error_is_still_a_lost_link(
    full_unit: MockModbusUnit,
) -> None:
    """The store working, the link's own `OSError` is the link's."""
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    saved: list[Snapshot] = []

    async def keep(snapshot: Snapshot) -> None:
        saved.append(snapshot)

    run = CapabilityTest(
        inverter,
        options=Options(restart=True),
        clock=FakeClock(),
        on_snapshot=keep,
    )

    async def lost() -> list[Any]:
        raise ConnectionResetError(errno.ECONNRESET, "Connection reset by peer")

    run._effects = lost  # type: ignore[method-assign]

    outcome = await run.async_run()

    assert saved, "the store was asked"
    assert outcome.code == 1
    assert "ConnectionResetError" in outcome.conditions["failed"]
    assert "snapshot_not_saved" not in outcome.conditions
    assert LOST_LINK in outcome.unestablished
