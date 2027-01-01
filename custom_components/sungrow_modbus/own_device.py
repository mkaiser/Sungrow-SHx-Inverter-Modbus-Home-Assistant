"""A device that is its entry's own: its coordinators, and the sensors they feed.

An iHomeManager's and a microinverter's. Each entry has its diagnosis and shows
what the device reports, read only (`ihomemanager_descriptions.py` and
`micro_inverter_descriptions.py` say what, and why some fields are left out).
The library's device polls, one coordinator per tier, as on an SG.

**An iHomeManager has no serial** (`sungrow_modbus.ihomemanager.registers`), so
its entities' unique ids are the entry's unique id (kind, host and port), as its
device's identifier already is. A microinverter's are its serial.

**Each port of an iHomeManager takes one connection** (V1.0.2, table 2).
Polling holds it while the entry is loaded. Any other client of it -- evcc, a
second Home Assistant -- needs one of the other two ports. How many a
microinverter takes is not known.
"""

from __future__ import annotations

from datetime import timedelta
import logging
from typing import TYPE_CHECKING

from modbus_connection import ModbusConnectionError, ModbusError

from homeassistant.components.sensor import SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.update_coordinator import (
    CoordinatorEntity,
    DataUpdateCoordinator,
    UpdateFailed,
)
from sungrow_modbus.ihomemanager import SungrowIHomeManager
from sungrow_modbus.micro_inverter import SungrowMicroInverter
from sungrow_modbus.model import UpdateReport

from .const import DOMAIN
from .coordinator import PausableCoordinator, TransitionLog, nothing_answered
from .entity import EnglishEntityId, SungrowSensorDescription, as_state

if TYPE_CHECKING:
    from .coordinator import SungrowConfigEntry

_LOGGER = logging.getLogger(__name__)


class OwnDeviceCoordinator(
    PausableCoordinator, TransitionLog, DataUpdateCoordinator[UpdateReport]
):
    """Poll one tier of the device's registers."""

    config_entry: SungrowConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: SungrowConfigEntry,
        device: SungrowIHomeManager | SungrowMicroInverter,
        tier: str,
        interval: timedelta,
        device_info: dr.DeviceInfo,
    ) -> None:
        """Initialize the coordinator for one tier."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{entry.title} {tier}",
            update_interval=interval,
        )
        self.device = device
        self.tier = tier
        self.device_info = device_info
        self._init_transitions()

    async def _async_update_data(self) -> UpdateReport:
        """Poll the tier, unless a diagnosis has asked for the link."""
        if (paused := self._skip_while_paused()) is not None:
            return paused
        try:
            report = await self.device.async_update_tier(self.tier)
        except ModbusConnectionError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="connection_lost",
                translation_placeholders={"error": str(err)},
            ) from err
        except ModbusError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="communication_error",
                translation_placeholders={"error": str(err)},
            ) from err
        self._log_transitions(report)
        if nothing_answered(report) and not self._keeps_values(report):
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="no_block_answered",
            )
        return report


class OwnDeviceSensor(
    EnglishEntityId,
    CoordinatorEntity[OwnDeviceCoordinator],
    SensorEntity,
):
    """A sensor reading one value the device reports."""

    _attr_has_entity_name = True
    entity_description: SungrowSensorDescription

    def __init__(
        self,
        coordinator: OwnDeviceCoordinator,
        entity_description: SungrowSensorDescription,
        unique_prefix: str,
    ) -> None:
        """Initialize the sensor on the entry's own device."""
        super().__init__(coordinator)
        self.entity_description = entity_description
        self._attr_unique_id = f"{unique_prefix}_{entity_description.key}"
        self._attr_device_info = coordinator.device_info

    @property
    def available(self) -> bool:
        """Whether the block this entity reads is answering (`TransitionLog`)."""
        if not super().available:
            return False
        return self.coordinator.answering(self.entity_description.component)

    @property
    def native_value(self) -> float | int | str | None:
        """Return the reading, or None where the device has none."""
        description = self.entity_description
        return as_state(description, self.coordinator.device.field(description.field))
