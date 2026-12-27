"""Reading whole address bands raw, including the addresses nothing maps.

The rest of this library reads *fields*: an address it can name, decoded into
a value with a unit. A dump is the opposite and exists for the opposite
reason -- it reads neighbourhoods, keeps whatever comes back as a raw word,
and is most interesting exactly where no field is declared. Every register
this project knows about that Sungrow never documented was found this way.

Bands rather than the whole space. A blind sweep of 0-40000 is tens of
thousands of reads, almost all of them "Reserved", and each one is a chance
to drop a link on a device that grants very few sessions. `DUMP_BANDS` is the
set of neighbourhoods the specification and the YAML package actually use,
plus the ones that turned out to hold real values anyway.

**The cost is the whole design problem here.** An unmapped address on a
Sungrow does not refuse in milliseconds -- it goes quiet, and the read waits
out its full timeout. A measured SH10RT takes about 300 seconds to read these
bands for that reason, not because the bytes are slow. So this is bounded by
a budget, reports which bands it never reached rather than pretending it
covered them, and belongs behind a switch the owner can turn off.

The standalone diagnosis imports these bands, and the wallbox's, from here.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Iterator, Mapping, Sequence
import time
from typing import TYPE_CHECKING, Any

from modbus_connection import ModbusError, ModbusExceptionError

from .addresses import reg
from .model import SETTLES_NOTHING, Silent

if TYPE_CHECKING:
    from modbus_connection.model import Component

#: Address bands worth dumping raw, with why each is here. Each starts at a
#: protocol address, written as `reg()` of the register number in Sungrow's
#: document.
DUMP_BANDS: tuple[tuple[str, int, int, str], ...] = (
    ("input", reg(2581), 80, "the 26xx firmware strings"),
    ("input", reg(4950), 210, "identity, firmware, AC and DC basics"),
    ("input", reg(5601), 160, "meter and battery"),
    ("input", reg(6100), 100, "the block a WiNet-S does not forward"),
    ("input", reg(10741), 60, "an SBR's own registers, when it answers here"),
    ("input", reg(13000), 110, "the 13xxx measurements"),
    ("input", reg(13200), 160, "meter channel 2 and the firmware block"),
    ("holding", reg(5000), 60, "holding-side identity"),
    ("holding", reg(13000), 110, "the 13xxx settings"),
    ("holding", reg(31201), 60, "the active-power-limit block"),
    ("input", reg(33001), 200, "undocumented, and known to hold real values"),
    # From 32990, not 33000: 32997 holds a site import power limit and
    # 33207-33218 the forced-charging schedule (#785), which a band ending
    # at 33199 never read.
    (
        "holding",
        reg(32991),
        240,
        "battery power limits, start thresholds, forced charging",
    ),
    # Three registers V1.1.16 documents that no band reached, read alone
    # rather than by stretching a band over the undocumented addresses
    # between, each of which would cost a timeout.
    (
        "input",
        reg(5214),
        2,
        "battery power, the wide-range S32 the specification recommends",
    ),
    (
        "input",
        reg(5242),
        1,
        "grid frequency, the 0.01 Hz one the specification recommends",
    ),
    ("holding", reg(33274), 1, "load rated power"),
    # Registers 33500-33502, outside Sungrow's document: 33500 is 0xAA on a
    # cluster member and 0x55 on a lone inverter (wiki: register-33500).
    ("holding", reg(33500), 3, "cluster mode, role and count"),
    # Registers 33538-33550: the EV charger block of a wallbox the inverter
    # manages, outside Sungrow's document, with the two unnamed words below
    # it. Read whole at gerd's over the cable and the WiNet-S alike (wiki:
    # gerd-wallbox-inverter-control-2026-11-14).
    ("holding", reg(33538), 13, "the EV charger block of a managed wallbox"),
    # The rest of the history block, registers 6200-6826: daily, monthly and
    # yearly PV, direct-consumption, export and battery-charge energy. V1.1.16:
    # "WiNet-S/S2 and Logger is not supported", so a dongle refuses every
    # address of it. Last, so that on a slow link it is this band the budget
    # cuts short and not one before it.
    (
        "input",
        reg(6200),
        627,
        "the energy history, which no communication module forwards",
    ),
)

#: Never published raw, whatever band covers it: the serial number's ten
#: registers. A document carries a stand-in precisely so the real serial
#: stays out of it, and a raw dump would hand it over in words instead of
#: characters. Applied by `masked`, which every caller runs before publishing.
DUMP_MASKED: tuple[tuple[str, int, int], ...] = (("input", reg(4990), 10),)

#: A wallbox's own register space, on the unit that answered for it. Sungrow
#: publishes nothing for its AC wallboxes, so a document that said only "a
#: wallbox answered" would throw away the one chance to record what it holds.
#:
#: Measured on an AC22E-01 through a WiNet-S (`doc/wallbox_registers.md`):
#: input 21201-21280 and 21297-21340 answer, 21281-21296 refuse, and holding
#: answers 21201-21248 and scattered addresses up to 21328. Another model may
#: differ; a band that reads nothing costs one refused block and says so.
#:
#: The first band is cut at the firmware string (input 21226, ten registers)
#: so that it is read whole, in a request of its own. The wallbox answers a
#: read that starts inside a string with zeros for the rest of it: a 32-word
#: block ending at 21231 cut `LE-01.1E1.001.901.25` to `LE-01.1E1.001.`,
#: while the integration's own read of the field got all of it.
#: `tests/test_wallbox_registers.py` holds every string field to one block.
WALLBOX_BANDS: tuple[tuple[str, int, int, str], ...] = (
    ("input", reg(21201), 25, "identity, model, type code, phases"),
    ("input", reg(21226), 10, "the firmware string, read whole"),
    ("input", reg(21236), 45, "ratings"),
    ("input", reg(21297), 44, "the live measurements: state, power, energy"),
    ("holding", reg(21201), 50, "settings, as far as they answer"),
    ("holding", reg(21298), 32, "the scattered upper settings"),
)

#: The same wallbox read at its **own address**, over TLS (port 516, unit
#: 248), where a read must **start on a data point's first register** or it
#: times out -- a WiNet-S answers any start, so `WALLBOX_BANDS` cannot be used
#: there. Each band is one read (none is longer than `BLOCK`), starting on a
#: start measured on an AC22E-01 and spanning whole data points up to 32
#: registers; all twelve answered on that unit. Holding 21249-21312 answers
#: here where no read through the dongle reached it.
WALLBOX_TLS_BANDS: tuple[tuple[str, int, int, str], ...] = (
    ("input", reg(21201), 25, "identity, model, type code, phases"),
    ("input", reg(21226), 18, "the firmware string, read whole, and a second version"),
    ("input", reg(21244), 32, "ratings and phase mode"),
    ("input", reg(21276), 32, "the live measurements, first half"),
    ("input", reg(21308), 32, "the live measurements, second half"),
    ("input", reg(21340), 30, "above the live block"),
    ("input", reg(21370), 9, "the last answering data points"),
    ("holding", reg(21201), 32, "settings"),
    ("holding", reg(21233), 17, "settings, and the clock"),
    ("holding", reg(21250), 32, "the upper settings, first half"),
    ("holding", reg(21282), 32, "the upper settings, second half"),
    ("holding", reg(21314), 8, "the last answering settings"),
)

#: The wallbox's serial, input 21201-21206, first -- `wallbox.SERIAL_*` reads
#: its position from that entry. A serial like any other, and as easily
#: published by accident as raw words.
#:
#: Then input 21211-21214: a short code the wallbox answers only at its own
#: address (a WiNet-S answers 0 there). One unit has been read, so whether it
#: is the same on every AC22E-01 or tells one apart is unknown -- and until a
#: second wallbox says which, it is treated as the serial is.
#:
#: Then holding 21250-21259: twenty ASCII digits, constant across readings a
#: fortnight apart, only at the wallbox's own address. Undecoded, and shaped
#: like an identifier -- a charge point or card number -- so it is treated
#: as one until something says otherwise.
WALLBOX_MASKED: tuple[tuple[str, int, int], ...] = (
    ("input", reg(21201), 6),
    ("input", reg(21211), 4),
    ("holding", reg(21250), 10),
)

#: A Sungrow meter's block at forwarding unit 3 -- an EB80S EnergyBridge's
#: (#806) -- which the inverter itself polls and serves from 4096 to 4300.
#: Read raw, with no device map yet: the map follows from what this reads.
#:
#: The three blocks the inverter reads come first, each whole (identity
#: 4096-4137, the measurements 4161-4192, reactive power, counters and trips
#: 4193-4218), then the gaps between and above them, so a budget running out
#: costs exploration and never a block the reporter's table names.
METER_BANDS: tuple[tuple[str, int, int, str], ...] = (
    ("input", reg(4096), 42, "identity: protocol, model, maker, code, firmware"),
    ("input", reg(4161), 32, "switch status, voltages, frequency, power, current"),
    ("input", reg(4193), 26, "reactive power, energy counters, breaker trips"),
    ("input", reg(4138), 23, "undocumented, between identity and measurements"),
    ("input", reg(4219), 82, "undocumented, up to the end of the window (4300)"),
)

#: The meter's serial, input 4097-4106: twenty characters, which the
#: dongle's device list shows beside its address.
METER_MASKED: tuple[tuple[str, int, int], ...] = (("input", reg(4097), 10),)

#: An iHomeManager's register space, unit 247. The first eight bands are
#: what Sungrow's V1.0.2 document defines (plus the charger power and phase
#: voltages read elsewhere), each read whole; the rest are the gaps between
#: them, read **last** so that a budget running out costs exploration and
#: never a documented field. A gap is where an undocumented register would
#: be, a serial included, so `ihomemanager.document` masks any text found
#: there.
IHOMEMANAGER_BANDS: tuple[tuple[str, int, int, str], ...] = (
    ("input", reg(8000), 7, "identity: type code, protocol, devices"),
    ("input", reg(8145), 19, "system totals, battery limits, power flows, level"),
    ("input", reg(8176), 4, "grid import and export energy"),
    ("input", reg(8318), 15, "the application software version, read whole"),
    ("input", reg(8552), 23, "charger status and the two CT channels"),
    ("input", reg(8594), 8, "charger power, from a scan elsewhere"),
    ("input", reg(4357), 6, "phase voltages, from a reading elsewhere"),
    ("holding", reg(8024), 30, "the settings: EMS mode, battery, limits, charger"),
    ("input", reg(8007), 138, "undocumented, between identity and the totals"),
    ("input", reg(8164), 12, "undocumented, between level and energy"),
    ("input", reg(8180), 138, "undocumented, above the energy counters"),
    ("input", reg(8333), 219, "undocumented, above the software version"),
    ("input", reg(8602), 173, "undocumented, as far as the scan elsewhere went"),
    ("holding", reg(8000), 24, "undocumented, below the settings"),
    ("holding", reg(8054), 75, "undocumented, above the settings"),
)

#: A Sungrow Logger's own register space, unit 247, mapped from Sungrow's
#: *Logger Communication Protocol* 1.0.2.9 (`logger.registers`) and never
#: measured here. The documented blocks come first, so a run out of time
#: still has them; the words between and above them follow, holding included
#: (read with function code 3, never written), and the diagnosis's text guard
#: masks anything shaped like a serial.
LOGGER_BANDS: tuple[tuple[str, int, int, str], ...] = (
    ("input", reg(8000), 7, "identity: type code, protocol, devices"),
    ("input", reg(8021), 16, "digital, temperature and analogue inputs"),
    ("input", reg(8058), 52, "the array: limits, state, power, yields"),
    ("holding", reg(8002), 19, "the plant controls, read only"),
    ("input", reg(8007), 14, "undocumented, between identity and inputs"),
    ("input", reg(8037), 21, "undocumented, between inputs and the array"),
    ("input", reg(8110), 90, "undocumented, above the array"),
    ("holding", reg(8000), 2, "undocumented, below the controls"),
    ("holding", reg(8021), 179, "undocumented, above the controls"),
)

#: An SG string inverter's register space, unit 1. The map is Sungrow's
#: string-inverter protocol V1.1.53 by way of ha-modbus-manager
#: (`string_inverter.registers`), so the documented blocks are read whole
#: and the addresses around them raw. The serial at
#: input 4990-4999 is masked by `DUMP_MASKED`, as on a hybrid.
SG_BANDS: tuple[tuple[str, int, int, str], ...] = (
    ("input", reg(4950), 210, "identity, firmware, PV, AC, state, meter, trackers"),
    ("input", reg(5160), 70, "above the documented block, export and meter power"),
    ("input", reg(7013), 20, "the per-string currents"),
    ("holding", reg(5000), 50, "clock, start/stop, power limitation, reactive power"),
    # Last, because it is not in the SG's document. The ARM and DSP strings are one pair
    # per family, so nothing known on an SG says it was updated; a hybrid keeps
    # that at 2582 and 13250, and a microinverter answers 2582 too.
    ("input", reg(2582), 48, "a hybrid's version strings, if it answers them"),
    ("input", reg(13250), 45, "a hybrid's firmware strings, if it answers them"),
)

#: A Sungrow microinverter's space, unit 1. Nothing is published or measured,
#: so where owners report values comes first (`.wiki/wiki/entities/device-s1600s.md`),
#: then whether it answers an inverter's identity block, then the ranges around
#: them, holding included (function code 3, never written). Its serial at 5378
#: and any copy at 4990 are masked by `micro_inverter.document`, and any other
#: text no field reads by its text guard.
MICRO_INVERTER_BANDS: tuple[tuple[str, int, int, str], ...] = (
    ("input", reg(2500), 150, "texts: device, model, firmware"),
    ("input", reg(5200), 60, "yield, power, grid, temperature"),
    ("input", reg(5320), 70, "the PV inputs, the serial"),
    ("input", reg(5500), 20, "the power limitation"),
    ("input", reg(5600), 60, "rating, power per MPPT"),
    ("input", reg(5790), 40, "product and firmware texts"),
    ("input", reg(6000), 20, "yield per MPPT"),
    ("holding", reg(32200), 50, "power, insulation, temperature, by owners"),
    ("input", reg(4950), 60, "an inverter's identity block, if it answers one"),
    ("input", reg(5010), 190, "undocumented, below the yield"),
    ("input", reg(5390), 110, "undocumented, above the PV inputs"),
    ("input", reg(5520), 80, "undocumented, above the limitation"),
    ("input", reg(5660), 130, "undocumented, above the MPPT power"),
    ("input", reg(5830), 170, "undocumented, above the texts"),
    ("input", reg(6020), 30, "undocumented, above the MPPT yields"),
    ("holding", reg(5000), 160, "undocumented: an SG's control block"),
    ("holding", reg(32100), 100, "undocumented, below the owners' values"),
    ("holding", reg(32250), 50, "undocumented, above the owners' values"),
)

#: Reads per request. Small, because the point is coverage: a band that fails
#: as a whole tells nobody anything, where a band with eight addresses missing
#: from the middle is a map of what this firmware answers.
BLOCK = 32

#: Seconds the whole dump may take before it starts marking bands unreached.
#: Twice the 300 seconds a reference SH10RT measured, so an ordinary run
#: finishes and a pathological one still ends.
BUDGET = 600.0

#: `async_read_words(space, address, count)` -- the seam `SungrowInverter`
#: offers, and the only thing this module needs from a device.
Read = Callable[[str, int, int], Awaitable[list[int]]]

#: Called after each block with (blocks done, blocks total, what it is on).
#: The count is blocks and not addresses, because a block that falls back to
#: single reads does not change how far through the bands we are.
Progress = Callable[[int, int, str], None]

#: Called before each single-address read of a failed block, with (the
#: address, which of the block's addresses it is, the block's size). A
#: fallback can wait out a timeout per address, so a caller drawing progress
#: needs to say which register it is waiting on, or the run looks hung.
Narrowing = Callable[[int, int, int], None]


def block_count(
    bands: tuple[tuple[str, int, int, str], ...] = DUMP_BANDS, block: int = BLOCK
) -> int:
    """How many requests a dump of these bands will make, before failures.

    Needed *before* the dump runs: a progress bar whose denominator grows
    halfway through is worse than none, and the caller has to add this to its
    own total.
    """
    return sum(len(range(0, count, block)) for _space, _start, count, _why in bands)


def _note_skipped(
    skipped: list[str],
    space: str,
    start: int,
    count: int,
    why: str,
    offset: int,
) -> None:
    """Record a band the budget cut short, distinguishing partly from not at all.

    The distinction is the point. A band that was never reached tells a reader
    nothing about the firmware; a band that was *part* read has real addresses
    in the dump and a boundary that is an artefact of the clock rather than of
    the device. Publishing the second as though it were complete is how an
    absent register gets inferred from a timeout, which `bands_not_reached`
    exists to stop.
    """
    label = f"{space} {start}+{count} ({why})"
    if label not in skipped:
        skipped.append(label if not offset else f"{label}, part read")


async def _async_narrow(
    read: Read,
    space: str,
    address: int,
    size: int,
    into: dict[str, int | None],
    lost: set[int],
    on_narrow: Narrowing | None = None,
    silent: Silent | None = None,
) -> None:
    """Read a failed block one address at a time, recording what each one says.

    A block fails as a whole, and a whole block recorded as absent is a map
    with a hole in it: one refused address in a block of 32 would hide the 31
    that answer, and the point of a dump is exactly which addresses this
    firmware has.

    One attempt each, deliberately. The retry that the block read gets is there
    for a link that dropped; here, a refusal is the answer -- an inverter that
    does not have a register says so in milliseconds -- and retrying 32 of them
    on a slow link costs minutes to learn nothing. An address that fails is
    recorded as `None`, which is a reading of "asked, and it would not say",
    not a gap; one that got no answer at all (a timeout, a lost link, an
    exception that settles nothing) is added to `lost` too, because that says
    nothing about the register. An address `silent` already knows timed out is
    recorded so without asking again.
    """
    for number, single in enumerate(range(address, address + size), 1):
        into[str(single)] = None
        if silent is not None and silent.covers(space, single, 1):
            lost.add(single)
            continue
        if on_narrow is not None:
            on_narrow(single, number, size)
        try:
            value = await read(space, single, 1)
        except TimeoutError:
            lost.add(single)
            if silent is not None:
                silent.note(space, single, 1)
        except ModbusExceptionError as err:
            if isinstance(err, SETTLES_NOTHING):
                lost.add(single)
        except (ModbusError, OSError):
            lost.add(single)
        else:
            into[str(single)] = value[0]


async def async_dump(
    read: Read,
    *,
    on_progress: Progress | None = None,
    on_narrow: Narrowing | None = None,
    budget: float = BUDGET,
    block: int = BLOCK,
    bands: tuple[tuple[str, int, int, str], ...] = DUMP_BANDS,
    silent: Silent | None = None,
) -> dict[str, dict[str, int | None] | list[str]]:
    """Read every band raw, one small block at a time.

    Returns `{"input": {address: word or None}, "holding": {...}}` keyed by
    address as a string, which is the shape every published document already
    uses, plus `bands_not_reached` when the budget ran out, and always
    `no_answer` (`NO_ANSWER`): the None addresses that got no answer at all,
    as against the ones the device refused (`no_answer_addresses` reads it).

    **A refused address is not retried.** Refusal is the expected answer over
    most of these bands, and retrying each one with a pause between attempts
    turns a few hundred reserved addresses into a run long enough to be
    killed. A dropped *block* is retried, because that is the case where the
    address might have answered; a refused one goes straight to the
    single-address fallback. With
    `silent`, the single-address fallback waits on each quiet register once
    across the whole run, not once per read that touches it.
    """
    dump: dict[str, dict[str, int | None] | list[str]] = {}
    skipped: list[str] = []
    lost: dict[str, set[int]] = {}
    started = time.perf_counter()
    total = block_count(bands, block)
    done = 0

    def step(note: str) -> None:
        nonlocal done
        done += 1
        if on_progress is not None:
            on_progress(done, total, note)

    for space, start, count, why in bands:
        into: dict[str, int | None] = dump.setdefault(space, {})  # type: ignore[assignment]
        for offset in range(0, count, block):
            # Checked per block and not only per band: on the reference
            # SH10RT one 80-address band spent minutes alone, because that
            # inverter goes quiet rather than refusing and every read waits
            # out its own timeout. A per-band check cannot interrupt the band
            # it is already inside, which is the opposite of what a budget is
            # for.
            if time.perf_counter() - started > budget:
                _note_skipped(skipped, space, start, count, why, offset)
                for _ in range(offset, count, block):
                    step("out of budget")
                break
            size = min(block, count - offset)
            address = start + offset
            step(why)
            try:
                words = await _async_read_retrying(read, space, address, size)
            except (ModbusError, TimeoutError, OSError):
                await _async_narrow(
                    read,
                    space,
                    address,
                    size,
                    into,
                    lost.setdefault(space, set()),
                    on_narrow,
                    silent,
                )
                continue
            for index, word in enumerate(words):
                into[str(address + index)] = word
                lost.get(space, set()).discard(address + index)
    if skipped:
        dump["bands_not_reached"] = skipped
    dump[NO_ANSWER] = [
        span
        for space, addresses in sorted(lost.items())
        for span in _spans(space, addresses)
    ]
    return dump


#: The key under which `async_dump` lists the addresses that got no answer at
#: all -- a timeout, a lost link, an exception that settles nothing -- as
#: `"<space> <first>-<last>"` runs, or `"<space> <address>"`. Every other None
#: in a band was refused. Written from schema 31, always, so its absence says
#: the dump could not tell the two apart.
NO_ANSWER = "no_answer"


def _spans(space: str, addresses: set[int]) -> list[str]:
    """Return sorted addresses as `NO_ANSWER` runs."""
    runs: list[list[int]] = []
    for address in sorted(addresses):
        if runs and address == runs[-1][1] + 1:
            runs[-1][1] = address
        else:
            runs.append([address, address])
    return [
        f"{space} {first}" if first == last else f"{space} {first}-{last}"
        for first, last in runs
    ]


def no_answer_addresses(
    dump: Mapping[str, object],
) -> frozenset[tuple[str, int]] | None:
    """Return the (space, address) pairs a dump got no answer from.

    None for a dump that did not record them (before schema 31), where a
    None word is a refusal or a lost read and nobody can say which.
    """
    spans = dump.get(NO_ANSWER)
    if not isinstance(spans, list):
        return None
    found: set[tuple[str, int]] = set()
    for span in spans:
        space, _, run = str(span).partition(" ")
        first, _, last = run.partition("-")
        found.update((space, a) for a in range(int(first), int(last or first) + 1))
    return frozenset(found)


def masked(
    dump: dict[str, dict[str, int | None] | list[str]],
    mask: tuple[tuple[str, int, int], ...] = DUMP_MASKED,
) -> dict[str, dict[str, int | None] | list[str]]:
    """Return the dump with the masked addresses blanked rather than removed.

    Blanked, because *absent* and *refused* are different claims and a reader
    cannot tell them apart once an address is gone. The mask is a parameter
    because there is more than one serial in a house: the inverter's at input
    4990, and a wallbox's at input 21201 on its own unit.
    """
    out: dict[str, dict[str, int | None] | list[str]] = {
        space: (dict(values) if isinstance(values, dict) else list(values))
        for space, values in dump.items()
    }
    for space, start, count in mask:
        values = out.get(space)
        if not isinstance(values, dict):
            continue
        for address in range(start, start + count):
            if str(address) in values:
                values[str(address)] = None
    return out


def answered(dump: Mapping[str, object]) -> int:
    """Count the addresses in a dump that answered with a word.

    A masked address counts as unanswered, which is what a published dump
    says about it; `bands_not_reached` is a list and holds no words.
    """
    return sum(
        1
        for band in dump.values()
        if isinstance(band, dict)
        for word in band.values()
        if word is not None
    )


def decoded_fields(
    dump: Mapping[str, Any], components: Mapping[str, type[Component]]
) -> Iterator[tuple[str, Any, Any]]:
    """Yield `(name, field, value)` for each declared field a dump holds whole.

    `dump` is `{"input": {"21299": 17805, ...}, "holding": {...}}`, as
    `async_dump` returns it; `name` drops a `_raw` suffix, as a document
    publishes it. A field with any word missing is not yielded at all -- a
    failed read published as 0 would be a claim made up out of nothing --
    and a masked word is a missing one, so a decoder run on the **masked**
    dump cannot read a register the document refuses to publish. Each
    device's document decides what to make of the value, None included.
    """
    for component in components.values():
        values = dump.get(component.register_space)
        if not isinstance(values, Mapping):
            continue
        for name, field in component.declared_fields.items():
            found = [values.get(str(field.address + i)) for i in range(field.count)]
            words = [int(word) for word in found if word is not None]
            if len(words) < field.count:
                continue
            yield name.removesuffix("_raw"), field, field.decode(words)


#: Seconds to wait before each retry of a read whose failure would be
#: published as a claim: a Sungrow grants very few sessions and reclaims them
#: slowly, and **90 seconds of quiet** is what recovers a contended link
#: (wiki: contention). Retrying a few seconds apart spends every attempt
#: inside the window where nothing can work -- the first daylight capability
#: test failed at 5010, then 5114, then 5241, each attempt a little further
#: into a poll before the link dropped. The capability test's opening reads
#: and the pack probes that decide the filename's battery word back off so.
CONTENTION_BACKOFF: tuple[float, ...] = (5.0, 20.0, 45.0, 90.0)


async def async_read_retrying(
    read: Callable[[int, int], Awaitable[list[int]]],
    address: int,
    count: int,
    attempts: int = 3,
    *,
    delay: float = 1.5,
    backoff: Sequence[float] | None = None,
) -> list[int]:
    """Read one block, retrying what the link failed to carry.

    A dropped block is not evidence about the registers in it: on a device
    that accepts very few Modbus sessions, another client polling at the same
    moment produces exactly the same failure as a register that is not there.
    An exception *response* is the device answering, so it is raised at once:
    retried, a refusal followed by a timeout would end as "no answer" in a
    published probe state. Except what `model.SETTLES_NOTHING` names, which
    settles nothing.

    `backoff` replaces `attempts` and `delay`: one retry after each of its
    pauses (`CONTENTION_BACKOFF` for a read that decides a published word).

    The one retry every raw read of a diagnosis goes through, the dump's and
    the probes' alike (`diagnosis` re-exports it).
    """
    pauses = list(backoff) if backoff is not None else [delay] * (max(1, attempts) - 1)
    for pause in [*pauses, None]:
        try:
            return list(await read(address, count))
        except ModbusExceptionError as err:
            if not isinstance(err, SETTLES_NOTHING) or pause is None:
                raise
            await asyncio.sleep(pause)
        except (ModbusError, TimeoutError, OSError):
            if pause is None:
                raise
            await asyncio.sleep(pause)
    raise AssertionError("unreachable")


async def _async_read_retrying(
    read: Read, space: str, address: int, count: int, attempts: int = 2
) -> list[int]:
    """`async_read_retrying` on one space of a `Read`, twice by default."""

    async def read_space(start: int, size: int) -> list[int]:
        return await read(space, start, size)

    return await async_read_retrying(read_space, address, count, attempts)
