"""What the band sweep does when a read fails, which is most of the time.

Over these bands a refusal is the *normal* answer -- they are mostly
"Reserved" -- so the failure paths are not edge cases here, they are the bulk
of the work. Driven through a fake read function rather than a mock inverter
because what is under test is the loop: how a failed block is retried, when it
falls back to reading singly, and what the budget does when it runs out.
"""

from collections.abc import Generator
from unittest.mock import patch

from modbus_connection import IllegalDataAddressError, ModbusTimeoutError
import pytest

from sungrow_modbus.dump import async_dump, block_count, decoded_fields, masked
from sungrow_modbus.wallbox.registers import COMPONENTS as WALLBOX_COMPONENTS

#: One band of 40 addresses, two blocks of 32 and 8. Small enough to read in
#: the head, which the real twelve are not.
BANDS = (("input", 100, 40, "a band to test with"),)


@pytest.fixture(autouse=True)
def no_waiting() -> Generator[None]:
    """Skip the retry pause, which is 1.5s and correct but slow in a test."""
    with patch("sungrow_modbus.dump.asyncio.sleep"):
        yield


async def test_a_band_that_answers_is_recorded_address_by_address() -> None:
    """Keyed by protocol address as a string, which is the document's shape."""

    async def read(space: str, address: int, count: int) -> list[int]:
        return [address + offset for offset in range(count)]

    dump = await async_dump(read, bands=BANDS)

    assert list(dump) == ["input", "no_answer"]
    assert dump["no_answer"] == []
    assert len(dump["input"]) == 40
    assert dump["input"]["100"] == 100
    assert dump["input"]["139"] == 139


async def test_one_bad_address_does_not_lose_the_block_around_it() -> None:
    """The whole reason the blocks are small and the fallback exists.

    A block of 32 containing one address the inverter will not answer would
    otherwise be recorded as 32 unknowns, which says nothing about the 31 that
    do answer. That is the difference between a dump and a map.
    """
    refused = 117

    async def read(space: str, address: int, count: int) -> list[int]:
        if address <= refused < address + count:
            raise IllegalDataAddressError
        return [address + offset for offset in range(count)]

    dump = await async_dump(read, bands=BANDS)

    assert dump["input"][str(refused)] is None
    assert dump["input"]["116"] == 116
    assert dump["input"]["118"] == 118
    assert sum(1 for value in dump["input"].values() if value is None) == 1
    # Refused, so it is not among the addresses that got no answer.
    assert dump["no_answer"] == []


async def test_a_timed_out_address_is_recorded_apart_from_a_refused_one() -> None:
    """Both are None in the band; only `no_answer` says which said nothing.

    A refusal is the device answering; a timeout says nothing about the
    register, so a generator must not read one as the other.
    """
    from modbus_connection import ServerDeviceBusyError

    from sungrow_modbus.dump import no_answer_addresses

    async def read(space: str, address: int, count: int) -> list[int]:
        if count > 1 and address <= 120 < address + count:
            raise ModbusTimeoutError
        if address in (110, 111, 112):
            raise ModbusTimeoutError
        if address == 115:
            raise ServerDeviceBusyError
        if address == 117:
            raise IllegalDataAddressError
        return [address + offset for offset in range(count)]

    dump = await async_dump(read, bands=BANDS)

    assert dump["input"]["110"] is None
    assert dump["input"]["117"] is None
    assert dump["no_answer"] == ["input 110-112", "input 115"]
    assert no_answer_addresses(dump) == {
        ("input", 110),
        ("input", 111),
        ("input", 112),
        ("input", 115),
    }
    # A dump from before it was recorded cannot tell, and says so.
    assert no_answer_addresses({"input": {"110": None}}) is None


async def test_a_dropped_block_is_retried_before_it_is_believed() -> None:
    """A drop is not evidence about the registers in it.

    On a device that grants very few sessions, another client polling at the
    same moment produces exactly the failure an absent register does. So a
    block gets a second attempt, and a block that answers on it is not
    degraded to single reads.
    """
    attempts: list[tuple[int, int]] = []

    async def read(space: str, address: int, count: int) -> list[int]:
        attempts.append((address, count))
        if len(attempts) == 1:
            raise ModbusTimeoutError("the link dropped")
        return [0] * count

    dump = await async_dump(read, bands=BANDS)

    # First block: failed, retried, answered as a block -- so the second call
    # asks for the same 32 rather than for one register.
    assert attempts[0] == (100, 32)
    assert attempts[1] == (100, 32)
    assert len(dump["input"]) == 40


async def test_the_budget_says_which_bands_it_never_reached() -> None:
    """Rather than leaving a short dump that looks complete.

    A document whose dump quietly stops at band four is worse than one that
    says it stopped: the missing addresses read as refusals, and refusals are
    what this project changes `src/sungrow_modbus/hybrid_inverter/layout.py` from.
    """

    async def read(space: str, address: int, count: int) -> list[int]:
        return [0] * count

    with patch("sungrow_modbus.dump.time.perf_counter", side_effect=range(1000)):
        dump = await async_dump(read, bands=BANDS, budget=0)

    assert dump["bands_not_reached"] == ["input 100+40 (a band to test with)"]


async def test_progress_is_reported_once_per_block_including_skipped_ones() -> None:
    """So a bar cannot stall on a band the budget cut, or overrun its total."""
    seen: list[tuple[int, int, str]] = []

    async def read(space: str, address: int, count: int) -> list[int]:
        return [0] * count

    await async_dump(read, bands=BANDS, on_progress=lambda *args: seen.append(args))

    assert len(seen) == block_count(BANDS) == 2
    assert [done for done, _total, _why in seen] == [1, 2]
    assert {total for _done, total, _why in seen} == {2}


def test_masking_blanks_rather_than_removes() -> None:
    """Absent and refused are different claims about a register."""
    dump = {"input": {"4989": 0x4131, "4990": 0x3233, "5000": 7}}

    out = masked(dump, mask=(("input", 4989, 2),))

    assert out["input"] == {"4989": None, "4990": None, "5000": 7}
    # And the original is untouched, so a caller can still use what it read.
    assert dump["input"]["4989"] == 0x4131


async def test_a_quiet_address_is_waited_on_once_in_a_run() -> None:
    """A timeout is noted, and no later fallback read waits on it again.

    fwitten's master goes quiet at four registers instead of refusing them, and
    every read that touched one waited out the whole timeout: about 39 minutes
    a diagnosis. A refusal is still asked each time, because it costs nothing.
    """
    from sungrow_modbus.model import Silent

    quiet, refused = 117, 120
    asked: list[int] = []

    async def read(space: str, address: int, count: int) -> list[int]:
        if count == 1:
            asked.append(address)
        if address <= quiet < address + count:
            raise ModbusTimeoutError
        if address <= refused < address + count:
            raise IllegalDataAddressError
        return [address + offset for offset in range(count)]

    silent = Silent()
    first = await async_dump(read, bands=BANDS, silent=silent)
    second = await async_dump(read, bands=BANDS, silent=silent)

    assert first["input"][str(quiet)] is None
    assert second["input"][str(quiet)] is None
    assert second["input"]["118"] == 118
    assert asked.count(quiet) == 1
    assert asked.count(refused) == 2


def test_a_field_with_a_masked_word_is_not_decoded() -> None:
    """A masked word is a missing one, so no reading comes from it."""
    component = next(iter(WALLBOX_COMPONENTS.values()))
    name, field = next(
        (name, field)
        for name, field in component.declared_fields.items()
        if field.count > 1
    )
    words = {str(field.address + i): 0x4142 for i in range(field.count)}
    dump = {component.register_space: words}
    names = {
        published
        for published, _field, _value in decoded_fields(dump, WALLBOX_COMPONENTS)
    }
    assert name.removesuffix("_raw") in names

    words[str(field.address + 1)] = None  # type: ignore[assignment]
    names = {
        published
        for published, _field, _value in decoded_fields(dump, WALLBOX_COMPONENTS)
    }
    assert name.removesuffix("_raw") not in names
