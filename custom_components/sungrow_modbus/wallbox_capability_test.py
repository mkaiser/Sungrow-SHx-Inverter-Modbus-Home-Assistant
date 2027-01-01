"""The wallbox's capability test inside Home Assistant: a port, a snapshot, a ledger.

`sungrow_modbus.wallbox.capability_test` decides everything: what is written,
what is judged, what is put back. This is the part that needs Home Assistant,
the same four things the inverter's `capability_test.py` supplies: a port over
the entry's own connection to the wallbox, a snapshot that survives a restart,
the ledger of every kept run, and the options that say what a run may do.

**The port has no fresh session.** The wallbox is read and written through the
connection the entry already has -- its own address over TLS (unit 248), or unit
3 behind the dongle -- which every coordinator shares and which Home Assistant
serializes. A second connection to a wallbox that accepts few sessions would
be worse than the stale readback it would cure, so `fresh` is False: the run
says leg B is not independent, and what the car does is the evidence.

**Polling is held off** for the whole run (`SungrowRuntimeData.async_paused`),
the wallbox's coordinator included, and the run's own reads keep the session
alive: a wallbox drops a quiet one after 60 s and applies its fallback current.

**Nothing writes at setup.** A snapshot left by a run that did not finish
raises a repair when the entry loads (`entry_kinds.py`); the owner's
confirmation there puts it back, or the next run does first thing, each an
explicit act with leave.

**A wallbox an inverter manages is tested at the inverter.** Its own registers
are the inverter's to drive (gerd, 2026-11-14), so where an inverter entry in
this Home Assistant left the wallbox to this entry (`wallbox_elsewhere`), a run
is `sungrow_modbus.wallbox.managed_test`: it writes that inverter entry's EV
charger block, reads this entry's wallbox for what the car does, and holds both
entries' polling off. An inverter entry that reads the wallbox behind its own
dongle runs the same test itself, with its own leave: the only way in for a
wallbox with no Modbus at its own address (an AC011E-01, #828), and it writes
nothing but the inverter. A wallbox with no inverter entry beside it is not
written from here at all: nothing an entry has can say no inverter manages it.
"""

from __future__ import annotations

import asyncio
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from sungrow_modbus.wallbox import (
    capability_test as wct,
    ledger,
    managed_test as mt,
    plausibility,
)

from .const import (
    CONF_CAPABILITY_TEST_WALLBOX,
    CONF_KIND,
    CONF_WALLBOX_MAX_AMPS,
    CONF_WALLBOX_STANDALONE,
    DEFAULT_CAPABILITY_TEST_WALLBOX,
    DEFAULT_WALLBOX_MAX_AMPS,
    DEFAULT_WALLBOX_STANDALONE,
    DOMAIN,
    KIND_WALLBOX,
)
from .diagnosis_settings import on_a_simulator, tests_dongle_wallbox
from .kept_firmware import LEDGER_MAX_RUNS, kept_runs, kept_under, key_of, to_keep
from .repairs import async_clear_wallbox, async_raise_wallbox
from .snapshot_save import async_save_snapshot
from .write_owner import async_test_owns_writes

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping

    from .coordinator import SungrowConfigEntry

_LOGGER = logging.getLogger(__name__)

SNAPSHOT_VERSION = 1
SNAPSHOT_KEY = f"{DOMAIN}.wallbox_capability_snapshot"
LEDGER_VERSION = 1
LEDGER_KEY = f"{DOMAIN}.wallbox_capability_ledger"
PLAUSIBILITY_VERSION = 1
PLAUSIBILITY_KEY = f"{DOMAIN}.wallbox_plausibility"


#: How long a change to the plausibility state may wait before it is saved.
PLAUSIBILITY_SAVE_DELAY = 600


def _store(
    hass: HomeAssistant, entry: SungrowConfigEntry, key: str, version: int
) -> Store[dict[str, Any]]:
    return Store(hass, version, f"{key}.{entry.entry_id}")


def snapshot_store(
    hass: HomeAssistant, entry: SungrowConfigEntry
) -> Store[dict[str, Any]]:
    """Return this entry's wallbox snapshot store."""
    return _store(hass, entry, SNAPSHOT_KEY, SNAPSHOT_VERSION)


def plausibility_store(
    hass: HomeAssistant, entry: SungrowConfigEntry
) -> Store[dict[str, Any]]:
    """Return this entry's wallbox plausibility store."""
    return _store(hass, entry, PLAUSIBILITY_KEY, PLAUSIBILITY_VERSION)


def _ledger_store(
    hass: HomeAssistant, entry: SungrowConfigEntry
) -> Store[dict[str, Any]]:
    return _store(hass, entry, LEDGER_KEY, LEDGER_VERSION)


def firmware_of(device: Any) -> str:
    """Return the firmware a wallbox's evidence is kept for (input 21226)."""
    try:
        return key_of([device.field("version_string")])
    except AttributeError:
        return ""


class EntryWallboxPort:
    """The entry's own connection to its wallbox, as the procedure's port."""

    fresh = False

    def __init__(self, device: Any) -> None:
        """Bind the wallbox device the coordinator polls."""
        self._device = device

    async def read(self, space: str, address: int, count: int) -> list[int]:
        """Read on the connection the entry already has."""
        words: list[int] = await self._device.async_read_words(space, address, count)
        return words

    async def read_fresh(self, space: str, address: int, count: int) -> list[int]:
        """Read as `read`: there is no second session, and `fresh` says so."""
        return await self.read(space, address, count)

    async def write(self, address: int, word: int) -> None:
        """Write one holding word."""
        await self._device.async_write_word(address, word)


def consented(entry: SungrowConfigEntry) -> bool:
    """Whether the owner has allowed the wallbox test to write.

    A wallbox entry of its own, or an inverter entry that reads its wallbox
    behind its own dongle (`diagnosis_settings.tests_dongle_wallbox`). The
    latter only ever runs the managed test: it writes the inverter, on the
    session the entry already has, and never the wallbox's own registers.
    """
    if entry.data.get(CONF_KIND) != KIND_WALLBOX and not tests_dongle_wallbox(entry):
        return False
    return bool(
        entry.options.get(CONF_CAPABILITY_TEST_WALLBOX, DEFAULT_CAPABILITY_TEST_WALLBOX)
    )


def declared_standalone(entry: SungrowConfigEntry) -> bool:
    """Whether the owner has said no inverter manages this wallbox.

    Their word, from the entry's options, and never an inference: a wrong yes
    writes registers an inverter overwrites within seconds. What the
    integration itself makes of the wallbox's behaviour is shown beside the
    question instead (`sungrow_modbus.wallbox.management`), so the person
    answering it has the reading in front of them.
    """
    return bool(entry.options.get(CONF_WALLBOX_STANDALONE, DEFAULT_WALLBOX_STANDALONE))


def managing_entry(
    hass: HomeAssistant | None, entry: SungrowConfigEntry
) -> SungrowConfigEntry | None:
    """Return the loaded inverter entry that manages this entry's wallbox, or None.

    The inverter entry that found this wallbox behind its dongle and left it to
    this entry (`SungrowRuntimeData.wallbox_elsewhere`), or an inverter entry
    that reads it there itself, which is then its own. Behind the dongle means
    on the inverter's bus, which is what an inverter manages.
    """
    if tests_dongle_wallbox(entry):
        return entry
    if hass is None or entry.data.get(CONF_KIND) != KIND_WALLBOX or not entry.unique_id:
        return None
    for other in hass.config_entries.async_entries(DOMAIN):
        if other.entry_id == entry.entry_id:
            continue
        runtime = getattr(other, "runtime_data", None)
        if getattr(runtime, "wallbox_elsewhere", None) == entry.unique_id:
            return other
    return None


def _distinct(
    entry: SungrowConfigEntry, other: SungrowConfigEntry | None
) -> list[SungrowConfigEntry]:
    """Return the entries a run holds: this one, and its inverter's if another."""
    return [entry] if other is None or other is entry else [entry, other]


def transport_of(entry: SungrowConfigEntry) -> str:
    """Name the path to the wallbox: its own address, or the dongle."""
    return "tls" if entry.data.get(CONF_KIND) == KIND_WALLBOX else "dongle"


def check_options(
    entry: SungrowConfigEntry, hass: HomeAssistant | None = None
) -> dict[str, bool]:
    """Return the checks the entry's leave allows, by who drives the wallbox.

    One an inverter entry here manages gets the inverter's checks (`managed`)
    and start/stop, whatever its owner declared: it answered on that inverter's
    bus, and a run goes there (`WallboxTestRunner.async_run`). One declared
    standalone gets its own registers' checks; any other gets none, so auto
    repeat waits for nothing it cannot do. The cap decides the checks that go
    beyond the default (`cap_explicit`).
    """
    on = consented(entry)
    managed = on and managing_entry(hass, entry) is not None
    alone = (
        on
        and not managed
        and entry.data.get(CONF_KIND) == KIND_WALLBOX
        and declared_standalone(entry)
    )
    return {
        "standalone": alone,
        "follow": alone,
        "below_minimum": alone,
        "above_rating": alone,
        "start_stop": alone or managed,
        "enable": alone,
        "phase": alone,
        "phase_charging": alone,
        "fallback": alone,
        "managed": managed,
    }


def run_options(
    entry: SungrowConfigEntry, skip: frozenset[str] = frozenset()
) -> wct.Options:
    """Return what a run of the wallbox's own checks may do.

    `skip` names the checks earlier runs established, which auto repeat leaves
    out so that a run every half hour does not stop a car for answers kept.
    """
    cap = entry.options.get(CONF_WALLBOX_MAX_AMPS)
    # An option's checks are left out only when every one of them is established.
    owned: dict[str, list[str]] = {}
    for name, (_need, option) in ledger.CHECKS.items():
        if option is not None:
            owned.setdefault(option, []).append(name)
    fields = wct.Options.__dataclass_fields__
    wanted = {
        option: allowed and not all(name in skip for name in owned[option])
        for option, allowed in check_options(entry).items()
        if option in fields and option != "standalone"
    }
    return wct.Options(
        leave=consented(entry),
        max_amps=float(cap) if cap else DEFAULT_WALLBOX_MAX_AMPS,
        cap_explicit=bool(cap),
        current="output current" not in skip,
        # A managed wallbox overwrites every write (gerd, 2026-11-14), and an
        # inverter's charger access port reading Off does not prove that none
        # manages this one (it may be another inverter's): unless declared,
        # the library writes nothing and says why.
        standalone=declared_standalone(entry),
        simulated=on_a_simulator(entry),
        **wanted,
    )


def managed_run_options(
    entry: SungrowConfigEntry, skip: frozenset[str] = frozenset()
) -> mt.Options:
    """Return what a run at the managing inverter may do, the owner's leave first."""
    cap = entry.options.get(CONF_WALLBOX_MAX_AMPS)
    return mt.Options(
        leave=consented(entry),
        max_amps=float(cap) if cap else DEFAULT_WALLBOX_MAX_AMPS,
        current="user current" not in skip,
        floor="floor" not in skip,
        start_stop="start/stop" not in skip,
        simulated=on_a_simulator(entry),
    )


class InverterBlockPort:
    """The managing inverter entry's own connection, as the managed test's port."""

    def __init__(self, device: Any) -> None:
        """Bind the inverter device that entry polls."""
        self._device = device

    async def read(self, address: int, count: int) -> list[int]:
        """Read holding words on that entry's connection."""
        words: list[int] = await self._device.async_read_words(
            "holding", address, count
        )
        return words

    async def write(self, address: int, word: int) -> None:
        """Write one holding word."""
        await self._device.async_write_word(address, word)


# -- the snapshot ---------------------------------------------------------------


async def async_leftover(
    hass: HomeAssistant, entry: SungrowConfigEntry
) -> dict[str, Any] | None:
    """Return a snapshot a run never finished with, or None."""
    data = await snapshot_store(hass, entry).async_load()
    if not data or not data.get("touched"):
        return None
    return {
        "raw": {int(a): int(w) for a, w in (data.get("raw") or {}).items()},
        "touched": [int(a) for a in data["touched"]],
        "managed": bool(data.get("managed")),
        "charging_at_start": bool(data.get("charging_at_start")),
        "back": [int(a) for a in data.get("back") or ()],
    }


def still_changed(leftover: Mapping[str, Any]) -> list[int]:
    """Return the touched registers no restore has put back yet, in order.

    What a repair lists. The snapshot itself keeps every touched register:
    the restore's order depends on which were written together (a phase is
    never switched under load), so it is given the whole list again.
    """
    back = set(leftover.get("back") or ())
    return [address for address in leftover["touched"] if address not in back]


def _note_back(leftover: dict[str, Any], restores: Iterable[Any]) -> None:
    """Record on a leftover which registers a restore put back and read back."""
    back = set(leftover.get("back") or ())
    back |= {row.address for row in restores if row.restored}
    leftover["back"] = [a for a in leftover["touched"] if a in back]


#: What a managing inverter writes on a wallbox itself, so a standalone run's
#: snapshot of them cannot be put back while it manages: the output current and
#: the phase setpoint.
INVERTER_OWNED = (wct.OUTPUT_CURRENT, wct.PHASE_SETPOINT)


async def async_put_back(
    leftover: dict[str, Any],
    port: EntryWallboxPort,
    inverter: InverterBlockPort | None,
    *,
    inverter_manages: bool = False,
) -> bool:
    """Put a leftover snapshot back, and say whether the house is as it was.

    Checked on the house, not only on the words: a word read back after a
    desync can be anybody's, so a standalone wallbox whose enable was touched
    must also not report status 8 (*disabled*); the managed test checks that
    the charge is back. A managed leftover needs the inverter that manages it.
    Where not everything went back, `leftover` is told what did (`back`), for
    the caller to keep.

    A standalone run's snapshot on a wallbox an inverter manages now (one
    uncoupled for the run and coupled again since) leaves the output current
    (holding 21203) and the phase setpoint (21204) to the inverter: it writes
    the current every few seconds and decides the phases, and neither holds a
    word written from outside, so the snapshot's could never read back (gerd,
    2026-12-25 and 2026-12-26; wiki: device-wallbox, managed-wallbox-phases).
    The rest goes back as ever.
    """
    kept = leftover
    if leftover["managed"]:
        if inverter is None:
            return False
        managed = mt.ManagedWallboxTest(inverter, port, mt.Options())
        managed.snapshot = leftover
        await managed.async_restore()
        return bool(managed.restored)
    owned = [a for a in INVERTER_OWNED if a in leftover["touched"]]
    if inverter_manages and owned:
        _LOGGER.info(
            "wallbox capability test: %s the managing inverter's; not put "
            "back from the snapshot",
            ", ".join(f"holding {a + 1}" for a in owned),
        )
        leftover = leftover | {
            "touched": [a for a in leftover["touched"] if a not in owned]
        }
        if not leftover["touched"]:
            return True
    restorer = wct.WallboxCapabilityTest(port, wct.Options())
    restorer.snapshot = leftover
    await restorer.async_restore()
    if any(not row.restored for row in restorer.restores):
        _note_back(kept, restorer.restores)
        return False
    if wct.ENABLED in leftover["touched"] and leftover["raw"].get(wct.ENABLED) == 1:
        status = (await port.read_fresh("input", wct.CHARGING_STATUS_ADDRESS, 1))[0]
        return status != wct.DISABLED_STATUS
    return True


async def async_restore_leftover(
    hass: HomeAssistant, entry: SungrowConfigEntry
) -> bool:
    """Put back what an unfinished run left, for the repair; True when done.

    The entry's own polling is held off, and a managed run's inverter entry's
    too, as during a run. The issue comes down only on success.
    """
    leftover = await async_leftover(hass, entry)
    if leftover is None:
        async_clear_wallbox(hass, entry)
        return True
    wallbox = entry.runtime_data.wallbox
    if wallbox is None:
        return False
    port = EntryWallboxPort(wallbox.device)
    manager = managing_entry(hass, entry)
    inverter_entry = manager if leftover["managed"] else None
    if leftover["managed"] and inverter_entry is None:
        return False
    held = _distinct(entry, inverter_entry)
    async with (
        entry.runtime_data.async_paused(),
        async_test_owns_writes(held, entry.title),
    ):
        if inverter_entry is None:
            done = await async_put_back(
                leftover, port, None, inverter_manages=manager is not None
            )
        else:
            inverter = InverterBlockPort(
                inverter_entry.runtime_data.inverter_coordinator.device
            )
            async with inverter_entry.runtime_data.async_paused():
                done = await async_put_back(leftover, port, inverter)
    if done:
        await snapshot_store(hass, entry).async_remove()
        async_clear_wallbox(hass, entry)
    else:
        # Listed anew: what this attempt did put back is not left to do.
        await async_keep_leftover(hass, entry, leftover)
        await async_raise_wallbox(hass, entry, leftover)
    return done


def _snapshot_data(snapshot: dict[str, Any]) -> dict[str, Any]:
    """Return the snapshot as JSON: store keys are strings."""
    return {
        "raw": {str(a): w for a, w in snapshot["raw"].items()},
        "touched": list(snapshot["touched"]),
        "taken_at": dt_util.utcnow().isoformat(),
        "managed": bool(snapshot.get("managed")),
        "charging_at_start": bool(snapshot.get("charging_at_start")),
        "back": list(snapshot.get("back") or ()),
    }


def _all_put_back(test: wct.WallboxCapabilityTest) -> bool:
    """Say whether every register a cancelled run wrote was restored and read back.

    A cancelled run returns no `Outcome`; its restore rows say what came back.
    A restore cut short has no row for what it did not reach.
    """
    touched = set(test.snapshot["touched"])
    back = {row.address for row in test.restores if row.restored}
    return touched <= back


async def async_keep_leftover(
    hass: HomeAssistant, entry: SungrowConfigEntry, leftover: dict[str, Any]
) -> None:
    """Save a leftover snapshot again, after the owner's write replaced a word."""
    await snapshot_store(hass, entry).async_save(_snapshot_data(leftover))


# -- the ledger -----------------------------------------------------------------


async def async_ledger_runs(
    hass: HomeAssistant, entry: SungrowConfigEntry, firmware: str
) -> list[dict[str, Any]]:
    """Return the kept runs for this firmware, oldest first, within the bounds."""
    return (await _async_ledger(hass, entry, firmware))[1]


async def _async_ledger(
    hass: HomeAssistant, entry: SungrowConfigEntry, firmware: str
) -> tuple[str, list[dict[str, Any]]]:
    """Return the firmware to keep runs under, and the runs kept for it."""
    data = await _ledger_store(hass, entry).async_load()
    return kept_runs(data, firmware)


async def async_ledger_add(
    hass: HomeAssistant,
    entry: SungrowConfigEntry,
    firmware: str,
    block: dict[str, Any],
) -> list[dict[str, Any]]:
    """Keep a finished run and return the runs that fold with it.

    A run of another path or session kind starts the ledger again, as the
    inverter's does; a dry run is never kept.
    """
    if not block.get("leave"):
        return [block]
    keep_under, runs = await _async_ledger(hass, entry, firmware)
    if runs and ledger.fold_key(runs[-1]) != ledger.fold_key(block):
        runs = []
    runs = [*runs, block][-LEDGER_MAX_RUNS:]
    await _ledger_store(hass, entry).async_save(to_keep(keep_under, runs=runs))
    return runs


async def async_ledger_clear(hass: HomeAssistant, entry: SungrowConfigEntry) -> None:
    """Forget every kept run."""
    await _ledger_store(hass, entry).async_remove()


async def async_plausibility_load(
    hass: HomeAssistant, entry: SungrowConfigEntry, firmware: str
) -> tuple[str, dict[str, Any] | None]:
    """Return the firmware to keep the state under, and the state kept for it."""
    data = await plausibility_store(hass, entry).async_load()
    keep_under = kept_under(data, firmware)
    if data is None or keep_under is None:
        return firmware, None
    return keep_under, data.get("state")


def live_of(device: Any) -> ledger.Live:
    """Return the wallbox now, from what the coordinator last polled."""
    status: int | None
    try:
        raw = device.field("charging_status_raw")
        status = None if raw is None else int(raw)
    except AttributeError:
        status = None
    draws: list[float] = []
    for phase in "abc":
        try:
            value = device.field(f"phase_{phase}_current")
        except AttributeError:
            continue
        if value is not None:
            draws.append(float(value))
    try:
        setting = device.field("output_current_setting")
    except AttributeError:
        setting = None
    return ledger.Live(
        status,
        max(draws) if draws else None,
        None if setting is None else float(setting),
    )


def readings_of(device: Any) -> dict[str, float | None]:
    """Return the wallbox's polled fields the plausibility checks read."""
    out: dict[str, float | None] = {}
    for name in plausibility.FIELDS:
        try:
            value = device.field(name)
        except AttributeError:
            value = None
        out[name] = None if value is None else float(value)
    return out


# -- the run ---------------------------------------------------------------------


def _cancel_this_run() -> Callable[[], None]:
    """Return a stop for Home Assistant's shutdown: cancel the task running this.

    The wallbox tests have no check boundary to end at, and their restores are
    shielded (`sungrow_modbus.shield`): a cancellation runs the restore first,
    on a link core still keeps open while it waits for its shutdown jobs, then
    passes on. A restore longer than core's 20 s for them -- a car's charge
    watched for a minute or two -- loses the link and stays a repair.
    """
    task = asyncio.current_task()

    def cancel() -> None:
        if task is not None:
            task.cancel()

    return cancel


class WallboxTestRunner:
    """Drives one entry's wallbox test, and guarantees the wallbox comes back."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: SungrowConfigEntry,
        *,
        skip: frozenset[str] = frozenset(),
    ) -> None:
        """Prepare a run; nothing is read or written until `async_run`."""
        self.hass = hass
        self.entry = entry
        self.skip = skip
        self._test: wct.WallboxCapabilityTest | None = None

    def _device(self) -> Any:
        coordinator = self.entry.runtime_data.wallbox
        assert coordinator is not None
        return coordinator.device

    async def _async_restore_leftover(
        self, port: EntryWallboxPort, inverter: InverterBlockPort | None = None
    ) -> None:
        """Put back what a run that never finished left, before anything else.

        Before a new snapshot replaces it: the new one would record the
        leftover's values as the owner's. A managed run's snapshot is the
        inverter's block and goes back through the inverter entry; without one
        it cannot, and the run is refused.
        """
        leftover = await async_leftover(self.hass, self.entry)
        if leftover is None:
            return
        _LOGGER.warning(
            "%s: a wallbox capability test did not finish; putting its settings "
            "back before this run",
            self.entry.title,
        )
        if leftover["managed"] and inverter is None:
            raise wct.Guard(
                5, "an earlier run's inverter settings are not back: no inverter"
            )
        if not await async_put_back(
            leftover, port, inverter, inverter_manages=inverter is not None
        ):
            # Kept: the registers still hold a test's values, and a new
            # snapshot would call them the owner's. The run is refused, and
            # the owner is told in Repairs, of what is still not back.
            await async_keep_leftover(self.hass, self.entry, leftover)
            await self._async_raise(leftover)
            raise wct.Guard(
                5,
                f"an earlier run left the house changed: {mt.ON_SITE}"
                if leftover["managed"]
                else "the wallbox settings of an earlier run are not back",
            )
        await snapshot_store(self.hass, self.entry).async_remove()
        async_clear_wallbox(self.hass, self.entry)

    async def _async_raise(self, leftover: dict[str, Any] | None = None) -> None:
        """Raise the Repairs issue for what a run left changed."""
        leftover = leftover or await async_leftover(self.hass, self.entry)
        if leftover is not None:
            await async_raise_wallbox(self.hass, self.entry, leftover)

    async def _async_keep_rest(self, test: wct.WallboxCapabilityTest) -> None:
        """Keep the snapshot with what the run's restore put back, and say the rest."""
        leftover = await async_leftover(self.hass, self.entry)
        if leftover is None:
            return
        _note_back(leftover, test.restores)
        await async_keep_leftover(self.hass, self.entry, leftover)
        await self._async_raise(leftover)

    async def async_run(
        self, on_progress: Callable[[str], None] | None = None
    ) -> dict[str, Any]:
        """Run the procedure and return the run's block for the ledger."""
        inverter_entry = managing_entry(self.hass, self.entry)
        if inverter_entry is not None:
            return await self._async_run_managed(inverter_entry, on_progress)
        device = self._device()
        port = EntryWallboxPort(device)
        store = snapshot_store(self.hass, self.entry)
        options = run_options(self.entry, self.skip)

        async def keep(snapshot: dict[str, Any]) -> None:
            # Before the first write, and awaited: a snapshot that reaches the
            # disk after the write it was taken to undo describes a house that
            # has already been changed.
            await async_save_snapshot(self.hass, store, _snapshot_data(snapshot))

        async with async_test_owns_writes(
            [self.entry], self.entry.title, stop=_cancel_this_run()
        ):
            try:
                await self._async_restore_leftover(port)
            except wct.Guard as guard:
                outcome = wct.Outcome(
                    guard.code, (), (), {"guard": guard.reason}, (guard.reason,)
                )
                return ledger.block(
                    outcome,
                    options,
                    transport=transport_of(self.entry),
                    fresh=False,
                    firmware=firmware_of(device),
                )
            self._test = wct.WallboxCapabilityTest(
                port,
                options,
                on_snapshot=keep if options.leave else None,
                on_step=on_progress,
            )
            _LOGGER.warning(
                "%s: running the wallbox capability test. It writes to the "
                "wallbox's settings and puts each one back.",
                self.entry.title,
            )
            try:
                outcome = await self._test.async_run()
            except (asyncio.CancelledError, Exception):
                # The owner stopped it, or it failed on a fault of its own:
                # the library finished its restore first.
                # What it could not put back is a repair now, not at the next
                # restart: the car may not charge tonight.
                if _all_put_back(self._test):
                    await store.async_remove()
                    async_clear_wallbox(self.hass, self.entry)
                else:
                    await self._async_keep_rest(self._test)
                raise
        if outcome.not_restored:
            _LOGGER.error(
                "%s: the wallbox capability test could not put %s back; the "
                "snapshot is kept and the next run restores it first",
                self.entry.title,
                ", ".join(str(row.address + 1) for row in outcome.not_restored),
            )
            await self._async_keep_rest(self._test)
        else:
            await store.async_remove()
            async_clear_wallbox(self.hass, self.entry)
        return ledger.block(
            outcome,
            options,
            transport=transport_of(self.entry),
            fresh=port.fresh,
            firmware=firmware_of(device),
        )

    async def _async_run_managed(
        self,
        inverter_entry: SungrowConfigEntry,
        on_progress: Callable[[str], None] | None,
    ) -> dict[str, Any]:
        """Test the wallbox at the inverter that manages it; keep the run."""
        device = self._device()
        reader = EntryWallboxPort(device)
        port = InverterBlockPort(
            inverter_entry.runtime_data.inverter_coordinator.device
        )
        store = snapshot_store(self.hass, self.entry)
        options = managed_run_options(self.entry, self.skip)

        async def keep(snapshot: dict[str, Any]) -> None:
            # Before the first write, and awaited, as for the wallbox's own test.
            await async_save_snapshot(
                self.hass, store, _snapshot_data({**snapshot, "managed": True})
            )

        # The inverter entry polls the same inverter: held off as this one is.
        # And its controls refuse: the block this run writes is theirs, and
        # an owner's write in between would be undone by the restore. Once,
        # where this entry is that inverter's own (`tests_dongle_wallbox`).
        entries = _distinct(self.entry, inverter_entry)
        async with (
            inverter_entry.runtime_data.async_paused(),
            async_test_owns_writes(entries, self.entry.title, stop=_cancel_this_run()),
        ):
            try:
                await self._async_restore_leftover(reader, port)
            except wct.Guard as guard:
                return ledger.managed_block(
                    mt.Outcome(guard.code, (), False, {"guard": guard.reason}),
                    options,
                    firmware=firmware_of(device),
                )
            test = mt.ManagedWallboxTest(
                port,
                reader,
                options,
                on_snapshot=keep if options.leave else None,
                on_step=on_progress,
            )
            _LOGGER.warning(
                "%s: running the wallbox capability test at the inverter that "
                "manages it (%s). It writes the inverter's EV charger settings "
                "and puts them back, the charge included.",
                self.entry.title,
                inverter_entry.title,
            )
            try:
                outcome = await test.async_run()
            except (asyncio.CancelledError, Exception):
                # As for the wallbox's own test: nothing written, or all back;
                # otherwise the repair now.
                if not test.touched or test.put_back:
                    await store.async_remove()
                    async_clear_wallbox(self.hass, self.entry)
                else:
                    await self._async_raise()
                raise
        if outcome.restored:
            await store.async_remove()
            async_clear_wallbox(self.hass, self.entry)
        else:
            _LOGGER.error(
                "%s: the wallbox capability test left the house changed: %s",
                self.entry.title,
                mt.ON_SITE,
            )
            await self._async_raise()
        return ledger.managed_block(outcome, options, firmware=firmware_of(device))
