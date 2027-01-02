"""Part B of the diagnosis: write each control, read it back, and put it back.

Part A asks what is here and answers it entirely by reading. This asks whether
writing works -- whether a value sent to a register arrives at the scale
everybody involved believes it has -- and there is no way to ask that without
writing. So this is the one part of the integration that changes a setting
without a person having set it, and every design decision below follows from
that being true.

**Nothing here decides anything.** The procedure, the probe values, the
verdicts, the restore order and the refusals all live in
`sungrow_modbus.capability_test`, which has no Home Assistant in it and is driven
identically by `device-diagnosis/scripts/python/sungrow_capability_test.py`. What
lives here is the four things that need Home Assistant: a snapshot that
survives a restart, a shutdown hook so a stopped inverter is started again, the
progress callback the device page draws, and the options that say what this run
has leave to do.

The snapshot is the part worth reading twice. It goes into HA's own store
*before the first write*, and it is cleared only once everything has been put
back and read back. Anything left in it on the next setup is a house still
carrying this run's values, which `repairs.py` turns into a repair somebody can
click.
"""

from __future__ import annotations

import asyncio
from collections.abc import Sequence
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.core import CALLBACK_TYPE, HassJob, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.storage import Store
from sungrow_modbus.capability_test import (
    CapabilityTest,
    Options,
    RestoreResult,
    Snapshot,
    document,
    is_running,
)
from sungrow_modbus.capability_test.ledger import can_fold, fold_key

from .cluster import members_battery
from .const import CONF_BATTERY_MAX_POWER, DOMAIN
from .diagnosis_settings import on_a_simulator, permissions
from .kept_firmware import LEDGER_MAX_RUNS, kept_runs, kept_under, key_of, to_keep
from .snapshot_save import async_save_snapshot
from .write_owner import async_test_owns_writes, cluster_busy

if TYPE_CHECKING:
    from .coordinator import SungrowConfigEntry

_LOGGER = logging.getLogger(__name__)


class UnfinishedRestoreError(HomeAssistantError):
    """A run refused because an earlier one has not put everything back.

    Its snapshot holds the owner's values, and a new run would save its own
    over it before the first write: the test's values would become "the
    owner's", and the repair would offer to put back the wrong thing.
    """


class ClusterBusyError(HomeAssistantError):
    """A run refused because another member of the cluster is under test."""


#: One store per config entry, because one entry is one endpoint and a house
#: may have two. Version 1; a future shape change bumps it and migrates, which
#: is why the payload is a plain dict rather than the dataclass.
STORE_VERSION = 1
STORE_KEY = f"{DOMAIN}.capability_test"


def _store(hass: HomeAssistant, entry: SungrowConfigEntry) -> Store[dict[str, Any]]:
    """Return this entry's snapshot store."""
    return Store(hass, STORE_VERSION, f"{STORE_KEY}.{entry.entry_id}")


async def async_leftover(
    hass: HomeAssistant, entry: SungrowConfigEntry
) -> Snapshot | None:
    """Return a snapshot a previous run never finished with, if there is one.

    Called on setup. A snapshot here means the last run did not reach the end
    of its restore -- Home Assistant was restarted, the entry was reloaded, the
    link went away -- and the registers it names may still hold this run's
    values rather than the owner's.

    A snapshot whose run moved nothing (`Snapshot.narrowed` empty, the
    inverter not possibly stopped) is no leftover: the run died after saving
    it and before any write but a register's own word. It is dropped here,
    or it would hold every later run off with nothing for a repair to do.
    """
    data = await _store(hass, entry).async_load()
    if not data:
        return None
    snapshot = Snapshot.from_dict(data)
    if not snapshot.narrowed().values and snapshot.stopped_at is None:
        await async_forget(hass, entry)
        return None
    return snapshot


async def async_forget(hass: HomeAssistant, entry: SungrowConfigEntry) -> None:
    """Drop the snapshot, once everything in it is known to be back."""
    await _store(hass, entry).async_remove()


async def async_keep(
    hass: HomeAssistant, entry: SungrowConfigEntry, snapshot: Snapshot
) -> None:
    """Save a leftover snapshot again, after the owner's write replaced a field."""
    await _store(hass, entry).async_save(snapshot.to_dict())


async def async_keep_unrestored(
    hass: HomeAssistant,
    entry: SungrowConfigEntry,
    snapshot: Snapshot,
    results: Sequence[RestoreResult],
) -> Snapshot | None:
    """Keep only what a restore could not put back; None once nothing is left.

    The change log a repair works from: a field leaves it once its restore
    put it back and checked it, and what remains is what the house may still
    carry. A field the restore made no row for has no control it could be
    written through, and is dropped with the rest.
    """
    left = snapshot.narrowed()
    left.without([name for name in left.values if name not in _unrestored(results)])
    if not left.values and left.stopped_at is None:
        await async_forget(hass, entry)
        return None
    await async_keep(hass, entry, left)
    return left


@callback
def async_watch_stopped(
    hass: HomeAssistant, entry: SungrowConfigEntry, *, polled: bool
) -> None:
    """Take "may still be stopped" back once a poll sees the inverter running.

    After dark with an empty pack an inverter can wait in standby until the
    sun is up, past the test's deadline, and then starts by itself. Nothing is
    written here: a setting still to put back keeps its repair.

    Only a poll that read the state itself counts: the device keeps its last
    value through a lost read, and a coordinator its last report while polling
    is paused, and either may be from before the stop. `polled` says the
    report at hand is from after it, as it is at setup.
    """
    coordinator = entry.runtime_data.coordinators.get("realtime_input")
    if coordinator is None:
        return
    removers: list[CALLBACK_TYPE] = []
    before_the_stop = None if polled else coordinator.data

    @callback
    def stop_watching() -> None:
        while removers:
            removers.pop()()

    @callback
    def look() -> None:
        report = coordinator.data
        if (
            not removers
            or not coordinator.last_update_success
            or report is None
            or report is before_the_stop
            or "realtime_input" not in report.updated
        ):
            return
        word = coordinator.device.field("running_state_raw")
        if word is None or not is_running(int(word)):
            return
        stop_watching()
        entry.async_create_task(hass, _async_seen_running(hass, entry))

    removers.append(coordinator.async_add_listener(look))
    entry.async_on_unload(stop_watching)
    look()


async def _async_seen_running(hass: HomeAssistant, entry: SungrowConfigEntry) -> None:
    """Drop the stop from the leftover, and the repair with nothing else in it."""
    from .repairs import async_clear, async_raise

    leftover = await async_leftover(hass, entry)
    if leftover is None or leftover.stopped_at is None:
        return
    _LOGGER.info(
        "%s: running again after the capability test that stopped it", entry.title
    )
    leftover.stopped_at = None
    if leftover.narrowed().values:
        await async_keep(hass, entry, leftover)
        async_raise(hass, entry, leftover)
        return
    await async_forget(hass, entry)
    async_clear(hass, entry)


def _unrestored(results: Sequence[RestoreResult]) -> set[str]:
    return {row.field for row in results if not row.restored}


#: The ledger: every finished run's block, so runs at different moments of a
#: day fold into one document (`sungrow_modbus.capability_test.ledger`). Its
#: own store, because the snapshot's is removed after every clean restore.
LEDGER_VERSION = 1
LEDGER_KEY = f"{DOMAIN}.capability_ledger"


def _ledger_store(
    hass: HomeAssistant, entry: SungrowConfigEntry
) -> Store[dict[str, Any]]:
    """Return this entry's ledger store."""
    return Store(hass, LEDGER_VERSION, f"{LEDGER_KEY}.{entry.entry_id}")


def firmware_of(device: Any) -> str:
    """Return the firmware a ledger is kept for: evidence is per firmware.

    2582 and 13250, because an update can change the first alone (95.14 and
    95.15 are both P023), then the battery's (13280) and the communication
    module's (13265): what a check watches is all of them at work. Not the ARM
    and DSP strings of the identity block, which are one pair per inverter
    family, on any firmware.
    """

    def version(name: str) -> object:
        try:
            return device.field(name)
        except AttributeError:
            return None

    return key_of(
        (
            *device.firmware_strings,
            version("battery_firmware_version"),
            version("communication_module_firmware_version"),
        )
    )


async def async_ledger_runs(
    hass: HomeAssistant, entry: SungrowConfigEntry, firmware: str
) -> list[dict[str, Any]]:
    """Return the runs kept for this firmware, oldest first, within the bounds."""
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
    run: dict[str, Any],
) -> list[dict[str, Any]]:
    """Add a finished run and return the runs that fold with it.

    A run that cannot fold with the kept ones -- a cable run beside dongle
    runs, or a simulated run beside real ones -- starts the ledger again rather
    than being dropped: the newest run is the one somebody just asked for. A
    run whose transport is unknown folds with either (`can_fold`), so it never
    wipes the ledger. A dry run is never kept; it wrote nothing.
    """
    block = run["block"]
    if (block.get("conditions") or {}).get("dry_run"):
        return [run]
    keep_under, runs = await _async_ledger(hass, entry, firmware)
    if runs and not can_fold(fold_key(kept["block"]) for kept in [*runs, run]):
        runs = []
    runs = [*runs, run][-LEDGER_MAX_RUNS:]
    await _ledger_store(hass, entry).async_save(to_keep(keep_under, runs=runs))
    return runs


async def async_ledger_clear(hass: HomeAssistant, entry: SungrowConfigEntry) -> None:
    """Forget every kept run."""
    await _ledger_store(hass, entry).async_remove()


#: The readings' plausibility checks (`sungrow_modbus.capability_test.plausibility`),
#: kept per firmware like the ledger, in a store of their own: they are fed
#: every minute and saved lazily, where the ledger is saved once per run.
PLAUSIBILITY_VERSION = 1
PLAUSIBILITY_KEY = f"{DOMAIN}.plausibility"

#: How long a change to the plausibility state may wait before it is saved.
#: A restart loses at most this much of a collection that runs for days.
PLAUSIBILITY_SAVE_DELAY = 600


def plausibility_store(
    hass: HomeAssistant, entry: SungrowConfigEntry
) -> Store[dict[str, Any]]:
    """Return this entry's plausibility store."""
    return Store(hass, PLAUSIBILITY_VERSION, f"{PLAUSIBILITY_KEY}.{entry.entry_id}")


async def async_plausibility_load(
    hass: HomeAssistant, entry: SungrowConfigEntry, firmware: str
) -> tuple[str, dict[str, Any] | None]:
    """Return the firmware to keep the state under, and the state kept for it."""
    data = await plausibility_store(hass, entry).async_load()
    keep_under = kept_under(data, firmware)
    if data is None or keep_under is None:
        return firmware, None
    return keep_under, data.get("state")


class CapabilityTestRunner:
    """Drives one entry's capability test, and guarantees the inverter comes back.

    Built by the diagnosis runner for each run rather than standing alone, because
    the two share a connection and a Sungrow grants very few sessions: two of
    these at once on one endpoint would interleave their reads and their
    writes, and the writes are the half where that matters.
    """

    def __init__(
        self,
        hass: HomeAssistant,
        entry: SungrowConfigEntry,
        *,
        forced_startup: bool = False,
        skip: frozenset[str] = frozenset(),
        futile: frozenset[str] = frozenset(),
    ) -> None:
        """Prepare a runner. Nothing is read or written until `async_run`.

        `forced_startup` runs the forced startup check alone, the mode that
        needs the inverter in low-SoC standby. `skip` names the checks this run
        leaves out (`Options.skip`), the ones earlier runs established, and
        `futile` the ones no run here will settle (`Options.futile`).
        """
        self.hass = hass
        self.entry = entry
        self.forced_startup = forced_startup
        self.skip = skip
        self.futile = futile
        self._remove_shutdown_job: Any = None
        self._test: CapabilityTest | None = None
        self._stop_requested = False
        #: Whether the run ended with something it could not put back.
        self.left_changed = False

    def request_stop(self) -> None:
        """End the run at its next check; everything is still put back.

        Kept when no run has been built yet, so a stop pressed while part B
        is still reading its snapshot is not lost.
        """
        self._stop_requested = True
        if self._test is not None:
            self._test.request_stop()

    def _options(self) -> Options:
        """Read what this run has leave to do, from the entry's options.

        `allow_dark` is **always on here**, and it is the one flag that differs
        from the CLI's default. The reason is who is pressing the button.

        A CLI user chose the moment and can pass `--allow-dark` when they mean
        it. Somebody on Home Assistant OS has no terminal at all, so a run
        refused for want of sun is a run they can never make -- and in a German
        December that is most of the day. What the refusal would cost them is
        the **readback** half, which is the half that finds a factor-10 error
        and which does not care whether the sun is up: it writes a register and
        compares the word that comes back against the specification.

        The behavioural half genuinely cannot run in the dark, and it is not
        pretended otherwise -- each check self-skips and says why, and those
        reasons are what "what this run could not establish" is generated from.
        A report that names four things it could not measure is worth more than
        a refusal that measures nothing.
        """
        options = self.entry.options
        return Options(
            allow_dark=True,
            forced_startup=self.forced_startup,
            skip=self.skip,
            futile=self.futile,
            # The same figure the number entities take. Without it this run
            # would compute the unconstrained ceiling and could ask the pack
            # for more than its owner has said it should ever be asked for.
            configured_battery_w=options.get(CONF_BATTERY_MAX_POWER) or None,
            # A simulator cannot produce a finding: its run is stamped, kept
            # apart from a device's (`ledger.fold_key`) and unlocks nothing.
            simulated=on_a_simulator(self.entry),
            **permissions(options),
        )

    @callback
    def _arm_shutdown_guard(self) -> None:
        """Make sure a shutdown cannot leave the inverter stopped.

        A shutdown job is awaited **before** `EVENT_HOMEASSISTANT_STOP` fires,
        and background tasks are cancelled after that -- so a job registered
        here runs while the event loop and this connection are still alive,
        which a `finally` inside a cancelled task cannot promise.

        Armed when the snapshot first records the inverter stopped, before
        0xCE goes out, and removed when the run ends or the hook has started
        the inverter.
        """
        if self._remove_shutdown_job is not None:
            return
        self._remove_shutdown_job = self.hass.async_add_shutdown_job(
            HassJob(
                self._async_start_again, "sungrow capability test: start the inverter"
            )
        )

    @callback
    def _disarm_shutdown_guard(self) -> None:
        """Remove the hook once the inverter is known to be running."""
        if self._remove_shutdown_job is not None:
            self._remove_shutdown_job()
            self._remove_shutdown_job = None

    async def _async_start_again(self, *_args: Any) -> None:
        """Start the inverter, from wherever this is called."""
        if self._test is not None:
            _LOGGER.warning(
                "%s: the capability test is stopping; starting the inverter first",
                self.entry.title,
            )
            await self._test.async_ensure_running()
        self._disarm_shutdown_guard()

    async def async_run(self, on_progress: Any = None) -> dict[str, Any]:
        """Run the procedure and return the block for the diagnosis document."""
        from .repairs import async_clear, async_raise

        runtime = self.entry.runtime_data
        coordinator = next(iter(runtime.coordinators.values()))
        store = _store(self.hass, self.entry)
        if (leftover := await async_leftover(self.hass, self.entry)) is not None:
            async_raise(self.hass, self.entry, leftover)
            raise UnfinishedRestoreError(
                "an earlier capability test did not put back "
                + ", ".join(leftover.narrowed().values)
                + "; see Settings -> Repairs before running another"
            )

        async def keep(snapshot: Snapshot) -> None:
            # Before the first write, and awaited rather than scheduled: a
            # snapshot that reaches the disk after the write it was taken to
            # undo describes a house that has already been changed.
            if snapshot.stopped_at is not None:
                self._arm_shutdown_guard()
            await async_save_snapshot(self.hass, store, snapshot.to_dict())

        self._test = CapabilityTest(
            coordinator.device,
            options=self._options(),
            on_progress=on_progress,
            on_snapshot=keep,
            sungrow_pack=self.entry.runtime_data.battery is not None,
            members_battery=members_battery(self.hass, self.entry.unique_id),
        )
        if self._stop_requested:
            self._test.request_stop()
        # Nothing is awaited between this and the hold below, so two members'
        # runs cannot both pass it.
        if (other := cluster_busy(self.hass, self.entry)) is not None:
            raise ClusterBusyError(
                f"{other.title} is in the same cluster and its capability test "
                "is running; a cluster's inverters are tested one at a time"
            )
        _LOGGER.warning(
            "%s: running the capability test. It writes to every control this "
            "integration can write to, and puts each one back.",
            self.entry.title,
        )
        try:
            # The controls refuse from before the snapshot until the restore
            # is checked: a write in between would be undone by the restore,
            # and read as this run's effect. The same hold keeps the link
            # open under an unload and asks this run to end when Home
            # Assistant stops (`async_test_owns_writes`).
            async with async_test_owns_writes(
                [self.entry], self.entry.title, stop=self.request_stop
            ):
                outcome = await self._test.async_run()
        except (asyncio.CancelledError, Exception):
            # A restart, an unload or a fault of the engine's own: its restore
            # ran to its end before this reached here, on a link the run held
            # itself (`async_test_owns_writes`), so an unload did not close it.
            # Home Assistant's stop does: core closes every connection then,
            # and what the restore had not written by then did not go back.
            # Keep only what did not go back, so a restore that completed
            # leaves no repair behind, and say so at once where one did not.
            restores = self._test.last_restores
            leftover = await async_leftover(self.hass, self.entry)
            if restores is not None and leftover is not None:
                # The shutdown hook may have started the inverter already.
                leftover.stopped_at = self._test.snapshot.stopped_at
                leftover = await async_keep_unrestored(
                    self.hass, self.entry, leftover, restores
                )
            if leftover is not None:
                async_raise(self.hass, self.entry, leftover)
            else:
                # The setup that followed an unload may have raised the repair
                # from the snapshot this restore has served since.
                async_clear(self.hass, self.entry)
            raise
        finally:
            self._disarm_shutdown_guard()

        # A stop whose start was not seen to work leaves the house changed as
        # much as a setting does, with every setting back.
        stopped = self._test.snapshot.stopped_at
        self.left_changed = bool(outcome.not_restored) or stopped is not None
        if self.left_changed:
            # Left deliberately: the repair below is raised from it, and the
            # next setup raises it again if this session ends first.
            if outcome.not_restored:
                _LOGGER.error(
                    "%s: the capability test could not put %s back; the snapshot is "
                    "kept so this can be repaired",
                    self.entry.title,
                    ", ".join(row.field for row in outcome.not_restored),
                )
            if stopped is not None:
                _LOGGER.error(
                    "%s: the inverter was not seen running again after the "
                    "capability test stopped it. See Settings -> Repairs",
                    self.entry.title,
                )
            # Cut down to what is still changed, so the repair lists and
            # writes only that, then raised now rather than at the next setup:
            # the owner is owed the repair while this session runs.
            if (leftover := await async_leftover(self.hass, self.entry)) is not None:
                # The stored one was saved before the stop, and still says
                # stopped after a restart that worked.
                leftover.stopped_at = stopped
                leftover = await async_keep_unrestored(
                    self.hass, self.entry, leftover, outcome.restores
                )
                if leftover is not None:
                    async_raise(self.hass, self.entry, leftover)
                    if leftover.stopped_at is not None:
                        async_watch_stopped(self.hass, self.entry, polled=False)
        else:
            await store.async_remove()

        await coordinator.async_refresh()
        return document(outcome)

    async def async_restore(self, snapshot: Snapshot) -> list[RestoreResult]:
        """Put a leftover snapshot back, and return what would not go back.

        Used by the repair flow. Only what the run may still have changed
        (`Snapshot.narrowed`), in the restore's own safe order. What went back
        leaves the stored snapshot at once, so pressing again tries only the
        rest; an empty one is removed.

        Starts the inverter first where the snapshot says it was stopped,
        because a register written to a stopped inverter is a register written
        to something that may not be listening.
        """
        runtime = self.entry.runtime_data
        coordinator = next(iter(runtime.coordinators.values()))
        test = CapabilityTest(coordinator.device)
        snapshot = snapshot.narrowed()
        # Polling paused, as the wallbox's and the documented repairs do: a
        # dongle grants few sessions, and the restore must not share them.
        async with (
            async_test_owns_writes([self.entry], self.entry.title),
            runtime.async_paused(),
        ):
            if snapshot.stopped_at is not None and await test.async_ensure_running():
                snapshot.stopped_at = None
            results = await test.async_restore(snapshot)
        await coordinator.async_refresh()
        await async_keep_unrestored(self.hass, self.entry, snapshot, results)
        return [row for row in results if not row.restored]
