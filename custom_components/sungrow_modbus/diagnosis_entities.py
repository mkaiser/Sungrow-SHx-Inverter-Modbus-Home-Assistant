"""The device page's diagnosis controls: the buttons, and the things to watch.

These are the entities that replace the options flow's spinner. They are
deliberately ordinary Home Assistant entities rather than anything clever,
because that is what buys the things a modal dialog could not do:

- the **history** of `diagnosis_step` is the log of what was probed, in order,
  with timestamps, kept by the recorder like any other state;
- `diagnosis_progress` is a number, so it draws a bar on a dashboard, and can
  be watched by an automation on a link where a diagnosis takes a quarter of an
  hour;
- a button can be pressed by a script, so a maintainer walking somebody
  through a problem can say "run this" rather than "click through there".

Every one is `EntityCategory.DIAGNOSTIC`: they describe the integration
rather than the inverter, and they belong under the diagnostic heading of
the device page rather than among the readings. Every name starts
*Diagnosis:* (`naming.py`), because that card sorts by name.

Every inverter entry has them, whatever its mode; on an entry set up for
the diagnosis alone they are the only entities. A hybrid's capability test
adds its own counters and summary, and an SG gets neither (`sensor.py`). The
`run_diagnosis` and `run_capability_test` actions start the same runs.

What runs is chosen in *Diagnosis: mode*, whether it goes on with further runs
in the *continuous* switch beside it, and *Diagnosis: start* starts it;
*Diagnosis: stop* ends a run, and auto repeat, early -- everything a run
changed is still put back.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.components.button import ButtonEntity
from homeassistant.components.select import SelectEntity
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.components.switch import SwitchEntity
from homeassistant.const import PERCENTAGE, EntityCategory
from homeassistant.core import CALLBACK_TYPE, Context, HomeAssistant, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.restore_state import RestoredExtraData, RestoreEntity
from homeassistant.util import dt as dt_util
from sungrow_modbus.capability_test import ledger

from .const import (
    DIAGNOSIS_MODE_AUTO_REPEAT,
    DIAGNOSIS_MODE_EXTENDED,
    DIAGNOSIS_MODE_READ_ONLY,
    DIAGNOSIS_MODES,
    DOMAIN,
    PERMISSION_CAPABILITY_TEST,
)
from .entity import EnglishEntityId
from .services import async_authorize
from .testimony import async_check, async_refuse_if_unanswered
from .write_owner import holder, refuse_while_cluster_tested

if TYPE_CHECKING:
    from .coordinator import SungrowRuntimeData
    from .diagnosis import DiagnosisRunner

#: Domain and translation key of every entity in this module.
#:
#: Here rather than in the generator so that adding one cannot forget to name
#: it: `scripts/generate/descriptions.py strings` reads this, and these keys have no
#: legacy name to derive from -- they are named in `naming.OVERRIDES` like the SBR
#: pack's, which are hand-written for the same reason.
DIAGNOSIS_ENTITIES: tuple[tuple[str, str], ...] = (
    ("select", "diagnosis_mode"),
    ("switch", "diagnosis_continuous"),
    ("sensor", "diagnosis_what_follows"),
    ("button", "diagnosis_start"),
    ("button", "diagnosis_stop"),
    ("button", "clear_capability_test_history"),
    ("button", "clear_capability_test_readings"),
    ("sensor", "diagnosis_progress"),
    ("sensor", "diagnosis_step"),
    ("sensor", "diagnosis_finished"),
    ("sensor", "diagnosis_next_start"),
    ("sensor", "diagnosis_test_runs"),
    ("sensor", "capability_test_status"),
    *(("sensor", f"diagnosis_tests_{bucket}") for bucket in ledger.BUCKETS),
    ("switch", "skip_established_capability_tests"),
    ("switch", "diagnosis_recording"),
    ("button", "clear_diagnosis_recording"),
)

#: The unique-id suffixes of entities this module no longer makes. Setup
#: removes them from the registry; they were diagnostic, so no history is
#: worth keeping, and a stale "unavailable" button only confuses.
RETIRED_ENTITIES: tuple[tuple[str, str], ...] = (
    ("button", "run_diagnosis"),
    ("button", "run_capability_test"),
    ("switch", "continuous_capability_test"),
)

#: What *Diagnosis: current step* starts with while auto repeat waits; what for
#: follows, and it may be the clock as well as the house. The frontend
#: (`shared.js`) reads the same word.
WAITING = "continuous mode"

#: What comes after the run in flight, or after none: the states of *Diagnosis:
#: mode, what follows*.
FOLLOWS_REPEATS = "repeats"
FOLLOWS_LAST_RUN = "last_run"
FOLLOWS_WAITING = "waiting"
FOLLOWS_WATCHING = "watching"
FOLLOWS_NOTHING = "nothing"
FOLLOWS: tuple[str, ...] = (
    FOLLOWS_REPEATS,
    FOLLOWS_LAST_RUN,
    FOLLOWS_WAITING,
    FOLLOWS_WATCHING,
    FOLLOWS_NOTHING,
)

#: How many log lines the status sensor's attribute carries. The whole log is
#: in the ledger and in Download diagnostics; this is the tail worth a glance.
LOG_LINES = 30

#: The longest a step label may be. Home Assistant refuses to record a state
#: over 255 characters, and a probe label is nowhere near that -- but a
#: failure message inherited from the stack can be, and a diagnosis that
#: silently stopped being recorded is worse than a truncated line.
MAX_STATE = 255

#: How often the test summary rewrites its state while an extended run is in
#: flight, so the time it shows moves on between the run's own updates.
ELAPSED_TICK = timedelta(minutes=1)


def elapsed(started: datetime, now: datetime) -> str:
    """Return how long a run has taken, in whole minutes: `1 h 05 min`."""
    minutes = max(0, int((now - started).total_seconds()) // 60)
    if minutes < 1:
        return "<1 min"
    if minutes < 60:
        return f"{minutes} min"
    return f"{minutes // 60} h {minutes % 60:02d} min"


def to_start(mode: str, repeat: bool) -> str:
    """Return what a press of Start runs, from the select and the switch."""
    if mode == DIAGNOSIS_MODE_EXTENDED and repeat:
        return DIAGNOSIS_MODE_AUTO_REPEAT
    return mode


def follows(runner: DiagnosisRunner) -> str:
    """Return what comes after what a runner does now, one of `FOLLOWS`."""
    continuous = runner.continuous
    if runner.state.running:
        return FOLLOWS_REPEATS if continuous.active else FOLLOWS_LAST_RUN
    if continuous.watching:
        return FOLLOWS_WATCHING
    return FOLLOWS_WAITING if continuous.active else FOLLOWS_NOTHING


def _last_outcome(capability_test: dict[str, Any]) -> str | None:
    """Return what the latest kept run came to, not the ledger's worst.

    The folded ledger's own `outcome_means` is the worst code over every run
    it keeps, so a night of Standby refusals would read "this cannot run here"
    beside runs that measured. This sensor is about the last run.
    """
    runs = capability_test.get("runs")
    if runs:
        last: Any = runs[-1].get("outcome_means")
        return str(last) if last is not None else None
    means = capability_test.get("outcome_means")
    return str(means) if means is not None else None


def _findings(capability_test: dict[str, Any]) -> int | None:
    """Count the decade findings in part B's block, or None if it never ran."""
    readback = capability_test.get("readback")
    if readback is None:
        return None
    return sum(1 for row in readback if "decade" in str(row.get("verdict", "")))


class DiagnosisEntity(EnglishEntityId):
    """Common wiring: which device, which runner, and how updates arrive.

    Not a `CoordinatorEntity`: a diagnosis is not polled. It is pushed, from the
    reading loop, through one dispatcher signal per config entry -- so the
    entity updates when something actually happened rather than on a timer
    that would be wrong in both directions on a slow link.
    """

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, runtime_data: SungrowRuntimeData, key: str) -> None:
        """Attach to the entry's inverter device."""
        self._runner: DiagnosisRunner = runtime_data.diagnosis
        serial, device_info = runtime_data.diagnosis_device
        self._attr_unique_id = f"{serial}_{key}"
        self._attr_translation_key = key
        self._attr_device_info: DeviceInfo = device_info

    @callback
    def async_entity_id_changed(self, old_entity_id: str) -> None:
        """Take a new entity id in place; nothing here is keyed on the id.

        Defining it opts this class's add hook out of Home Assistant's
        remove-and-re-add on a rename (2026.11 to 2027.11).
        """
        super().async_entity_id_changed(old_entity_id)

    async def async_added_to_hass(self) -> None:
        """Listen for diagnosis state changes for as long as this entity lives."""
        await super().async_added_to_hass()
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass, self._runner.signal, self._handle_update
            )
        )

    @callback
    def _handle_update(self) -> None:
        self.async_write_ha_state()


class DiagnosisModeSelect(DiagnosisEntity, SelectEntity, RestoreEntity):
    """What *Diagnosis: start* runs: read-only, or the extended test.

    Restored, because it is a choice rather than a leave: choosing a mode
    starts nothing. A string inverter's extended test is its own
    (`documented_capability_test.py`). Whether the extended test goes on with
    further runs is `DiagnosisContinuousSwitch`.

    A fresh entry sits at *Extended test* with that switch on; an entry that
    has chosen a mode before keeps its own.
    """

    def __init__(self, runtime_data: SungrowRuntimeData) -> None:
        """Offer the modes this inverter has, starting at the extended test.

        **Auto repeat is what the project wants run** (the maintainer's): one
        read-only pass settles almost nothing that is still
        open, while a collection across a day and a night is what the
        capability ledger is built from, a string inverter's included.

        It is still a choice and not a leave: this entity starts nothing.
        What starts a run is a press of *Diagnosis: start*, which on anything
        but read-only is held to the `capability_test` permission
        (administrators by default), so that press grants leave to write
        without the mode having been touched. The rest still guards the run:
        the per-check consents in the options, the engine's own refusals, and
        the restore.
        """
        super().__init__(runtime_data, "diagnosis_mode")
        # An SG repeats its own documented test (`continuous._documented_tick`).
        self._attr_options = list(DIAGNOSIS_MODES)
        self._attr_current_option = DIAGNOSIS_MODE_EXTENDED

    async def async_added_to_hass(self) -> None:
        """Take the last choice back, then listen like every diagnosis entity."""
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is not None and last.state in self.options:
            self._attr_current_option = last.state
            # Before 1.0.11 repeating was a mode of its own, so this state
            # meant a single run; the repeating one is no option any more and
            # falls to the defaults, which are it.
            if (
                last.state == DIAGNOSIS_MODE_EXTENDED
                and await self.async_get_last_extra_data() is None
            ):
                self._runner.repeat = False
                self._runner.async_notify()
        self._runner.mode = self.current_option or DIAGNOSIS_MODE_READ_ONLY

    @property
    def extra_restore_state_data(self) -> RestoredExtraData:
        """Mark the choice as made beside the *continuous* switch."""
        return RestoredExtraData({"continuous_apart": True})

    @callback
    def async_entity_id_changed(self, old_entity_id: str) -> None:
        """Take a new entity id in place: the choice is not keyed on it.

        Declared beside the add hook above, for the reason
        `CapabilityTestStatusSensor.async_entity_id_changed` gives.
        """
        super().async_entity_id_changed(old_entity_id)

    async def async_select_option(self, option: str) -> None:
        """Remember the mode; nothing starts until Start is pressed.

        An extended mode is the moment to look at the diagnosis's questions:
        it is the one chosen in order to contribute a reading, and it is
        still before the run. Read-only says nothing here -- Start says it
        for every mode.
        """
        self._attr_current_option = option
        self._runner.mode = option
        if option != DIAGNOSIS_MODE_READ_ONLY:
            async_check(self.hass, self._runner.entry)
        self.async_write_ha_state()


class DiagnosisContinuousSwitch(DiagnosisEntity, SwitchEntity, RestoreEntity):
    """Whether an extended test goes on with further runs (`continuous.py`).

    A choice, taken by the next *Diagnosis: start*, and restored like the mode:
    on after a restart starts nothing. On by default (the maintainer's), for
    the reason `DiagnosisModeSelect` gives.

    While an extended run is in flight it acts at once: off, that run finishes
    and none follows, where *Diagnosis: stop* breaks it off; on, further runs
    follow it. That gives leave to write, so it is held to the permission Start
    is held to.
    """

    def __init__(self, runtime_data: SungrowRuntimeData) -> None:
        """Name it for what it adds to the mode."""
        super().__init__(runtime_data, "diagnosis_continuous")

    async def async_added_to_hass(self) -> None:
        """Take the last choice back, then listen like every diagnosis entity."""
        await super().async_added_to_hass()
        if (last := await self.async_get_last_state()) is not None:
            self._runner.repeat = last.state != "off"

    @callback
    def async_entity_id_changed(self, old_entity_id: str) -> None:
        """Take a new entity id in place: the choice is not keyed on it.

        Declared beside the add hook above, for the reason
        `CapabilityTestStatusSensor.async_entity_id_changed` gives.
        """
        super().async_entity_id_changed(old_entity_id)

    @property
    def is_on(self) -> bool:
        """Whether further runs follow an extended one."""
        return self._runner.repeat

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Let further runs follow, the one in flight included."""
        await async_continue(self.hass, self._context, self._runner)
        self._runner.repeat = True
        self._runner.async_notify()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Let no run follow; one in flight finishes, restore included."""
        self._runner.repeat = False
        self._runner.continuous.async_turn_off("continuous mode was switched off")


async def async_continue(
    hass: HomeAssistant, context: Context | None, runner: DiagnosisRunner
) -> None:
    """Let further runs follow the extended one in flight, if there is one."""
    if runner.state.running and runner.state.extended and not runner.continuous.active:
        await async_authorize(hass, context, runner.entry, PERMISSION_CAPABILITY_TEST)
        runner.continuous.async_turn_on()


class DiagnosisFollowsSensor(DiagnosisEntity, SensorEntity):
    """What comes after the run in flight, in words, beside the mode."""

    _attr_device_class = SensorDeviceClass.ENUM

    def __init__(self, runtime_data: SungrowRuntimeData) -> None:
        """Name it for the question it answers."""
        super().__init__(runtime_data, "diagnosis_what_follows")
        self._attr_options = list(FOLLOWS)

    @property
    def native_value(self) -> str:
        """One of `FOLLOWS`."""
        return follows(self._runner)


class DiagnosisStartButton(DiagnosisEntity, ButtonEntity):
    """Start what *Diagnosis: mode* names.

    Worth stating plainly, because Home Assistant gives a button no
    confirmation dialog: in an extended mode, pressing this changes settings on
    the device. It moves the state-of-charge limits, commands a charge and a
    discharge at a power derived from the battery's own rating, and -- where
    the entry's options say it may -- limits export and restarts the
    inverter. Every one of those is put back and read back before the run
    reports success, and anything that could not be put back becomes a repair
    at once, and again at the next start, rather than a line in a log.

    What protects it is therefore not a dialog but the guard list in
    `sungrow_modbus.capability_test`, which refuses the run outright when the
    inverter is not running, when another client is polling, or when the
    battery is at a state of charge that would make a probe value unsafe --
    and the permission below, held exactly as the `run_capability_test`
    action holds it.
    """

    def __init__(self, runtime_data: SungrowRuntimeData) -> None:
        """Name it for what pressing it does."""
        super().__init__(runtime_data, "diagnosis_start")

    async def async_press(self) -> None:
        """Start the chosen mode, if the presser may write where it writes.

        Refused while a run is in flight or auto repeat is on: two at once
        would interleave on one serialized connection, and their writes would
        restore each other's probe values. Refused rather than greyed out,
        because an unavailable entity reads as a fault in Home Assistant's
        health dialog (#786).
        """
        _refuse_while_running(self._runner, "diagnosis_already_running", repeat=True)
        mode = to_start(self._runner.mode, self._runner.repeat)
        # The notification first, and whatever the mode: it lists the
        # questions, and it has to be there to be read *after* the refusal
        # below closes the dialog. Auto repeat can also run for days, so an
        # unanswered one is worth saying while somebody is still at the
        # screen.
        async_check(self.hass, self._runner.entry)
        if mode != DIAGNOSIS_MODE_READ_ONLY:
            await async_authorize(
                self.hass,
                self._context,
                self._runner.entry,
                PERMISSION_CAPABILITY_TEST,
            )
            # Refused, not warned: a capability test's findings are read
            # against the house they were taken in, and the three questions
            # it needs each have a truthful answer for every house
            # (`testimony.py`). A read-only run is never refused.
            async_refuse_if_unanswered(self.hass, self._runner.entry)
        # Auto repeat is let through: it waits for the other run by itself.
        if mode == DIAGNOSIS_MODE_EXTENDED:
            refuse_while_cluster_tested(self.hass, self._runner.entry)
        if mode == DIAGNOSIS_MODE_AUTO_REPEAT:
            self._runner.async_announce_start(mode)
            self._runner.continuous.async_turn_on()
        elif self._runner.async_start(capability_test=mode == DIAGNOSIS_MODE_EXTENDED):
            self._runner.async_announce_start(mode)
        self.async_write_ha_state()


def _refuse_while_running(
    runner: DiagnosisRunner, translation_key: str, *, repeat: bool = False
) -> None:
    """Refuse a press while a run is in flight (or, with `repeat`, auto repeat).

    The buttons stay available whatever the runner does: Home Assistant's
    health dialog counts an unavailable entity as a fault, and an idle Stop
    button made a healthy entry read as broken (#786).
    """
    if runner.state.running or (repeat and runner.continuous.active):
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key=translation_key
        )


class DiagnosisStopButton(DiagnosisEntity, ButtonEntity):
    """End the run in flight, and auto repeat, putting everything back.

    No permission: stopping writes is never something to be refused.
    """

    def __init__(self, runtime_data: SungrowRuntimeData) -> None:
        """Name it for what pressing it does."""
        super().__init__(runtime_data, "diagnosis_stop")

    async def async_press(self) -> None:
        """Ask the runner to stop; with nothing to stop, say so."""
        if not self._runner.state.running and not self._runner.continuous.active:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="nothing_to_stop"
            )
        self._runner.async_stop()


class DiagnosisProgressSensor(DiagnosisEntity, SensorEntity):
    """How far through the current diagnosis is, in percent.

    **No `state_class`, deliberately.** A measurement state class makes the
    recorder keep long-term statistics, and those are the one thing here that
    would outlive the integration: deleting the config entry takes the
    entities, the device and their states with it -- measured -- but
    statistics rows survive their entity and turn into an "entity no longer
    exists" repair for somebody who uninstalled weeks ago. Hourly averages of
    a progress bar are meaningless anyway; what is worth keeping is the
    *step* sensor's plain history, which the recorder purges on its ordinary
    schedule.
    """

    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_suggested_display_precision = 0

    def __init__(self, runtime_data: SungrowRuntimeData) -> None:
        """Name it for the fraction it reports."""
        super().__init__(runtime_data, "diagnosis_progress")

    @property
    def native_value(self) -> int | None:
        """Percent complete, or None before the first run."""
        return self._runner.state.percent


class DiagnosisStepSensor(DiagnosisEntity, SensorEntity):
    """What the diagnosis is reading right now.

    Its recorded history is the point of it: every probe, in the order it
    happened, which is what tells a maintainer *where* a slow link stalls
    rather than that it did.
    """

    def __init__(self, runtime_data: SungrowRuntimeData) -> None:
        """Name it for the step it reports."""
        super().__init__(runtime_data, "diagnosis_step")

    @property
    def native_value(self) -> str | None:
        """The current step, what auto repeat waits for, the last failure, or idle."""
        return step_text(self._runner)


def step_text(runner: DiagnosisRunner) -> str:
    """Say what a runner does now: its step, what auto repeat waits for, or idle.

    Shared with the Site's step sensor, which says it for each inverter.
    """
    state = runner.state
    if state.running:
        return (state.step or f"starting the {state.part or 'diagnosis'}")[:MAX_STATE]
    continuous = runner.continuous
    if continuous.active:
        return f"{WAITING}: {continuous.waiting}"[:MAX_STATE]
    if state.stopped:
        return "stopped"
    if state.error:
        return f"failed: {state.error}"[:MAX_STATE]
    if state.finished:
        return "finished"
    return "never run"


class DiagnosisResultSensor(DiagnosisEntity, SensorEntity):
    """When the last diagnosis finished, with what it found beside it."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, runtime_data: SungrowRuntimeData) -> None:
        """Name it for the run it describes."""
        super().__init__(runtime_data, "diagnosis_finished")

    @property
    def native_value(self) -> Any:
        """When the last run ended, or None if none has."""
        return self._runner.state.finished

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """The numbers a summary line needs, without a second entity each."""
        state = self._runner.state
        capability_test = state.capability_test or {}
        return {
            # When the run it describes started, or the one in flight: a run a
            # schedule started has no button press to tell it by.
            "started": state.started.isoformat() if state.started else None,
            "fields_read": state.fields_read,
            "error": state.error,
            "has_document": state.document is not None,
            # None rather than 0 when part B did not run, so a reader cannot
            # mistake "this run only read" for "the write test found nothing".
            "capability_test_outcome": _last_outcome(capability_test),
            "capability_test_findings": _findings(capability_test),
        }


class DiagnosisNextStartSensor(DiagnosisEntity, SensorEntity):
    """When auto repeat may start its next run, where the clock decides it.

    Unknown while it is off, while a run is in flight, and while what decides
    is the house rather than the clock -- `waiting_for` then says what for,
    as *Diagnosis: current step* does.
    """

    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, runtime_data: SungrowRuntimeData) -> None:
        """Name it for the start it reports."""
        super().__init__(runtime_data, "diagnosis_next_start")

    @property
    def native_value(self) -> datetime | None:
        """When auto repeat next looks whether a run is due, or None."""
        return self._runner.continuous.next_start(dt_util.utcnow())

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """What auto repeat waits for."""
        continuous = self._runner.continuous
        return {"waiting_for": continuous.waiting if continuous.active else None}


class DiagnosisTestRunsSensor(DiagnosisEntity, SensorEntity):
    """How many capability test runs are kept, with how many auto repeat started.

    No `state_class`, for the reason `DiagnosisProgressSensor` gives.
    """

    def __init__(self, runtime_data: SungrowRuntimeData) -> None:
        """Name it for the runs it counts."""
        super().__init__(runtime_data, "diagnosis_test_runs")

    @property
    def native_value(self) -> int:
        """The number of kept runs."""
        folded = self._runner.state.capability_test or {}
        return len(folded.get("runs") or [])

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Runs auto repeat started since Start was pressed."""
        return {"runs_started": self._runner.continuous.runs_started}


class DocumentedTestRunsSensor(DiagnosisTestRunsSensor):
    """How many runs of a device's own test are kept: an SG's, an iHomeManager's.

    Their test keeps its runs in a ledger of its own (`documented_runs`), which
    the hybrid's sensor above does not read.
    """

    @property
    def native_value(self) -> int:
        """The number of kept runs."""
        return len(self._runner.documented_runs)


class DocumentedTestStatusSensor(DiagnosisEntity, SensorEntity):
    """How far a device's own test has got, and what auto repeat waits on.

    The documented table's counterpart of `CapabilityTestStatusSensor`, one
    line too: `auto repeat · 1/2 established · 6 runs · waiting for:
    feed_in_limitation_effect`. Established and awaited are the device
    ledger's (`documented_ledger`), over the checks the owner allows; each
    check's row is an attribute, kept out of the recorder.
    """

    _unrecorded_attributes = frozenset({"checks"})

    def __init__(self, runtime_data: SungrowRuntimeData) -> None:
        """Name it as the hybrid's status is named: it says the same thing."""
        super().__init__(runtime_data, "capability_test_status")

    def _counts(self) -> tuple[int, int, list[str]]:
        """Return (established, allowed, awaited) over the checks allowed."""
        from sungrow_modbus.capability_test import documented_ledger

        from . import documented_capability_test as documented

        runner = self._runner
        allowed = documented.consented(runner.entry)
        established = documented_ledger.established(runner.documented_runs)
        awaited = [name for name, _need in runner.documented_awaited()]
        return len(established & allowed), len(allowed), awaited

    @property
    def native_value(self) -> str:
        """The one-line progress, or that no run is kept yet."""
        runner = self._runner
        prefix = f"{WAITING} · " if runner.continuous.active else ""
        if not runner.documented_runs:
            return f"{prefix}{ledger.NO_RUN_YET}"
        established, allowed, awaited = self._counts()
        line = (
            f"{prefix}{established}/{allowed} established · "
            f"{len(runner.documented_runs)} runs"
        )
        if awaited:
            line += f" · waiting for: {', '.join(awaited)}"
        return line[:MAX_STATE]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """The counts, what is awaited, and each check's folded row."""
        from sungrow_modbus.capability_test import documented_ledger

        runner = self._runner
        runs = runner.documented_runs
        established, allowed, awaited = self._counts()
        return {
            **runner.continuous.attributes(),
            "established": established,
            "total": allowed,
            "runs": len(runs),
            "last_run_at": runs[-1].get("read_at") if runs else None,
            "waiting_for": awaited,
            "checks": documented_ledger.checks(runs),
        }


class ClearCapabilityTestHistoryButton(DiagnosisEntity, ButtonEntity):
    """Forget every kept capability test run, to start a collection afresh.

    Writes nothing to the inverter; it empties this entry's ledger. Held to
    the capability test's permission all the same, because what it removes is
    evidence somebody may have spent a day collecting.
    """

    def __init__(self, runtime_data: SungrowRuntimeData) -> None:
        """Name it for what pressing it does."""
        super().__init__(runtime_data, "clear_capability_test_history")

    async def async_press(self) -> None:
        """Empty the ledger; refused while a run is about to add to it."""
        _refuse_while_running(self._runner, "clear_while_running")
        await async_authorize(
            self.hass, self._context, self._runner.entry, PERMISSION_CAPABILITY_TEST
        )
        await self._runner.async_clear_ledger()


class ClearCapabilityTestReadingsButton(DiagnosisEntity, ButtonEntity):
    """Forget what the readings' checks have gathered, and watch afresh.

    The other half of the button above, and the expensive one: those checks
    are fed every minute for days (`capability_test/plausibility.py`), so a
    house that presses this waits days for the evidence back, where a run can
    be asked for again this evening. Writes nothing to the inverter.

    **Not the remedy for a wrong verdict.** A check whose rule changed carries
    a revision (`plausibility.CHECK_REVISIONS`), and raising it makes every
    house drop that check's evidence alone, on update, with nothing for an
    owner to press.
    """

    def __init__(self, runtime_data: SungrowRuntimeData) -> None:
        """Name it for what pressing it does."""
        super().__init__(runtime_data, "clear_capability_test_readings")

    async def async_press(self) -> None:
        """Empty the readings' store; refused while a run is about to publish them."""
        _refuse_while_running(self._runner, "clear_while_running")
        await async_authorize(
            self.hass, self._context, self._runner.entry, PERMISSION_CAPABILITY_TEST
        )
        await self._runner.async_clear_readings()


class CapabilityTestStatusSensor(DiagnosisEntity, SensorEntity):
    """How far a collection of capability test runs has got, and what it awaits.

    The state is one line -- `running 12 min · 14/49 established · 5 runs ·
    waiting for: site import limit, PV generation cut` -- because a state
    stops at 255 characters. The time is counted from the press of an
    extended run, and rewritten every minute while it lasts. The tail of the
    log and each missing check's reason are attributes, kept out of the
    recorder: they grow with every run, and the recorded history of the
    state is already the log over time. The long form is the dashboard's
    Diagnosis view.
    """

    _unrecorded_attributes = frozenset({"still_missing", "log"})

    def __init__(self, runtime_data: SungrowRuntimeData) -> None:
        """Name it for the collection it reports."""
        super().__init__(runtime_data, "capability_test_status")
        self._tick: CALLBACK_TYPE | None = None

    def _timing(self) -> bool:
        """Whether an extended run is in flight, which is when time is shown."""
        state = self._runner.state
        return state.running and state.extended and state.started is not None

    def _management(self) -> dict[str, Any]:
        """Return what drives the wallbox, where there is one, and why.

        Shown so that an owner can see what the integration believes before
        anything acts on it -- and it is read here only: what may be written
        to a wallbox is their own answer in the entry's options
        (`sungrow_modbus.wallbox.management`). Absent where there is no
        wallbox, rather than an attribute saying "unknown" about nothing.
        """
        if not self._runner.wallbox_present:
            return {}
        return self._runner.wallbox_management_view()

    async def async_added_to_hass(self) -> None:
        """Listen, start the clock if a run is already going, stop it at removal."""
        await super().async_added_to_hass()
        self.async_on_remove(self._stop_tick)
        self._sync_tick()

    @callback
    def async_entity_id_changed(self, old_entity_id: str) -> None:
        """Take a new entity id in place: the minute clock is not keyed on it.

        Declared here, beside the add hook above, because Home Assistant
        (2026.11 to 2027.11) re-adds a class whose own add hook no
        `async_entity_id_changed` of the same class or a subclass covers.
        """
        super().async_entity_id_changed(old_entity_id)

    @callback
    def _handle_update(self) -> None:
        self._sync_tick()
        super()._handle_update()

    @callback
    def _sync_tick(self) -> None:
        """Run the minute clock exactly while an extended run is in flight."""
        if self._timing():
            if self._tick is None:
                self._tick = async_track_time_interval(
                    self.hass, self._async_minute, ELAPSED_TICK
                )
        else:
            self._stop_tick()

    @callback
    def _stop_tick(self) -> None:
        if self._tick is not None:
            self._tick()
            self._tick = None

    @callback
    def _async_minute(self, _now: datetime) -> None:
        self.async_write_ha_state()

    @property
    def native_value(self) -> str:
        """The one-line progress, or that no capability test has run yet."""
        state = self._runner.state
        folded = self._runner.tests
        if self._timing():
            assert state.started is not None
            prefix = f"running {elapsed(state.started, dt_util.now())} · "
        elif self._runner.continuous.active:
            prefix = f"{WAITING} · "
        else:
            prefix = ""
        if not folded or "summary" not in folded:
            return f"{prefix}{ledger.NO_RUN_YET}"
        return prefix + ledger.status_line(folded, limit=MAX_STATE - len(prefix))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """The counts, what is missing and why, and the tail of the log."""
        state = self._runner.state
        folded = self._runner.tests or {}
        running_since = (
            state.started.isoformat()
            if self._timing() and state.started is not None
            else None
        )
        if "summary" not in folded:
            return {
                **self._runner.continuous.attributes(),
                **self._management(),
                "running_since": running_since,
                "established": None,
                "total": None,
                "runs": 0,
            }
        established, total = ledger.progress(folded)
        runs = folded.get("runs") or []
        return {
            **self._runner.continuous.attributes(),
            **self._management(),
            "running_since": running_since,
            "established": established,
            "total": total,
            "runs": len(runs),
            "last_run_at": runs[-1].get("read_at") if runs else None,
            "contradictions": [
                item["name"] for item in folded.get("contradictions") or []
            ],
            "still_missing": folded.get("still_missing") or [],
            "log": ledger.run_lines(folded)[-LOG_LINES:],
        }


class CapabilityTestCountSensor(DiagnosisEntity, SensorEntity):
    """How many of the kept runs' checks ended one way: `17/58`.

    One per bucket of `ledger.BUCKETS`; the five add up to the total. Text
    rather than a number, because the total belongs beside the count and
    differs by model and firmware. The checks themselves are an attribute,
    unrecorded, so the count can be read without opening the summary.
    """

    _unrecorded_attributes = frozenset({"checks"})

    def __init__(self, runtime_data: SungrowRuntimeData, bucket: str) -> None:
        """Name it for the bucket it counts."""
        super().__init__(runtime_data, f"diagnosis_tests_{bucket}")
        self._bucket = bucket

    @property
    def native_value(self) -> str | None:
        """`count/total`, or None while no run is kept."""
        folded = self._runner.tests or {}
        if "summary" not in folded:
            return None
        _, total = ledger.progress(folded)
        return f"{ledger.counts(folded)[self._bucket]}/{total}"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """The checks in this bucket, by name."""
        summary = ledger.counted(self._runner.tests or {})
        return {
            "checks": sorted(
                name
                for name, row in summary.items()
                if ledger.bucket(row.get("verdict")) == self._bucket
            )
        }


class SkipEstablishedCapabilityTestsSwitch(
    DiagnosisEntity, SwitchEntity, RestoreEntity
):
    """Whether a capability test leaves out what earlier runs established.

    On, a single extended run and the action write only for the checks the
    ledger still misses (`ledger.established`), the restart included, so a
    run started at night for the import limit does not write every control
    again. Auto repeat always does, whatever this says. Off, a single run is
    the full test, which is also what can turn up a contradiction between two
    runs. A check two runs disagree on is never left out.

    Restored, because it gives no leave to write: it only narrows what a run
    that has leave writes. No permission either way, for the same reason.
    """

    def __init__(self, runtime_data: SungrowRuntimeData) -> None:
        """Name it for what a run leaves out."""
        super().__init__(runtime_data, "skip_established_capability_tests")

    async def async_added_to_hass(self) -> None:
        """Take the last state back, then listen like every diagnosis entity."""
        await super().async_added_to_hass()
        if (last := await self.async_get_last_state()) is not None:
            # On by default: only an explicit off survives a restart as off.
            self._runner.skip_established = last.state != "off"

    @callback
    def async_entity_id_changed(self, old_entity_id: str) -> None:
        """Take a new entity id in place: the setting is not keyed on it.

        Declared beside the add hook above, for the reason
        `CapabilityTestStatusSensor.async_entity_id_changed` gives.
        """
        super().async_entity_id_changed(old_entity_id)

    @property
    def is_on(self) -> bool:
        """Whether runs leave out established checks."""
        return self._runner.skip_established

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Leave established checks out of the next runs."""
        self._runner.skip_established = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Run the full test again; refused while auto repeat runs.

        Auto repeat leaves established checks out whatever this says, so an
        off here would only show something that is not happening.
        """
        if self._runner.continuous.active:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="skip_completed_tests_during_auto_repeat",
            )
        self._runner.skip_established = False
        self.async_write_ha_state()


class DiagnosisRecordingSwitch(DiagnosisEntity, SwitchEntity, RestoreEntity):
    """Whether this entry is being recorded (`recording.RecordingRunner`).

    On every entry, whatever its kind. It writes nothing to any device, so it
    asks no permission and **comes back on after a restart**: a recording a
    restart ended without saying so is a week of evidence with a hole the
    owner never knew about. The records kept so far stay until *Diagnosis:
    clear recording*; turning this off only stops adding to them.
    """

    def __init__(self, runtime_data: SungrowRuntimeData) -> None:
        """Attach to the entry's recording."""
        super().__init__(runtime_data, "diagnosis_recording")
        self._recording = runtime_data.recording

    async def async_added_to_hass(self) -> None:
        """Resume a recording that was on before the restart."""
        await super().async_added_to_hass()
        if (
            last := await self.async_get_last_state()
        ) is not None and last.state == "on":
            await self._recording.async_start()

    @callback
    def async_entity_id_changed(self, old_entity_id: str) -> None:
        """Take a new entity id in place: the recording is not keyed on it.

        Declared beside the add hook above, for the reason
        `CapabilityTestStatusSensor.async_entity_id_changed` gives.
        """
        super().async_entity_id_changed(old_entity_id)

    @property
    def is_on(self) -> bool:
        """Whether samples are being taken."""
        return bool(self._recording.active)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """How long, how much, and why it stopped if it stopped itself."""
        return dict(self._recording.attributes())

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Start recording, or carry on from what is already kept."""
        await self._recording.async_start()
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Stop adding to the recording, and say how to hand it over."""
        await self._recording.async_stop()
        self._recording.async_notify_stopped()
        self.async_write_ha_state()


class ClearDiagnosisRecordingButton(DiagnosisEntity, ButtonEntity):
    """Delete what the recording has kept; a running one starts afresh."""

    def __init__(self, runtime_data: SungrowRuntimeData) -> None:
        """Attach to the entry's recording."""
        super().__init__(runtime_data, "clear_diagnosis_recording")
        self._recording = runtime_data.recording

    async def async_press(self) -> None:
        """Delete the recording's file."""
        await self._recording.async_clear()


def recording_entities(
    runtime_data: SungrowRuntimeData, domain: str
) -> list[DiagnosisEntity]:
    """Return the recording's entities of one platform, where the entry has one."""
    if getattr(runtime_data, "recording", None) is None:
        return []
    if domain == "switch":
        return [DiagnosisRecordingSwitch(runtime_data)]
    return [ClearDiagnosisRecordingButton(runtime_data)]


class ControlsHeldByTestBinarySensor(DiagnosisEntity, BinarySensorEntity):
    """On while a capability test holds this entry's controls (`write_owner`).

    On every entry with controls, which stay available while held and
    refuse: an automation that writes then gets an error it can see, and a
    dashboard can hide them behind this. A wallbox test writing this
    inverter's EV charger block turns it on too, and names that entry.
    """

    def __init__(self, runtime_data: SungrowRuntimeData) -> None:
        """Attach to the entry's inverter device."""
        super().__init__(runtime_data, "controls_held_by_test")
        self._runtime_data = runtime_data

    @property
    def is_on(self) -> bool:
        """Whether a run holds the controls now."""
        return holder(self._runtime_data) is not None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Whose run holds them, and since when."""
        owner = holder(self._runtime_data)
        return {
            "held_by": None if owner is None else owner.by,
            "since": None if owner is None else owner.since.isoformat(),
        }
