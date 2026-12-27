"""Enumerations the user can change: EMS mode, forced charge, load control.

These are the settings the YAML package guards behind a dashboard toggle it
calls danger mode, and the reason is not that a wrong value damages anything
— it is that a wrong value changes what the whole inverter does. An inverter
left in External EMS mode with no EMS on the other end, or in forced
discharge, is a house that behaves oddly until somebody works out why.

So two things are deliberate here. The mapping between what the interface
shows and what goes in the register is **one table**, generated, because two
tables — one for reading and one for writing — eventually disagree. And a
register holding a value the table does not know reports `None` rather than
the nearest guess: the YAML falls back to a default option, which shows the
user a mode their inverter is not in.
"""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from sungrow_modbus.hybrid_inverter import ev_charger

from .const import CONF_KIND, CONF_MODE, KIND_SITE, MODE_DEVICES, MODE_DIAGNOSTICS
from .coordinator import SungrowConfigEntry
from .diagnosis_entities import DiagnosisModeSelect
from .entity import SungrowEntity, SungrowSelectDescription
from .select_descriptions import SELECT_DESCRIPTIONS

#: The managed wallbox's charging mode, and the charging word written after it.
EV_CHARGER_MODE = "ev_charger_mode"
CHARGING = "ev_charger_charging_raw"

# One write at a time, as on every platform that writes: see `number.py`.
PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SungrowConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the modes this device actually has."""
    if entry.data.get(CONF_KIND) == KIND_SITE:
        from .site import Site
        from .site_diagnosis import SiteDiagnosisModeSelect, site_diagnosis

        async_add_entities(
            [
                SiteDiagnosisModeSelect(
                    site_diagnosis(hass, entry), Site(hass, entry).device_info
                )
            ]
        )
        return
    runtime_data = entry.runtime_data
    # What *Diagnosis: start* runs, on every entry that has a diagnosis: the
    # read-only pass, one extended test, or extended on auto repeat.
    async_add_entities([DiagnosisModeSelect(runtime_data)])
    if (
        runtime_data.is_wallbox_only
        or runtime_data.is_string_inverter
        or runtime_data.is_device_only
        or entry.data.get(CONF_MODE, MODE_DEVICES) == MODE_DIAGNOSTICS
    ):
        # None of them has settings to offer beside it: an SG and an
        # iHomeManager are read only by decision, and the others have no
        # settings at all.
        return
    async_add_entities(
        (EvChargerModeSelect if description.key == EV_CHARGER_MODE else SungrowSelect)(
            runtime_data, description
        )
        for description in SELECT_DESCRIPTIONS
        if runtime_data.serves(description)
    )


class SungrowSelect(SungrowEntity, SelectEntity):
    """One enumeration register, read and written by the same entity."""

    entity_description: SungrowSelectDescription

    @property
    def current_option(self) -> str | None:
        """Return the option the register currently holds, if it is one.

        An unrecognised value returns `None`, which shows as unknown. The
        YAML package falls back to the default option instead, which tells the
        user the inverter is in a mode it is not in — and hides the fact that
        Sungrow has added a value nobody has written down yet.
        """
        raw = self.native_value_source
        if raw is None:
            return None
        value = int(raw)
        for option, candidate in self.entity_description.values.items():
            if candidate == value:
                return option
        return None

    async def async_select_option(self, option: str) -> None:
        """Write the value this option maps to, then read the register back."""
        description = self.entity_description
        await self._async_write((description.field, description.values[option]))


class EvChargerModeSelect(SungrowSelect):
    """The managed wallbox's charging mode, which keeps charging as it was.

    A mode change has side effects, measured at gerd's: leaving user defined,
    and fast charge to PV surplus, end the session; to user defined switches
    charging on by itself from off, and ended a session while charging. So
    the charging word is written after the mode, back to what it was
    (`ev_charger.mode_writes`). In PV surplus the inverter then drives that
    word itself.
    """

    @property
    def extra_state_attributes(self) -> dict[str, str] | None:
        """User-defined mode's daily window, as the inverter holds it.

        Attributes, not entities: the window means something only in user
        defined, and it is the app that sets it. Wall-clock times
        (`ev_charger.window_times`); none while the words hold no window.
        """
        block = self.coordinator.device.component(self.entity_description.component)
        window = getattr(block, "ev_charger_window", None)
        if window is None:
            return None
        return {"window_start": window[0], "window_end": window[1]}

    async def async_select_option(self, option: str) -> None:
        """Write the mode, then charging as it was, then read the block back."""
        description = self.entity_description
        await self._async_read_before_write()
        block = self.coordinator.device.component(description.component)
        charging = getattr(block, "ev_charger_charging", None)
        mode = description.values[option]

        def then_charging() -> float | None:
            """Return the charging word to write after the mode, or None.

            Asked once the mode is written: a switch-off since the read above
            must not be written over with on.
            """
            keep = charging
            if CHARGING in self._runtime_data.held_off:
                # Just switched off: the word reads on for some seconds more,
                # and written back it would start the car again.
                keep = False
            if keep is None:
                # A word that is neither on nor off says nothing about a
                # session: the mode alone, rather than an off nobody asked for.
                return None
            rest = ev_charger.mode_writes(mode, charge=bool(keep))[1:]
            return rest[0][1] if rest else None

        await self._async_write((description.field, mode), (CHARGING, then_charging))
