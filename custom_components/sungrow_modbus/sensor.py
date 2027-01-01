"""Sensor platform for the Sungrow Modbus integration."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from homeassistant.components.sensor import (
    DOMAIN as SENSOR_DOMAIN,
    RestoreSensor,
    SensorDeviceClass,
    SensorEntity,
)
from homeassistant.const import CONF_HOST, CONF_PORT, EntityCategory
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import ExtraStoredData, RestoreEntity
from homeassistant.util import dt as dt_util, slugify
from sungrow_modbus.capability_test import ledger
from sungrow_modbus.energy_integral import EnergyIntegral
from sungrow_modbus.hybrid_inverter.daily_cycle import DailyCycle
from sungrow_modbus.hybrid_inverter.faults import active
from sungrow_modbus.hybrid_inverter.smoothing import TimeWeightedAverage
from sungrow_modbus.model import present

from .battery_descriptions import (
    CELL_DESCRIPTIONS,
    MODULE_DESCRIPTIONS,
    PACK_DESCRIPTIONS,
)
from .cluster import CHANNEL_2_POWER
from .const import CONF_KIND, DOMAIN, KIND_SITE
from .coordinator import SungrowConfigEntry, SungrowRuntimeData, diagnostics_only
from .derived_descriptions import DERIVED_SENSORS
from .diagnosis_entities import (
    CapabilityTestCountSensor,
    CapabilityTestStatusSensor,
    DiagnosisFollowsSensor,
    DiagnosisNextStartSensor,
    DiagnosisProgressSensor,
    DiagnosisResultSensor,
    DiagnosisStepSensor,
    DiagnosisTestRunsSensor,
    DocumentedTestRunsSensor,
    DocumentedTestStatusSensor,
)
from .energybridge_descriptions import CHANNEL_2_DESCRIPTIONS, ENERGYBRIDGE_DESCRIPTIONS
from .entity import (
    EnglishEntityId,
    SungrowBatteryEntity,
    SungrowDeviceEntity,
    SungrowEntity,
    SungrowExternalSensorDescription,
    SungrowSensorDescription,
    SungrowStringInverterEntity,
    as_reading,
    as_state,
)
from .external import CHANNEL_2_SOURCE, combined, external_power
from .external_descriptions import EXTERNAL_SENSORS
from .history_descriptions import HISTORY_DESCRIPTIONS, YEAR_OF
from .ihomemanager_descriptions import IHOMEMANAGER_DESCRIPTIONS
from .inverter_clock import clock_sensors
from .micro_inverter_descriptions import MICRO_INVERTER_DESCRIPTIONS
from .own_device import OwnDeviceSensor
from .route import ROUTE_TEXTS, address
from .sensor_descriptions import SENSOR_DESCRIPTIONS
from .site import NotReporting, Site
from .site_descriptions import SITE_COUNT, SITE_SENSORS, SungrowSiteSensorDescription
from .string_inverter_descriptions import POWER_LIMIT, STRING_INVERTER_DESCRIPTIONS
from .wallbox_descriptions import WALLBOX_DESCRIPTIONS

# The coordinator does the polling; entities never talk to the inverter.
PARALLEL_UPDATES = 0


def _add_documented_test(
    entry: SungrowConfigEntry,
    runtime_data: SungrowRuntimeData,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add auto repeat's sensors for a device whose own test is a documented table.

    An SG and an iHomeManager: *next attempt*, the kept runs and the status
    line, read from that table's ledger. A Logger has no table yet, so none.
    """
    from . import documented_capability_test as documented

    if documented.kind_of(entry) is None:
        return
    async_add_entities(
        [
            DiagnosisFollowsSensor(runtime_data),
            DiagnosisNextStartSensor(runtime_data),
            DocumentedTestRunsSensor(runtime_data),
            DocumentedTestStatusSensor(runtime_data),
        ]
    )


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SungrowConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Sungrow sensors."""
    if entry.data.get(CONF_KIND) == KIND_SITE:
        _async_setup_site(hass, entry, async_add_entities)
        return

    runtime_data = entry.runtime_data

    # An iHomeManager, Logger or microinverter entry: its diagnosis, and all but
    # a Logger's readings. An entity only for a field the device served on the
    # first poll, because nothing ever removes an entity once made.
    if runtime_data.is_device_only:
        async_add_entities(_diagnosis_sensors(runtime_data))
        _add_documented_test(entry, runtime_data, async_add_entities)
        prefix, _info = runtime_data.device
        for polled, descriptions in (
            (runtime_data.ihomemanager, IHOMEMANAGER_DESCRIPTIONS),
            (runtime_data.micro_inverter, MICRO_INVERTER_DESCRIPTIONS),
        ):
            async_add_entities(
                OwnDeviceSensor(polled[description.component], description, prefix)
                for description in descriptions
                if description.component in polled
                and polled[description.component].device.serves(description.field)
            )
        return

    # A wallbox entry has the wallbox's readings, its diagnosis and its
    # capability test: no inverter to say how it is reached.
    if runtime_data.is_wallbox_only:
        assert runtime_data.wallbox is not None
        async_add_entities(
            SungrowDeviceSensor(runtime_data.wallbox, description)
            for description in WALLBOX_DESCRIPTIONS
        )
        # And the diagnosis's sensors, the capability test's beside them.
        async_add_entities(
            [
                *_diagnosis_sensors(runtime_data),
                DiagnosisFollowsSensor(runtime_data),
                DiagnosisNextStartSensor(runtime_data),
                CapabilityTestStatusSensor(runtime_data),
                *(
                    CapabilityTestCountSensor(runtime_data, bucket)
                    for bucket in ledger.BUCKETS
                ),
            ]
        )
        return

    # Every entry, whatever its mode or kind: how this endpoint is reached.
    async_add_entities([SungrowConnectionSensor(entry)])

    # The diagnosis's own sensors, on every inverter entry whatever its mode,
    # so the integration's one way of measuring what a device answers is on
    # the entry its owner already has. They are diagnostic-category entities:
    # Home Assistant files them under *Diagnostic* on the device page, below
    # what the owner came for.
    async_add_entities(_diagnosis_sensors(runtime_data))
    if runtime_data.is_string_inverter:
        _add_documented_test(entry, runtime_data, async_add_entities)
    else:
        # These count a hybrid's capability test ledger. An SG's own test
        # (`documented_capability_test.py`) keeps its runs in a ledger of its
        # own, which `_add_documented_test` reads instead.
        async_add_entities(
            [
                DiagnosisFollowsSensor(runtime_data),
                DiagnosisNextStartSensor(runtime_data),
                DiagnosisTestRunsSensor(runtime_data),
                CapabilityTestStatusSensor(runtime_data),
                *(
                    CapabilityTestCountSensor(runtime_data, bucket)
                    for bucket in ledger.BUCKETS
                ),
            ]
        )

    # A diagnostics-only entry is the diagnosis and nothing else. The mode is
    # not offered to a new entry; the ones that have it load like this.
    if diagnostics_only(entry):
        return

    # The inverter's clock and its offset, whichever kind it is.
    async_add_entities(clock_sensors(runtime_data))

    # An SG: its own map, and nothing else on this entry. An entity only for
    # a field the machine serves, because tracker and phase counts differ by
    # model and nothing ever removes an entity once made.
    if runtime_data.is_string_inverter:
        async_add_entities(
            (
                SungrowStringInverterEnergySensor
                if description.integrated
                else SungrowStringInverterSensor
            )(runtime_data.string_inverter[description.component], description)
            for description in STRING_INVERTER_DESCRIPTIONS
            if description.component in runtime_data.string_inverter
            # The number shows it where the limit is a control.
            and not (
                description.key == POWER_LIMIT.key and runtime_data.limits_sg_power
            )
            and runtime_data.inverter_coordinator.device.serves(description.field)
        )
        return

    async_add_entities(
        _sensor_class(description)(runtime_data, description)
        for description in (*SENSOR_DESCRIPTIONS, *DERIVED_SENSORS)
        if runtime_data.serves(description)
    )
    async_add_entities(
        SungrowSensor(runtime_data, description)
        for description in HISTORY_DESCRIPTIONS
        if runtime_data.serves(description)
        and _year_holds_something(hass, runtime_data, description)
    )

    # The corrections, when the owner has said another inverter shares the
    # supply. Gated on an option rather than on a capability -- nothing the
    # inverter answers reveals a generator it cannot see, which is the whole
    # problem -- so it asks the runtime data (`external_sources`), not the
    # hardware.
    async_add_entities(
        SungrowExternalSensor(runtime_data, description)
        for description in EXTERNAL_SENSORS
        if runtime_data.serves(description) and runtime_data.corrects
    )

    # The pack's own entities, when this endpoint reaches one. Two gates
    # rather than one, because the pack's two blocks fail separately: a
    # WiNet-S can forward the summary and refuse the cell detail, and at
    # another house a different dongle firmware answered the cell block with
    # **zeros** -- which decode to values, so a successful read is not
    # evidence and a non-zero reading is what is required. Nothing ever
    # removes an entity, so ten of them reporting 0 V and module 0 forever
    # would have no recovery at all.
    for battery in (runtime_data.battery, *runtime_data.further_packs):
        if battery is None:
            continue
        descriptions = PACK_DESCRIPTIONS
        if battery.created_cells:
            descriptions += CELL_DESCRIPTIONS
        for module in battery.created_modules:
            descriptions += MODULE_DESCRIPTIONS[module]
        async_add_entities(
            SungrowBatterySensor(battery, description) for description in descriptions
        )

    # The wallbox, when one answered behind this endpoint. One gate, unlike
    # the battery's two: a wallbox either answers or it does not, and a block
    # one refuses is its entities' availability (`SungrowDeviceEntity`), not
    # a reason to make none. The `_raw` codes and register 21313 have no
    # descriptions, so there is nothing to filter out here.
    wallbox = runtime_data.wallbox
    if wallbox is not None:
        async_add_entities(
            SungrowDeviceSensor(wallbox, description)
            for description in WALLBOX_DESCRIPTIONS
        )

    # The EnergyBridge at unit 3, when one answered; its second channel only
    # where that channel had counted something (`energybridge_channel_2`).
    energybridge = runtime_data.energybridge
    if energybridge is not None:
        descriptions = ENERGYBRIDGE_DESCRIPTIONS
        if runtime_data.energybridge_channel_2:
            descriptions += CHANNEL_2_DESCRIPTIONS
        async_add_entities(
            SungrowDeviceSensor(energybridge, description)
            for description in descriptions
        )


def _diagnosis_sensors(runtime_data: SungrowRuntimeData) -> list[SensorEntity]:
    """Return the diagnosis's progress, step and result sensors."""
    return [
        DiagnosisProgressSensor(runtime_data),
        DiagnosisStepSensor(runtime_data),
        DiagnosisResultSensor(runtime_data),
    ]


def _year_holds_something(
    hass: HomeAssistant,
    runtime_data: SungrowRuntimeData,
    description: SungrowSensorDescription,
) -> bool:
    """Whether a yearly total is worth an entity; a month always is.

    A year at 0 kWh is before the installation or still to come, and nothing
    ever removes an entity once made. The inverter's own year counts from its
    first day, and one that has an entity keeps it through a failed read.
    """
    year = YEAR_OF.get(description.key)
    if year is None:
        return True
    device = runtime_data.inverter_coordinator.device
    if device.field("system_clock_year") == year or (
        device.field(description.field) or 0
    ):
        return True
    unique_id = f"{device.serial_number}_{description.key}"
    registry = er.async_get(hass)
    return registry.async_get_entity_id(SENSOR_DOMAIN, DOMAIN, unique_id) is not None


class SungrowConnectionSensor(EnglishEntityId, SensorEntity):
    """How this endpoint is reached: directly, or through a module.

    Measured once at setup by register 6100 (`route.py`), so it changes only
    with a reload. Unknown where 6100 neither answered nor refused. WiFi
    against cable behind a WiNet-S no register says, so it is not a state.
    """

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_translation_key = "connection"

    def __init__(self, entry: SungrowConfigEntry) -> None:
        """Take what setup measured from the inverter's coordinator."""
        coordinator = entry.runtime_data.inverter_coordinator
        serial = coordinator.device.serial_number
        assert serial is not None
        self._attr_unique_id = f"{serial}_connection"
        self._attr_options = list(ROUTE_TEXTS)
        self._attr_device_info = coordinator.device_info
        self._attr_native_value = coordinator.route
        self._attr_extra_state_attributes: dict[str, Any] = {
            "address": address(entry),
            CONF_HOST: entry.data.get(CONF_HOST),
            CONF_PORT: entry.data.get(CONF_PORT),
            "web_interface": coordinator.web_interface,
        }


def _sensor_class(
    description: SungrowSensorDescription,
) -> type[SungrowSensor | SungrowFlagsSensor | SungrowEnergySensor]:
    """Return the entity class an inverter sensor description asks for."""
    if description.key == "sungrow_inverter_state":
        return SungrowRunningStateSensor
    if description.flags:
        return SungrowFlagsSensor
    if description.history:
        return SungrowHistorySensor
    if description.integrated:
        return SungrowEnergySensor
    if description.resets_daily:
        return SungrowDailyTotalSensor
    return SungrowSensor


#: The shortest gap an energy integral bridges, in seconds, however fast the
#: polling: two or three missed polls at the default tiers.
_MIN_GAP = 60.0


class _IntegratesPower(RestoreSensor):
    """A power reading's running integral, in kWh, kept across restarts.

    Shared by the hybrid's and the SG's tracker energy. Sampled on every
    update of the coordinator that reads the power, never between them; the
    arithmetic, and what it does across a gap, is
    `sungrow_modbus.energy_integral`.

    A gap is longer than three polls of that coordinator, or a minute,
    whichever is longer: a missed poll or two is bridged, an hour offline is
    not. Restarting Home Assistant is always a gap, since the clock is the
    event loop's.
    """

    _integral: EnergyIntegral | None = None

    def _power(self) -> float | None:
        """Return the power to integrate now, in W, or None."""
        raise NotImplementedError

    def _update_interval(self) -> timedelta | None:
        raise NotImplementedError

    @property
    def native_value(self) -> float | None:
        """Return the total, or None until the entity has been added."""
        return None if self._integral is None else round(self._integral.total_kwh, 4)

    async def _async_start_integral(self) -> None:
        """Pick up where the last run left off, then take the first sample."""
        total = 0.0
        last = await self.async_get_last_sensor_data()
        if last is not None and isinstance(last.native_value, (int, float)):
            total = max(float(last.native_value), 0.0)
        elif last is not None and last.native_value is not None:
            try:
                total = max(float(str(last.native_value)), 0.0)
            except ValueError:
                total = 0.0
        interval = self._update_interval()
        polls = 3 * interval.total_seconds() if interval else 0.0
        self._integral = EnergyIntegral(
            total,
            max_gap=max(polls, _MIN_GAP),
            signed=getattr(self.entity_description, "signed_integral", False),
        )
        self._sample()

    @callback
    def _sample(self) -> None:
        """Feed the current power into the integral."""
        if self._integral is not None:
            self._integral.update(self.hass.loop.time(), self._power())


class SungrowEnergySensor(SungrowEntity, _IntegratesPower):
    """Energy through one of the hybrid's trackers, from its derived power."""

    entity_description: SungrowSensorDescription

    def _power(self) -> float | None:
        """Return the tracker's power, or None where this poll did not read it.

        Not `available`, which keeps a value through a busy dongle's few
        refusals: integrated again, a kept power would count twice. The
        integral bridges the gap instead.
        """
        value = as_reading(self.native_value_source) if self.read_this_poll else None
        return float(value) if isinstance(value, (int, float)) else None

    def _update_interval(self) -> timedelta | None:
        return self.coordinator.update_interval

    @callback
    def async_entity_id_changed(self, old_entity_id: str) -> None:
        """Take a new entity id in place; nothing here is keyed on the id.

        Defining it opts this class's add hook out of Home Assistant's
        remove-and-re-add on a rename (2026.11 to 2027.11).
        """
        super().async_entity_id_changed(old_entity_id)

    async def async_added_to_hass(self) -> None:
        """Restore the total, then start sampling."""
        await super().async_added_to_hass()
        await self._async_start_integral()

    @callback
    def _handle_coordinator_update(self) -> None:
        """Add this poll to the total, then write state."""
        self._sample()
        super()._handle_coordinator_update()


class SungrowDeviceSensor(SungrowDeviceEntity, SensorEntity):
    """A sensor reading one value a wallbox or an EnergyBridge reports itself."""

    entity_description: SungrowSensorDescription

    @property
    def native_value(self) -> float | int | str | None:
        """Return the reading, or None where the block did not answer."""
        return as_state(self.entity_description, self.native_value_source)


class SungrowStringInverterSensor(SungrowStringInverterEntity, SensorEntity):
    """A sensor reading one value off an SG."""

    entity_description: SungrowSensorDescription

    @property
    def native_value(self) -> float | int | str | None:
        """Return the reading, or None where the device has none."""
        description = self.entity_description
        return as_state(description, self.coordinator.device.field(description.field))


class SungrowStringInverterEnergySensor(SungrowStringInverterEntity, _IntegratesPower):
    """Energy through one of an SG's trackers, from voltage times current."""

    entity_description: SungrowSensorDescription

    def _power(self) -> float | None:
        """Return the tracker's power, or None where this poll did not read it."""
        if not self.coordinator.just_read(self.entity_description.component):
            return None
        value = as_reading(self.coordinator.device.field(self.entity_description.field))
        return float(value) if isinstance(value, (int, float)) else None

    def _update_interval(self) -> timedelta | None:
        return self.coordinator.update_interval

    @callback
    def async_entity_id_changed(self, old_entity_id: str) -> None:
        """Take a new entity id in place; nothing here is keyed on the id.

        Defining it opts this class's add hook out of Home Assistant's
        remove-and-re-add on a rename (2026.11 to 2027.11).
        """
        super().async_entity_id_changed(old_entity_id)

    async def async_added_to_hass(self) -> None:
        """Restore the total, then start sampling."""
        await super().async_added_to_hass()
        await self._async_start_integral()

    @callback
    def _handle_coordinator_update(self) -> None:
        """Add this poll to the total, then write state."""
        self._sample()
        super()._handle_coordinator_update()


class SungrowBatterySensor(SungrowBatteryEntity, SensorEntity):
    """A sensor reading one value the pack reports about itself."""

    entity_description: SungrowSensorDescription

    @property
    def native_value(self) -> float | int | str | None:
        """Return the reading, or None where the block did not answer."""
        return as_reading(self.native_value_source)


class SungrowSensor(SungrowEntity, SensorEntity):
    """A sensor reading one field off the inverter."""

    entity_description: SungrowSensorDescription

    def __init__(
        self,
        runtime_data: SungrowRuntimeData,
        entity_description: SungrowSensorDescription,
    ) -> None:
        """Initialize the entity."""
        super().__init__(runtime_data, entity_description)
        self._average: TimeWeightedAverage | None = None
        if entity_description.smoothed_over is not None:
            self._average = TimeWeightedAverage(entity_description.smoothed_over)

    @property
    def _reading(self) -> float | int | str | None:
        """Return the decoded register value."""
        return as_reading(self.native_value_source)

    @property
    def native_value(self) -> float | int | str | None:
        """Return the reading, or its moving average where one is asked for."""
        if self._average is None:
            return self._reading
        # Asked for the average as of now, not as of the last sample: a poll
        # that was missed must not make the value drift while the source sits
        # still. Samples are collected on the coordinator update.
        return self._average.value(self.hass.loop.time())

    @callback
    def async_entity_id_changed(self, old_entity_id: str) -> None:
        """Take a new entity id in place; nothing here is keyed on the id.

        Defining it opts this class's add hook out of Home Assistant's
        remove-and-re-add on a rename (2026.11 to 2027.11).
        """
        super().async_entity_id_changed(old_entity_id)

    async def async_added_to_hass(self) -> None:
        """Take the first sample from the reading already in hand."""
        await super().async_added_to_hass()
        if self._average is not None:
            self._sample()

    @callback
    def _handle_coordinator_update(self) -> None:
        """Add this poll to the average, then write state."""
        if self._average is not None:
            self._sample()
        super()._handle_coordinator_update()

    @callback
    def _sample(self) -> None:
        """Feed the current reading into the average.

        Nothing is fed that this poll did not read. A component that fails
        a poll keeps its previous values, and through a busy dongle its entity
        stays available on them (`UNSETTLED_POLLS`), so the reading is still
        *there* -- it is just a minute old and about to be a minute older, and
        averaging it in would report a moving average of a value nobody
        measured. Home Assistant's own filter ignores an unavailable source too.

        A poll that did read it and found no value (an idle inverter's self
        consumption) is something else: it lets the average run out.
        """
        assert self._average is not None
        if not self.read_this_poll:
            return
        value = self._reading
        if isinstance(value, (int, float)):
            self._average.update(self.hass.loop.time(), float(value))
        else:
            self._average.nothing_to_read(self.hass.loop.time())


class _DailyCycleData(ExtraStoredData):
    """What a day's total keeps over a restart of Home Assistant."""

    def __init__(
        self, last_reset: datetime | None, counters: tuple[float, ...] | None
    ) -> None:
        """Initialize with the last reset seen, and the counters after it."""
        self.last_reset = last_reset
        self.counters = counters

    def as_dict(self) -> dict[str, Any]:
        """Return what is stored."""
        return {
            "last_reset": self.last_reset.isoformat() if self.last_reset else None,
            "counters": list(self.counters) if self.counters is not None else None,
        }


class SungrowDailyTotalSensor(SungrowSensor, RestoreEntity):
    """A day's balance: a `total`, so statistics need to be told it began again.

    Without `last_reset` they book the reset as minus the whole day. There is
    none until a reset has been **seen**: setting it in the middle of a day
    would count that day's energy a second time.
    """

    def __init__(
        self,
        runtime_data: SungrowRuntimeData,
        entity_description: SungrowSensorDescription,
    ) -> None:
        """Initialize the entity."""
        super().__init__(runtime_data, entity_description)
        self._cycle = DailyCycle()
        self._held: float | int | str | None = None
        self._attr_last_reset: datetime | None = None

    @property
    def _reading(self) -> float | int | str | None:
        """Return the balance, or the old day's while its counters are falling."""
        return self._held if self._cycle.holding else super()._reading

    @property
    def extra_restore_state_data(self) -> _DailyCycleData:
        """Return the last reset, and the counters a missed one is seen by."""
        return _DailyCycleData(self._attr_last_reset, self._cycle.counters)

    @callback
    def async_entity_id_changed(self, old_entity_id: str) -> None:
        """Take a new entity id in place; nothing here is keyed on the id."""
        super().async_entity_id_changed(old_entity_id)

    async def async_added_to_hass(self) -> None:
        """Restore the cycle before the first sample is taken."""
        stored = await self.async_get_last_extra_data()
        if stored is not None:
            data = stored.as_dict()
            if isinstance(last_reset := data.get("last_reset"), str):
                self._attr_last_reset = dt_util.parse_datetime(last_reset)
            if isinstance(counters := data.get("counters"), list) and all(
                isinstance(counter, int | float) for counter in counters
            ):
                self._cycle = DailyCycle(counters)
        self._watch_counters()
        await super().async_added_to_hass()

    @callback
    def _handle_coordinator_update(self) -> None:
        """Look for a reset before this poll is averaged or written."""
        self._watch_counters()
        super()._handle_coordinator_update()

    @callback
    def _watch_counters(self) -> None:
        """Feed the counters to the cycle, and note a reset."""
        if not self.available:
            return
        device = self.coordinator.device
        counters: list[float] = []
        for field in self.entity_description.depends_on:
            value = device.shown(field)
            if not isinstance(value, int | float):
                return
            counters.append(float(value))
        if self._cycle.update(self.hass.loop.time(), counters):
            self._attr_last_reset = dt_util.utcnow()
            if self.entity_description.smoothed_over is not None:
                # The old day is not averaged into the new one.
                self._average = TimeWeightedAverage(
                    self.entity_description.smoothed_over
                )
        if not self._cycle.holding:
            self._held = super()._reading


class SungrowRunningStateSensor(SungrowSensor):
    """What the inverter is doing, as a key Home Assistant can translate.

    On legacy ids the state stays the YAML package's own text ("Running"):
    years of history hold it and automations compare with it.
    """

    @property
    def native_value(self) -> float | int | str | None:
        """Return the state's key, or the package's text on legacy ids."""
        value = super().native_value
        if self._runtime_data.legacy_ids or not isinstance(value, str):
            return value
        return slugify(value)


class SungrowFlagsSensor(SungrowEntity, SensorEntity):
    """One fault or alarm word: how many named flags are set, and which.

    A count rather than the flags as text, so `> 0` is the automation and a
    history graph shows when something was set. The names go in `active`,
    which is always present -- an empty list on a good day -- so the recorder
    sees one shape.
    """

    entity_description: SungrowSensorDescription

    @property
    def _active(self) -> tuple[str, ...] | None:
        value = self.native_value_source
        return active(
            self.entity_description.field,
            int(value) if isinstance(value, (int, float)) else None,
        )

    @property
    def native_value(self) -> int | None:
        """Return how many named flags are set, or None where unread."""
        flags = self._active
        return None if flags is None else len(flags)

    @property
    def extra_state_attributes(self) -> dict[str, list[str]]:
        """Name the flags that are set."""
        return {"active": list(self._active or ())}


class SungrowHistorySensor(SungrowSensor):
    """Energy so far this month or this year, with the periods behind it.

    The state is the running total, so long-term statistics keep every month
    from now on. The `history` attribute is what the inverter itself still
    holds -- this year's months, or every year since the installation --
    which is the only record of the time before Home Assistant polled it.
    """

    @property
    def extra_state_attributes(self) -> dict[str, dict[str, float]]:
        """Return the months or years the inverter holds, by period."""
        return {
            "history": self.coordinator.device.derived.history(
                self.entity_description.field
            )
        }


class SungrowExternalSensor(SungrowEntity, SensorEntity):
    """A Sungrow reading plus the generation this inverter cannot see.

    The only entity here whose value is not entirely a Modbus read: the
    Sungrow half comes from the coordinator as usual, and the other half from
    entities another integration owns. `external.py` carries the arithmetic,
    the sign convention and why a missing source makes this unknown rather
    than unchanged.

    **Updated on the poll, not on the sources.** Home Assistant could push a
    new state the moment a foreign inverter reports, and does not, because
    the sum would then advance on the strength of its foreign half while the
    Sungrow half sat at whatever the last poll returned, advertising a
    freshness the number does not have. Written on the coordinator update
    instead, the entity is exactly as current as the reading it corrects --
    which is also what makes it safe to put beside `sensor.load_power` on a
    dashboard.
    """

    entity_description: SungrowExternalSensorDescription

    @property
    def _external(self) -> tuple[float | None, tuple[str, ...]]:
        """Return the foreign total, and any source that did not answer.

        A generator on the meter's channel 2 is one more source, read from
        this inverter's own meter and negated: the clamp reads it negative
        while it produces. Unread, or its block no longer answering, it is
        missing like any other source: the block is polled apart from the
        reading it corrects, and its last value would otherwise stand.
        """
        runtime = self._runtime_data
        total, missing = external_power(self.hass, runtime.external_sources)
        if not runtime.channel_2_generator:
            return total, missing
        component = runtime.component_of(CHANNEL_2_POWER)
        polled = runtime.coordinators.get(component)
        channel_2 = present(self.coordinator.device.field(CHANNEL_2_POWER))
        if (
            polled is None
            or not polled.answering(component)
            or not isinstance(channel_2, (int, float))
            or isinstance(channel_2, bool)
        ):
            return None, (*missing, CHANNEL_2_SOURCE)
        return (None if total is None else total - channel_2), missing

    @property
    def native_value(self) -> float | None:
        """Return the corrected reading, or None if any input is missing."""
        base = self.native_value_source
        if not isinstance(base, (int, float)) or isinstance(base, bool):
            return None
        external, _ = self._external
        return combined(float(base), external)

    @property
    def extra_state_attributes(self) -> dict[str, list[str]]:
        """Name the sources, and any of them that is why this is unknown.

        Both keys are always present, so the recorder sees one shape rather
        than an attribute that appears only on a bad day. `not_reporting` is
        the answer to the only question this entity provokes -- it went
        unknown, and nothing else on the device did.
        """
        _, missing = self._external
        sources = list(self._runtime_data.external_sources)
        if self._runtime_data.channel_2_generator:
            sources.append(CHANNEL_2_SOURCE)
        return {
            "external_sources": sources,
            "external_sources_not_reporting": list(missing),
        }


@callback
def _async_setup_site(
    hass: HomeAssistant,
    entry: SungrowConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add a Site's sensors, the rest of them as its inverters load.

    The count is there at once, because it says which inverter the others
    are waiting for.
    """
    site = Site(hass, entry)
    made: set[str] = set()

    @callback
    def _add() -> None:
        new = [
            description
            for description in SITE_SENSORS
            if description.key not in made
            and (
                description.key == SITE_COUNT
                or site.can_have(description.depends_on, description.requires)
            )
        ]
        made.update(description.key for description in new)
        if new:
            async_add_entities(SungrowSiteSensor(site, one) for one in new)

    _add()
    entry.async_on_unload(site.async_on_member_change(_add))
    from .site_diagnosis import (
        SiteDiagnosisFollowsSensor,
        SiteDiagnosisStepSensor,
        site_diagnosis,
    )

    async_add_entities(
        [
            sensor(site_diagnosis(hass, entry), site.device_info)
            for sensor in (SiteDiagnosisStepSensor, SiteDiagnosisFollowsSensor)
        ]
    )


class SungrowSiteSensor(EnglishEntityId, SensorEntity):
    """A value of the whole cluster, on the Site's device (`site.py`).

    Written on the master's poll, with what each slave last read: a slave's
    own poll would advance the sum by half. Unavailable while a member is.
    """

    _attr_has_entity_name = True
    _attr_should_poll = False
    entity_description: SungrowSiteSensorDescription

    def __init__(self, site: Site, description: SungrowSiteSensorDescription) -> None:
        """Put the sensor on the Site's device.

        The id is given whole, `sensor.site_...`: the device's name is
        translated, and an id built from it would differ by language.
        """
        self.entity_description = description
        self.entity_id = f"{SENSOR_DOMAIN}.{description.key}"
        self._site = site
        self._attr_unique_id = f"{site.entry_id}_{description.key}"
        self._attr_device_info = site.device_info
        self._unfollow: CALLBACK_TYPE | None = None

    async def async_added_to_hass(self) -> None:
        """Follow the master's polls, and find it again when it reloads."""
        self.async_on_remove(self._site.async_on_member_change(self._member_changed))
        self.async_on_remove(self._stop_following)
        self._follow()

    @callback
    def async_entity_id_changed(self, old_entity_id: str) -> None:
        """Take a new entity id in place; nothing here is keyed on the id.

        Defining it opts this class's add hook out of Home Assistant's
        remove-and-re-add on a rename (2026.11 to 2027.11).
        """
        super().async_entity_id_changed(old_entity_id)

    @callback
    def _follow(self) -> None:
        self._stop_following()
        self._unfollow = self._site.async_listen(
            self.entity_description.depends_on, self.async_write_ha_state
        )

    @callback
    def _stop_following(self) -> None:
        if self._unfollow is not None:
            self._unfollow()
            self._unfollow = None

    @callback
    def _member_changed(self) -> None:
        self._follow()
        self.async_write_ha_state()

    @property
    def available(self) -> bool:
        """Whether every inverter the value needs is answering."""
        try:
            self._value  # noqa: B018
        except NotReporting:
            return False
        return True

    @property
    def _value(self) -> float | None:
        return self.entity_description.value(self._site)

    @property
    def native_value(self) -> float | None:
        """Return the value, or None while an inverter is not answering."""
        try:
            return self._value
        except NotReporting:
            return None

    @property
    def extra_state_attributes(self) -> dict[str, list[str]] | None:
        """Name the inverters not answering, on the sensor that counts them."""
        if self.entity_description.key != SITE_COUNT:
            return None
        return {"not_reporting": self._site.silent}
