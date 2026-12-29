"""The inverter's own clock: what it reads, how far off it is, and setting it.

The inverter's schedules and its daily counters run on its clock (holding
5000-5005), and nothing over Modbus lets it follow a time server. So the
offset is shown against Home Assistant's clock, and a button sets the inverter
to it: an automation that presses the button when the offset grows keeps the
two together (`doc/integration_help.md`).

The two sensors are on an SH and on an SG that answers all six registers. The
time is disabled until somebody enables it: it changes with every reading, and
the offset says what matters. The button is on an SH alone, and only
where a capability test watched the clock run on from a written time, on its
firmware or on the device itself (`Capability.CLOCK_CONTROL`): nothing here
has set an SG's clock.

The clock has no zone, so it is read as Home Assistant's local time: an
inverter that missed a change to daylight-saving time shows as an hour off.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from homeassistant.components.button import ButtonEntity
from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, UnitOfTime
from homeassistant.core import callback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util
from sungrow_modbus import clock
from sungrow_modbus.hybrid_inverter.capabilities import Capability

from .coordinator import SungrowRuntimeData
from .entity import EnglishEntityId, WritingEntity

#: Domain and translation key of each, named in `naming.OVERRIDES`
#: (`descriptions.names` reads this).
CLOCK_ENTITIES: tuple[tuple[str, str], ...] = (
    ("sensor", "inverter_clock"),
    ("sensor", "inverter_clock_offset"),
    ("button", "set_inverter_clock"),
)

#: The block each kind of inverter holds its clock in.
SH_CLOCK = "clock"
SG_CLOCK = "sg_clock"


def clock_sensors(runtime_data: SungrowRuntimeData) -> list[SensorEntity]:
    """Return both sensors, or none where the clock did not answer."""
    coordinator: Any
    if runtime_data.is_string_inverter:
        coordinator = runtime_data.string_inverter.get(SG_CLOCK)
        if coordinator is None or _reading(coordinator, SG_CLOCK) is None:
            return []
        component = SG_CLOCK
    else:
        if Capability.CLOCK not in runtime_data.capabilities:
            return []
        coordinator, component = runtime_data.coordinator_for(SH_CLOCK), SH_CLOCK
    return [
        InverterClockSensor(coordinator, component),
        InverterClockOffsetSensor(coordinator, component),
    ]


def clock_buttons(runtime_data: SungrowRuntimeData) -> list[ButtonEntity]:
    """Return the button, where this device's clock was watched being set."""
    if Capability.CLOCK_CONTROL not in runtime_data.capabilities:
        return []
    return [SetInverterClockButton(runtime_data)]


def _reading(coordinator: Any, component: str) -> tuple[datetime, float] | None:
    """Return the clock as last read, and when (epoch), or None."""
    block: clock.SystemClock = coordinator.device.component(component)
    return block.reading


class _ClockSensor(EnglishEntityId, CoordinatorEntity[Any], SensorEntity):
    """What both sensors share: the block they read and when it answers."""

    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: Any, component: str) -> None:
        """Sit on the inverter's device."""
        super().__init__(coordinator)
        self._component = component
        serial = coordinator.device.serial_number
        assert serial is not None
        self._attr_unique_id = f"{serial}_{self._attr_translation_key}"
        self._attr_device_info = coordinator.device_info
        self._take()

    @property
    def available(self) -> bool:
        """Whether the clock's block is answering (`TransitionLog`)."""
        return super().available and self.coordinator.answering(self._component)

    def _take(self) -> None:
        """Work out the state from the last reading."""
        raise NotImplementedError

    @callback
    def _handle_coordinator_update(self) -> None:
        self._take()
        super()._handle_coordinator_update()


class InverterClockSensor(_ClockSensor):
    """The time the inverter's clock showed when it was last read."""

    _attr_translation_key = "inverter_clock"
    _attr_entity_registry_enabled_default = False
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def _take(self) -> None:
        reading = _reading(self.coordinator, self._component)
        self._attr_native_value = (
            None
            if reading is None
            else reading[0].replace(tzinfo=dt_util.get_default_time_zone())
        )


class InverterClockOffsetSensor(_ClockSensor):
    """How far the inverter's clock is ahead of Home Assistant's, in seconds.

    Below 0 where it is behind. Kept as it was in the hour either side of the
    inverter's midnight, where its date and its time may not have rolled over
    together (`GridDay.note_clock`).
    """

    _attr_translation_key = "inverter_clock_offset"
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfTime.SECONDS

    def _take(self) -> None:
        reading = _reading(self.coordinator, self._component)
        if reading is None:
            self._attr_native_value = None
            return
        shown, at = reading
        if not 1 <= shown.hour < 23:
            return
        zone = dt_util.as_local(dt_util.utc_from_timestamp(at)).utcoffset()
        assert zone is not None
        self._attr_native_value = round(
            clock.offset_to_utc(shown, at) - zone.total_seconds()
        )


class SetInverterClockButton(WritingEntity, CoordinatorEntity[Any], ButtonEntity):
    """Set the inverter's clock to Home Assistant's local time."""

    #: None is set: `WritingEntity` and the platform declare it differently.
    entity_description: Any

    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.CONFIG
    _attr_translation_key = "set_inverter_clock"

    def __init__(self, runtime_data: SungrowRuntimeData) -> None:
        """Sit on the inverter's device."""
        super().__init__(runtime_data.coordinator_for(SH_CLOCK))
        self._runtime_data = runtime_data
        serial = self.coordinator.device.serial_number
        self._attr_unique_id = f"{serial}_set_inverter_clock"
        self._attr_device_info = self.coordinator.device_info

    async def async_press(self) -> None:
        """Write the six words in one go, then read the clock back."""

        def send() -> Any:
            # Asked for when its turn has come, so no wait makes it late. Half
            # a second on, because the clock takes whole seconds.
            words = clock.encode(dt_util.now() + timedelta(seconds=0.5))
            return (
                self.coordinator.device.async_write_block(clock.CLOCK_ADDRESS, words),
                list(enumerate(words, clock.CLOCK_ADDRESS)),
            )

        await self._async_send(SH_CLOCK, send)
