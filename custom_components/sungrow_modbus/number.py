"""Settings the user can change, over the same register that reads them.

The YAML package needed three pieces for one setting: a `template number` to
hold the value, a `modbus.write_register` action to send it, and a
`homeassistant.update_entity` call afterwards to see the result — because YAML
Modbus has no write-then-read, so without that last step the user set a value
and the interface showed the old one until the next poll.

An integration does not need any of that. One entity reads and writes one
register, and asks its coordinator to refresh straight after the write. That
is the whole reason the YAML's readback automations are deleted rather than
ported.
"""

from __future__ import annotations

from contextlib import suppress
import logging

from modbus_connection import ModbusError

from homeassistant.components.number import NumberEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util
from sungrow_modbus import FALLBACK_W, Capability
from sungrow_modbus.battery import LIMIT_FIELDS, ceiling as battery_ceiling, family_of
from sungrow_modbus.capability_test import FORCE_DISCHARGE, FORCED_CMD
from sungrow_modbus.hybrid_inverter import ev_charger, export_scale
from sungrow_modbus.hybrid_inverter.capabilities import Family, family_for
from sungrow_modbus.hybrid_inverter.derived import EXTERNAL_EMS, VPP
from sungrow_modbus.string_inverter.registers import LIMITATION_ON

from .const import (
    CONF_BATTERY_MAX_POWER,
    CONF_EXPORT_WRITE_SCALE,
    CONF_EXPORT_WRITE_SCALE_FIRMWARE,
    CONF_EXPORT_WRITE_SCALE_PROBE,
    DOMAIN,
)
from .coordinator import (
    SungrowConfigEntry,
    SungrowRuntimeData,
    SungrowStringInverterCoordinator,
    SungrowWallboxCoordinator,
)
from .entity import (
    SungrowEntity,
    SungrowNumberDescription,
    SungrowStringInverterEntity,
    WritingEntity,
    write_failed,
)
from .number_descriptions import NUMBER_DESCRIPTIONS
from .string_inverter_descriptions import POWER_LIMIT
from .write_owner import async_owner_wrote

# One at a time, and not for the usual reason. A Sungrow accepts very few
# simultaneous Modbus sessions, and everything on this endpoint is already
# serialized behind one connection -- so two writes issued at once do not go
# faster, they queue, and the second one's timeout starts while it is still
# waiting. Worse, these registers interlock: `battery_min_soc` and
# `battery_max_soc` are rejected if they cross, so an automation that sets both
# in one call has an ordering that matters and must not be raced.
#
# `sensor` and `binary_sensor` set 0 instead because the coordinator does their
# polling and the entities never talk to the inverter at all.
PARALLEL_UPDATES = 1

_LOGGER = logging.getLogger(__name__)

#: The one setting whose write scale differs between firmwares.
EXPORT_LIMIT = "export_power_limit"

#: The managed wallbox's user-defined current, and the mode select it needs.
EV_CHARGER_USER_CURRENT = "ev_charger_user_current"
EV_CHARGER_MODE_KEY = "ev_charger_mode"

#: The External EMS heartbeat (13080), and the EMS modes (13050) it runs in:
#: External EMS and VPP. In any other the inverter takes a word and drops it.
EMS_HEARTBEAT = "ems_heartbeat"
EMS_MODE = "ems_mode_selection_raw"
EMS_MODE_KEY = "ems_mode"
HEARTBEAT_MODES = (EXTERNAL_EMS, VPP)

#: The wallbox's own rated current (input 21263), which bounds that current.
WALLBOX_RATED_CURRENT = "rated_current"

#: An entity's unit against its field's, where the two differ on purpose.
#: Register 32998 is kept in kW, as the YAML package reads it, and shown in W
#: like every other power setting.
UNIT_FACTORS: dict[tuple[str | None, str | None], float] = {("kW", "W"): 1000.0}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SungrowConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the settings this device actually has."""
    runtime_data = entry.runtime_data
    if runtime_data.is_string_inverter:
        # A diagnostics entry forwards no number platform (`platforms`).
        if runtime_data.limits_sg_power:
            async_add_entities([SgPowerLimitNumber(runtime_data)])
        return
    async_add_entities(
        _number_class(description)(runtime_data, description)
        for description in NUMBER_DESCRIPTIONS
        if runtime_data.serves(description)
    )


def _number_class(description: SungrowNumberDescription) -> type[SungrowNumber]:
    """Return the entity class a number needs: most need none of their own."""
    if description.field == EXPORT_LIMIT:
        return SungrowExportLimitNumber
    if description.field == EV_CHARGER_USER_CURRENT:
        return EvChargerUserCurrentNumber
    if description.field == EMS_HEARTBEAT:
        return EmsHeartbeatNumber
    return SungrowNumber


class SungrowNumber(SungrowEntity, NumberEntity):
    """One writable register, read and written by the same entity."""

    entity_description: SungrowNumberDescription

    @property
    def native_min_value(self) -> float:
        """Return the lower bound, from the inverter where it states one."""
        field = self.entity_description.minimum_field
        if field is not None and (value := self._field(field)) is not None:
            return float(value)
        return super().native_min_value

    @property
    def native_max_value(self) -> float:
        """Return the upper bound, from whichever source actually knows it.

        For a battery power this is the lower of two ceilings, because both
        are real: V1.1.11 says the range is "from 0 to BDC rated power
        (register 5628)", which is the inverter's converter, and the pack has
        its own limit which the inverter does not know.
        """
        description = self.entity_description
        field = description.maximum_field
        if field is not None and (value := self._field(field)) is not None:
            return float(value)
        if description.maximum_from_battery:
            return float(self._battery_maximum())
        return super().native_max_value

    def _bounds_a_discharge(self) -> bool:
        """Whether this power is bounded by what the battery gives, not takes.

        The forced power is one register for both directions: the discharge
        bound applies while the command says discharge.
        """
        field = self.entity_description.field
        return field == "battery_max_discharge_power" or (
            field == "battery_forced_charge_discharge_power"
            and self._field(FORCED_CMD.field) == FORCE_DISCHARGE
        )

    def _battery_maximum(self) -> int:
        """Return the lower of the inverter's rating and the pack's limit.

        The ladder itself lives in the library, in `battery.ceiling`, because
        the capability test needs the same answer and an entity that disagreed
        with it would refuse values the test had just written -- or accept ones
        it would not. One home for the arithmetic; this decides only what to
        feed it, which is the part that needs a config entry.
        """
        sungrow_capacity = None
        if Capability.SUNGROW_BATTERY in self._runtime_data.capabilities:
            sungrow_capacity = self._float("battery_capacity_high_precision")
        code = self._field("sungrow_device_type_code")
        limit = battery_ceiling(
            configured_w=self.coordinator.config_entry.options.get(
                CONF_BATTERY_MAX_POWER
            ),
            sungrow_capacity_kwh=sungrow_capacity,
            sungrow_family=family_of(self._field("battery_firmware_version")),
            bms_max_charging_current_a=self._float("bms_max_charging_current"),
            bms_max_discharging_current_a=self._float("bms_max_discharging_current"),
            battery_voltage_v=self._float("battery_voltage"),
            bdc_rated_power_w=self._field("bdc_rated_power"),
            discharging=self._bounds_a_discharge(),
            on_sh_rt=family_for(None if code is None else int(code)) is Family.RT,
            limit_register=self.entity_description.field in LIMIT_FIELDS,
        )
        return limit if limit is not None else FALLBACK_W

    def _field(self, name: str) -> float | int | None:
        """Return one register's value, wherever it lives, or None."""
        try:
            return self.coordinator.device.field(name)  # type: ignore[return-value]
        except (AttributeError, KeyError):
            return None

    def _float(self, name: str) -> float | None:
        """Return one register's value as a float, or None."""
        value = self._field(name)
        return None if value is None else float(value)

    @property
    def _per_field_unit(self) -> float:
        """Return how many of this entity's units make one of the field's."""
        description = self.entity_description
        field = getattr(
            type(self.coordinator.device.component(description.component)),
            description.field,
            None,
        )
        return UNIT_FACTORS.get(
            (getattr(field, "unit", None), description.native_unit_of_measurement),
            1.0,
        )

    @property
    def native_value(self) -> float | None:
        """Return what the register currently holds, in this entity's unit."""
        value = self.native_value_source
        return None if value is None else float(value) * self._per_field_unit

    async def async_set_native_value(self, value: float) -> None:
        """Write the register, then read it back.

        The engineering value goes to the library, which applies the register's
        scale: 20.5 % becomes the raw 205 that a 0.1 %-per-count register
        expects. Doing that arithmetic here is how a template gets it wrong.
        Only a unit is converted here (W to the field's kW), never a scale.
        """
        await self._async_write(
            (self.entity_description.field, value / self._per_field_unit)
        )


#: The repair for a write-scale probe that left 13074 or 13087 changed.
EXPORT_LIMIT_LEFT_CHANGED = "export_limit_left_changed"


class SungrowExportLimitNumber(SungrowNumber):
    """The export power limit, written at this inverter's own scale.

    Register 13074 reads in watts everywhere, but its write side follows the
    firmware: some multiply the word they are handed by ten, others store it
    as handed (wiki: register-13074 has which). The library's field divides
    every write by ten -- one constant, shared by every inverter in Home
    Assistant -- which sets a tenth of what was asked on the second kind.

    So this entity asks. The first write runs `export_scale.async_probe`,
    whose write sets nothing but the limit asked for, keeps the answer in
    the entry's data, and from then on writes the raw word itself.
    """

    async def async_set_native_value(self, value: float) -> None:
        """Write the limit at the measured scale, probing for it first if need be."""
        # Before the probe too: its one write is a write.
        self._refuse_while_held()
        factor = await self._async_write_scale(value)
        word = export_scale.word_for(value, factor)
        address = export_scale.LIMIT.address
        # The probe took round trips: the refusals are asked again there.
        await self._async_send(
            self.entity_description.component,
            lambda: (
                self.coordinator.device.async_write_word(address, word),
                [(address, word)],
            ),
        )

    @property
    def _left_changed_id(self) -> str:
        return f"{EXPORT_LIMIT_LEFT_CHANGED}_{self.coordinator.config_entry.entry_id}"

    async def _async_left_changed(self, result: export_scale.Result) -> None:
        """Say that the probe left a register changed, and whose it is now.

        What it wrote is the owner's from here: a leftover snapshot of a
        capability test must not put an older word back over it. The repair
        names both registers the probe can touch and stays until a later
        probe leaves nothing changed, or Home Assistant restarts.
        """
        touched: list[tuple[int, int | None]] = []
        if result.wrote is not None:
            touched.append((export_scale.LIMIT.address, None))
        if result.mode_lifted:
            touched.append((export_scale.MODE.address, None))
        if touched:
            await async_owner_wrote(
                self.hass,
                self.coordinator.config_entry,
                self.entity_description.component,
                touched,
            )
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            self._left_changed_id,
            is_fixable=False,
            is_persistent=False,
            severity=ir.IssueSeverity.ERROR,
            translation_key=EXPORT_LIMIT_LEFT_CHANGED,
            translation_placeholders={
                "name": self.coordinator.config_entry.title,
                "entity_id": self.entity_id,
                "reason": result.reason,
            },
        )
        await self.async_refresh_after_write()

    async def _async_write_scale(self, value: float) -> int:
        """Return this inverter's write factor, measuring it if it is not known.

        A probe that cannot answer falls back to `export_scale.fallback`, and
        is **not** stored, so the next write asks again: the factor measured
        on this firmware, else the word as handed while feed-in limitation is
        off, else the write is refused. It cannot answer while the limitation
        is off and the held limit caps something -- where B001 ignores the
        write and P073 stores it as handed (#817). Nor from a low held limit,
        such as 0 W, to a new one of a tenth of the maximum or less, where
        either factor is a new limit. A higher `value` is asked with itself
        (`export_scale`, probe C).

        While either firmware string (2582, 13250) is unread, the write is
        refused: a factor is kept with the firmware it was measured on, so
        with one string unknown no stored factor can be trusted and no new
        one can be stored -- and a guessed one would set a real house's
        export limit a decade off. The one exception is 13250 on firmware
        measured not to have it (`ABSENT_ON_FIRMWARE`, which skips its
        block): there 2582 alone is the firmware's identity, and the factor
        is kept with 13250 as None (#802). A 13250 that merely refused a
        read is no such measurement and still refuses the write.
        """
        entry = self.coordinator.config_entry
        device = self.coordinator.device
        firmware = device.firmware_strings
        if firmware[0] is None or (
            firmware[1] is None
            and "firmware_block_inverter" not in device.skipped_components()
        ):
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="firmware_not_read_yet",
                translation_placeholders={"entity_id": self.entity_id},
            )
        stored = self._stored_write_scale(list(firmware))
        if stored is not None:
            return stored
        try:
            result = await export_scale.async_probe(
                self.coordinator.device,
                lift_mode=True,
                target=export_scale.word_for(value, 1),
            )
        except ModbusError as err:
            # The probe failed before it could answer: guessing a factor here
            # would be guessing at a real house's export limit. It raises only
            # from the reads before its first write (`export_scale.async_probe`).
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="write_scale_unread",
                translation_placeholders={
                    "entity_id": self.entity_id,
                    "error": str(err),
                },
            ) from err
        if result.left_changed:
            _LOGGER.error(
                "The export limit write-scale probe left %s changed: %s",
                self.entity_id,
                result.reason,
            )
            await self._async_left_changed(result)
            raise write_failed(self.entity_id, result.reason)
        ir.async_delete_issue(self.hass, DOMAIN, self._left_changed_id)
        if result.write_units_per_count is None:
            factor = export_scale.fallback(firmware, result.mode)
            if factor is None:
                raise HomeAssistantError(
                    translation_domain=DOMAIN,
                    translation_key="write_scale_undetermined",
                    translation_placeholders={
                        "entity_id": self.entity_id,
                        "reason": result.reason,
                    },
                )
            _LOGGER.info(
                "Export limit write scale for %s not measured, writing at %s: %s",
                self.entity_id,
                factor,
                result.reason,
            )
            return factor
        _LOGGER.info(
            "Export limit write scale for %s: %s per count, because %s",
            self.entity_id,
            result.write_units_per_count,
            result.reason,
        )
        self.hass.config_entries.async_update_entry(
            entry,
            data={
                **entry.data,
                CONF_EXPORT_WRITE_SCALE: result.write_units_per_count,
                CONF_EXPORT_WRITE_SCALE_FIRMWARE: list(firmware),
                CONF_EXPORT_WRITE_SCALE_PROBE: {
                    **export_scale.document(result),
                    "read_on": dt_util.now().date().isoformat(),
                },
            },
        )
        return result.write_units_per_count

    def _stored_write_scale(self, firmware: list[str | None]) -> int | None:
        """Return the stored factor, unless either firmware string has changed.

        A factor measured on other firmware is discarded rather than trusted:
        the YAML package's users saw this register change behaviour across a
        firmware update (#763), and the probe that replaces it changes
        nothing. Both strings count, because they move independently and the
        times-ten behaviour follows 13250's. A factor stored without the
        strings it was measured on is measured again as well.
        """
        entry = self.coordinator.config_entry
        stored = entry.data.get(CONF_EXPORT_WRITE_SCALE)
        if stored is None:
            return None
        measured_on = entry.data.get(CONF_EXPORT_WRITE_SCALE_FIRMWARE)
        if measured_on == firmware:
            return int(stored)
        _LOGGER.info(
            "Firmware of %s is %s, the export limit's write scale was measured "
            "on %s; measuring it again",
            self.entity_id,
            firmware,
            measured_on,
        )
        data = {
            k: v
            for k, v in entry.data.items()
            if k
            not in (
                CONF_EXPORT_WRITE_SCALE,
                CONF_EXPORT_WRITE_SCALE_FIRMWARE,
                CONF_EXPORT_WRITE_SCALE_PROBE,
            )
        }
        self.hass.config_entries.async_update_entry(entry, data=data)
        return None


class EmsHeartbeatNumber(SungrowNumber):
    """The seconds until the inverter leaves External EMS or VPP by itself.

    A countdown, so what it shows falls between writes. An automation writes
    it again to stay in the mode; when Home Assistant stops writing, the
    inverter ends the charge and returns to self-consumption on its own.
    """

    async def async_set_native_value(self, value: float) -> None:
        """Restart the countdown, or refuse where the inverter would drop it."""
        if not self._counts():
            # The mode may have been set since the last poll, by an app or an
            # energy manager: ask before refusing.
            await self.coordinator.async_refresh()
            if not self._counts():
                raise ServiceValidationError(
                    translation_domain=DOMAIN,
                    translation_key="ems_heartbeat_mode",
                    translation_placeholders={
                        "mode_entity": _sibling_select(
                            self.hass,
                            self.unique_id,
                            self.entity_description.key,
                            EMS_MODE_KEY,
                        )
                    },
                )
        await super().async_set_native_value(value)

    def _counts(self) -> bool:
        """Whether the inverter is in a mode the heartbeat runs in."""
        return self._field(EMS_MODE) in HEARTBEAT_MODES


class EvChargerUserCurrentNumber(SungrowNumber):
    """The managed wallbox's user-defined current, taken only in that mode.

    The inverter refuses a write of register 33545 with exception 0x04 in any
    mode but user defined (37 times at gerd's), so this says why before it
    writes, rather than passing on a refusal nobody can read.

    It also does not stop at the wallbox's rating -- 33.0 A was taken on a
    32 A wallbox -- so this entity's maximum is the only guard there is, and
    it comes from the wallbox where the wallbox reports one.
    """

    @property
    def native_max_value(self) -> float:
        """Return the lower of this wallbox's rating and the static ceiling.

        The static one is 32 A, the largest Sungrow wallbox's rating, and on
        an AC011E-01 that is twice what the hardware takes: a wallbox reports
        its own at input 21263, read 16.0 A there. The lower of the
        two, because a rating above the largest unit Sungrow makes is a
        misread rather than a bigger wallbox.
        """
        ceiling = super().native_max_value
        rating = self._wallbox_rating()
        return ceiling if rating is None else min(rating, ceiling)

    def _wallbox_rating(self) -> float | None:
        """Return the rated current of the wallbox this inverter manages.

        From the wallbox this entry polls itself, or -- where the wallbox has
        an entry of its own and this one left it to it
        (`SungrowRuntimeData.wallbox_elsewhere`) -- from that entry's
        reading, which is the same register on the same hardware. Reaching
        across costs no session: the figure is already polled there.

        A 0 is not a rating (wiki: zero means absent; one reading of 21263
        answered 0), and neither is anything below the 6.0 A the inverter
        takes as its floor -- a bound under the minimum would offer nothing
        at all. Either leaves the static ceiling standing.
        """
        coordinator = self._wallbox_coordinator()
        if coordinator is None:
            return None
        try:
            rating = coordinator.device.field(WALLBOX_RATED_CURRENT)
        except (AttributeError, KeyError):
            return None
        if not isinstance(rating, (int, float)) or rating < ev_charger.MIN_AMPS:
            return None
        return float(rating)

    def _wallbox_coordinator(self) -> SungrowWallboxCoordinator | None:
        """Return the coordinator reading this wallbox, in this entry or another."""
        runtime_data = self._runtime_data
        if runtime_data.wallbox is not None:
            return runtime_data.wallbox
        serial = runtime_data.wallbox_elsewhere
        if serial is None:
            return None
        this_entry = self.coordinator.config_entry.entry_id
        for other in self.hass.config_entries.async_entries(DOMAIN):
            if other.entry_id == this_entry or other.unique_id != serial:
                continue
            return getattr(getattr(other, "runtime_data", None), "wallbox", None)
        return None

    async def async_set_native_value(self, value: float) -> None:
        """Write the current, or refuse while the mode is not user defined."""
        # The app may have changed the mode since the last poll.
        await self._async_read_before_write()
        block = self.coordinator.device.component(self.entity_description.component)
        if getattr(block, "ev_charger_mode_raw", None) != ev_charger.USER_DEFINED:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="ev_charger_user_current_mode",
                translation_placeholders={"mode_entity": self._mode_entity_id()},
            )
        await super().async_set_native_value(value)

    def _mode_entity_id(self) -> str:
        """Return the mode select's entity id, or its key if it has none."""
        return ev_charger_mode_entity_id(
            self.hass, self.unique_id, self.entity_description.key
        )


class SgPowerLimitNumber(WritingEntity, SungrowStringInverterEntity, NumberEntity):
    """An SG's power limit, as a share of its rated power (holding 5008)."""

    entity_description: SungrowNumberDescription
    coordinator: SungrowStringInverterCoordinator

    def __init__(self, runtime_data: SungrowRuntimeData) -> None:
        """Initialize the entity."""
        super().__init__(
            runtime_data.string_inverter[POWER_LIMIT.component], POWER_LIMIT
        )
        self._runtime_data = runtime_data

    @property
    def native_value(self) -> float | None:
        """Return the limit the inverter holds, or None where it did not read."""
        value = self.coordinator.device.field(self.entity_description.field)
        return float(value) if isinstance(value, int | float) else None

    async def async_set_native_value(self, value: float) -> None:
        """Switch the limitation on, then set it.

        In the order that was watched working: the inverter takes the setting
        only while the switch (5007) is on.
        """
        await self._async_write(
            ("power_limitation_raw", LIMITATION_ON),
            (self.entity_description.field, value),
        )

    async def async_refresh_after_write(self) -> None:
        """Read the block twice and show the second answer.

        A WiNet-S answers the first read after a write from its cache, and
        this tier is next polled minutes later. The capability test reads
        back the same way (`capability_test.documented`).
        """
        with suppress(ModbusError):
            await self.coordinator.device.component(
                self.entity_description.component
            ).async_update()
        await super().async_refresh_after_write()


def ev_charger_mode_entity_id(
    hass: HomeAssistant, unique_id: str | None, key: str
) -> str:
    """Return the mode select's entity id beside a control, or its key if none.

    For the refusals of what the inverter takes only in user-defined mode:
    they name the select that sets it.
    """
    return _sibling_select(hass, unique_id, key, EV_CHARGER_MODE_KEY)


def _sibling_select(
    hass: HomeAssistant, unique_id: str | None, key: str, select_key: str
) -> str:
    """Return the entity id of the same device's select, or its key if none."""
    if unique_id and unique_id.endswith(key):
        registry = er.async_get(hass)
        if entity_id := registry.async_get_entity_id(
            "select", DOMAIN, unique_id.removesuffix(key) + select_key
        ):
            return entity_id
    return select_key
