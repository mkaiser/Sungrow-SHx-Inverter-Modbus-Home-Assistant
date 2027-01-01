"""The raw band sweep a diagnosis can be asked to do, and when it must not.

Two switches in this integration are called a register dump and they are not
the same thing. `register_dump` in the options' Advanced section re-reads the
addresses this library already maps and lands in the diagnostics file;
`diagnosis_register_dump` here sweeps every address in
`sungrow_modbus.dump.DUMP_BANDS`, most of which nothing maps, and lands in the
diagnosis document. The second is the one that can discover a register, and
the one that costs five minutes.

These tests pin the three things that make it safe to ship: it holds the
owner's answer (on until they turn it off), it never runs behind a button
somebody is waiting on, and the serial number does not come out in it.
"""

from modbus_connection import IllegalDataAddressError
from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import (
    CONF_DIAGNOSIS_DUMP,
    CONF_MODE,
    MODE_DIAGNOSTICS,
)
from custom_components.sungrow_modbus.diagnosis_document import async_build, summarise
from custom_components.sungrow_modbus.diagnostics import (
    async_get_config_entry_diagnostics,
)
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from sungrow_modbus.dump import DUMP_BANDS, DUMP_MASKED

from .conftest import SERIAL, english_texts
from .flow_helpers import setup_inverter_entry


async def _setup(
    hass: HomeAssistant, unit: MockModbusUnit, options: dict | None = None
) -> MockConfigEntry:
    return await setup_inverter_entry(
        hass,
        unit,
        data={CONF_HOST: "192.168.178.35", CONF_PORT: 502, CONF_MODE: MODE_DIAGNOSTICS},
        options=options,
        check=False,
    )


async def test_a_diagnosis_dumps_when_the_option_was_never_saved(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """The default is what the options form shows: on.

    An entry whose options were never opened runs with the dump, as the form
    shows the box ticked; otherwise a contributor who checked it and pressed
    the button would get less than they were shown.
    """
    entry = await _setup(hass, sungrow_unit)

    document = await async_build(hass, entry, allow_dump=True)

    assert "register_dump" in document


async def test_a_diagnosis_does_not_dump_when_it_is_turned_off(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Off is the user's answer, and it holds."""
    entry = await _setup(hass, sungrow_unit, {CONF_DIAGNOSIS_DUMP: False})

    document = await async_build(hass, entry, allow_dump=True)

    assert "register_dump" not in document


async def test_the_option_alone_is_not_enough(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Both halves are required, and this is the half that is easy to lose.

    The owner's answer says they are willing; `allow_dump` says the caller can
    afford to wait. A call that forgets the second is the diagnostics
    download, and it must stay fast.
    """
    entry = await _setup(hass, sungrow_unit, {CONF_DIAGNOSIS_DUMP: True})

    document = await async_build(hass, entry)

    assert "register_dump" not in document


async def test_the_diagnostics_download_never_dumps_however_the_option_is_set(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Because somebody is watching a spinner while it builds.

    The same document, from the same code, with the expensive part left out.
    Five minutes behind a download button reads as a hang, and the owner who
    turned the option on was answering a question about *diagnoses*.
    """
    entry = await _setup(hass, sungrow_unit, {CONF_DIAGNOSIS_DUMP: True})

    report = await async_get_config_entry_diagnostics(hass, entry)

    assert "register_dump" not in report["diagnosis"]


async def test_an_asked_for_dump_covers_every_band(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Every band of `DUMP_BANDS`, in the shape the published documents use.

    Keyed by address as a string and split by register space, because that is
    what `device-diagnosis/scripts/python/sungrow_diagnosis.py` writes and one
    generator reads both.
    """
    entry = await _setup(hass, sungrow_unit, {CONF_DIAGNOSIS_DUMP: True})

    document = await async_build(hass, entry, allow_dump=True)

    dump = document["register_dump"]
    # `no_answer` (schema 31): the None addresses that were not refused.
    assert set(dump) == {"input", "holding", "no_answer"}
    assert sum(len(dump[space]) for space in ("input", "holding")) == sum(
        count for _space, _start, count, _why in DUMP_BANDS
    )
    for space, start, count, _why in DUMP_BANDS:
        assert str(start) in dump[space]
        assert str(start + count - 1) in dump[space]


async def test_the_serial_never_comes_out_in_the_dump(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """The reason the mask exists, asserted against a device that has one.

    The serial sits at input 4990 inside the identity band, so a dump reads it
    whether anybody meant to or not. It is blanked rather than dropped, so the
    addresses still read as covered -- and the words are gone.
    """
    entry = await _setup(hass, sungrow_unit, {CONF_DIAGNOSIS_DUMP: True})

    document = await async_build(hass, entry, allow_dump=True)

    space, start, count = DUMP_MASKED[0]
    dump = document["register_dump"]
    for address in range(start, start + count):
        assert str(address) in dump[space]
        assert dump[space][str(address)] is None
    # And the real serial's characters are nowhere else in the file either.
    assert SERIAL not in str(document)


async def test_the_progress_bar_knows_the_dump_is_coming(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """A denominator that grows halfway through is worse than no bar.

    So the dump's blocks are counted before the first read, which shows up as
    a fraction that rises monotonically to exactly 1.0 and steps that name
    which band is being swept.
    """
    entry = await _setup(hass, sungrow_unit, {CONF_DIAGNOSIS_DUMP: True})

    seen: list[tuple[float, str]] = []
    await async_build(
        hass,
        entry,
        on_progress=lambda fraction, step: seen.append((fraction, step)),
        allow_dump=True,
    )

    fractions = [fraction for fraction, _step in seen]
    assert fractions == sorted(fractions)
    assert fractions[-1] == pytest.approx(1.0)
    assert any("reading raw registers" in step for _fraction, step in seen)
    # Named by what the band is for, not by an address: "the block a WiNet-S
    # does not forward" is something a reader can check.
    assert any(
        "the block a WiNet-S does not forward" in step for _fraction, step in seen
    )


async def test_the_read_comparison_does_not_run_the_bar_past_its_end(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Through a module every holding word is read again, alone, uncounted.

    How many depends on what the dump answered, so the comparison cannot be
    counted up front; counted as it goes, its five hundred reads ran the bar
    to several hundred percent.
    """
    # 6100 refused with an exception, as a WiNet-S refuses it.
    sungrow_unit.fail_read(
        6099, IllegalDataAddressError(message="exception 0x02"), register_type="input"
    )
    entry = await _setup(hass, sungrow_unit, {CONF_DIAGNOSIS_DUMP: True})

    seen: list[tuple[float, str]] = []
    document = await async_build(
        hass,
        entry,
        on_progress=lambda fraction, step: seen.append((fraction, step)),
        allow_dump=True,
    )

    assert document["read_framing"]["compared"] > 0
    assert any("one at a time" in step for _fraction, step in seen)
    fractions = [fraction for fraction, _step in seen]
    assert fractions == sorted(fractions)
    assert fractions[-1] == pytest.approx(1.0)


async def test_the_summary_says_the_sweep_happened(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Somebody who waited five minutes should see that it landed.

    The notification is the only place most contributors ever read the result,
    and a document twenty times the usual size with nothing in the summary to
    show for it invites the reasonable conclusion that the switch did nothing.
    """
    entry = await _setup(hass, sungrow_unit, {CONF_DIAGNOSIS_DUMP: True})

    document = await async_build(hass, entry, allow_dump=True)

    assert "Raw band sweep" in summarise(english_texts(), document)
    # And a diagnosis without one does not mention it at all.
    assert "Raw band sweep" not in summarise(
        english_texts(), await async_build(hass, entry)
    )
