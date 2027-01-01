"""Look again for a battery pack, wallbox or EnergyBridge setup did not find.

Each is looked for once, at setup, by the unit sweep
(`entry_subdevices.async_find`), and one that missed it -- a busy dongle, an
outage, an EnergyBridge while the house islands -- stays unavailable until the
entry reloads. So one this entry has had before is
asked for again, and the entry reloads once it answers.

Only one it has had before, by the device registry: every other unit costs a
timeout, and an inverter without an SBR drops the connection on one. Or one
that may be at a unit setup left busy (0x04 or 0x06 after its one more ask,
`sweep.Found.unsettled`): that unit answered, and settled nothing. Less and
less often, too, because a device can be gone for good, as after moving from
the dongle to the cable.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta
import logging

from modbus_connection import ModbusError, ModbusUnit

from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.event import async_call_later
from homeassistant.util.hass_dict import HassKey
from sungrow_modbus import UpdateReport
from sungrow_modbus.battery.device import SungrowBattery
from sungrow_modbus.energybridge import SungrowEnergyBridge
from sungrow_modbus.prober import Prober
from sungrow_modbus.sweep import async_sweep
from sungrow_modbus.wallbox.device import SungrowWallbox

from .const import CONF_UNIT_ID, DOMAIN
from .coordinator import (
    SungrowBatteryCoordinator,
    SungrowConfigEntry,
    SungrowEnergyBridgeCoordinator,
    SungrowWallboxCoordinator,
)
from .entry_setup import unit_factory
from .route import ROUTE_MODULE, ROUTE_WINET
from .silent_units import PACK_KINDS, SWEEP_KIND, in_order, known, unit_of

_LOGGER = logging.getLogger(__name__)

#: The first look after a setup, doubled after every one that found nothing.
FIRST_LOOK = timedelta(minutes=10)
LONGEST_WAIT = timedelta(hours=6)

#: Looks that found nothing or ended in a reload, by entry id. Outside the
#: entry, so a device that answers here and misses each setup after it does
#: not reload the entry every ten minutes.
_LOOKS: HassKey[dict[str, int]] = HassKey(f"{DOMAIN}_subdevice_looks")


@callback
def async_setup(
    hass: HomeAssistant,
    entry: SungrowConfigEntry,
    route: str | None = None,
    unsettled: tuple[str, ...] = (),
) -> None:
    """Look again later where this setup missed a device the entry has had.

    `unsettled` are the sweep's kinds a unit it left busy may hold, looked
    for as if the entry had had them.
    """
    if not missing(hass, entry, unsettled):
        hass.data.setdefault(_LOOKS, {}).pop(entry.entry_id, None)
        return
    retry = _Retry(hass, entry, route, unsettled)
    entry.async_on_unload(retry.async_cancel)
    retry.async_schedule()


@callback
def missing(
    hass: HomeAssistant, entry: SungrowConfigEntry, unsettled: tuple[str, ...] = ()
) -> tuple[str, ...]:
    """Return the kinds this entry has a device for and did not find at setup.

    And those of `unsettled` (the sweep's kinds) it did not find. Asked anew
    before every look, so a device its owner deleted or disabled is not looked
    for. A wallbox read by an entry of its own is not missing.
    """
    runtime = entry.runtime_data
    kinds = []
    if runtime.battery is None:
        kinds.append(SungrowBatteryCoordinator.kind)
    if runtime.wallbox is None and runtime.wallbox_elsewhere is None:
        kinds.append(SungrowWallboxCoordinator.kind)
    if runtime.energybridge is None:
        kinds.append(SungrowEnergyBridgeCoordinator.kind)
    had = known(hass, entry, str(runtime.inverter_coordinator.device.serial_number))
    polled = {pack.kind for pack in runtime.further_packs}
    further = [kind for kind in PACK_KINDS[1:] if kind in had and kind not in polled]
    return (
        *(kind for kind in kinds if kind in had or SWEEP_KIND[kind] in unsettled),
        *further,
    )


async def async_answers(
    kind: str,
    unit_for: Callable[[int], ModbusUnit],
    prober: Prober,
    route: str | None = None,
    had: set[str] | None = None,
) -> bool:
    """Whether the device is there and reads, not only its probe.

    `had` are the kinds the entry has had, which decide how far a battery
    stack's place in the row is trusted (`silent_units.in_order`).

    Setup skips one that answers its probe and then fails a read, so a probe
    alone would reload the entry for nothing.
    """
    report: UpdateReport
    wanted = SWEEP_KIND[kind]
    found = await async_sweep(prober, route in (ROUTE_WINET, ROUTE_MODULE), (wanted,))
    if (unit := unit_of(in_order(found, had or set()), kind)) is None:
        return False
    try:
        if kind in PACK_KINDS:
            report = await SungrowBattery(unit_for(unit), unit).async_update()
        elif kind == SungrowWallboxCoordinator.kind:
            report = await SungrowWallbox(unit_for(unit), unit).async_update(
                only=SungrowWallboxCoordinator.fast
            )
        else:
            report = await SungrowEnergyBridge(unit_for(unit), unit).async_update(
                only=SungrowEnergyBridgeCoordinator.fast
            )
    except (ModbusError, TimeoutError, OSError) as err:
        _LOGGER.debug("The %s did not answer: %s", kind, err)
        return False
    return bool(report.updated)


class _Retry:
    """One entry's next look, until it finds one of them or the entry unloads."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: SungrowConfigEntry,
        route: str | None,
        unsettled: tuple[str, ...],
    ) -> None:
        """Hold the entry; nothing is asked before `async_schedule`'s time."""
        self.hass = hass
        self.entry = entry
        self._route = route
        self._unsettled = unsettled
        self._cancel: CALLBACK_TYPE | None = None
        self._units: dict[int, ModbusUnit] = {}

    @property
    def _looks(self) -> dict[str, int]:
        return self.hass.data.setdefault(_LOOKS, {})

    def _unit(self, unit_id: int) -> ModbusUnit:
        """Return the endpoint's unit, asked for once: each hold is kept till unload."""
        if unit_id not in self._units:
            self._units[unit_id] = unit_factory(self.hass, self.entry)(unit_id)
        return self._units[unit_id]

    @callback
    def async_schedule(self) -> None:
        """Set the next look, later the more of them found nothing."""
        looks = min(self._looks.get(self.entry.entry_id, 0), 10)
        self._cancel = async_call_later(
            self.hass, min(FIRST_LOOK * 2**looks, LONGEST_WAIT), self._async_due
        )

    @callback
    def async_cancel(self) -> None:
        """Drop the next look."""
        if self._cancel is not None:
            self._cancel()
            self._cancel = None

    @callback
    def _async_due(self, _now: datetime) -> None:
        self._cancel = None
        # The entry's own task, so unloading it ends a look still under way.
        self.entry.async_create_background_task(
            self.hass, self._async_look(), f"{DOMAIN} sub-device look"
        )

    def _link_is_taken(self) -> bool:
        """Whether a run holds the link, or the inverter itself does not answer."""
        runtime = self.entry.runtime_data
        return bool(
            runtime.polling_paused
            or runtime.write_owners
            or not runtime.inverter_coordinator.last_update_success
        )

    async def _async_look(self) -> None:
        """Ask for each missing device, one at a time; reload on the first."""
        if not (kinds := missing(self.hass, self.entry, self._unsettled)):
            return
        # A silent unit can cost the questions after it (`sungrow_modbus.prober`),
        # so each look starts with another kind as well.
        first = self._looks.get(self.entry.entry_id, 0) % len(kinds)
        prober = Prober(self._unit, self.entry.data[CONF_UNIT_ID])
        serial = str(self.entry.runtime_data.inverter_coordinator.device.serial_number)
        had = known(self.hass, self.entry, serial)
        for kind in (*kinds[first:], *kinds[:first]):
            if self._link_is_taken():
                # No look, so the next one is not put off further.
                self.async_schedule()
                return
            if not await async_answers(kind, self._unit, prober, self._route, had):
                continue
            if self._link_is_taken():
                # A run began meanwhile: a reload would end it.
                self.async_schedule()
                return
            self._count()
            _LOGGER.info(
                "%s: the %s missed at setup answers now; reloading to add it",
                self.entry.title,
                kind,
            )
            self.hass.config_entries.async_schedule_reload(self.entry.entry_id)
            return
        self._count()
        self.async_schedule()

    def _count(self) -> None:
        self._looks[self.entry.entry_id] = self._looks.get(self.entry.entry_id, 0) + 1
