"""Buttons: the diagnosis on every entry, and the inverter's commands besides.

**The diagnosis's buttons** -- start, stop, and clear the capability test's
runs and readings -- are on every inverter entry, so the one way this project measures
what a model answers is on the device page of whoever has the model, not
behind a diagnostics-only entry or an action in Developer tools. They are
diagnostic-category entities, so Home Assistant files them under their own
heading on the device page.

Start runs the capability test too, in the extended modes, and
deliberately: the contributor who has hardware is exactly who this project
needs a write measurement from. What carries the warning is the button's own
description, the mode select beside it, the `capability_test` permission and
the guards in `sungrow_modbus.capability_test`, not a missing entity.

**The commands** in `button_descriptions.py` come after, each gated on a
capability only a watched write grants: a register that holds no state worth
a switch, so a press writes one word and the device page shows nothing else.
The global MPP scan is one (`writes.BUTTONS`); 13017 holds its state, so
forced startup is a switch. Setting the clock (`inverter_clock.py`) is
another, of six words written together.
A diagnostics-only entry and an SG get none of them: the first writes nothing
but the capability test's own probes, and nothing here writes to an SG at all.

The same runs are reachable as the `run_diagnosis` and `run_capability_test`
actions, which is what a script or an automation can call.

**Look for new devices** is on every hybrid inverter entry that shows its
devices: setup looks for a battery and a wallbox, leaves out the units that
stayed silent before (`silent_units.py`), and nothing looks again while the
entry runs, because each look costs sessions on an inverter that grants very
few. A battery or wallbox fitted later is found on request: this button
forgets the silent units and reloads the entry.
"""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import silent_units
from .button_descriptions import BUTTON_DESCRIPTIONS
from .const import CONF_KIND, KIND_SITE
from .coordinator import SungrowConfigEntry, SungrowRuntimeData, diagnostics_only
from .diagnosis_entities import (
    ClearCapabilityTestHistoryButton,
    ClearCapabilityTestReadingsButton,
    DiagnosisStartButton,
    DiagnosisStopButton,
    recording_entities,
)
from .entity import EnglishEntityId, SungrowButtonDescription, SungrowEntity
from .inverter_clock import clock_buttons
from .write_owner import refuse_while_test_writes

# One at a time, as on every platform that writes (see `number.py`):
# everything on this endpoint shares one serialized connection. The diagnosis
# buttons schedule their run and return, and the runner refuses a second run
# itself, so the limit costs them nothing.
PARALLEL_UPDATES = 1

#: Domain and translation key of the entry's own buttons, named in
#: `naming.OVERRIDES` like the diagnosis's (`descriptions.names` reads this).
ENTRY_BUTTONS: tuple[tuple[str, str], ...] = (("button", "look_for_new_devices"),)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SungrowConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the commands this device has, or the diagnosis's buttons.

    No command buttons on an SG: only its capability test writes to one, from
    the diagnosis's extended mode.
    """
    if entry.data.get(CONF_KIND) == KIND_SITE:
        _async_setup_site(hass, entry, async_add_entities)
        return
    runtime_data = entry.runtime_data
    # The recording's own, on every entry whatever its kind or mode.
    async_add_entities(recording_entities(runtime_data, "button"))
    if runtime_data.is_wallbox_only:
        # Its diagnosis and capability test; the test writes only with leave.
        async_add_entities(
            [
                *_start_and_stop(runtime_data),
                ClearCapabilityTestHistoryButton(runtime_data),
                ClearCapabilityTestReadingsButton(runtime_data),
            ]
        )
        return
    if runtime_data.is_device_only:
        # Its diagnosis, and an iHomeManager's own test, nothing else.
        async_add_entities(_start_and_stop(runtime_data))
        return
    # The diagnosis's own buttons, on every inverter entry whatever its mode:
    # the one thing this project needs from a device -- a measurement of what
    # it answers -- belongs on its device page, not behind Developer tools.
    async_add_entities(_start_and_stop(runtime_data))
    if runtime_data.is_string_inverter:
        # An SG's test keeps its runs per firmware and needs no clearing
        # buttons yet; and no commands: only its capability test writes.
        return
    async_add_entities(
        [
            ClearCapabilityTestHistoryButton(runtime_data),
            ClearCapabilityTestReadingsButton(runtime_data),
        ]
    )

    # A diagnostics-only entry stops there: no commands, because it writes
    # nothing but the capability test's own probes.
    if diagnostics_only(entry):
        return

    async_add_entities([LookForNewDevicesButton(entry)])
    async_add_entities(clock_buttons(runtime_data))
    async_add_entities(
        SungrowButton(runtime_data, description)
        for description in BUTTON_DESCRIPTIONS
        if runtime_data.serves(description)
    )


def _start_and_stop(runtime_data: SungrowRuntimeData) -> list[ButtonEntity]:
    """Return the diagnosis's Start and Stop, which every entry with one has."""
    return [DiagnosisStartButton(runtime_data), DiagnosisStopButton(runtime_data)]


class SungrowButton(SungrowEntity, ButtonEntity):
    """One command register: a press writes its word, then reads back."""

    entity_description: SungrowButtonDescription

    async def async_press(self) -> None:
        """Send the command."""
        await self._async_write(
            (self.entity_description.field, self.entity_description.press_value)
        )


class LookForNewDevicesButton(EnglishEntityId, ButtonEntity):
    """Reload the entry, and have setup ask every unit for a device again.

    Never in the background: a look costs sessions on an inverter that grants
    very few. Refused while a capability test holds the controls, because a
    reload would end the run in the middle of its writes.
    """

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_entity_category = EntityCategory.CONFIG
    _attr_translation_key = "look_for_new_devices"

    def __init__(self, entry: SungrowConfigEntry) -> None:
        """Sit on the entry's inverter device."""
        self._entry = entry
        coordinator = entry.runtime_data.inverter_coordinator
        serial = coordinator.device.serial_number
        assert serial is not None
        self._attr_unique_id = f"{serial}_look_for_new_devices"
        self._attr_device_info = coordinator.device_info

    async def async_press(self) -> None:
        """Schedule the reload, unless a test run holds the controls."""
        refuse_while_test_writes(self._entry.runtime_data, self.entity_id)
        silent_units.async_forget(self.hass, self._entry)
        self.hass.config_entries.async_schedule_reload(self._entry.entry_id)


def _async_setup_site(
    hass: HomeAssistant,
    entry: SungrowConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add a Site's Start and Stop, for every member's diagnosis at once."""
    from .site import Site
    from .site_diagnosis import (
        SiteDiagnosisStartButton,
        SiteDiagnosisStopButton,
        site_diagnosis,
    )

    diagnosis = site_diagnosis(hass, entry)
    device_info = Site(hass, entry).device_info
    async_add_entities(
        [
            SiteDiagnosisStartButton(diagnosis, device_info),
            SiteDiagnosisStopButton(diagnosis, device_info),
        ]
    )
