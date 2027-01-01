"""Asking an inverter how it writes 13074, without changing what it holds.

The probe in `sungrow_modbus.hybrid_inverter.export_scale` makes one write to
a real house's export limit. The claim that makes that acceptable is that the write is a
no-op on one firmware and refused on the other, so **nothing changes on
either**. That claim is what is tested hardest here: against a fake inverter
that does what the measured firmwares do, over every held value and bound in a
grid, on both firmwares and with and without 16-bit wrapping.

The fake is built from measurements, not from the probe's own reasoning:

* a multiplying firmware multiplies **before** the range check (3400 became
  34000 and was refused at the reference house, 2026-09-19);
* a refusal is exception 0x04 and leaves the register as it was;
* with feed-in limitation off (0x55) the register ignores writes with no
  exception at all;
* through a WiNet-S a readback is a stale cache, so only the refusal can be
  trusted (gerd, 2026-09-19).
"""

from __future__ import annotations

from dataclasses import dataclass, field
import itertools

from modbus_connection import (
    ModbusConnectionError,
    ModbusTimeoutError,
    ServerDeviceBusyError,
    ServerDeviceFailureError,
)
import pytest

from sungrow_modbus.addresses import Address
from sungrow_modbus.hybrid_inverter import export_scale
from sungrow_modbus.hybrid_inverter.export_scale import (
    LIMIT,
    MAXIMUM,
    MINIMUM,
    MODE,
    MODE_ON,
    MULTIPLIER,
    Plan,
    async_probe,
    choose,
)

OFF = 0x55


@dataclass
class Inverter:
    """Register 13074 and its neighbours, as the two measured firmwares behave."""

    multiplies: bool
    held: int
    minimum: int
    maximum: int
    mode: int = MODE_ON
    wraps: bool = False
    """Multiply in 16 bits, as a firmware might."""
    stale: bool = False
    """Answer reads from a cache, as a WiNet-S does."""
    busy: bool = False
    writes: list[tuple[int, int]] = field(default_factory=list)

    def __post_init__(self) -> None:
        """Remember what the probe found, to check it is still there after."""
        self.found = (self.held, self.mode)

    async def async_read(self, where: Address) -> list[int]:
        """Answer the four registers the probe reads, stale if a dongle."""
        if where == LIMIT:
            return [self.found[0] if self.stale else self.held]
        if where == MODE:
            return [self.found[1] if self.stale else self.mode]
        if where == MINIMUM:
            return [self.minimum // 10]
        if where == MAXIMUM:
            return [self.maximum // 10]
        raise AssertionError(f"unexpected read {where}")

    async def async_write_word(self, address: int, word: int) -> None:
        """Store, multiply, refuse or ignore, as the measured firmwares do."""
        self.writes.append((address, word))
        if self.busy:
            raise ServerDeviceBusyError
        if address == MODE.address:
            self.mode = word
            return
        assert address == LIMIT.address
        if self.mode != MODE_ON:
            return  # ignored, and silently
        stored = word * MULTIPLIER if self.multiplies else word
        if self.wraps:
            stored %= 0x10000
        if not self.minimum <= stored <= self.maximum:
            raise ServerDeviceFailureError
        self.held = stored

    @property
    def unchanged(self) -> bool:
        """Whether the limit and the mode both hold what they held."""
        return (self.held, self.mode) == self.found


# -- the houses this was measured at ---------------------------------------


@pytest.mark.parametrize(
    ("house", "inverter", "lift", "expected"),
    [
        # Limitation off, limit at the maximum: lifting caps nothing.
        ("reference", Inverter(True, 10000, 0, 10000, OFF), True, 10),
        ("bar12", Inverter(True, 10000, 0, 10000, OFF), True, 10),
        ("gerd", Inverter(True, 8000, 0, 8000, OFF), True, 10),
        # Limitation on, 1:1, cluster-sized bounds.
        ("fwitten master", Inverter(False, 24990, 11880, 24990), False, 1),
        ("fwitten slave", Inverter(False, 11880, 11880, 24990), False, 1),
    ],
)
async def test_each_measured_house_gets_its_measured_answer(
    house, inverter, lift, expected
) -> None:
    """Each answer matches what part B measured there by writing for real."""
    result = await async_probe(inverter, lift_mode=lift)

    assert result.write_units_per_count == expected, (house, result.reason)
    assert inverter.unchanged, house
    assert not result.left_changed


async def test_a_zero_export_house_is_not_asked() -> None:
    """jm493: 0 W held, 0 W minimum -- no word is refused by either firmware."""
    inverter = Inverter(True, 0, 0, 15000)
    result = await async_probe(inverter)

    assert result.write_units_per_count is None
    assert inverter.writes == []


async def test_with_limitation_off_it_asks_only_with_leave_to_lift() -> None:
    """Off, every write is ignored without an exception: no answer means anything."""
    inverter = Inverter(True, 10000, 0, 10000, OFF)
    result = await async_probe(inverter)

    assert result.write_units_per_count is None
    assert "off" in result.reason
    assert inverter.writes == []


async def test_it_never_lifts_the_mode_under_a_limit_that_would_bite() -> None:
    """Switching it on with 3000 held would cap a 10 kW house at 3 kW."""
    inverter = Inverter(True, 3000, 0, 10000, OFF)
    result = await async_probe(inverter, lift_mode=True)

    assert result.write_units_per_count is None
    assert "curtails" in result.reason
    assert inverter.writes == []


async def test_a_lifted_mode_goes_back_to_the_word_it_held() -> None:
    """Back to the found word, not to a named "off"."""
    inverter = Inverter(True, 10000, 0, 10000, mode=0x57)
    await async_probe(inverter, lift_mode=True)

    assert inverter.mode == 0x57
    assert inverter.writes[0] == (MODE.address, MODE_ON)
    assert inverter.writes[-1] == (MODE.address, 0x57)


async def test_a_dry_run_reads_and_writes_nothing() -> None:
    inverter = Inverter(True, 10000, 0, 10000, OFF)
    result = await async_probe(inverter, lift_mode=True, dry_run=True)

    assert inverter.writes == []
    assert result.reason.startswith("dry run: would write 10000")


async def test_the_answer_survives_a_dongle_s_stale_readback() -> None:
    """Decided by the refusal, which is the inverter's own reply."""
    inverter = Inverter(True, 10000, 0, 10000, stale=True)
    result = await async_probe(inverter)

    assert result.write_units_per_count == 10


async def test_a_busy_device_settles_nothing() -> None:
    """0x06 is "ask me later", not "out of range"."""
    inverter = Inverter(True, 10000, 0, 10000, busy=True)
    result = await async_probe(inverter)

    assert result.write_units_per_count is None
    assert inverter.held == 10000


# -- the claim the whole probe rests on ----------------------------------------

HELD = range(0, 30001, 1990)
BOUNDS = [(0, 5000), (0, 10000), (0, 15000), (0, 24990), (11880, 24990), (0, 60000)]


@pytest.mark.parametrize(
    ("multiplies", "wraps"), [(True, False), (True, True), (False, False)]
)
async def test_it_never_changes_the_register_and_is_never_wrong(
    multiplies, wraps
) -> None:
    """Every held value and bound in the grid, mode on, on each firmware.

    Either it answers correctly, or it does not answer -- and in both cases
    the register holds what it held. A probe that is right only where it was
    expected to be asked is not the claim; this is.
    """
    expected = MULTIPLIER if multiplies else 1
    for held, (minimum, maximum) in itertools.product(HELD, BOUNDS):
        if not minimum <= held <= maximum:
            continue
        inverter = Inverter(multiplies, held, minimum, maximum, wraps=wraps)
        result = await async_probe(inverter)

        where = (held, minimum, maximum)
        assert inverter.unchanged, where
        assert not result.left_changed, where
        assert result.write_units_per_count in (None, expected), where


@pytest.mark.parametrize("stale", [False, True])
@pytest.mark.parametrize(
    ("multiplies", "wraps"), [(True, False), (True, True), (False, False)]
)
async def test_a_wanted_limit_is_the_only_other_thing_it_ever_sets(
    monkeypatch: pytest.MonkeyPatch, multiplies, wraps, stale
) -> None:
    """The same grid with a limit to set: never wrong, and never a third value."""
    monkeypatch.setattr("sungrow_modbus.hybrid_inverter.export_scale.ASK_PAUSE", 0)
    expected = MULTIPLIER if multiplies else 1
    answered = 0
    for held, target, (minimum, maximum) in itertools.product(HELD, HELD, BOUNDS):
        if not minimum <= held <= maximum:
            continue
        inverter = Inverter(
            multiplies, held, minimum, maximum, wraps=wraps, stale=stale
        )
        result = await async_probe(inverter, target=target)

        where = (held, target, minimum, maximum)
        assert inverter.held in (held, target), where
        assert multiplies is False or inverter.unchanged, where
        assert not result.left_changed, where
        assert result.write_units_per_count in (None, expected), where
        answered += held == 0 and result.write_units_per_count == expected
    assert answered


async def test_a_wanted_limit_is_not_written_with_limitation_off() -> None:
    """The register ignores writes then, so an acceptance would mean nothing."""
    inverter = Inverter(True, 0, 0, 10000, OFF)
    result = await async_probe(inverter, lift_mode=True, target=9000)

    assert result.write_units_per_count is None
    assert not inverter.writes


def test_it_asks_at_the_settings_most_houses_have() -> None:
    """A limit at the maximum -- "no limit" -- is the common case, and askable."""
    for maximum in (5000, 8000, 10000, 15000, 24990):
        assert isinstance(choose(maximum, 0, maximum), Plan), maximum


async def test_an_unreadable_register_after_the_write_counts_as_changed() -> None:
    """Once it has written, a failed read means the state is not known.

    Raised, the caller saw an error and no `left_changed`, and a capability test
    carried on as if the house were as it found it.
    """

    class LosesTheLink(Inverter):
        async def async_read(self, where: Address) -> list[int]:
            if self.writes and where == LIMIT:
                raise ModbusConnectionError("lost")
            return await super().async_read(where)

    inverter = LosesTheLink(False, 11880, 11880, 24990)

    result = await async_probe(inverter)

    assert inverter.writes, "the probe wrote before the read failed"
    assert result.write_units_per_count is None
    assert result.left_changed
    assert result.wrote is not None
    assert "not known" in result.reason


class BusyDongle(Inverter):
    """A WiNet-S other clients poll: 0x04 to some requests, whatever they are."""

    def __init__(self, *args, refuse: list[bool], **kwargs) -> None:
        """Take the firmware's arguments, and which writes to refuse."""
        super().__init__(*args, **kwargs)
        self.refuse = refuse

    async def async_write_word(self, address: int, word: int) -> None:
        """Refuse a limit write when the list says so, else be the firmware."""
        if address == LIMIT.address and self.refuse and self.refuse.pop(0):
            self.writes.append((address, word))
            raise ServerDeviceFailureError
        await super().async_write_word(address, word)


async def test_a_busy_dongle_s_0x04_does_not_pass_for_out_of_range() -> None:
    """Fwitten's 1:1 slave behind a busy dongle: refused once, then accepted.

    Believed, the first refusal would store ten, and every limit after it
    would be written a tenth of what was asked.
    """
    inverter = BusyDongle(False, 11880, 11880, 24990, refuse=[True, False])

    result = await async_probe(inverter)

    assert result.write_units_per_count == 1, result.reason
    assert "after 1 refusal" in result.response
    assert inverter.unchanged


async def test_a_refusal_with_an_unanswered_read_after_it_settles_nothing() -> None:
    """A busy link refuses the read after the write as well."""

    class AlsoRefusesReads(BusyDongle):
        async def async_read(self, where: Address) -> list[int]:
            if self.writes and where == LIMIT:
                raise ServerDeviceFailureError
            return await super().async_read(where)

    inverter = AlsoRefusesReads(False, 11880, 11880, 24990, refuse=[True])

    result = await async_probe(inverter)

    assert result.write_units_per_count is None
    assert "busy" in result.response


async def test_a_real_out_of_range_refusal_is_asked_three_times() -> None:
    """A multiplying firmware refuses every ask, and that is the answer."""
    inverter = Inverter(True, 10000, 0, 10000)

    result = await async_probe(inverter)

    assert result.write_units_per_count == 10
    assert sum(1 for address, _ in inverter.writes if address == LIMIT.address) == 3
    assert inverter.unchanged


# -- the restore paths: a firmware nobody has measured, and a failing link ---


class UnknownFirmware(Inverter):
    """A firmware that stores a limit write as `word * num // den`.

    Neither measured firmware does this; the construction says the register
    cannot move. These are the cases where it does anyway, and the probe has
    to notice and put the held value back, or say that it could not.
    """

    def __init__(self, *args, num: int, den: int = 1, **kwargs) -> None:
        """Take the firmware's arguments, and its unexpected factor."""
        super().__init__(False, *args, **kwargs)
        self.num, self.den = num, den

    async def async_write_word(self, address: int, word: int) -> None:
        """Store the limit scaled by the unknown factor, or be the firmware."""
        if address == LIMIT.address and self.mode == MODE_ON:
            self.writes.append((address, word))
            self.held = word * self.num // self.den
            return
        await super().async_write_word(address, word)


async def test_a_limit_outside_its_own_bounds_is_not_asked() -> None:
    """Neither reading of a write can be trusted, so there is none."""
    inverter = Inverter(True, 12000, 0, 10000)

    result = await async_probe(inverter)

    assert result.write_units_per_count is None
    assert inverter.writes == []
    assert "outside its own bounds" in result.reason


async def test_a_register_that_moves_is_put_back_under_the_factor_it_showed() -> None:
    """Stored three times the word: the put-back writes a third of the held value.

    3000 W is held; the probe writes 3000 and the register shows 9000. The
    factor the register showed, 3, is the one observation there is, so 1000
    is written to undo it -- and checked by reading.
    """
    inverter = UnknownFirmware(3000, 0, 10000, num=3)

    result = await async_probe(inverter)

    assert result.write_units_per_count is None
    assert not result.left_changed
    assert "it was put back" in result.reason
    assert inverter.unchanged
    assert inverter.writes[-1] == (LIMIT.address, 1000)


async def test_a_register_that_moves_and_will_not_go_back_is_reported_changed() -> None:
    """Halved on every write: neither the inferred word nor the raw one restores it."""
    inverter = UnknownFirmware(10000, 0, 10000, num=1, den=2)

    result = await async_probe(inverter)

    assert result.write_units_per_count is None
    assert result.left_changed
    assert "could not be put back" in result.reason
    assert not inverter.unchanged


async def test_a_put_back_whose_check_read_fails_counts_as_changed() -> None:
    """The register moved, and the read that would confirm the restore fails."""

    class LosesTheLinkWhileRestoring(UnknownFirmware):
        reads_of_limit = 0

        async def async_read(self, where: Address) -> list[int]:
            if where == LIMIT:
                self.reads_of_limit += 1
                if self.reads_of_limit > 2:
                    raise ModbusConnectionError("lost")
            return await super().async_read(where)

    inverter = LosesTheLinkWhileRestoring(3000, 0, 10000, num=3)

    result = await async_probe(inverter)

    assert result.left_changed
    assert "could not be put back" in result.reason


class ModeWritesFail(Inverter):
    """Refuses the first `failures` writes that put 13087 back after the probe."""

    def __init__(self, *args, failures: int, **kwargs) -> None:
        """Take the firmware's arguments, and how many restores to refuse."""
        super().__init__(*args, **kwargs)
        self.failures = failures

    async def async_write_word(self, address: int, word: int) -> None:
        """Refuse a restore of the mode while failures remain."""
        if address == MODE.address and word != MODE_ON and self.failures:
            self.failures -= 1
            self.writes.append((address, word))
            raise ServerDeviceBusyError
        await super().async_write_word(address, word)


async def test_a_lifted_mode_is_put_back_on_the_second_try() -> None:
    """One busy answer to the restore is retried, and the house is as found."""
    inverter = ModeWritesFail(True, 10000, 0, 10000, OFF, failures=1)

    result = await async_probe(inverter, lift_mode=True)

    assert result.write_units_per_count == 10
    assert not result.left_changed
    assert inverter.unchanged


async def test_a_lifted_mode_that_will_not_go_back_is_reported() -> None:
    """Both restores refused: the house is still capped, and the result says so."""
    inverter = ModeWritesFail(True, 10000, 0, 10000, OFF, failures=2)

    result = await async_probe(inverter, lift_mode=True)

    assert result.write_units_per_count is None
    assert result.left_changed
    assert "could not be put back to 0x55" in result.reason
    assert inverter.mode == MODE_ON


class MovesAndStaysLifted(ModeWritesFail):
    """Stores a limit as three times the word, and refuses 13087's restore."""

    async def async_write_word(self, address: int, word: int) -> None:
        """Scale a limit by three; leave the mode to `ModeWritesFail`."""
        if address == LIMIT.address:
            self.writes.append((address, word))
            self.held = word * 3
            return
        await super().async_write_word(address, word)


async def test_a_mode_left_on_is_reported_though_the_limit_went_back() -> None:
    """Two registers may be left changed, and one going back hides neither."""
    inverter = MovesAndStaysLifted(False, 9990, 0, 9990, OFF, failures=2)

    result = await async_probe(inverter, lift_mode=True)

    assert inverter.held == 9990
    assert inverter.mode == MODE_ON
    assert result.left_changed
    assert "it was put back" in result.reason
    assert "could not be put back to 0x55" in result.reason


class LiftAnswerLost(Inverter):
    """Takes the lift of 13087, and its answer never arrives."""

    async def async_write_word(self, address: int, word: int) -> None:
        """Store the lift, then lose its answer."""
        await super().async_write_word(address, word)
        if address == MODE.address and word == MODE_ON:
            raise ModbusTimeoutError("the answer was lost")


async def test_a_lift_whose_answer_was_lost_is_still_put_back() -> None:
    """The lift landed, its answer did not: 13087 goes back all the same.

    The lift sat outside the `try` whose `finally` puts the mode back, so a
    lost answer left feed-in limitation switched on.
    """
    inverter = LiftAnswerLost(True, 10000, 0, 10000, OFF)

    result = await async_probe(inverter, lift_mode=True)

    assert inverter.mode == OFF
    assert result.write_units_per_count is None
    assert not result.left_changed
    assert not [word for address, word in inverter.writes if address == LIMIT.address]


class LiftStaysOn(LiftAnswerLost):
    """Takes the lift, loses its answer, and then answers nothing more."""

    async def async_write_word(self, address: int, word: int) -> None:
        """Lose every write after the lift landed."""
        if self.mode == MODE_ON:
            raise ModbusTimeoutError("the link is down")
        await super().async_write_word(address, word)


async def test_a_lost_lift_that_cannot_be_put_back_is_a_house_left_changed() -> None:
    """The lift landed, the link went: that is reported, not raised past.

    The lost answer was raised on past the restore's own verdict, so a caller
    saw a link error and no `left_changed` with 13087 still switched on.
    """
    inverter = LiftStaysOn(True, 10000, 0, 10000, OFF)

    result = await async_probe(inverter, lift_mode=True)

    assert inverter.mode == MODE_ON
    assert result.left_changed
    assert result.mode_lifted
    assert "could not be put back to 0x55" in result.reason


async def test_a_probe_write_whose_answer_was_lost_is_still_checked() -> None:
    """The probe word landed and moved the register, and its answer was lost.

    A bare socket error from the write escaped `_ask` before the read after it,
    so a register that moved was never put back.
    """

    class LosesTheAnswer(UnknownFirmware):
        async def async_write_word(self, address: int, word: int) -> None:
            first = not self.writes
            await super().async_write_word(address, word)
            if first:
                raise OSError("connection reset")

    inverter = LosesTheAnswer(3000, 0, 10000, num=3)

    result = await async_probe(inverter)

    assert result.write_units_per_count is None
    assert not result.left_changed
    assert inverter.unchanged


async def test_a_put_back_tries_on_past_a_read_that_fails() -> None:
    """One lost check read is not the end of the restore."""
    from sungrow_modbus.hybrid_inverter.export_scale import _put_back

    class OneReadLost(Inverter):
        lost = 1

        async def async_read(self, where: Address) -> list[int]:
            if where == LIMIT and self.lost:
                self.lost -= 1
                raise ModbusTimeoutError("lost")
            return await super().async_read(where)

    # Moved from 3000 to 30000 by a word of 3000: the factor-10 candidate 300
    # goes out first, its check read is lost, then 3000 as handed.
    inverter = OneReadLost(False, 30000, 0, 40000)

    assert await _put_back(inverter, 3000, 30000, 3000)
    assert inverter.held == 3000


@pytest.mark.parametrize(
    ("firmware", "mode", "factor"),
    [
        # Measured on this firmware: that factor, whatever the mode.
        (("SAPPHIRE-H_01011.95.14", "SAPPHIRE-H_B001.V000.P023"), 0xAA, 10),
        (("PEARL-H_01011.01.47", "PEARL-H_B000.V000.P073"), 0xAA, 1),
        (("SAPPHIRE-H_01011.95.03", None), 0x55, 1),
        # Unmeasured, limitation off: as handed (#817).
        (("SAPPHIRE-H_01011.95.99", "SAPPHIRE-H_B001.V000.P099"), 0x55, 1),
        # Unmeasured, limitation on or unread: no safe word, refused.
        (("SAPPHIRE-H_01011.95.99", "SAPPHIRE-H_B001.V000.P099"), 0xAA, None),
        (("SAPPHIRE-H_01011.95.99", None), None, None),
    ],
)
def test_an_unanswered_probe_falls_back_on_the_firmware_then_the_mode(
    firmware: tuple[str | None, ...], mode: int | None, factor: int | None
) -> None:
    """The factor is never guessed where it would set a live limit."""
    assert export_scale.fallback(firmware, mode) == factor


def test_every_measured_factor_is_on_the_wiki_page() -> None:
    """Each firmware in the table has its houses on `register-13074`."""
    from pathlib import Path

    page = (
        Path(__file__).resolve().parent.parent / ".wiki/wiki/entities/register-13074.md"
    ).read_text(encoding="utf-8")
    for version in export_scale.WRITE_SCALE_ON_FIRMWARE:
        short = (
            version.rsplit(".", 1)[-1] if "_B0" in version else version.split("_")[-1]
        )
        assert short in page, version


async def test_the_caller_hears_of_a_write_before_it_goes_out() -> None:
    """A caller cancelled after the write never sees `left_changed`.

    So it is told first, with what both registers held: an interrupt can then
    say the house may be changed, and name what to check.
    """
    inverter = Inverter(True, 10000, 0, 10000, OFF)
    heard: list[tuple[str, bool]] = []

    result = await async_probe(
        inverter,
        lift_mode=True,
        on_write=lambda said: heard.append((said, inverter.unchanged)),
    )

    assert result.wrote is not None
    assert len(heard) == 1
    said, nothing_written_yet = heard[0]
    assert nothing_written_yet
    assert "10000 W" in said
    assert "13087" in said


@pytest.mark.parametrize("dry_run", [False, True])
async def test_a_probe_that_writes_nothing_announces_no_write(dry_run: bool) -> None:
    """Limitation off and no leave to lift it, or a dry run: nothing goes out."""
    inverter = Inverter(True, 10000, 0, 10000, OFF)
    heard: list[str] = []

    result = await async_probe(
        inverter, lift_mode=dry_run, dry_run=dry_run, on_write=heard.append
    )

    assert result.wrote is None
    assert heard == []


def _probe_answers(node: object) -> list[dict[str, object]]:
    """Every export-scale block in a diagnosis, at any depth."""
    if isinstance(node, dict):
        found = [node] if "write_units_per_count" in node and "answer" in node else []
        return found + [b for v in node.values() for b in _probe_answers(v)]
    if isinstance(node, list):
        return [b for v in node for b in _probe_answers(v)]
    return []


def test_every_factor_a_diagnosis_measured_is_in_the_table() -> None:
    """A probe's answer in a committed diagnosis reaches the fallback.

    Where the probe cannot ask (a house at 0 W, or below a tenth of its
    maximum), the number entity writes only at the factor measured on that
    exact firmware. 51.04, 01.31 and the MG's P021 had each answered 1:1 in a
    diagnosis and were missing, so such a house could not set its limit.
    """
    import json
    from pathlib import Path

    results = Path(__file__).resolve().parent.parent / "device-diagnosis/results"
    missing: dict[tuple[object, ...], tuple[object, str]] = {}
    for path in sorted(results.glob("inverter/*.json")):
        document = json.loads(path.read_text(encoding="utf-8"))
        values = (document.get("readings") or {}).get("values") or {}
        firmware = (
            values.get("sungrow_version_1"),
            values.get("inverter_firmware_version"),
        )
        for block in _probe_answers(document):
            factor = block["write_units_per_count"]
            if factor not in (1, MULTIPLIER) or block.get("left_changed"):
                continue
            if export_scale.fallback(firmware, MODE_ON) != factor:
                missing[firmware] = (factor, path.name)
    assert not missing, missing
