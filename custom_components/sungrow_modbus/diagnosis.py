"""Running a capability diagnosis from the device page, and saying where it is.

Not in a config flow, because a flow is wrong in three ways a contributor
feels: a modal dialog cannot be left while it works, an indeterminate spinner
says nothing about how long a slow link will take, and a flow has nowhere to
put a *download* button.

So it lives here, as state a device page can render. One runner per config
entry, holding what the last run did and what the current one is doing, and
telling the entities when either changes.

Three things this buys that a flow could not:

- **It survives navigation.** Press the button, go and look at something
  else, come back. The run is a task on the event loop, not a dialog.
- **The step is a state**, so the recorder keeps it. The history of the
  "current step" sensor *is* the log of what was probed and in what order --
  which is the thing a maintainer asks for when a diagnosis stalls on one
  house's link and nowhere else.
- **A document can be downloaded**, because a signed URL can be put in a
  notification. See `download.py`.

**A run has two parts.** Part A is the capability diagnosis and reads only. Part
B is the capability test, which **writes** to each control and puts it back, and
runs only when a caller asks for it by name (`async_start`'s `capability_test`).
One runner owns both because they share one
serialized connection, and a Sungrow grants very few sessions: two runs at once
would interleave, and with writes in the picture that means restoring each
other's probe values.

Nothing here talks Modbus. `diagnosis_document.async_build` does the reading,
`capability_test.CapabilityTestRunner` does the writing, and both call back with a
fraction and a label; this turns those into state and splits one progress bar
between them.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.components import persistent_notification
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_call_later, async_track_time_interval
from homeassistant.util import dt as dt_util
from sungrow_modbus import Capability, block_test, string_inverter
from sungrow_modbus.capability_test import (
    Options as ControlOptions,
    labels,
    ledger,
    planned_steps as capability_test_steps,
    unlock,
)
from sungrow_modbus.capability_test.plausibility import FIELDS, Plausibility
from sungrow_modbus.hybrid_inverter.capabilities import (
    awaiting_test,
    confirmed_on_firmware,
    firmware_strings,
    grant,
)
from sungrow_modbus.hybrid_inverter.seen_firmware import SEEN_FIRMWARE
from sungrow_modbus.wallbox import (
    ledger as wallbox_ledger,
    management as wallbox_management,
    plausibility as wallbox_plausibility,
)
from sungrow_modbus.wallbox.plausibility import LOAD_INCLUDES
from sungrow_modbus.wallbox.registers import CHARGING as WALLBOX_CHARGING

from . import interactive_diagnosis, recording
from .const import (
    CONF_DIAGNOSIS_DUMP,
    DEFAULT_DIAGNOSIS_DUMP,
    DIAGNOSIS_MODE_AUTO_REPEAT,
    DIAGNOSIS_MODE_EXTENDED,
    DIAGNOSIS_MODE_READ_ONLY,
    DOMAIN,
    LINK_VALID,
)
from .continuous import INTERVAL, ContinuousCapabilityTest
from .diagnosis_settings import async_load_labels, label, permissions, switched_off
from .documented_runs import DocumentedRuns
from .kept_firmware import kept_for, to_keep
from .lazy_save import LazySave
from .texts import Texts, async_cached_texts
from .wallbox_capability_test import (
    PLAUSIBILITY_SAVE_DELAY as WALLBOX_PLAUSIBILITY_SAVE_DELAY,
    WallboxTestRunner,
    async_ledger_add as async_wallbox_ledger_add,
    async_ledger_clear as async_wallbox_ledger_clear,
    async_ledger_runs as async_wallbox_ledger_runs,
    async_plausibility_load as async_wallbox_plausibility_load,
    check_options as wallbox_check_options,
    consented as wallbox_consented,
    firmware_of as wallbox_firmware_of,
    live_of as wallbox_live_of,
    plausibility_store as wallbox_plausibility_store,
    readings_of as wallbox_readings_of,
)

if TYPE_CHECKING:
    from .coordinator import SungrowConfigEntry

_LOGGER = logging.getLogger(__name__)

#: Dispatcher signal, per entry, fired whenever the state below changes.
#: Entities subscribe to it rather than polling the runner.
SIGNAL_DIAGNOSIS = "sungrow_modbus_diagnosis_{}"

#: The two halves of a full run. Part A asks what is here and answers it
#: entirely by reading; part B asks whether writing to it works, which cannot
#: be answered without writing. One runner owns both because they share one
#: serialized connection, and a Sungrow grants very few sessions.
PART_A = "diagnosis"
PART_B = "capability test"

#: Why auto repeat stops after a run that could not put everything back: the
#: next run would save the test's values as the owner's, over the snapshot
#: the repair restores from.
LEFT_CHANGED = (
    "a run could not put everything back; see Settings -> Repairs, then start again"
)

#: A run of the wallbox's own checks, which only a wallbox entry makes
#: (`wallbox_capability_test.consented`): after its read in an extended run, or
#: alone when auto repeat finds one due. Never beside another run.
PART_WALLBOX = "wallbox capability test"


#: Each entry's last state across a reload, in `hass.data`: the document it
#: offered stays downloadable until Home Assistant restarts.
KEPT_STATES = f"{DOMAIN}.diagnosis_states"


@dataclass(frozen=True)
class DiagnosisState:
    """What the diagnosis is doing, or last did.

    Frozen, and replaced rather than mutated, so an entity reading it while a
    probe updates it can never see half of one state -- the callback runs on
    the event loop between awaits, which is exactly where a mutable version
    would tear.
    """

    running: bool = False
    """True from the moment the button is pressed until the task ends."""

    fraction: float | None = None
    """Progress from 0.0 to 1.0, or None when nothing has run yet.

    Derived from a count of reads, not from time: a diagnosis over a VPN takes
    twenty times as long as one over a cable, and the count is the only part
    of that which is knowable in advance.
    """

    step: str | None = None
    """What is being read right now, in the words the document uses."""

    started: datetime | None = None
    finished: datetime | None = None

    extended: bool = False
    """Whether the run started (or last started) includes part B.

    Set at the start rather than read from `part`, because part A runs first
    in an extended run too, and the test summary counts its time from the
    press, not from the first write.
    """

    fields_read: int | None = None
    """Decoded fields in the finished document, for the summary line."""

    error: str | None = None
    """Why the last run failed, or None. Kept until the next run starts."""

    part: str | None = None
    """Which half is running: `PART_A` reads, `PART_B` writes.

    Recorded as state rather than inferred from the step label, because the
    distinction is the one a person most needs while it is happening -- part A
    only looks at their inverter and part B changes its settings, and somebody
    deciding whether to interrupt a run deserves to know which is in front of
    them without reading the label carefully.
    """

    stopped: bool = False
    """Whether the last run was ended early by its owner (`async_stop`)."""

    capability_test: dict[str, Any] | None = field(default=None, repr=False)
    """Part B's result, or None when the last run only read."""

    document: dict[str, Any] | None = field(default=None, repr=False)
    """The last document, held in memory for the download view to serve.

    Not written to disk. It carries a stand-in serial rather than a real one,
    but it is still somebody's installation, and a file in `www/` is served
    to anyone who can reach Home Assistant.
    """

    @property
    def percent(self) -> int | None:
        """The fraction as whole percent, which is what a sensor shows."""
        if self.fraction is None:
            return None
        return round(self.fraction * 100)


#: How often the polled readings are fed to the plausibility checks. One
#: minute, and deliberately the same as auto repeat's tick: the checks that
#: want "a day of polls" count ticks, and 1440 of them is a day only at this
#: cadence.
OBSERVE_EVERY = timedelta(minutes=1)


def polled_load(device: Any) -> float | None:
    """Return an inverter's house load as last polled, or None."""
    try:
        found = device.field("load_power")
    except AttributeError:
        return None
    return None if found is None else float(found)


#: The notice's sentence for each of `DiagnosisRunner.worth_sending`'s reasons.
_NOTICE_OF = {
    "unlocked": "notice_unlocked",
    "unseen": "notice_unseen",
    "findings": "notice_findings",
    "hidden": "notice_hidden",
    "known": "notice_known",
}


class DiagnosisRunner(DocumentedRuns):
    """Owns one entry's diagnosis: starts it, tracks it, announces it."""

    #: Whether this entry has an inverter whose checks auto repeat waits for
    #: and whose load the wallbox's readings are compared with. False on a
    #: wallbox at its own address (`wallbox_diagnosis.WallboxDiagnosisRunner`).
    inverter_tests = True

    #: Whether part B has anything to run: always here, an inverter's and a
    #: wallbox's (`device_diagnosis.DeviceDiagnosisRunner` says per device).
    has_capability_test = True

    #: How far apart auto repeat starts the wallbox's runs.
    wallbox_interval = INTERVAL

    def __init__(self, hass: HomeAssistant, entry: SungrowConfigEntry) -> None:
        """Prepare a runner. Nothing runs until `async_start`."""
        from .capability_test import PLAUSIBILITY_SAVE_DELAY, plausibility_store

        self.hass = hass
        self.entry = entry
        # A reload this runner asked for (`reload_wanted`) must not cost the
        # owner the document it just offered them.
        self.state: DiagnosisState = hass.data.get(KEPT_STATES, {}).pop(
            entry.entry_id, DiagnosisState()
        )
        #: Whether what the kept runs watched work changed what this entry
        #: has, so it wants a reload once nothing is running
        #: (`SungrowDataUpdateCoordinator._async_recheck_capabilities`).
        self.reload_wanted = False
        #: The controls the last run watched work that this entry lacked,
        #: for the notice that offers its document.
        self._unlocked: frozenset[Capability] = frozenset()
        self._task: asyncio.Task[None] | None = None
        #: Whether this run's part B is the forced startup check alone.
        self._forced_startup = False
        self._lapsed: CALLBACK_TYPE | None = None
        #: Every kept capability test run, folded into one block, or None.
        #: Survives a read-only run and a restart (`capability_test.LEDGER_KEY`).
        self._folded: dict[str, Any] | None = None
        #: An SG's kept runs of its own test, for this firmware, oldest first
        #: (`documented_capability_test.ledger_store`): what its auto repeat
        #: waits on.
        self.documented_runs: list[dict[str, Any]] = []
        #: Runs started on their own while a person has switched it on.
        self.continuous = ContinuousCapabilityTest(hass, entry, self)
        #: Whether a capability test leaves out the checks earlier runs
        #: established, for single runs and the action. Set by its switch,
        #: which restores it; on until someone turns it off. Auto-repeat runs
        #: always leave them out.
        self.skip_established = True
        #: What *Diagnosis: start* runs; set by the mode select.
        self.mode = DIAGNOSIS_MODE_READ_ONLY
        #: Whether an extended test goes on with further runs: the choice of the
        #: *continuous* switch, taken by the next Start.
        self.repeat = True
        #: Whether the owner asked the run in flight to end (`async_stop`).
        self._stop_requested = False
        #: Part B's runner while it is in flight, so a stop can reach it.
        self._capability_runner: Any = None
        #: The readings checked against each other, fed by this runner's own
        #: timer and kept per firmware (`capability_test.PLAUSIBILITY_KEY`).
        self.plausibility = Plausibility()
        self._plausibility_firmware: str | None = None
        self._plausibility_save = LazySave(
            plausibility_store(hass, entry), PLAUSIBILITY_SAVE_DELAY
        )
        #: The wallbox's kept runs, folded (`sungrow_modbus.wallbox.ledger`).
        self._wallbox_folded: dict[str, Any] | None = None
        #: The wallbox's readings checked against each other, kept per firmware.
        self.wallbox_plausibility = wallbox_plausibility.WallboxPlausibility()
        self._wallbox_plausibility_save = LazySave(
            wallbox_plausibility_store(hass, entry), WALLBOX_PLAUSIBILITY_SAVE_DELAY
        )
        #: What drives the wallbox, inferred from how its output current
        #: setting behaves while a car charges. It decides what is shown and
        #: nothing else: what may be written to a wallbox is the owner's word
        #: in the entry's options (`sungrow_modbus.wallbox.management`).
        self.wallbox_management = wallbox_management.Management()
        self._wallbox_slow_reads: int | None = None
        self._wallbox_firmware: str | None = None
        #: The readings' own checks are fed on their own timer, not auto
        #: repeat's, because **they write nothing**. Auto repeat is a leave to
        #: write: behind it, a house whose owner never switched it on would
        #: never settle a plausibility check, and whatever the house did while
        #: auto repeat waited for another test would be lost -- a 4.5 kW
        #: charge, measured on 2026-11-17, left no observations. One minute, because
        #: the checks that want "a day of polls" count ticks and a day is
        #: 1440 of them; the coordinator's own interval would reach that in
        #: two hours and mean something else. Bounded by `MAX_RATIOS`.
        #: Started by `_async_start_observing` once the kept readings are
        #: loaded, and cancelled on shutdown. Not started in the constructor:
        #: a timer begun there outlives any runner built without a matching
        #: shutdown, which Home Assistant's harness reports as a lingering
        #: timer and which would be a real leak in a failed setup.
        self._observing: CALLBACK_TYPE | None = None

    def watched_here(self) -> dict[Capability, str | None]:
        """Return the controls the kept runs watched work, with when.

        An inverter's runs only: a wallbox at its own address has none of the
        checks (`capability_test.unlock`).
        """
        return unlock.watched(self._folded) if self.inverter_tests else {}

    def confirmed_here(self) -> frozenset[Capability]:
        """Return the controls the kept runs watched work; see `watched_here`."""
        return frozenset(self.watched_here())

    def awaiting_test(self) -> frozenset[Capability]:
        """Return the controls an extended test could unlock here.

        Not the clock's while its check is switched off, as it is by default:
        the test would run without it, and the owner would wait for nothing.
        Nor what the kept runs watched work already: bar12's tab called the
        clock hidden beside the box saying its run had just unlocked it.
        """
        runtime = self.entry.runtime_data
        waiting = awaiting_test(runtime.capabilities, runtime.firmware)
        if not permissions(self.entry.options)["clock"]:
            waiting -= {Capability.CLOCK_CONTROL}
        return (waiting - self.confirmed_here()) & unlock.UNLOCKABLE

    @callback
    def _async_follow_confirmations(self) -> frozenset[Capability]:
        """Take in what the kept runs now watched work; return what it adds.

        A control watched for the first time, or one a newer run saw fail,
        changes the entities, so the entry wants a reload; the coordinator
        does it once no run is going and auto repeat is off.
        """
        if not self.inverter_tests:
            return frozenset()
        device = self._device()
        here = self.confirmed_here()
        before = device.confirmed_here
        if here == before:
            return frozenset()
        device.confirmed_here = here
        runtime = self.entry.runtime_data
        added = grant(runtime.capabilities, here) - runtime.capabilities
        dropped = (
            (before - here) - confirmed_on_firmware(runtime.firmware)
        ) & runtime.capabilities
        if added or dropped:
            self.reload_wanted = True
        return added

    @property
    def tests(self) -> dict[str, Any] | None:
        """The kept runs, folded, with the readings' checks counted in.

        What the counters, the test summary and the dashboard show. The
        document a run publishes carries the two apart: `capability_test` is
        the runs, `plausibility` the readings.
        """
        return ledger.with_plausibility(
            self.state.capability_test,
            {**self.plausibility.summary(), **self._wallbox_rows()},
        )

    @property
    def wallbox_present(self) -> bool:
        """Whether this endpoint has a wallbox the tests can reach."""
        return self.entry.runtime_data.wallbox is not None

    def _wallbox_device(self) -> Any:
        coordinator = self.entry.runtime_data.wallbox
        assert coordinator is not None
        return coordinator.device

    def _wallbox_rows(self) -> dict[str, dict[str, Any]]:
        """Return the wallbox's checks as summary rows, to count with the rest."""
        if not self.wallbox_present:
            return {}
        rows = {
            name: row
            for name, row in self.wallbox_plausibility.summary().items()
            if name != LOAD_INCLUDES or self.house_load_known
        }
        if wallbox_consented(self.entry):
            rows = {
                **wallbox_ledger.summary_rows(
                    self._wallbox_folded, wallbox_check_options(self.entry, self.hass)
                ),
                **rows,
            }
        return rows

    @property
    def house_load_known(self) -> bool:
        """Whether an inverter's load can be set beside the wallbox's power."""
        return self.inverter_tests and not self.entry.runtime_data.is_string_inverter

    def _house_load(self) -> float | None:
        """Return the inverter's load as last polled, or None."""
        if not self.house_load_known:
            return None
        return polled_load(self._device())

    def wallbox_unsettled(self) -> list[tuple[str, str]]:
        """Return the wallbox's readings' checks that can still settle here."""
        return [
            (name, need)
            for name, need in self.wallbox_plausibility.unsettled()
            if name != LOAD_INCLUDES or self.house_load_known
        ]

    def wallbox_management_view(self) -> dict[str, Any]:
        """Return what drives the wallbox, as the status sensor shows it.

        What the inverter says outranks how the wallbox behaves: in
        user-defined mode a managed wallbox's setting stands at the owner's
        current, so the inference alone would read it as standalone.
        """
        view = self.wallbox_management.as_dict()
        if (coupled := self._wallbox_coupling()) is not None:
            view["management"] = wallbox_management.MANAGED
            view["management_detail"] = coupled
        return view

    def _wallbox_coupling(self) -> str | None:
        """Return what says this entry's inverter manages the wallbox, or None.

        Its charger access port reading a port, or the wallbox answering at
        unit 3 behind this entry's WiNet-S, which it does only on the
        inverter's RS485-1 (wiki: register-33539).
        """
        runtime = self.entry.runtime_data
        if Capability.EV_CHARGER_PORT in runtime.capabilities:
            return "the inverter's charger access port (register 33539) reads a port"
        if runtime.wallbox is not None and not runtime.is_wallbox_only:
            return (
                "it answers at unit 3 behind the inverter's WiNet-S, which it does "
                "only on the inverter's RS485-1"
            )
        return None

    def wallbox_awaited(self) -> list[tuple[str, str]]:
        """Return the wallbox checks still unanswered, empty without leave."""
        if not self.wallbox_present or not wallbox_consented(self.entry):
            return []
        return wallbox_ledger.awaited(
            self._wallbox_folded, wallbox_check_options(self.entry, self.hass)
        )

    def wallbox_due(self) -> list[str]:
        """Return the unanswered checks the wallbox's state allows right now."""
        if not self.wallbox_awaited():
            return []
        return wallbox_ledger.due(
            self._wallbox_folded,
            wallbox_live_of(self._wallbox_device()),
            wallbox_check_options(self.entry, self.hass),
        )

    def _wallbox_established(self) -> frozenset[str]:
        rows = (self._wallbox_folded or {}).get("checks") or {}
        return frozenset(name for name, row in rows.items() if row["established"])

    @callback
    def async_observe(self, now: datetime) -> None:
        """Feed the last polled readings to the plausibility checks.

        Only between runs: a run holds polling off, and the readings it
        leaves behind are minutes old. Nor from a device that does not answer:
        it keeps its last values, and a night offline is not a night of polls.
        """
        if self.state.running:
            return
        runtime = self.entry.runtime_data
        if not runtime.is_string_inverter and any(
            coordinator.last_update_success
            for coordinator in runtime.coordinators.values()
        ):
            self._async_observe_inverter(now)
        if runtime.wallbox is not None and runtime.wallbox.last_update_success:
            self._async_observe_wallbox(now)

    @callback
    def _async_observe_wallbox(self, now: datetime) -> None:
        """Feed the wallbox's polled readings, and the inverter's load beside them."""
        reading = wallbox_readings_of(self._wallbox_device())
        if all(value is None for value in reading.values()):
            return
        load = self._house_load()
        self.wallbox_plausibility.observe(
            wallbox_plausibility.values(reading, load), dt_util.as_local(now)
        )
        # The same poll answers who drives the wallbox, at no extra read: an
        # inverter that manages a charge rewrites 21203 every few seconds. The
        # setting is in the slow block, so between two reads of that it is the
        # same value again, which is no evidence that it held still.
        status = reading.get("charging_status_raw")
        charging = status is not None and int(status) == WALLBOX_CHARGING
        coordinator = self.entry.runtime_data.wallbox
        reads = getattr(coordinator, "slow_reads", 0)
        if not charging or reads != self._wallbox_slow_reads:
            self.wallbox_management.observe(
                reading.get("output_current_setting"), charging=charging
            )
        self._wallbox_slow_reads = reads
        firmware = self._wallbox_firmware
        collection = self.wallbox_plausibility
        self._wallbox_plausibility_save.async_later(
            lambda: to_keep(firmware, state=collection.as_dict())
        )

    @callback
    def _async_observe_inverter(self, now: datetime) -> None:
        """Feed the inverter's polled readings."""
        device = self._device()
        values: dict[str, float | None] = {}
        for name in FIELDS:
            try:
                value = device.field(name)
            except AttributeError:
                value = None
            values[name] = None if value is None else float(value)
        if all(value is None for value in values.values()):
            return
        self.plausibility.observe(values, dt_util.as_local(now))
        self._async_save_plausibility()

    @callback
    def _async_save_plausibility(self) -> None:
        """Save the plausibility state, lazily."""
        firmware = self._plausibility_firmware
        collection = self.plausibility
        self._plausibility_save.async_later(
            lambda: to_keep(firmware, state=collection.as_dict())
        )

    @property
    def signal(self) -> str:
        """The dispatcher signal this runner's entities listen on."""
        return SIGNAL_DIAGNOSIS.format(self.entry.entry_id)

    @callback
    def async_notify(self) -> None:
        """Tell the entities something changed that is not in the state."""
        async_dispatcher_send(self.hass, self.signal)

    @callback
    def _set(self, **changes: Any) -> None:
        """Replace the state and tell the entities, in that order.

        A run ending is the moment auto repeat's line goes stale: it said
        "running for ..." or "a run is in progress", and would keep saying it
        until the next tick. So it looks again at once. That cannot
        start the next run early: every way a run ends sets `finished`, and
        both of its paths keep the quiet after a run before starting one.

        A run starting breaks the plausibility checks' chains: polling stops
        for it, and what it writes -- a wallbox's stop and start restarts the
        session's energy -- must not read as a fault once polling resumes.
        """
        if not self.state.running and changes.get("running") is True:
            self.plausibility.interrupt()
            self.wallbox_plausibility.interrupt()
        ended = self.state.running and changes.get("running") is False
        self.state = replace(self.state, **changes)
        async_dispatcher_send(self.hass, self.signal)
        if ended and self.continuous.active:
            self.continuous.async_run_ended()

    @callback
    def async_start(
        self, *, capability_test: bool = False, forced_startup: bool = False
    ) -> bool:
        """Begin a run. Returns False when one is already running.

        `capability_test` adds part B, which **writes** to every control the
        integration can write to and puts each one back. It is off unless a
        caller asks for it, and every caller that asks has checked the
        presser's `capability_test` permission first: the Start button in the
        extended mode, its action, the Site's Start, and auto repeat, which
        only those Starts turn on -- so the read-only mode, the options
        flow and the diagnostics download cannot acquire the power to write by
        inheriting a default.

        Refusing rather than queueing: two runs at once would interleave on one
        serialized connection, and a Sungrow grants few sessions. With part B
        in the picture that stops being a politeness -- interleaved *writes*
        are how two runs would restore each other's probe values.

        `forced_startup` makes part B the forced startup check alone, which
        runs only on an inverter in low-SoC standby.
        """
        if self._task is not None and not self._task.done():
            _LOGGER.debug("Diagnosis already running for %s", self.entry.title)
            return False
        # A run already announced has a timer waiting to mark its link
        # lapsed. Left alone it would fire later and overwrite *this* run's
        # notification -- same `notification_id` -- with the words "the link
        # has expired", on a link that is minutes old.
        self._async_cancel_lapse()
        self._forced_startup = capability_test and forced_startup
        self._stop_requested = False

        self._set(
            running=True,
            fraction=0.0,
            step=None,
            started=dt_util.now(),
            finished=None,
            extended=capability_test,
            error=None,
            fields_read=None,
            part=PART_A,
            stopped=False,
            capability_test=self._folded,
        )
        self._task = self.entry.async_create_background_task(
            self.hass,
            self._async_run_stoppable(capability_test),
            name=f"sungrow diagnosis {self.entry.entry_id}",
        )
        return True

    @callback
    def async_start_wallbox(self) -> bool:
        """Begin a run of the wallbox's own checks, and nothing else.

        For auto repeat, which finds one due. Refused while another run is in
        flight and without the owner's leave: the wallbox and the inverter share
        one connection, and only one run writes at a time.
        """
        if self._task is not None and not self._task.done():
            return False
        if not self.wallbox_present or not wallbox_consented(self.entry):
            return False
        self._async_cancel_lapse()
        self._stop_requested = False
        self._set(
            running=True,
            fraction=0.0,
            step=None,
            started=dt_util.now(),
            finished=None,
            extended=True,
            error=None,
            fields_read=None,
            part=PART_WALLBOX,
            stopped=False,
            capability_test=self._folded,
        )
        self._task = self.entry.async_create_background_task(
            self.hass,
            self._async_run_wallbox(),
            name=f"sungrow wallbox test {self.entry.entry_id}",
        )
        return True

    async def _async_run_wallbox(self) -> None:
        """Run the wallbox's checks under paused polling, and end in a state.

        The owner's stop reaches this run as a cancellation (`async_stop`),
        which the wallbox test answers by putting everything back before it
        propagates; this run then ends stopped, as `_async_run_stoppable` does.
        """
        try:
            async with self.entry.runtime_data.async_paused():
                await self._async_wallbox_test()
        except asyncio.CancelledError:
            if not self._stop_requested:
                raise
            self._set(
                running=False,
                step=None,
                fraction=None,
                finished=dt_util.now(),
                error=None,
                part=None,
                stopped=True,
            )
            return
        except Exception as err:  # a background run must not be able to crash the loop
            _LOGGER.exception("Wallbox capability test failed for %s", self.entry.title)
            self._set(
                running=False,
                step=None,
                fraction=None,
                finished=dt_util.now(),
                error=f"{type(err).__name__}: {err}",
                part=None,
            )
            return
        coordinator = self.entry.runtime_data.wallbox
        if coordinator is not None:
            await coordinator.async_refresh()
        self._set(
            running=False,
            fraction=1.0,
            step=None,
            finished=dt_util.now(),
            error=None,
            part=None,
            stopped=self._stop_requested,
        )

    async def _async_wallbox_test(self) -> dict[str, Any]:
        """Run the wallbox's checks, keep the run and fold it with the rest.

        What earlier runs established is left out, as for the inverter: a run
        every half hour must not stop a car for answers already kept.
        """
        self._set(part=PART_WALLBOX, step=f"starting the {PART_WALLBOX}")
        skip = (
            self._wallbox_established()
            if self.skip_established or self.continuous.active
            else frozenset()
        )
        runner = WallboxTestRunner(self.hass, self.entry, skip=skip)
        block = await runner.async_run(
            on_progress=lambda label: self._on_progress(
                self.state.fraction or 0.0, f"{PART_WALLBOX}: {label}"
            )
        )
        runs = await async_wallbox_ledger_add(
            self.hass,
            self.entry,
            wallbox_firmware_of(self._wallbox_device()),
            block,
        )
        self._wallbox_folded = wallbox_ledger.fold(runs)
        self.async_notify()
        return block

    def _shares(
        self, options: dict[str, Any], capability_test: bool, block_reads: int
    ) -> tuple[float, int]:
        """Split one progress bar between the two parts, before either starts.

        Both halves can say how many steps they will report without being run,
        which is what makes a single honest bar possible. The split is by step
        count rather than by time, and that is a known approximation: part B
        spends most of its minutes *waiting* inside a sampling window rather
        than reading, so its share of the bar advances more slowly than part
        A's. The alternative -- a bar that resets, or a second bar -- is worse
        for the person watching, and the step label names the part throughout.
        """
        from .diagnosis_document import planned_steps as diagnosis_steps

        dumping = bool(options.get(CONF_DIAGNOSIS_DUMP, DEFAULT_DIAGNOSIS_DUMP))
        a_steps = diagnosis_steps(
            dumping,
            block_reads,
            wallbox=self.entry.runtime_data.wallbox is not None,
            energybridge=self.entry.runtime_data.energybridge is not None,
        )
        if not capability_test:
            return 1.0, a_steps
        b_steps = capability_test_steps(self._control_options())
        return a_steps / (a_steps + b_steps), a_steps

    def _device(self) -> Any:
        """Return the inverter this entry's coordinators share."""
        return self.entry.runtime_data.inverter_coordinator.device

    async def _async_capability_test(self, share: float) -> dict[str, Any]:
        """Run part B, reporting into the tail of the same progress bar.

        The runner is built here rather than held, because it owns a shutdown
        hook for the window in which the inverter may be stopped and that hook
        should not outlive the run that armed it.
        """
        from .capability_test import CapabilityTestRunner, UnfinishedRestoreError

        self._set(part=PART_B, step="starting the capability test")
        leave_out = self.skip_established or self.continuous.active
        runner = CapabilityTestRunner(
            self.hass,
            self.entry,
            forced_startup=self._forced_startup,
            # Auto repeat always leaves out what is established, the restart
            # included: a run every half hour must not stop the inverter or
            # write every control again for answers already kept. Nor what no
            # run here will settle, which a run started for another check
            # would otherwise write again (`ledger.futile`).
            skip=(
                ledger.established(
                    self._folded,
                    moment=ledger.live_moment(self.continuous.live()),
                )
                if leave_out
                else frozenset()
            ),
            futile=ledger.futile(self._folded) if leave_out else frozenset(),
        )
        self._capability_runner = runner
        try:
            block = await runner.async_run(
                on_progress=lambda fraction, label: self._on_progress(
                    share + fraction * (1.0 - share), f"{PART_B}: {label}"
                )
            )
        except UnfinishedRestoreError:
            self.continuous.async_turn_off(LEFT_CHANGED)
            raise
        finally:
            self._capability_runner = None
        if runner.left_changed:
            # The next run would snapshot the test's values as the owner's, and
            # is refused anyway while the inverter may still be stopped.
            self.continuous.async_turn_off(LEFT_CHANGED)
        return block

    async def async_wait(self) -> None:
        """Return once the run in flight, if any, has ended; never cancel it.

        `asyncio.wait`, not `await`: a caller that is cancelled while it
        waits must not cancel the run, whose restore has its own shield.
        """
        if self._task is not None and not self._task.done():
            await asyncio.wait({self._task})

    @callback
    def async_stop(self) -> None:
        """End auto repeat, and the run in flight, putting everything back.

        Part A only reads, so it is simply cancelled. Part B is asked to end
        at its next check: what it measured so far is kept, every check left
        is recorded as stopped, the restore runs in full as always, and no
        restart is started. A cancel would skip the restart's own recovery.
        """
        self.continuous.async_turn_off("stopped by the owner")
        if not self.state.running:
            return
        self._stop_requested = True
        if self._capability_runner is not None:
            self._capability_runner.request_stop()
            self._set(step=f"{PART_B}: stopping, putting everything back")
        elif self._task is not None and not self._task.done():
            # The task starts eagerly, so it is only missing here while its
            # first synchronous stretch runs -- which part A cannot be in when
            # a person presses a button.
            self._task.cancel()

    def _control_options(self) -> ControlOptions:
        """Return what part B has leave to do, from this entry's options."""
        return ControlOptions(
            forced_startup=self._forced_startup,
            **permissions(self.entry.options),
        )

    async def _async_run_stoppable(self, capability_test: bool) -> None:
        """Run, and end in the stopped state when the owner cancelled part A.

        Any other cancellation -- an unload, a shutdown -- propagates as
        before; part B's restore is shielded against it either way.
        """
        try:
            await self._async_run(capability_test)
        except asyncio.CancelledError:
            if not self._stop_requested:
                raise
            # Stopped in part A, which only reads, or in a wallbox entry's
            # test, which puts its settings back before the cancellation
            # arrives here: no document worth offering.
            self._set(
                running=False,
                step=None,
                fraction=None,
                finished=dt_util.now(),
                error=None,
                part=None,
                stopped=True,
            )

    async def _async_run(self, capability_test: bool = False) -> None:
        """Build the document, and end in a state either way.

        A failure is kept and shown rather than raised. Somebody who pressed
        a button offering to help is owed the reason, and a link that fails
        here is worth reporting in its own right -- the four states a probe
        can end in exist precisely because "it did not work" is not one
        answer but several.

        Part B runs **after** part A and only if part A succeeded. Not for
        tidiness: part A is what establishes that this device answers, what it
        is and what it has, and writing to a device none of that is known about
        is exactly the thing the capability test's own guards exist to refuse.
        """
        # Imported here rather than at module level: `diagnosis_document` imports
        # the library, and this module is imported by the platforms.
        from .diagnosis_document import async_build, attach_capability_test

        share, _a_steps = (
            (1.0, 0)
            if self.entry.runtime_data.is_string_inverter
            else self._shares(
                dict(self.entry.options),
                capability_test,
                block_test.planned_steps(await block_test.inverter_blocks()),
            )
        )
        try:
            # Both parts run with this entry's own polling held off. They read
            # and write the same endpoint the coordinators do, over the same
            # serialized connection, so without this a diagnosis measures the
            # inverter *and* the contention it is causing -- and part B's power
            # sampling competes with tier polls for the whole of every window.
            async with self.entry.runtime_data.async_paused():
                document = await async_build(
                    self.hass,
                    self.entry,
                    on_progress=lambda fraction, label: self._on_progress(
                        fraction * share, label
                    ),
                    # Only here. This is the one caller that can spend five
                    # minutes: a background task, with a progress bar somebody
                    # can watch and a notification at the end. The diagnostics
                    # download builds the same document and leaves it off,
                    # because nothing there survives a wait like that.
                    allow_dump=True,
                    # Likewise only here, and not an option: the measurement
                    # `src/sungrow_modbus/hybrid_inverter/layout.py` is changed from.
                    allow_block_test=True,
                    # What decides whether Home Assistant could have found
                    # this device by itself: mDNS, DHCP name, MAC prefix.
                    allow_network_names=True,
                )
                if self.entry.runtime_data.is_string_inverter:
                    # An SG's own test, on its documented controls; its kept
                    # runs ride along in every document, read-only included.
                    from . import documented_capability_test as documented

                    section = (
                        await documented.async_run(
                            self.hass,
                            self.entry,
                            on_progress=lambda label: self._on_progress(
                                0.5, f"{PART_B}: {label}"
                            ),
                            skip=self._documented_established(),
                            futile=self._documented_futile(),
                        )
                        if capability_test
                        else await documented.async_section(self.hass, self.entry)
                    )
                    if section is not None:
                        document[documented.DOCUMENT_KEY] = section
                        self.documented_runs = list(section.get("runs") or [])
                    if capability_test and documented.left_changed(section):
                        # The next run would save the test's values as the
                        # owner's, as on a hybrid.
                        self.continuous.async_turn_off(LEFT_CHANGED)
                elif capability_test:
                    block = await self._async_capability_test(share)
                    # Checked through the door on its own first, then kept
                    # and folded with the runs before it.
                    attach_capability_test(document, block, self._device())
                    self._folded = await self._async_record(block, document)
                    self._unlocked = self._async_follow_confirmations()
                    if self.wallbox_due():
                        # The managed test of the wallbox behind this entry's
                        # dongle, with its own leave and only with a car to
                        # judge by (`diagnosis_settings.tests_dongle_wallbox`).
                        await self._async_wallbox_test()
                self.attach_kept(document)
                await recording.async_attach(document, self.entry)
                await interactive_diagnosis.async_attach(document, self.entry)
                # The finished notice names the switches that were off by
                # their labels, and it is a callback.
                await async_load_labels(self.hass)
        except Exception as err:  # a button press must not be able to crash the loop
            # `exception`, not `warning`: this catches everything, so the type
            # alone is often useless -- a bare `KeyError: 'realtime'` says
            # nothing about which of a dozen lookups it was. The person who
            # hits this is usually a contributor who will paste the log into
            # an issue, and a traceback is the difference between a fix and a
            # conversation. The *state* keeps the short form, because that one
            # is read in a dialog.
            _LOGGER.exception("Diagnosis failed for %s", self.entry.title)
            self._set(
                running=False,
                step=None,
                fraction=None,
                finished=dt_util.now(),
                error=f"{type(err).__name__}: {err}",
                part=None,
            )
            return

        # `values` is the decoded map, and its size is the number worth
        # showing: "95 of 104 fields" is how every summary in this project
        # reports a diagnosis, and the other 9 are named beside it.
        readings = document.get("readings", {})
        decoded = (
            document["string_inverter"]["readings"]
            if document.get("document") == string_inverter.DOCUMENT
            else readings.get("values", {})
        )
        self._set(
            running=False,
            fraction=1.0,
            step=None,
            finished=dt_util.now(),
            fields_read=len(decoded),
            error=None,
            document=document,
            part=None,
            stopped=self._stop_requested,
            capability_test=document.get("capability_test"),
        )
        try:
            self._async_offer_the_document(document)
        # Deliberately broad, and logged rather than raised: the diagnosis
        # succeeded and its state already says so. Losing the announcement
        # is bad; losing it *silently* -- a bare asyncio traceback and a
        # device page claiming success -- is worse.
        except Exception:
            _LOGGER.exception(
                "The diagnosis for %s finished but could not be announced. "
                "The document is still on the device page, under Download "
                "diagnostics",
                self.entry.title,
            )

    def attach_kept(self, document: dict[str, Any]) -> None:
        """Put what this entry keeps between runs into a part A document.

        The kept capability test runs, folded, the wallbox's, and what the
        readings' checks gathered. A run's document and Download diagnostics
        both carry them through here, so the two cannot differ in it.
        """
        from .diagnosis_document import attach_capability_test

        if self._folded is not None:
            attach_capability_test(document, self._folded, self._device())
        if self._wallbox_folded is not None:
            document["wallbox_capability_test"] = wallbox_ledger.document(
                self._wallbox_folded,
                wallbox_check_options(self.entry, self.hass),
            )
        if self.plausibility.observations:
            document["plausibility"] = self.plausibility.document()
        if self.wallbox_plausibility.observations:
            document["wallbox_plausibility"] = self.wallbox_plausibility.document()

    @property
    def documented_tests(self) -> bool:
        """Whether this entry's test is a documented device's (an SG's) table."""
        from .documented_capability_test import kind_of

        return kind_of(self.entry) is not None

    async def async_load_ledger(self) -> None:
        """Fold the runs kept from before a restart, for this firmware."""
        from .capability_test import (
            async_ledger_runs,
            async_plausibility_load,
            firmware_of,
        )

        if self.documented_tests:
            await self.async_load_documented_runs()

        firmware = firmware_of(self._device())
        runs = await async_ledger_runs(self.hass, self.entry, firmware)
        self._folded = self._fold(runs)
        self._plausibility_firmware, state = await async_plausibility_load(
            self.hass, self.entry, firmware
        )
        self.plausibility = Plausibility.from_dict(state)
        if self.wallbox_present:
            wallbox_firmware = wallbox_firmware_of(self._wallbox_device())
            wallbox_runs = await async_wallbox_ledger_runs(
                self.hass, self.entry, wallbox_firmware
            )
            self._wallbox_folded = (
                wallbox_ledger.fold(wallbox_runs) if wallbox_runs else None
            )
            (
                self._wallbox_firmware,
                state,
            ) = await async_wallbox_plausibility_load(
                self.hass, self.entry, wallbox_firmware
            )
            self.wallbox_plausibility = (
                wallbox_plausibility.WallboxPlausibility.from_dict(state)
            )
        # Now that the kept readings are loaded -- starting any earlier is
        # pointless, because the load above replaces the object.
        self._async_start_observing()
        self._set(capability_test=self._folded)

    async def async_clear_ledger(self) -> None:
        """Forget every kept run.

        **The readings' own evidence stays**, and the two are separate
        because they are gathered differently: a run is minutes of writing
        that can be asked for again this evening, where the readings' checks
        are fed every minute for days and a house that loses them waits days
        for them back. An owner starting the runs afresh -- after a wrong
        verdict, or a changed installation -- keeps the readings
        (`async_clear_readings` is the other half).
        """
        from .capability_test import async_ledger_clear

        await async_ledger_clear(self.hass, self.entry)
        self._folded = None
        if self.wallbox_present:
            await async_wallbox_ledger_clear(self.hass, self.entry)
            self._wallbox_folded = None
        self._set(capability_test=None)

    async def async_clear_readings(self) -> None:
        """Forget what the readings' checks have gathered. The runs stay.

        Days of observations, so this is the expensive one to press and the
        reason the two are apart. Nothing has to be re-armed afterwards:
        ordinary polling feeds the checks again from the next minute, whatever
        the diagnosis mode.
        """
        await self._plausibility_save.async_remove()
        self.plausibility = Plausibility()
        if self.wallbox_present:
            await self._wallbox_plausibility_save.async_remove()
            self.wallbox_plausibility = wallbox_plausibility.WallboxPlausibility()
        # The summary counts the readings' rows, so it has just changed.
        self.async_notify()

    @staticmethod
    def _fold(runs: list[dict[str, Any]]) -> dict[str, Any] | None:
        """Fold kept runs, or None when there are none."""
        if not runs:
            return None
        return ledger.fold(runs, readings=runs[-1].get("readings"))

    async def _async_record(
        self, block: dict[str, Any], document: dict[str, Any]
    ) -> dict[str, Any]:
        """Keep this run's block and return every kept run, folded."""
        from .capability_test import async_ledger_add, firmware_of

        run = {
            "read_at": dt_util.utcnow().isoformat(),
            "block": block,
            "readings": dict((document.get("readings") or {}).get("values") or {}),
        }
        runs = await async_ledger_add(
            self.hass, self.entry, firmware_of(self._device()), run
        )
        folded = self._fold(runs)
        assert folded is not None
        return folded

    @callback
    def _async_offer_the_document(self, document: dict[str, Any]) -> None:
        """Put the finished document in front of the person who asked for it.

        A notification rather than anything in the entity: this is the one
        moment the integration has something to *give* somebody, and a
        sensor's attributes are not a place you can click. The link is signed
        and short-lived; `download.py` says why.

        Three things are said, each because a contributor needs it:

        - **where the notification is.** A persistent notification is a badge
          in the sidebar, and somebody watching the device page for a progress
          bar does not see it appear. So the button's own sensors say a run
          finished, and this says where the file is.
        - **that the link lapses, and when.** The notification outlives its
          signature by design -- an hour later it is still sitting there with
          a URL that now 401s, which reads as the integration being broken.
          The time is named here, and `_async_mark_lapsed` rewrites this
          message when it arrives.
        - **that a markdown link does not work at all.** Measured, after a
          contributor clicked one and nothing happened while the endpoint
          answered 200 to the same URL from curl. The frontend routes
          same-origin anchors internally; see the comment on the anchor
          below.

        And the route that never expires is named beside the one that does:
        the device page's own **Download diagnostics** builds the same
        document, from the same code, with the same testimony.
        """
        # Imported late for the same reason as `async_build`: this module is
        # imported by the platforms, and `download` imports the HTTP stack.
        from .diagnosis_document import summarise
        from .download import async_offer_text

        texts = async_cached_texts(self.hass)
        # The summary is rendered from the document rather than from the run,
        # so it cannot promise something the file does not carry.
        offer = async_offer_text(
            self.hass, self.entry, texts, summarise(texts, document)
        )
        persistent_notification.async_create(
            self.hass,
            f"{offer} {texts('notice_send_why')}{self._worth_sending(texts)}"
            f"{self._switched_off(texts)}",
            title=self._finished_title(texts),
            notification_id=self._notification_id,
        )
        self._lapsed = async_call_later(self.hass, LINK_VALID, self._async_mark_lapsed)

    def worth_sending(
        self, unlocked: frozenset[Capability] | None = None
    ) -> list[dict[str, Any]]:
        """Return what makes the last document worth sending, or that nothing does.

        In the order it matters to the project: controls watched work where no
        release had (`unlocked`), a firmware no committed diagnosis reports
        (`unseen`), a finding (`findings`), what a read-only run leaves hidden
        (`hidden`); else `known`. Each reason is a dict with its `reason` and
        what its sentence names, the controls as labels in both languages, so
        the finished notice and the Diagnosis tab say the same. Empty for a
        device without an inverter's test, which has no firmware table to
        weigh.

        `unlocked` is what the run just finished added, which the notice says
        once; None takes every control the kept runs watched work that no
        release confirms on this firmware, which the tab says as long as it
        holds.
        """
        if not self.inverter_tests:
            return []
        runtime = self.entry.runtime_data
        strings = firmware_strings(runtime.firmware)
        if not strings:
            return []
        firmware = strings[-1]
        if unlocked is None:
            unlocked = self.confirmed_here() - confirmed_on_firmware(runtime.firmware)

        def named(controls: Iterable[Capability]) -> list[dict[str, str]]:
            return [
                labels.CONTROLS.get(c.value) or {"en": c.value, "de": c.value}
                for c in sorted(controls)
            ]

        said: list[dict[str, Any]] = []
        if unlocked:
            said.append(
                {
                    "reason": "unlocked",
                    "controls": named(unlocked),
                    "firmware": firmware,
                }
            )
        if not SEEN_FIRMWARE & set(strings):
            said.append({"reason": "unseen", "firmware": firmware})
        tested = self.state.extended
        if tested and (count := unlock.findings(self._folded)):
            said.append({"reason": "findings", "count": count})
        hidden = self.awaiting_test()
        if hidden and not tested:
            said.append(
                {"reason": "hidden", "controls": named(hidden), "firmware": firmware}
            )
        if not said:
            said.append({"reason": "known", "firmware": firmware})
        return said

    def _worth_sending(self, texts: Texts) -> str:
        """Say `worth_sending` in the notice, with what this run unlocked."""
        # Imported late, as above.
        from .download import diagnosis_form_url

        unlocked, self._unlocked = self._unlocked, frozenset()
        lang = "de" if self.hass.config.language.startswith("de") else "en"
        out = []
        url = diagnosis_form_url(self.hass, self.entry)
        for one in self.worth_sending(unlocked):
            reason = one["reason"]
            values = {
                "firmware": str(one.get("firmware", "")),
                "count": str(one.get("count", len(one.get("controls", [])))),
                "controls": ", ".join(c[lang] for c in one.get("controls", [])),
                "url": url,
            }
            out.append(f"\n\n{texts(_NOTICE_OF[reason], **values)}")
        return "".join(out)

    @callback
    def async_announce_start(self, mode: str) -> None:
        """Say what was started and what to expect, until the result replaces it.

        Under the finished notice's id, so the document's notice takes its
        place rather than stacking. A button shows no text of its own, so this
        is where somebody who pressed Start learns that they may leave.
        """
        texts = async_cached_texts(self.hass)
        what = {
            DIAGNOSIS_MODE_READ_ONLY: "notice_start_read_only",
            DIAGNOSIS_MODE_EXTENDED: "notice_start_extended",
            DIAGNOSIS_MODE_AUTO_REPEAT: "notice_start_auto_repeat",
        }[mode]
        persistent_notification.async_create(
            self.hass,
            f"{texts(what)}\n\n{texts('notice_start_background')}",
            title=texts("notice_title_started", title=self.entry.title),
            notification_id=self._notification_id,
        )

    def _switched_off(self, texts: Texts) -> str:
        """Name the tests an extended run had no leave for, and where to give it.

        A read-only run writes nothing anyway, and its notice says what that
        leaves hidden.
        """
        if not self.state.extended:
            return ""
        off = switched_off(self.entry)
        if not off:
            return ""
        steps = ", ".join(label(self.hass, self.entry, one["key"]) for one in off)
        return f"\n\n{texts('notice_switched_off', steps=steps)}"

    def _finished_title(self, texts: Texts) -> str:
        """Return the title of a run's result: it finished, or was stopped."""
        if self.state.stopped:
            return texts("notice_title_stopped", title=self.entry.title)
        return texts("notice_title_finished", title=self.entry.title)

    @property
    def _notification_id(self) -> str:
        """One id per entry, so a second run replaces rather than stacks."""
        return f"{DOMAIN}_diagnosis_{self.entry.entry_id}"

    @callback
    def async_shutdown(self) -> None:
        """Drop the pending timer when the entry unloads.

        An hour-long timer outliving its config entry would fire against a
        runner nobody can see and a notification nobody asked for, and it is
        what Home Assistant's own test harness calls a lingering timer.
        """
        self._async_cancel_lapse()
        if self.state.document is not None and not self.state.running:
            self.hass.data.setdefault(KEPT_STATES, {})[self.entry.entry_id] = self.state
        if self._observing is not None:
            self._observing()
            self._observing = None
        self.continuous.async_turn_off("the entry was unloaded")

    @callback
    def _async_start_observing(self) -> None:
        """Begin feeding the readings, once the kept ones are loaded.

        Called from `async_load_ledger` rather than the constructor, so the
        timer is created exactly where the entry registers the shutdown that
        cancels it, and so a runner built without one never starts it. The
        first reading is taken at once: auto repeat reads "nothing left to
        watch" from an `unsettled()` that is empty while nothing has been
        observed, and would switch itself off on its first tick.
        """
        if self._observing is not None:
            return
        self._observing = async_track_time_interval(
            self.hass, self._async_observe_tick, OBSERVE_EVERY
        )
        self.entry.async_on_unload(self._async_save_readings)
        self._async_observe_tick(dt_util.utcnow())

    async def _async_save_readings(self) -> None:
        """Write what is waiting, before the next setup reads it back."""
        await self._plausibility_save.async_now()
        await self._wallbox_plausibility_save.async_now()

    @callback
    def _async_observe_tick(self, now: datetime) -> None:
        """Feed the polled readings to the checks that need days of them.

        Skipped while a run has the link: its writes are what the house is
        answering then, so the readings are not the undisturbed house these
        checks are about.
        """
        if self.state.running:
            return
        if self._firmware_moved():
            _LOGGER.info("%s: new firmware, so its tests start again", self.entry.title)
            self.entry.async_create_task(
                self.hass, self.async_load_ledger(), "sungrow_modbus new firmware"
            )
            return
        self.async_observe(now)
        # Tell the entities. The counters and the test summary are computed
        # from the collection, so without this they show whatever they showed
        # when something else last changed, which can be hours: observing
        # has its own timer. Measured at the maintainer's on 2026-11-17: the
        # store held 811 observations while the summary still said 745.
        self.async_notify()

    def _firmware_moved(self) -> bool:
        """Whether a device here reports other firmware than its evidence is under.

        Setup compares too, but a wallbox, a battery or a module is updated
        while the entry stays loaded, and until the next restart auto repeat
        would leave out every check the old firmware settled. A string read
        for the first time joins the key (`kept_for`).
        """
        from .capability_test import firmware_of

        moved = False
        if self._plausibility_firmware is not None:
            keep_under = kept_for(
                self._plausibility_firmware, firmware_of(self._device())
            )
            if keep_under is None:
                moved = True
            else:
                self._plausibility_firmware = keep_under
        if self._wallbox_firmware is not None and self.wallbox_present:
            keep_under = kept_for(
                self._wallbox_firmware, wallbox_firmware_of(self._wallbox_device())
            )
            if keep_under is None:
                moved = True
            else:
                self._wallbox_firmware = keep_under
        return moved

    @callback
    def _async_cancel_lapse(self) -> None:
        """Forget a pending "the link has expired" rewrite."""
        if self._lapsed is not None:
            self._lapsed()
            self._lapsed = None

    @callback
    def _async_mark_lapsed(self, _now: datetime) -> None:
        """Say the link died, rather than leaving one that silently 401s.

        Replacing the notification rather than dismissing it: the summary is
        the part worth keeping -- somebody may not have read it yet -- and a
        notification that vanishes on its own looks like something went
        wrong. What changes is the promise, which is no longer true.
        """
        self._lapsed = None
        document = self.state.document
        if document is None:
            return
        # Imported late, as above.
        from .diagnosis_document import summarise
        from .download import lapsed_text

        texts = async_cached_texts(self.hass)
        persistent_notification.async_create(
            self.hass,
            lapsed_text(self.hass, self.entry, texts, summarise(texts, document)),
            title=self._finished_title(texts),
            notification_id=self._notification_id,
        )

    @callback
    def _on_progress(self, fraction: float, step: str) -> None:
        """Record one step. Called from the reading loop, on the event loop."""
        self._set(fraction=fraction, step=step)


Progress = Callable[[float, str], None]
"""What `diagnosis_document.async_build` calls after each read it can count."""
