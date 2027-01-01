"""Base entity for the Sungrow Modbus integration."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Mapping, Sequence
from contextlib import suppress
from dataclasses import dataclass
from typing import Any

from modbus_connection import ModbusError, ModbusExceptionError

from homeassistant.components.binary_sensor import BinarySensorEntityDescription
from homeassistant.components.button import ButtonEntityDescription
from homeassistant.components.number import NumberEntityDescription
from homeassistant.components.select import SelectEntityDescription
from homeassistant.components.sensor import SensorEntityDescription
from homeassistant.components.switch import SwitchEntityDescription
from homeassistant.components.time import TimeEntityDescription
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity import Entity, EntityDescription
from homeassistant.helpers.entity_platform import EntityPlatform
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import slugify
from sungrow_modbus import Capability, RegisterValue, present
from sungrow_modbus.hybrid_inverter.capabilities import confirmed_on_firmware
from sungrow_modbus.hybrid_inverter.derived import (
    GRID_VERDICT_FIELDS,
    UNMEASURED_UNDER_EMS,
)
from sungrow_modbus.hybrid_inverter.device import STOOD_IN_FOR

from .const import DOMAIN
from .coordinator import (
    SungrowDataUpdateCoordinator,
    SungrowRuntimeData,
    SungrowStringInverterCoordinator,
    SungrowSubDeviceCoordinator,
)
from .write_owner import (
    async_owner_wrote,
    refuse_while_cluster_tested,
    refuse_while_test_writes,
    written,
)


class EnglishEntityId(Entity):
    """Build the entity id from the English name, in every language.

    Home Assistant builds a new entity's id from its name in the system's
    language (German among them, `homeassistant.generated.languages`), so a
    German system would get German ids. One id has to mean the same entity
    in every house, in the docs and in support (`doc/architecture.md`), so
    the id comes from `en.json` and only the displayed name is translated.

    It is returned as `suggested_object_id`, which Home Assistant stores as
    `object_id_base`: the device name still goes in front and the owner's id
    settings still apply. Legacy ids are untouched; they are claimed in the
    registry before the platforms add anything (`migration.py`).
    """

    @property
    def suggested_object_id(self) -> str | None:
        """Return the English name the entity id is built from."""
        if self.translation_key is not None and self.platform_data is not None:
            platform = self.platform_data
            english = platform.default_language_platform_translations.get(
                f"component.{platform.platform_name}.entity.{platform.domain}"
                f".{self.translation_key}.name"
            )
            if english is not None:
                return english.format(**(self.translation_placeholders or {}))
        return super().suggested_object_id


@dataclass(frozen=True, kw_only=True)
class SungrowEntityDescription(EntityDescription):
    """Describe a Sungrow entity."""

    component: str
    """Attribute name of the component on SungrowInverter, for example readings."""

    field: str
    """Attribute name of the field on that component."""

    requires: Capability | None = None
    """A capability this entity needs, or None if every device has it.

    An entity is not created at all when its capability is absent, rather
    than created and left permanently unavailable. That is the difference
    between an integration that fits the hardware and the pile of dead
    entities the YAML package's `doc/cleanup_entities.md` exists to help
    people delete.
    """

    replaced_by: Capability | None = None
    """A capability under which another entity shows this value, or None.

    A read-only sensor of a register that becomes a `number` on confirmed
    firmware: there the number shows the value, and one entity per register
    is the rule outside the YAML package's own duplicates (`legacy_only`).
    """

    withheld_by: Capability | None = None
    """A capability under which this control is not offered, or None.

    For a control every device has, so there is no confirmed write to withhold
    in the library (`capabilities.WITHHELD_FROM`). The sensor that shows the
    value there instead names the same capability in `shown_under`.
    """

    shown_under: Capability | None = None
    """A capability that creates this `legacy_only` sensor without legacy ids.

    The counterpart of `withheld_by`: where the control is not offered, the
    sensor of its register is the only place the value shows.
    """

    depends_on: tuple[str, ...] = ()
    """Register fields a derived value reads.

    A derived value is computed on read, so it is never stale in itself — but
    something has to decide when Home Assistant writes the new state. That is
    the **fastest** tier among these fields: attached to a slower one, the
    derived entity would visibly lag the raw sensors it is computed from,
    which is the one thing the template sensors it replaces never did.

    It also decides availability: a derived value is unavailable when any
    component it reads is.
    """

    legacy_name: str | None = None
    """The name the YAML package used for this entity.

    `migration.legacy_entity_id` slugifies it, with the inverter slot's
    suffix, into the entity_id the YAML package produced -- the way Home
    Assistant derived that id in the first place -- and the migration claims
    that id in the registry before the platforms run. The entity's own name
    stays its translation either way.
    """

    legacy_unique_id: str | None = None
    """The `unique_id` the YAML package registered this entity under.

    This, with `legacy_platform`, is what actually identifies a YAML entity.
    The entity_id cannot: most carry nothing Sungrow-specific —
    `sensor.battery_level`, `sensor.grid_frequency`, `binary_sensor.
    battery_charging` — and matching on those would mistake another
    integration's entity for one of ours, then delete its registry entry to
    take the id.
    """

    legacy_platform: str | None = None
    """Which platform registered it: `modbus`, `template` or `filter`."""

    legacy_only: bool = False
    """Create this only when the entry keeps the YAML package's entity ids.

    These entities are a second copy of something the user already has -- a
    `number` of the same name, a raw code whose decoded counterpart exists,
    or the sign of another sensor -- and they are here because the YAML
    package had them, not because anybody wants them. Legacy mode has to
    create them or history keyed to `sensor.battery_max_soc` stops; modern
    mode is the clean cut, and does not. `scripts/generate/tables/naming.py`
    holds the list and the reasoning.
    """


def state_key(text: str) -> str:
    """Return the state a word of the library's tables is, for translation.

    Without a remark in brackets, which is about the table and not the state:
    `on (V1.0.2's code)` is `on`.
    """
    return slugify(text.partition(" (")[0])


def states_of(table: Mapping[int, str]) -> dict[str, str]:
    """Return a table's states by key, each with its label in English."""
    words = (text.partition(" (")[0] for text in table.values())
    return {state_key(word): word[:1].upper() + word[1:] for word in words}


@dataclass(frozen=True, kw_only=True)
class SungrowSensorDescription(SungrowEntityDescription, SensorEntityDescription):
    """Describe a Sungrow sensor."""

    flags: bool = False
    """The field is one of Appendix 4's fault or alarm words.

    Reported as the number of named flags set, with the flags themselves in
    an `active` attribute: two hundred bits as entities would bury the list,
    and the raw U32 means nothing to anybody reading it.
    """

    history: bool = False
    """The field is one of `Derived`'s energy history totals.

    Reported as this month's or this year's total, with the months or years
    behind it in a `history` attribute from `Derived.history`: twenty-seven
    registers per quantity as entities would be a page of numbers that
    mostly never change.
    """

    integrated: bool = False
    """Report the running time integral of this power field, in kWh.

    For the MPP trackers, which no register counts energy for: the sum of
    voltage times current over every poll, restored across restarts --
    see `sungrow_modbus.energy_integral`.
    """

    signed_integral: bool = False
    """Integrate readings below zero too, reporting the sum's highest value.

    For a power by energy balance, whose single readings swing either side
    of the true value: clamping them at zero would bias the total upwards
    (`EnergyIntegral`, `signed`). Only with `integrated`.
    """

    resets_daily: bool = False
    """Report `last_reset`: a `total` that starts again with the inverter's day.

    The moment is read off the daily counters in `depends_on` -- see
    `sungrow_modbus.hybrid_inverter.daily_cycle`.
    """

    states: Mapping[str, str] | None = None
    """What a coded value can say: the state's key, and its English label.

    From `states_of` the library's table, so that a German installation reads
    German. Set with `options`, which are the keys.
    """

    smoothed_over: float | None = None
    """Report a moving average over this many seconds, not the raw reading.

    Home Assistant's `time_simple_moving_average`, which is what the YAML
    package's one `filter` entity asks for. Weighted by how long each value
    held rather than by how many samples arrived, so an inverter answering
    irregularly does not skew it -- see `sungrow_modbus.hybrid_inverter.smoothing`.
    """


@dataclass(frozen=True, kw_only=True)
class SungrowExternalSensorDescription(SungrowSensorDescription):
    """Describe a Sungrow reading corrected for a generator it cannot see.

    `component` and `field` name the Sungrow value as they do everywhere
    else, so the uncorrected reading comes from `native_value_source`
    unchanged; the entity adds the foreign production to it. `depends_on`
    then places the entity on the tier that reads that value, which matters
    here: the corrected load must not visibly lag `sensor.load_power`, the
    number it exists to replace on a dashboard.
    """


@dataclass(frozen=True, kw_only=True)
class SungrowNumberDescription(SungrowEntityDescription, NumberEntityDescription):
    """Describe a Sungrow setting the user can change.

    The same register is read and written, so there is no separate state to
    keep in step — which is the whole reason the YAML package needed a
    `template number` plus a `modbus.write_register` action plus a
    `homeassistant.update_entity` call to see the result.
    """

    minimum_field: str | None = None
    """Read the lower bound from this register rather than the static one."""

    maximum_field: str | None = None
    """Read the upper bound from this register rather than the static one."""

    maximum_from_battery: bool = False
    """Cap at whichever is lower: the inverter's BDC rating or the pack's."""


@dataclass(frozen=True, kw_only=True)
class SungrowSwitchDescription(SungrowEntityDescription, SwitchEntityDescription):
    """Describe a Sungrow mode flag.

    The two codes travel with the description rather than being assumed. Most
    switches are on at 0xAA and off at 0x55, and 13017's forced startup is the
    other way round (`scripts/generate/tables/writes.py`), which is the bug an
    assumed pair would have been.
    """

    on_value: int
    off_value: int
    #: Words read as on that are never written: a factory value outside the
    #: two codes, such as 13017's 0, which the inverter refuses to take.
    also_on: tuple[int, ...] = ()
    #: The minute register of a window whose end this switch sets, where the
    #: switch writes a *time* rather than a mode code. A discharge window
    #: ends at hour 24, which is the end of the day and which a Home
    #: Assistant `time` entity cannot hold (00:00 to 23:59), so the end
    #: carries this switch beside its `time`: on writes 24:00, off writes
    #: 23:59 and hands the end back to the time entity to set properly.
    minute_field: str | None = None
    #: The minutes written with `on_value` and `off_value` on such a switch.
    on_minute: int = 0
    off_minute: int = 0
    #: Seconds after this switch writes off for which a read of `on_value` is
    #: taken for the register catching up rather than for the state: 33540
    #: reads on for about 10 s after it took an off. 0 believes every read.
    hold_off_seconds: float = 0.0


@dataclass(frozen=True, kw_only=True)
class SungrowButtonDescription(SungrowEntityDescription, ButtonEntityDescription):
    """Describe a Sungrow command: a press writes `press_value`, once."""

    press_value: int


@dataclass(frozen=True, kw_only=True)
class SungrowSelectDescription(SungrowEntityDescription, SelectEntityDescription):
    """Describe a Sungrow enumeration the user can change.

    The mapping goes both ways and is one table, so the label shown and the
    value written cannot disagree — which two separate maps, one for reading
    and one for writing, eventually would.
    """

    values: dict[str, int]
    """Option key to the value that goes in the register."""


@dataclass(frozen=True, kw_only=True)
class SungrowTimeDescription(SungrowEntityDescription, TimeEntityDescription):
    """Describe a time of day the inverter holds as an hour and a minute.

    `field` is the hour register and `minute_field` the minute beside it, in
    the same component, so one poll reads both.
    """

    minute_field: str


@dataclass(frozen=True, kw_only=True)
class SungrowBinarySensorDescription(
    SungrowEntityDescription, BinarySensorEntityDescription
):
    """Describe a Sungrow binary sensor."""

    delay_on: float | None = None
    """Seconds the bit must stay set before this reports on.

    The YAML package pairs each power-flow bit with a `(delay)` twin so a
    dashboard card does not flicker every time the house crosses between
    importing and exporting. Going off is immediate, which is what
    `delay_on` means and why these are useful.
    """


def as_reading(value: object) -> float | int | str | None:
    """Return a value a sensor can show, or None where there is nothing to show.

    Written once because the `bool` line is the kind of thing that looks like
    belt and braces and is not: **`isinstance(True, int)` is `True` in
    Python**, so without it a boolean would pass the numeric test and reach
    Home Assistant as a sensor reading of 1. Registers this project decodes as
    flags belong on `binary_sensor`, and one arriving here means a description
    is on the wrong platform -- so None is the honest answer rather than a
    number nobody asked for.

    None also covers "the block did not answer", which `present()` in the
    library has already mapped from the specification's sentinels.
    """
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float, str)):
        return value
    return None


def as_state(
    description: SungrowSensorDescription, value: object
) -> float | int | str | None:
    """Return a value as a sensor's state: a coded one as its key (`state_key`)."""
    reading = as_reading(value)
    if description.states is None or not isinstance(reading, str):
        return reading
    return state_key(reading)


def write_failed(entity_id: str, error: object) -> HomeAssistantError:
    """Return the error a control raises when its write did not happen."""
    return HomeAssistantError(
        translation_domain=DOMAIN,
        translation_key="write_failed",
        translation_placeholders={"entity_id": entity_id, "error": str(error)},
    )


#: A value decided when its write's turn has come, None for no write after all
#: (`WritingEntity._async_write`).
Later = Callable[[], float | None]

#: One write of an owner's, asked for when its turn has come: the write, and
#: the words it sends by protocol address (`WritingEntity._async_send`).
Step = Callable[[], tuple[Awaitable[None], Sequence[tuple[int, int | None]]] | None]


class WritingEntity(EnglishEntityId):
    """What a control does with its field: write it, record it, read it back.

    For a control of the entry's own inverter, hybrid or SG.
    """

    entity_description: SungrowEntityDescription
    coordinator: Any
    _runtime_data: SungrowRuntimeData

    def _refuse_while_held(self) -> None:
        """Raise while a capability test holds this entry's controls.

        Or another cluster member's (`write_owner`). Asked before anything is
        sent, and again right before each write: a write may wait on reads of
        its own, and a run that took the hold meanwhile would get the owner's
        write inside its snapshot and restore, which undoes it.
        """
        refuse_while_test_writes(self._runtime_data, self.entity_id)
        refuse_while_cluster_tested(
            self.hass, self.coordinator.config_entry, self.entity_id
        )

    async def _async_send(self, component: str, *steps: Step) -> None:
        """Send an owner's writes in order, record them, then read back.

        Each step is asked for its write only when its turn has come, after
        the refusals, so it can still decide on what the write before it did.
        It returns the write and the words it sends, by protocol address, or
        None where there is nothing to send after all.

        The refresh is not optimism about the write having worked — it is how
        the user finds out that it did. An inverter can clamp a value to
        something it prefers, and showing what was asked for rather than what
        was accepted is how the YAML package's own readback automations came
        to exist. Where a later write fails, or is refused, the read back
        shows what the earlier ones left: nothing is retried or undone.

        What went through is the owner's, even if the rest did not: a
        leftover snapshot must not write it back. So is the write whose
        answer was lost, which may have landed; a refusal has not.
        """
        done: list[tuple[int, int | None]] = []
        sent = False
        try:
            for step in steps:
                self._refuse_while_held()
                if (made := step()) is None:
                    continue
                send, words = made
                try:
                    await send
                except ModbusExceptionError as err:
                    raise write_failed(self.entity_id, err) from err
                except ModbusError as err:
                    sent = True
                    done.extend(words)
                    raise write_failed(self.entity_id, err) from err
                sent = True
                done.extend(words)
        finally:
            if done:
                await async_owner_wrote(
                    self.hass, self.coordinator.config_entry, component, done
                )
            if sent:
                await self.async_refresh_after_write()

    async def _async_write(self, *writes: tuple[str, float | Later]) -> None:
        """Write fields of this entity's component in order, then read back.

        A value may be a function, asked for the value when its write's turn
        has come. Refused, before anything is sent and before each write,
        while a capability test holds the controls (`_async_send`).
        """
        self._refuse_while_held()
        name = self.entity_description.component
        component = self.coordinator.device.component(name)

        def step(field: str, value: float | Later) -> Step:
            def send() -> (
                tuple[Awaitable[None], Sequence[tuple[int, int | None]]] | None
            ):
                now = value() if callable(value) else value
                if now is None:
                    return None
                return component.write(field, now), written(component, [(field, now)])

            return send

        await self._async_send(name, *(step(field, value) for field, value in writes))

    async def _async_read_before_write(self) -> None:
        """Read this entity's block now, for a write that depends on it.

        The last poll may be a minute old, and the app or the inverter may
        have changed the block since. A lost read leaves what was polled.
        Refused where the write would be, before anything is sent.
        """
        self._refuse_while_held()
        component = self.coordinator.device.component(self.entity_description.component)
        with suppress(ModbusError):
            await component.async_update()

    async def async_refresh_after_write(self) -> None:
        """Read the coordinator's registers back at once, past the debouncer.

        `async_refresh`, not `async_request_refresh`. The latter goes through
        the coordinator's debouncer, which has a **10 second cooldown** -- so
        a second change inside that window is written to the register and
        never read back, and the interface shows the previous value for up to
        ten seconds. That is precisely the bug the YAML package's
        `homeassistant.update_entity` calls existed to work around, and
        debouncing here would bring it back.

        The debouncer is there to coalesce storms of *automatic* refresh
        requests. An explicit user action is not a storm.
        """
        await self.coordinator.async_refresh()


#: The attribute of a control unlocked by this inverter's own capability
#: test: the time of the run that watched it work.
CONFIRMED_HERE = "confirmed_on_this_inverter"


class SungrowEntity(WritingEntity, CoordinatorEntity[SungrowDataUpdateCoordinator]):
    """Base entity backed by one field of one component."""

    _attr_has_entity_name = True
    coordinator: SungrowDataUpdateCoordinator
    entity_description: SungrowEntityDescription

    def __init__(
        self,
        runtime_data: SungrowRuntimeData,
        entity_description: SungrowEntityDescription,
    ) -> None:
        """Initialize the entity."""
        # A derived value has no component of its own, so it is written by
        # the fastest tier it reads — otherwise it would visibly lag the raw
        # sensors it is computed from.
        if entity_description.depends_on:
            polled = runtime_data.fastest_component(entity_description.depends_on)
        else:
            polled = entity_description.component
        super().__init__(runtime_data.coordinator_for(polled))
        self._runtime_data = runtime_data
        self.entity_description = entity_description
        serial = self.coordinator.device.serial_number
        assert serial is not None
        self._attr_unique_id = f"{serial}_{entity_description.key}"
        self._attr_device_info = self.coordinator.device_info
        # A control this inverter's own capability test unlocked says so, and
        # when: no release has it for this firmware, and a bug report should
        # show that it came from here.
        requires = entity_description.requires
        if (
            requires is not None
            and requires
            in getattr(self.coordinator.device, "confirmed_here", frozenset())
            and requires not in confirmed_on_firmware(runtime_data.firmware)
        ):
            watched = runtime_data.diagnosis.watched_here()
            self._attr_extra_state_attributes = {CONFIRMED_HERE: watched.get(requires)}

    @callback
    def add_to_platform_start(
        self,
        hass: HomeAssistant,
        platform: EntityPlatform,
        parallel_updates: asyncio.Semaphore | None,
    ) -> None:
        """Suggest the YAML package's id, where this entity adopted one.

        Home Assistant reads a preset `entity_id` as the integration's
        suggestion, and gives it back wherever it offers automatic ids
        (`migration.async_adopted_ids`).
        """
        super().add_to_platform_start(hass, platform, parallel_updates)
        adopted = self._runtime_data.adopted_ids.get(
            (platform.domain, self.entity_description.key)
        )
        if adopted is not None:
            self.entity_id = adopted

    @property
    def native_value_source(self) -> RegisterValue:
        """Return the decoded field value, or None if it was never read."""
        device = self.coordinator.device
        if self.entity_description.field in STOOD_IN_FOR:
            return device.shown(self.entity_description.field)
        component = (
            device.derived
            if self.entity_description.component == "derived"
            else device.component(self.entity_description.component)
        )
        return present(getattr(component, self.entity_description.field))

    @callback
    def async_entity_id_changed(self, old_entity_id: str) -> None:
        """Take a new entity id in place; nothing here is keyed on the id.

        Defining it opts this class's add hook out of Home Assistant's
        remove-and-re-add on a rename (2026.11 to 2027.11).
        """
        super().async_entity_id_changed(old_entity_id)

    async def async_added_to_hass(self) -> None:
        """Also follow the tiers that decide whether the grid is measured.

        The verdict reads 13050, the load, the meter and the export, polled
        on three tiers; an entity it can take away hears each, or it would
        keep a stale verdict until its own tier's data changed.
        """
        await super().async_added_to_hass()
        if self.entity_description.field not in UNMEASURED_UNDER_EMS:
            return
        coordinators = self._runtime_data.coordinators
        for component in {
            self._runtime_data.component_of(field) for field in GRID_VERDICT_FIELDS
        }:
            coordinator = coordinators.get(component)
            if coordinator is not None and coordinator is not self.coordinator:
                self.async_on_remove(
                    coordinator.async_add_listener(self._handle_coordinator_update)
                )

    @property
    def available(self) -> bool:
        """Whether every component this entity reads is answering.

        A component a busy dongle or a reset session put off for a poll or two
        keeps its last value and its entities (`TransitionLog`,
        `UNSETTLED_POLLS`). The grid
        and the load are unavailable, not 0 W, while an energy manager whose
        meter is elsewhere drives the inverter (`Derived.grid_unmeasured`).
        """
        if not super().available:
            return False
        if self.entity_description.field in UNMEASURED_UNDER_EMS:
            derived = getattr(self.coordinator.device, "derived", None)
            if derived is not None and derived.grid_unmeasured:
                return False
        return all(
            self._runtime_data.coordinator_for(component).answering(component)
            for component in self._sources
        )

    @property
    def read_this_poll(self) -> bool:
        """Whether every component this entity reads answered its last poll.

        Stricter than `available`, which keeps a value through a busy
        dongle's few refusals: for what must not count a kept value twice.
        """
        return all(
            self._runtime_data.coordinator_for(component).just_read(component)
            for component in self._sources
        )

    @property
    def _sources(self) -> set[str]:
        """Components this entity's value depends on."""
        description = self.entity_description
        if not description.depends_on:
            return {description.component}
        return {
            self._runtime_data.component_of(field) for field in description.depends_on
        }


class SungrowDeviceEntity(
    EnglishEntityId, CoordinatorEntity[SungrowSubDeviceCoordinator]
):
    """Base for a value some device other than the inverter reports.

    Shared by the SBR pack and the wallbox, because their needs are the same
    and neither is the inverter's: one coordinator rather than four, so no
    tier to choose and no `depends_on`; a device of their own; and a value
    that may come from a property rather than a register, which is how a
    packed position word becomes a module and a cell, and how a status code
    becomes a word.

    The unique id is `{inverter serial}_{key}`, the shape the inverter's own
    entities use (`SungrowSubDeviceCoordinator.inverter_serial`). An SBR
    reports no serial at all -- the whole 10740-10789 band was read and there
    is none in it -- and a wallbox's own (input registers 21201-21206) is shown
    on its device page but keys nothing, except on a wallbox entry of its own,
    which has no inverter serial to use.

    No extra prefix on top of the key: every key already begins with
    `battery_` or `wallbox_`, so a prefix would only double it. What keeps
    these ids apart from the inverter's own `battery_charging` is that the
    keys are unique across the whole integration, asserted per device. A
    further battery stack's carry its number (`battery_2_`).
    """

    _attr_has_entity_name = True
    entity_description: SungrowEntityDescription

    def __init__(
        self,
        coordinator: SungrowSubDeviceCoordinator,
        entity_description: SungrowEntityDescription,
    ) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        self.entity_description = entity_description
        self._attr_unique_id = coordinator.entity_unique_id(entity_description.key)
        self._attr_device_info = coordinator.device_info

    @property
    def native_value_source(self) -> object:
        """Return the value, whether it is a register or a decoded property."""
        return self.coordinator.device.field(self.entity_description.field)

    @property
    def available(self) -> bool:
        """Whether the block this entity reads is answering (`TransitionLog`).

        Per component, because these devices' blocks fail independently: a
        WiNet-S can refuse an SBR's cell block while its pack block answers,
        and a wallbox's slow components are only read every thirtieth poll.
        Without this, one refused block would take every entity on the device
        unavailable, which is a report that is wrong rather than incomplete.
        """
        if not super().available:
            return False
        return self.coordinator.answering(self.entity_description.component)


class SungrowStringInverterEntity(
    EnglishEntityId, CoordinatorEntity[SungrowStringInverterCoordinator]
):
    """Base for a value read off an SG.

    Its own small base rather than `SungrowEntity`, which is built on the
    hybrid's map: capabilities and derived values. The unique id is
    `{serial}_{key}`, the inverter's own shape, and every key starts `sg_`.
    """

    _attr_has_entity_name = True
    entity_description: SungrowEntityDescription

    def __init__(
        self,
        coordinator: SungrowStringInverterCoordinator,
        entity_description: SungrowEntityDescription,
    ) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        self.entity_description = entity_description
        serial = coordinator.device.serial_number
        assert serial is not None
        self._attr_unique_id = f"{serial}_{entity_description.key}"
        self._attr_device_info = coordinator.device_info

    @property
    def available(self) -> bool:
        """Whether the block this entity reads is answering (`TransitionLog`)."""
        if not super().available:
            return False
        return self.coordinator.answering(self.entity_description.component)


class SungrowBatteryEntity(SungrowDeviceEntity):
    """Base entity for a value the SBR pack reports about itself.

    Everything is inherited from `SungrowDeviceEntity`, which the wallbox
    shares. Kept as a name of its own because the platforms read better for
    it and because a pack has one thing worth saying that a wallbox does not:
    its two blocks are the case `available` was written for, a WiNet-S
    refusing the cell block while the pack block answers with identical
    values.
    """
