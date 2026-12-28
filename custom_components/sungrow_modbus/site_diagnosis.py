"""One diagnosis for a whole cluster, started from the Site.

Each inverter of a cluster has its own diagnosis, on its own entry and
connection (`diagnosis.py`). Asking an owner with a master and two slaves to
press Start three times, and to wait between the extended ones, is what this
replaces: the Site gets a mode, a Start, a Stop and a step, and hands the run
to each member's own runner. Nothing new is read or written here.

**How each mode runs the members:**

* *read-only*: all at once. Each reads its own inverter over its own link.
* *extended test*: one after another, master first. A cluster's members are
  tested one at a time (`write_owner.cluster_busy`), because a forced charge
  on one moves what the others measure.
* *auto repeat*: switched on for each. Each waits for the others by itself.

Each member is held to what its own Start button holds it to: its questions,
and for a writing mode the presser's `capability_test` permission. A member
whose entry is not loaded is skipped and named in the step; another make's
inverter on the Site has nothing to read.

The documents stay one per inverter, as their results are filed per device;
each member's Diagnosis view offers its own download.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.components.button import ButtonEntity
from homeassistant.components.select import SelectEntity
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import Context, HomeAssistant, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.dispatcher import (
    async_dispatcher_connect,
    async_dispatcher_send,
)
from homeassistant.helpers.restore_state import RestoredExtraData, RestoreEntity

from .cluster import hybrid_entries, ordered_members
from .const import (
    CONF_CLUSTER,
    DIAGNOSIS_MODE_AUTO_REPEAT,
    DIAGNOSIS_MODE_EXTENDED,
    DIAGNOSIS_MODE_READ_ONLY,
    DIAGNOSIS_MODES,
    DOMAIN,
    PERMISSION_CAPABILITY_TEST,
)
from .diagnosis_entities import (
    FOLLOWS,
    FOLLOWS_LAST_RUN,
    FOLLOWS_NOTHING,
    FOLLOWS_REPEATS,
    FOLLOWS_WAITING,
    MAX_STATE,
    async_continue,
    follows,
    step_text,
    to_start,
)
from .entity import EnglishEntityId
from .services import async_authorize
from .testimony import async_check, async_refuse_if_unanswered
from .write_owner import refuse_while_cluster_tested

#: Domain and translation key of every entity the Site's diagnosis makes,
#: named like a member's (`diagnosis_entities.DIAGNOSIS_ENTITIES`), so the
#: review sheets (`scripts/helpers/review_names.py`) list them under the Site.
SITE_DIAGNOSIS_ENTITIES: tuple[tuple[str, str], ...] = (
    ("select", "diagnosis_mode"),
    ("switch", "diagnosis_continuous"),
    ("sensor", "diagnosis_what_follows"),
    ("button", "diagnosis_start"),
    ("button", "diagnosis_stop"),
    ("sensor", "diagnosis_step"),
)

if TYPE_CHECKING:
    from .diagnosis import DiagnosisRunner

_LOGGER = logging.getLogger(__name__)

DATA_KEY = f"{DOMAIN}_site_diagnosis"
SIGNAL = f"{DOMAIN}_site_diagnosis_{{}}"


def site_diagnosis(hass: HomeAssistant, entry: ConfigEntry) -> SiteDiagnosis:
    """Return the Site entry's diagnosis, made on first use."""
    store: dict[str, SiteDiagnosis] = hass.data.setdefault(DATA_KEY, {})
    if entry.entry_id not in store:
        store[entry.entry_id] = SiteDiagnosis(hass, entry)
    return store[entry.entry_id]


@callback
def async_unload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Drop the Site's diagnosis with its entry; the members' runs go on."""
    diagnosis = hass.data.get(DATA_KEY, {}).pop(entry.entry_id, None)
    if diagnosis is not None:
        diagnosis.async_shutdown()


class SiteDiagnosis:
    """Start, follow and stop the members' diagnoses as one."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Hold the Site entry; the members are looked up on each use."""
        self.hass = hass
        self.entry = entry
        self.mode = DIAGNOSIS_MODE_EXTENDED
        #: The *continuous* switch's choice, as on a member's runner.
        self.repeat = True
        self._task: asyncio.Task[None] | None = None
        self._unsubs: list[Callable[[], None]] = []
        self._followed: set[str] = set()

    @property
    def signal(self) -> str:
        """The dispatcher signal the Site's entities listen on."""
        return SIGNAL.format(self.entry.entry_id)

    def serials(self) -> tuple[str, ...]:
        """Every member's serial, the master's first."""
        return ordered_members(self.entry.options[CONF_CLUSTER])

    def members(self) -> list[tuple[str, ConfigEntry, DiagnosisRunner | None]]:
        """Each member's serial, entry and runner; no runner while not loaded."""
        entries = hybrid_entries(self.hass)
        found = []
        for serial in self.serials():
            entry = entries.get(serial)
            if entry is None:
                continue
            runtime = getattr(entry, "runtime_data", None)
            found.append((serial, entry, getattr(runtime, "diagnosis", None)))
        return found

    @property
    def running(self) -> bool:
        """Whether the Site's sequence, or any member's run, is in flight."""
        if self._task is not None and not self._task.done():
            return True
        return any(
            runner is not None and (runner.state.running or runner.continuous.active)
            for _, _, runner in self.members()
        )

    def follows(self) -> str:
        """Return what comes after what the members do now, one of `FOLLOWS`.

        The furthest of theirs, in the order of `FOLLOWS`, but a run's last
        only where no member goes on by itself.
        """
        found = {
            follows(runner) for _, _, runner in self.members() if runner is not None
        }
        if FOLLOWS_LAST_RUN in found and FOLLOWS_WAITING in found:
            return FOLLOWS_REPEATS
        if self._task is not None and not self._task.done():
            found.add(FOLLOWS_LAST_RUN)
        return next((state for state in FOLLOWS if state in found), FOLLOWS_NOTHING)

    async def async_set_repeat(self, context: Context | None, repeat: bool) -> None:
        """Take the switch's choice, and pass it to every member at work."""
        runners = [runner for _, _, runner in self.members() if runner is not None]
        for runner in runners:
            if repeat:
                await async_continue(self.hass, context, runner)
            elif runner.continuous.active:
                runner.repeat = False
                runner.continuous.async_turn_off("continuous mode was switched off")
        self.repeat = repeat
        self.async_notify()

    def step(self) -> str:
        """Say what each member does, master first."""
        parts = [
            f"{entry.title}: "
            + (step_text(runner) if runner is not None else "not loaded")
            for _, entry, runner in self.members()
        ]
        return ("; ".join(parts) or "no inverter set up")[:MAX_STATE]

    @callback
    def async_follow(self) -> None:
        """Listen to every loaded member's runner, so the Site's step follows."""
        for _, entry, runner in self.members():
            if runner is None or entry.entry_id in self._followed:
                continue
            self._followed.add(entry.entry_id)
            self._unsubs.append(
                async_dispatcher_connect(self.hass, runner.signal, self.async_notify)
            )

    @callback
    def async_notify(self) -> None:
        """Tell the Site's entities something changed."""
        async_dispatcher_send(self.hass, self.signal)

    async def async_start(
        self, context: Context | None, mode: str | None = None
    ) -> None:
        """Start the chosen mode on every loaded member, or refuse before any.

        Every member is checked before the first is started, so a refusal
        leaves the cluster as it was rather than half started. `mode` is an
        action's, which says what it runs; the Start button runs the select's.
        """
        mode = mode or to_start(self.mode, self.repeat)
        runners: list[tuple[ConfigEntry, DiagnosisRunner]] = [
            (entry, runner) for _, entry, runner in self.members() if runner is not None
        ]
        if not runners:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="site_no_inverter_loaded",
                translation_placeholders={"title": self.entry.title},
            )
        if self.running:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="site_diagnosis_running"
            )
        for entry, _runner in runners:
            async_check(self.hass, entry)
            if mode != DIAGNOSIS_MODE_READ_ONLY:
                await async_authorize(
                    self.hass, context, entry, PERMISSION_CAPABILITY_TEST
                )
                async_refuse_if_unanswered(self.hass, entry)
            if mode == DIAGNOSIS_MODE_EXTENDED:
                refuse_while_cluster_tested(self.hass, entry)

        self.async_follow()
        if mode == DIAGNOSIS_MODE_AUTO_REPEAT:
            for _entry, runner in runners:
                runner.async_announce_start(mode)
                runner.continuous.async_turn_on()
        elif mode == DIAGNOSIS_MODE_READ_ONLY:
            for _entry, runner in runners:
                if runner.async_start():
                    runner.async_announce_start(mode)
        else:
            self._task = self.entry.async_create_background_task(
                self.hass,
                self._async_one_after_another(mode),
                name=f"sungrow site diagnosis {self.entry.entry_id}",
            )
        self.async_notify()

    async def _async_one_after_another(self, mode: str) -> None:
        """Run each member's extended test, the next once the last has ended.

        Each runner is looked up on its turn, many minutes after Start: an entry
        reloaded meanwhile has another one, and a run on the old one would write
        where no Stop reaches it.
        """
        try:
            for turn in self.serials():
                runner = next(
                    (one for serial, _, one in self.members() if serial == turn), None
                )
                if runner is not None and runner.async_start(capability_test=True):
                    runner.async_announce_start(mode)
                    self.async_notify()
                    await runner.async_wait()
        finally:
            self.async_notify()

    @callback
    def async_stop(self) -> None:
        """Stop the sequence and every member's run; each puts its writes back."""
        if self._task is not None and not self._task.done():
            self._task.cancel()
        for _, _, runner in self.members():
            if runner is not None and (
                runner.state.running or runner.continuous.active
            ):
                runner.async_stop()
        self.async_notify()

    @callback
    def async_shutdown(self) -> None:
        """Stop listening, and the sequence; a member's run in flight goes on."""
        if self._task is not None and not self._task.done():
            self._task.cancel()
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        self._followed.clear()


class SiteDiagnosisEntity(EnglishEntityId):
    """On the Site's device, pushed by the Site's signal."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, diagnosis: SiteDiagnosis, device_info: Any, key: str) -> None:
        """Attach to the Site's device."""
        self._diagnosis = diagnosis
        self._attr_unique_id = f"{diagnosis.entry.entry_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = device_info

    async def async_added_to_hass(self) -> None:
        """Follow the members, and listen for as long as this entity lives."""
        await super().async_added_to_hass()
        self._diagnosis.async_follow()
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass, self._diagnosis.signal, self.async_write_ha_state
            )
        )


class SiteDiagnosisModeSelect(SiteDiagnosisEntity, SelectEntity, RestoreEntity):
    """What the Site's Start runs on every member; choosing starts nothing."""

    def __init__(self, diagnosis: SiteDiagnosis, device_info: Any) -> None:
        """Offer the members' modes, starting at the extended test as they do."""
        super().__init__(diagnosis, device_info, "diagnosis_mode")
        self._attr_options = list(DIAGNOSIS_MODES)

    @property
    def current_option(self) -> str:
        """The Site's mode."""
        return self._diagnosis.mode

    async def async_added_to_hass(self) -> None:
        """Take the last choice back."""
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is not None and last.state in self.options:
            self._diagnosis.mode = last.state
            # As on a member's select: before 1.0.11 this was a single run.
            if (
                last.state == DIAGNOSIS_MODE_EXTENDED
                and await self.async_get_last_extra_data() is None
            ):
                self._diagnosis.repeat = False
                self._diagnosis.async_notify()

    @property
    def extra_restore_state_data(self) -> RestoredExtraData:
        """Mark the choice as made beside the *continuous* switch."""
        return RestoredExtraData({"continuous_apart": True})

    async def async_select_option(self, option: str) -> None:
        """Remember the mode."""
        self._diagnosis.mode = option
        self.async_write_ha_state()


class SiteDiagnosisContinuousSwitch(SiteDiagnosisEntity, SwitchEntity, RestoreEntity):
    """Whether the Site's extended test goes on, on every member.

    As a member's own switch (`diagnosis_entities.DiagnosisContinuousSwitch`):
    the choice of the next Start, and at once for the members at work.
    """

    def __init__(self, diagnosis: SiteDiagnosis, device_info: Any) -> None:
        """Name it as the member's."""
        super().__init__(diagnosis, device_info, "diagnosis_continuous")

    @property
    def is_on(self) -> bool:
        """Whether further runs follow an extended one."""
        return self._diagnosis.repeat

    async def async_added_to_hass(self) -> None:
        """Take the last choice back."""
        await super().async_added_to_hass()
        if (last := await self.async_get_last_state()) is not None:
            self._diagnosis.repeat = last.state != "off"

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Let further runs follow on every member."""
        await self._diagnosis.async_set_repeat(self._context, True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Let no run follow; one in flight finishes, restore included."""
        await self._diagnosis.async_set_repeat(self._context, False)


class SiteDiagnosisStartButton(SiteDiagnosisEntity, ButtonEntity):
    """Start the Site's mode on every member; held as each member's Start is."""

    def __init__(self, diagnosis: SiteDiagnosis, device_info: Any) -> None:
        """Name it for what pressing it does."""
        super().__init__(diagnosis, device_info, "diagnosis_start")

    async def async_press(self) -> None:
        """Start, as the presser."""
        await self._diagnosis.async_start(self._context)


class SiteDiagnosisStopButton(SiteDiagnosisEntity, ButtonEntity):
    """Stop every member's run and auto repeat; never refused."""

    def __init__(self, diagnosis: SiteDiagnosis, device_info: Any) -> None:
        """Name it for what pressing it does."""
        super().__init__(diagnosis, device_info, "diagnosis_stop")

    async def async_press(self) -> None:
        """Stop; with nothing to stop, say so, as the inverter's button does."""
        if not self._diagnosis.running:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="site_nothing_to_stop"
            )
        self._diagnosis.async_stop()


class SiteDiagnosisFollowsSensor(SiteDiagnosisEntity, SensorEntity):
    """What comes after the members' runs in flight, in words."""

    _attr_device_class = SensorDeviceClass.ENUM

    def __init__(self, diagnosis: SiteDiagnosis, device_info: Any) -> None:
        """Name it as the member's."""
        super().__init__(diagnosis, device_info, "diagnosis_what_follows")
        self._attr_options = list(FOLLOWS)

    @property
    def native_value(self) -> str:
        """One of `FOLLOWS`."""
        return self._diagnosis.follows()


class SiteDiagnosisStepSensor(SiteDiagnosisEntity, SensorEntity):
    """What each member's diagnosis does now, master first."""

    def __init__(self, diagnosis: SiteDiagnosis, device_info: Any) -> None:
        """Name it for the step it reports."""
        super().__init__(diagnosis, device_info, "diagnosis_step")

    @property
    def native_value(self) -> str:
        """Each member's step."""
        return self._diagnosis.step()
