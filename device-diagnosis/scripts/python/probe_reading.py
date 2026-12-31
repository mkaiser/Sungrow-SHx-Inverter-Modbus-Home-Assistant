"""The reading of one inverter from a terminal, with its progress lines."""

from __future__ import annotations

import argparse
import sys
import time

from modbus_connection import ModbusError
import probe_link

from sungrow_modbus import (
    COMPONENTS,
    async_decoded_readings,
    async_probe_fields,
    async_probe_siblings,
    async_read_6100,
    async_read_firmware,
    battery_pack_unit,
    battery_readings,
    connection_block,
    dump as register_dump,
    further_pack_units,
    meter_unit,
    read_framing,
    wallbox_unit,
    word_reader,
)
from sungrow_modbus.addresses import field_address
from sungrow_modbus.battery import PACK_UNITS
from sungrow_modbus.battery.device import (
    COMPONENTS as BATTERY_COMPONENTS,
    DIAGNOSIS_COMPONENTS as BATTERY_DIAGNOSIS_COMPONENTS,
    PUBLISHED_NAMES as BATTERY_NAMES,
    SungrowBattery,
)
from sungrow_modbus.diagnosis import CapabilityDiagnosis
from sungrow_modbus.document_privacy import stand_in
from sungrow_modbus.document_probes import UNAVAILABLE, slave_inverter_at
from sungrow_modbus.document_sections import OUTPUT_TYPES
from sungrow_modbus.document_transport import effective_verdict, transport_contradiction
from sungrow_modbus.dump import DUMP_BANDS, METER_BANDS, WALLBOX_BANDS
from sungrow_modbus.model import Silent, words_text


class _Progress:
    """A line that rewrites itself while something slow happens.

    Written to **stderr**, so redirecting the report to a file still shows
    progress on the terminal and the file stays clean.

    Two modes, because both matter here. On a terminal it redraws one line.
    Piped -- into a log, or a CI job -- redrawing produces a file full of
    carriage returns, so it prints a line at most every `every` seconds
    instead. Either way the total is known up front: "47 of 48" tells somebody
    whether to wait, and a spinner does not.

    No dependency. `tqdm` would do this better and this script is one users
    run against their own hardware from a checkout, where a pip install is a
    reason not to bother.
    """

    WIDTH = 24

    def __init__(self, label: str, total: int, *, every: float = 3.0) -> None:
        """Start a bar, and draw it once so something appears immediately."""
        self.label = label
        self.total = max(total, 1)
        self.every = every
        self.done = 0
        self.live = sys.stderr.isatty()
        self.last = 0.0
        self._draw("")

    def step(self, note: str = "") -> None:
        """Count one unit of work, and redraw if it is time to."""
        self.done += 1
        now = time.monotonic()
        if self.live or now - self.last >= self.every:
            self.last = now
            self._draw(note)

    def redraw(self, note: str = "") -> None:
        """Re-draw at the same count, to show that slow work is still moving.

        `step` advances the count, which is wrong for work that is *inside*
        one unit -- the dump's fallback to single reads can spend a minute
        below one block, and counting each read would push the bar past its
        own total. This keeps the count honest and the note moving, which is
        the only thing distinguishing slow from stuck.
        """
        now = time.monotonic()
        if self.live or now - self.last >= self.every:
            self.last = now
            self._draw(note)

    def finish(self, note: str = "") -> None:
        """Clear the line, so the report that follows starts clean."""
        if self.live:
            sys.stderr.write("\r" + " " * 78 + "\r")
            sys.stderr.flush()
        elif note:
            print(f"  {self.label}: {note}", file=sys.stderr)

    def _draw(self, note: str) -> None:
        filled = round(self.WIDTH * self.done / self.total)
        bar = "#" * filled + "-" * (self.WIDTH - filled)
        line = f"  {self.label} [{bar}] {self.done}/{self.total}"
        if note:
            line += f"  {note}"
        if self.live:
            sys.stderr.write(f"\r{line[:78]:<78}")
            sys.stderr.flush()
        else:
            print(line, file=sys.stderr)


#: How many registers a dump asks for at once.
DUMP_BLOCK = 32

#: How long a dump may take. Enforced per block, so it can stop a run.
#: Measured: the reference SH10RT's dump takes about 300 seconds -- it stops
#: answering rather than refusing, so every unmapped address waits out a
#: timeout -- and a budget of 240 would truncate a dump that completes.
DUMP_BUDGET = 600.0


async def _async_dump_bands(
    unit,
    bands: tuple = DUMP_BANDS,
    what: str = "register dump",
    silent: Silent | None = None,
) -> dict:
    """Read every band raw through `sungrow_modbus.dump.async_dump`, with a bar.

    The library reads; this says what it is reading. The fallback to single
    reads can wait out a timeout per address, so the bar is redrawn for each
    one with the register and the seconds spent in the block: a bar that sat
    unchanged for minutes read as a hung tool, convincingly enough that a run
    which had in fact finished was killed. Whoever runs this on their own
    house gets no transcript to check afterwards.
    """
    print(f"  {'':<38}reading these ranges, as register numbers:")
    for space, start, count, why in bands:
        print(f"  {'':<38}  {space:<8}{start + 1}-{start + count:<7} {why}")
    print(f"  {'':<38}Most of these addresses are 'Reserved' and answer nothing.")
    print(f"  {'':<38}A block that fails is retried one register at a time, and")
    print(f"  {'':<38}an address that does not answer costs a whole timeout -- so")
    print(f"  {'':<38}the bar can sit on one block for a minute. It says which")
    print(f"  {'':<38}register it is waiting on and for how long.")
    bar = _Progress(what, register_dump.block_count(bands, DUMP_BLOCK))
    current = {"why": "", "fell_back": 0.0}

    def on_block(_done: int, _total: int, why: str) -> None:
        current["why"] = why
        bar.step(why)

    def on_narrow(single: int, number: int, size: int) -> None:
        if number == 1:
            current["fell_back"] = time.perf_counter()
        waited = time.perf_counter() - current["fell_back"]
        bar.redraw(
            f"{current['why']} -- reg {single + 1} alone, {number} of {size}, "
            f"{waited:.0f}s in this block"
        )

    try:
        return await register_dump.async_dump(
            word_reader(unit),
            on_progress=on_block,
            on_narrow=on_narrow,
            budget=DUMP_BUDGET,
            block=DUMP_BLOCK,
            bands=bands,
            silent=silent,
        )
    finally:
        bar.finish()


async def _async_battery_readings(connection, unit_id: int) -> dict[str, object]:
    """Read the SBR's own three components, on the unit that answered for it.

    A probe says *whether* a pack answered; only a reading says what it
    holds and which blocks a dongle withholds.

    Forty-two registers in three reads, against an inverter dump of two
    thousand. The
    wallbox had the same gap and was given its own dump for the same reason:
    a rare device whose registers nobody else has measured is exactly the one
    worth carrying.

    The components are read **separately and reported separately**, because
    they fail separately -- measured on one SBR096 read both ways within
    seconds, the cell and module blocks refuse through a dongle while the
    pack block answers. Pooled into one read, a document would say the pack
    was unreadable when it was not.
    """
    battery = SungrowBattery(connection.for_unit(unit_id), unit_id)
    missed: list[str] = []
    failed: list[str] = []
    for attribute in (*BATTERY_COMPONENTS, *BATTERY_DIAGNOSIS_COMPONENTS):
        try:
            await battery.component(attribute).async_update()
        except (ModbusError, TimeoutError, OSError) as err:
            failed.append(attribute)
            missed.append(f"{BATTERY_NAMES[attribute]} ({type(err).__name__})")
    return battery_readings(
        battery, missed, unanswered_fields=battery.fields_of(failed)
    )


async def _async_decoded_readings(
    unit, passes: int = 8, silent: Silent | None = None
) -> dict[str, object]:
    """Return every register the integration reads, decoded, with a bar.

    `sungrow_modbus.diagnosis.async_decoded_readings` reads; this draws it.
    """
    bar = _Progress("reading registers", len(COMPONENTS))

    def note(text: str) -> None:
        print(f"  {'':<38}{text}", flush=True)

    return await async_decoded_readings(
        unit,
        passes=passes,
        on_component=bar.step,
        on_passes_done=lambda answered, total: bar.finish(
            f"{answered} of {total} components"
        ),
        on_note=note,
        silent=silent,
    )


async def _async_connection(unit, firmware: dict) -> dict:
    """Work out how we got in, from evidence rather than from asking.

    Two signals, both from the specification rather than inferred:

    * **Registers 6100-6195** are documented "WiNet-S/S2 and Logger is not
      supported". If they answer, we are not behind one of those.
    * **Register 13265**, Communication Module Firmware Information, names the
      module if there is one. A direct-LAN inverter has no module and returns
      the specification's UTF-8 unavailable, which decodes to an empty string.

    The first decides. The second does not: two measured dongles return an
    empty string for it, which is exactly what an inverter with no module
    returns, so its silence is no evidence either way, and only its presence
    adds anything.

    What neither signal can reach is the **medium**: a WiNet-S answers the
    same wired as it does over WiFi. Nothing in the protocol reports it, so
    `--transport` is how a contributor supplies what only they can know. Both
    signals stay in the document regardless.

    Both are recorded, not just the conclusion, because the conclusion is a
    reading of them and somebody may later read them differently.

    **WiFi versus Ethernet on a WiNet-S is not determinable over Modbus.**
    Settled against the controlled
    case: bar12's SH10RT-20, one dongle, read wired and then over WiFi. The
    structural diff is *nil* -- identical capability probe states, identical
    failed components, identical fields filled, identical firmware strings.
    Nothing in the register space moves.

    Round-trip time is not a signal: it describes the path from whoever reads
    to the inverter -- a VPN for most documents -- and the same dongle varied
    more between two nights than a cable and a dongle did within one. So
    `--transport` carries what only the owner knows, and no code guesses.
    """
    # Retried with the long budget: this single read decides the transport
    # verdict, and losing it to a moment's contention once put `winet` in the
    # filename of a reading taken on an inverter's own LAN port.
    state_6100 = await async_read_6100(unit, attempts=probe_link.IDENTITY_ATTEMPTS)
    module = str(firmware.get("communication_module") or "")

    # Register 6100 decides; 13265 only ever corroborates. The truth table
    # below is measured on three installations, not reasoned:
    #
    #   6100 answered, no module named    fwitten, direct   -> direct
    #   6100 refused,  no module named    fwitten, dongle   -> dongle
    #   6100 refused,  module named       bar12, dongle     -> dongle
    #   6100 answered, module named       gerd, LAN port    -> direct
    #
    # Sungrow documents 6100-6195 as not forwarded by a WiNet-S or Logger, so
    # answering it means nothing is in the way -- and that holds whatever
    # 13265 says. The last row is the one that settles the module string's
    # role: gerd's inverter has a WiNet-S fitted and answers on its own LAN
    # port too, so 13265 names the dongle on a reading that never went
    # through it. It reports what is **attached**, not the route taken.
    #
    # Which leaves 13265 unable to conclude anything in either direction:
    # fwitten's dongles return it **empty**, exactly as an inverter with no
    # module does. It is recorded, and it decides nothing.
    return connection_block(state_6100, module)


class _TerminalSource:
    """How a terminal collects each step of a diagnosis: raw, and out loud.

    The order is the library's (`async_capability_diagnosis`); what is here is
    the reading and the lines a contributor watches go by. Nothing is polled
    yet when a terminal diagnosis runs, so the identity and the readings are
    read, not looked up.
    """

    def __init__(self, conn, args: argparse.Namespace, probed: dict) -> None:
        self.conn = conn
        self.unit = conn.for_unit(args.unit)
        self.args = args
        self.probed = probed
        # One record for the whole run, so a register that went quiet while
        # the readings were salvaged is not waited on again by the dump.
        self.silent = Silent()

    async def identity(self) -> tuple[str | None, dict]:
        serial = None
        try:
            space, start, count = field_address("serial_number")
            words = await probe_link._async_read_retrying(
                probe_link._reader(self.unit, space),
                start,
                count,
                probe_link.IDENTITY_ATTEMPTS,
            )
            serial = words_text(words)
            # Both, so that somebody about to send the file can see exactly
            # what leaves the building in place of their serial.
            print(f"  {'serial':<38}{serial}  (anonymized to {stand_in(serial)})")
        except (ModbusError, TimeoutError, OSError) as err:
            print(f"  {'serial':<38}unreadable ({type(err).__name__})")

        # Firmware first, because it is what makes two diagnoses
        # comparable: which registers a device answers moves between versions.
        firmware = await async_read_firmware(
            self.unit,
            on_string=lambda name, value: print(f"  {'firmware ' + name:<38}{value!r}"),
        )
        return serial, firmware

    async def readings(self) -> dict:
        # Every register the integration reads, decoded: a block read per
        # component, so the wider net costs almost nothing.
        readings = await _async_decoded_readings(
            self.unit, self.args.passes, silent=self.silent
        )
        values = readings["values"]
        answered = sum(1 for value in values.values() if value is not None)
        missed = readings["components_that_did_not_answer"]
        note = f", {len(missed)} component(s) missed" if missed else ""
        print(f"  {'decoded readings':<38}{answered} of {len(values)} fields{note}")
        return readings

    async def probes(self) -> tuple[dict, dict]:
        def probe_attempts(label: str) -> int:
            return (
                probe_link.IDENTITY_ATTEMPTS
                if label.startswith(("device type", "output type", "battery capacity"))
                else 3
            )

        values_by_label, states = await async_probe_fields(
            self.unit, attempts=probe_attempts
        )
        for label, state in states.items():
            values = values_by_label.get(label)
            if values is None:
                print(f"  {label:<38}{state}")
                continue
            if all(v in UNAVAILABLE for v in values):
                print(f"  {label:<38}unavailable (0x{values[0]:04X})")
                continue
            note = ""
            if label.startswith("device type"):
                note = f"  -> 0x{values[0]:04X}"
                # The model and phase are capability facts, not private ones.
                self.probed["device_type_code"] = f"0x{values[0]:04X}"
            elif label.startswith("output type"):
                note = f"  -> {OUTPUT_TYPES.get(values[0], 'unknown')}"
                self.probed["output_type"] = OUTPUT_TYPES.get(values[0], "unknown")
            print(f"  {label:<38}{values}{note}")

        # Devices that live on their own unit ids behind the same endpoint.
        def sibling(label: str, values: list[int] | None) -> None:
            unit_word, other_unit, name = label.split(" ", 2)
            if values is None:
                print(f"  {unit_word} {other_unit:<4} {name:<32} no answer")
                return
            # A device type code is a hex code in Sungrow's document, in the
            # model table, and in `device.device_type_code` -- so [3598] was
            # the one place it had to be converted by hand to be looked up.
            note = (
                " -> " + ", ".join(f"0x{value:04X}" for value in values)
                if "device type code" in name
                else ""
            )
            print(f"  {unit_word} {other_unit:<4} {name:<32} {list(values)}{note}")

        sibling_values, sibling_states = await async_probe_siblings(
            self.conn.for_unit, attempts=probe_link.IDENTITY_ATTEMPTS, on_probe=sibling
        )
        return {**values_by_label, **sibling_values}, {**states, **sibling_states}

    async def connection(self, diagnosis: CapabilityDiagnosis) -> dict:
        # The connection type, from the two signals the specification gives
        # rather than from asking the user -- who mostly does not know, and
        # reasonably confuses a WiNet-S with the inverter's own LAN port.
        connection = await _async_connection(self.unit, diagnosis.firmware)
        transport = self.args.transport
        if transport:
            connection["reported_by_hand"] = transport
            # A disagreement between what the contributor reports and what the
            # signals measured is evidence about the *signals* rather than
            # about this house, and both have been caught out. It is said
            # here, at the moment it can be acted on, rather than stored: a
            # stored comparison of two values in the same file is neither
            # what a person typed nor what a wire said, and goes stale when
            # the verdict logic changes. Somebody who has just typed the wrong
            # cable can retype it; somebody whose hardware really contradicts
            # the specification has found the interesting case and can say so
            # in --comment. A measurement that concluded nothing does not
            # disagree.
            contradiction = transport_contradiction(
                str(connection.get("verdict", "")), transport
            )
            if contradiction is not None:
                measured, _said = contradiction
                print(
                    f"\n  WARNING: you reported {transport!r}, but the "
                    f"registers say {measured!r}.\n"
                    "  Register 6100 has agreed with the reported transport on "
                    "every reading so far,\n"
                    "  so this is worth a second look -- and worth a --comment "
                    "if the hardware really\n"
                    "  does contradict it.\n"
                )
        print(f"  {'connection':<38}{effective_verdict(connection)}")
        return connection

    async def register_dump(self) -> dict | None:
        if not self.args.dump:
            return None
        print(f"  {'register dump':<38}reading {len(DUMP_BANDS)} bands...")
        dump = await _async_dump_bands(self.unit, silent=self.silent)
        bands = [values for values in dump.values() if isinstance(values, dict)]
        answered = sum(
            1 for values in bands for value in values.values() if value is not None
        )
        total = sum(len(values) for values in bands)
        if total:
            print(f"  {'register dump':<38}{answered} of {total} addresses")
        return dump

    async def read_framing(self, diagnosis: CapabilityDiagnosis) -> dict:
        # Through a module only (`read_framing.wanted`): each holding word the
        # dump's blocks answered, read alone once more.
        holding = (diagnosis.register_dump or {}).get("holding") or {}
        answered = sum(1 for word in holding.values() if word is not None)
        bar = _Progress("single reads", answered)
        try:
            section = await read_framing.async_compare(
                word_reader(self.unit),
                holding,
                block=DUMP_BLOCK,
                silent=self.silent,
                on_progress=lambda _done, _total: bar.step(),
            )
        finally:
            bar.finish()
        print(
            f"  {'single reads':<38}{len(section['differs'])} of "
            f"{section['compared']} differ from the block"
        )
        return section

    async def battery(self, diagnosis: CapabilityDiagnosis) -> dict | None:
        # The battery's own registers, on whichever unit answered for it.
        # Forty-two registers, so it is not behind the dump question either.
        states = diagnosis.probe_states
        for unit_id in PACK_UNITS:
            if slave_inverter_at(states, unit_id) and (
                states.get(f"unit {unit_id} SBR battery module block") == "present"
            ):
                print(
                    f"  {'battery readings':<38}unit {unit_id} is an inverter, "
                    "not a pack"
                )
        pack_unit = battery_pack_unit(states)
        if pack_unit is None:
            return None
        print(f"  {'battery readings':<38}unit {pack_unit}, 42 registers...")
        readings = await _async_battery_readings(self.conn, pack_unit)
        got = len(readings.get("values") or {})
        missed = readings.get("components_that_did_not_answer") or []
        print(
            f"  {'battery readings':<38}{got} values"
            + (f", missed {', '.join(missed)}" if missed else "")
        )
        section: dict = {"unit": pack_unit, "readings": readings}
        # A second pack's own registers, which no device maps yet: this
        # reading is what confirms its map (T-347 (Second battery pack)).
        further = []
        for unit_id in further_pack_units(states, diagnosis.probe_values):
            print(f"  {'further pack readings':<38}unit {unit_id}, 42 registers...")
            more = await _async_battery_readings(self.conn, unit_id)
            print(
                f"  {'further pack readings':<38}{len(more.get('values') or {})} values"
            )
            further.append({"unit": unit_id, "readings": more})
        if further:
            section["further_packs"] = further
        return section

    async def wallbox(self, diagnosis: CapabilityDiagnosis) -> dict | None:
        # The wallbox's own register space, whenever one answered. Read
        # unconditionally rather than behind the dump question, because that
        # question is about the inverter's two thousand addresses and this
        # is 206:
        # a wallbox is rare, its registers have no public document at all,
        # and a diagnosis that recorded only "a wallbox answered" was
        # throwing away the whole reason to have found it.
        wallbox_at = wallbox_unit(diagnosis.probe_states)
        if wallbox_at is None:
            return None
        print(f"  {'wallbox dump':<38}unit {wallbox_at}, 206 addresses...")
        dump = await _async_dump_bands(
            self.conn.for_unit(wallbox_at), bands=WALLBOX_BANDS, what="wallbox dump"
        )
        print(
            f"  {'wallbox dump':<38}{register_dump.answered(dump)} addresses answered"
        )
        return {"unit": wallbox_at, "register_dump": dump}

    async def meter(self, diagnosis: CapabilityDiagnosis) -> dict | None:
        # A Sungrow meter at unit 3 or 4 -- an EnergyBridge answers there as
        # the meter block from 4096 -- read whole and raw, as the wallbox is:
        # no device maps it yet, and this reading is what the map follows.
        meter_at = meter_unit(diagnosis.probe_states, diagnosis.probe_values)
        if meter_at is None:
            return None
        print(f"  {'meter dump':<38}unit {meter_at}, 205 addresses...")
        dump = await _async_dump_bands(
            self.conn.for_unit(meter_at), bands=METER_BANDS, what="meter dump"
        )
        print(f"  {'meter dump':<38}{register_dump.answered(dump)} addresses answered")
        return {"unit": meter_at, "register_dump": dump}
