"""Times of day the inverter holds as two registers, an hour and a minute.

The forced-charging schedule (V1.1.16, registers 33210-33213 and 33215-33218)
is the first. Shown as one `time` entity per pair, so a window reads as
02:00-05:00 rather than as four numbers an automation has to keep in step.

And the managed wallbox's user-defined window (33546-33549), hand-written
here: two 32-bit times written as one four-word block, which the write
table's hour-and-minute pairs are not (`ev_charger.window_words`).
"""

from __future__ import annotations

from datetime import time

from modbus_connection import ModbusError, ModbusExceptionError

from homeassistant.components.time import TimeEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util
from sungrow_modbus import Capability, present
from sungrow_modbus.hybrid_inverter import ev_charger

from .const import DOMAIN
from .coordinator import SungrowConfigEntry
from .entity import SungrowEntity, SungrowTimeDescription, write_failed
from .number import ev_charger_mode_entity_id
from .time_descriptions import TIME_DESCRIPTIONS
from .write_owner import (
    async_owner_wrote,
    refuse_while_cluster_tested,
    refuse_while_test_writes,
)

# One write at a time: see `number.py`. A time is two writes, and two of them
# interleaved would leave each window half moved.
PARALLEL_UPDATES = 1

WINDOW_START = "ev_charger_window_start"
WINDOW_END = "ev_charger_window_end"

#: The wallbox window's two ends. No minute register: each end is one
#: 32-bit time, read by the block's `ev_charger_window`.
WINDOW_DESCRIPTIONS: tuple[SungrowTimeDescription, ...] = tuple(
    SungrowTimeDescription(
        key=key,
        component="ev_charger",
        field=field,
        minute_field="",
        translation_key=key,
        requires=Capability.EV_CHARGER_WINDOW_CONTROL,
        entity_category=EntityCategory.CONFIG,
    )
    for key, field in (
        (WINDOW_START, "ev_charger_window_start_raw"),
        (WINDOW_END, "ev_charger_window_end_raw"),
    )
)

#: Domain and translation key of each, named in `naming.OVERRIDES`
#: (`descriptions.names` reads this).
WINDOW_ENTITIES: tuple[tuple[str, str], ...] = tuple(
    ("time", d.key) for d in WINDOW_DESCRIPTIONS
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SungrowConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the times this device actually has."""
    runtime_data = entry.runtime_data
    async_add_entities(
        SungrowTime(runtime_data, description)
        for description in TIME_DESCRIPTIONS
        if runtime_data.serves(description)
    )
    async_add_entities(
        EvChargerWindowTime(runtime_data, description)
        for description in WINDOW_DESCRIPTIONS
        if runtime_data.serves(description)
    )


class SungrowTime(SungrowEntity, TimeEntity):
    """One time of day, read and written by the same entity."""

    entity_description: SungrowTimeDescription

    @property
    def native_value(self) -> time | None:
        """Return the time, or None where either register is not a time.

        The specification gives 0-23 for the hour and 0-59 for the minute.
        Anything else, 0xFFFF included, is not a time of day, and showing a
        nearby one instead would be a guess about what the inverter does.
        """
        hour = self.native_value_source
        component = self.coordinator.device.component(self.entity_description.component)
        minute = present(getattr(component, self.entity_description.minute_field))
        if hour is None or minute is None:
            return None
        hour, minute = int(hour), int(minute)
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            return None
        return time(hour, minute)

    async def async_set_value(self, value: time) -> None:
        """Write the hour, then the minute, then read both back at once."""
        description = self.entity_description
        await self._async_write(
            (description.field, value.hour), (description.minute_field, value.minute)
        )


class EvChargerWindowTime(SungrowEntity, TimeEntity):
    """One end of the managed wallbox's daily window in user-defined mode.

    Measured at gerd's: the window's start switches charging on by itself,
    its end ends the session and moves the window a day on, so in
    user-defined mode it is a daily on/off schedule the inverter keeps
    whatever Home Assistant last switched (wiki: device-wallbox). An end of
    24:00, a whole day, shows as 00:00, and 00:00 set as the end means 24:00.

    Written only in user-defined mode, and as one four-word write with the
    other end as it reads: the inverter takes nothing else. Only what the
    app's dial can set: 10-minute steps, an hour or more (`window_problem`).
    """

    entity_description: SungrowTimeDescription

    @property
    def _is_end(self) -> bool:
        return self.entity_description.key == WINDOW_END

    def _held(self) -> tuple[int, int] | None:
        """Return the window as it reads, in minutes since midnight, or None."""
        block = self.coordinator.device.component(self.entity_description.component)
        window = getattr(block, "ev_charger_window", None)
        if window is None:
            return None
        return ev_charger.window_minutes(window[0]), ev_charger.window_minutes(
            window[1]
        )

    @property
    def native_value(self) -> time | None:
        """Return this end, or None while the words hold no window."""
        held = self._held()
        if held is None:
            return None
        minutes = held[1] if self._is_end else held[0]
        minutes %= ev_charger.DAY
        return time(minutes // 60, minutes % 60)

    async def async_set_value(self, value: time) -> None:
        """Write the window with this end moved, then read the block back."""
        block = self.coordinator.device.component(self.entity_description.component)
        if getattr(block, "ev_charger_mode_raw", None) != ev_charger.USER_DEFINED:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="ev_charger_window_mode",
                translation_placeholders={
                    "mode_entity": ev_charger_mode_entity_id(
                        self.hass, self.unique_id, self.entity_description.key
                    )
                },
            )
        start, end = self._held() or (0, ev_charger.DAY)
        minutes = value.hour * 60 + value.minute
        if self._is_end:
            end = minutes or ev_charger.DAY
        else:
            start = minutes
        if ev_charger.window_problem(start, end) is not None:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="ev_charger_window_invalid",
                translation_placeholders={
                    "start": f"{start // 60:02d}:{start % 60:02d}",
                    "end": f"{end // 60:02d}:{end % 60:02d}",
                },
            )
        words = ev_charger.window_words(start, end, dt_util.now())
        refuse_while_test_writes(self._runtime_data, self.entity_id)
        entry = self.coordinator.config_entry
        refuse_while_cluster_tested(self.hass, entry, self.entity_id)
        written = list(
            zip(range(ev_charger.WINDOW, ev_charger.WINDOW + 4), words, strict=True)
        )
        try:
            await self.coordinator.device.async_write_block(ev_charger.WINDOW, words)
        except ModbusError as err:
            # A lost answer may have landed; a refusal has not (`_async_write`).
            if not isinstance(err, ModbusExceptionError):
                await async_owner_wrote(
                    self.hass, entry, self.entity_description.component, written
                )
            raise write_failed(self.entity_id, err) from err
        await async_owner_wrote(
            self.hass, entry, self.entity_description.component, written
        )
        await self.async_refresh_after_write()
