"""The setup flow's search: sweep a network, or ask at a typed address.

Both end in the same place, a device that has answered over Modbus, which
`config_flow_entry.py` makes an entry of. What is asked at an address is
`config_flow_probes.py`.
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import suppress
import logging
from typing import Any

from modbus_connection import ModbusError
import probatio

from homeassistant.components import network
from homeassistant.config_entries import (
    SOURCE_INTEGRATION_DISCOVERY,
    SOURCE_USER,
    ConfigFlowResult,
)
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import callback
from homeassistant.data_entry_flow import UnknownFlow
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import discovery_flow
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)
from sungrow_modbus import MAX_HOSTS, NetworkTooLarge, async_sweep, hosts_in, network_of
from sungrow_modbus.discovery import CONCURRENCY, TIMEOUT, async_port_open

from . import config_flow_probes as probes
from .config_flow_entry import SungrowEntrySteps
from .config_flow_schemas import (
    NOT_LISTED,
    STEP_USER_DATA_SCHEMA,
    _described,
    _is_container_bridge,
    _scan_schema,
)
from .const import (
    CONF_KIND,
    CONF_MODE,
    CONF_NETWORK,
    CONF_UNIT_ID,
    DEFAULT_NAME,
    DOMAIN,
    IDENTIFY_UNITS,
    KIND_IHOMEMANAGER,
    SCAN_PORTS,
    UNIT_247_PORTS,
    WALLBOX_TLS_PORT,
)
from .flow_entity_ids import flow_texts

_LOGGER = logging.getLogger(__name__)

#: Every port a sweep looks on: the inverter's two, the other two an
#: iHomeManager or a Logger may serve unit 247 on, and 516, where a wallbox
#: or a Logger speaks Modbus inside TLS. A port is only a TCP connect here;
#: what answers is asked afterwards.
SWEEP_PORTS: tuple[int, ...] = tuple(
    sorted({*SCAN_PORTS, *UNIT_247_PORTS, WALLBOX_TLS_PORT})
)

#: The picker's value for a wallbox, so it cannot collide with an inverter's
#: address.
WALLBOX_PREFIX = "wallbox:"

#: The picker's value for an iHomeManager or Logger: `unit247:<host>:<port>`.
UNIT_247_PREFIX = "unit247:"

#: What a search's leftover offer holds (`_async_offer_the_rest`).
DEVICE_INVERTER = "inverter"
DEVICE_WALLBOX = "wallbox"
DEVICE_UNIT_247 = "unit_247"


def _judge_identity(
    inverter: Any, errors: dict[str, str], placeholders: dict[str, str]
) -> None:
    """Say in `errors` why an inverter that answered cannot be added, if so."""
    code = inverter.device_type_code
    if inverter.serial_number is None:
        errors["base"] = "no_serial_number"
    elif probes.model_of(inverter) is None:
        errors["base"] = "unrecognized_inverter"
        placeholders["code"] = "unknown" if code is None else f"0x{code:04X}"


class SungrowSearchSteps(SungrowEntrySteps):
    """Find what there is to set up, and let the owner pick."""

    async def async_step_find(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Offer to look for the inverter, or to be told where it is.

        Searching first, because the question this flow opens with -- what is
        the inverter's IP address -- is one many users cannot answer without
        going to look at their router.
        """
        return self.async_show_menu(step_id="find", menu_options=["search", "manual"])

    async def async_step_search(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the range to sweep, and start the sweep once it parses.

        The sweep itself, and why an open port is not an inverter, is
        `_async_sweep_and_identify`.
        """
        errors: dict[str, str] = {}
        placeholders: dict[str, str] = {}

        if user_input is not None:
            self._searched = user_input[CONF_NETWORK]
            try:
                # Validated here rather than inside the task, so a typed
                # range that cannot be parsed comes straight back to this
                # form. A progress step that appeared for a second and
                # returned an error would be a worse way to say the same
                # thing.
                hosts_in(self._searched)
            # `NetworkTooLarge` subclasses `ValueError`, so this order is not
            # cosmetic: catching the general one first turns "that is 16
            # million addresses" into "that is not a network", which is both
            # wrong and unhelpful.
            except NetworkTooLarge as err:
                errors["base"] = "network_too_large"
                placeholders["hosts"] = str(err.hosts)
                placeholders["limit"] = str(MAX_HOSTS)
            except ValueError as err:
                errors[CONF_NETWORK] = "invalid_network"
                placeholders["error"] = str(err)
            else:
                if self._searched not in self._tried:
                    self._tried.append(self._searched)
                return await self.async_step_searching()

        own = await self._async_default_network()
        # After a search that found nothing the field is empty, because any
        # range filled in there would be a guess.
        network = "" if self._tried else own
        if errors:
            # Mistyped: correcting it beats typing it again.
            network = self._searched
        return self.async_show_form(
            # Says whether the field was prefilled from a real adapter or
            # left empty because nothing usable was found. Without this a
            # blank box looks like a bug rather than an honest answer. A step
            # each, so the sentence is the translation's (`texts.py`).
            step_id=(
                "search_tried"
                if self._tried
                else "search"
                if own
                else "search_not_detected"
            ),
            data_schema=_scan_schema(network),
            errors=errors,
            description_placeholders={**placeholders, "tried": ", ".join(self._tried)},
            last_step=False,
        )

    async def async_step_search_tried(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the search page after a search that found nothing."""
        return await self.async_step_search(user_input)

    async def async_step_search_not_detected(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the search page where no network could be detected."""
        return await self.async_step_search(user_input)

    async def async_step_searching(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Sweep, with a bar, because a quiet network is slow and silent.

        Every address with nothing listening costs the full connect timeout,
        so the sweep of a /24 spends most of its time proving absences. That
        is exactly when somebody wonders whether it has hung.

        The bar is driven by addresses settled rather than by time: how long
        a sweep takes depends on how many addresses are quiet, which is the
        thing nobody knows in advance.
        """
        if self._sweep_task is None:
            self._sweep_task = self.hass.async_create_task(
                self._async_sweep_and_identify(), eager_start=False
            )

        if not self._sweep_task.done():
            action, values = self._stage
            return self.async_show_progress(
                step_id="searching",
                progress_action=action,
                progress_task=self._sweep_task,
                description_placeholders={"network": self._searched, **values},
            )

        self._sweep_task = None
        return self.async_show_progress_done(
            next_step_id=(
                "pick"
                if self._found or self._wallboxes or self._unit_247
                else "nothing_found"
            )
        )

    async def _async_sweep_and_identify(self) -> None:
        """Look on every port this project knows, and ask what answered.

        Both passes matter, and the second is the one that decides: an open
        port 502 is not a Modbus device. A sweep of the maintainer's own LAN
        turned up a gateway that accepts the connection and echoes bytes
        back, so nothing is called an inverter until it has answered a read
        of its device type register.
        """
        texts = await flow_texts(self)
        candidates: list[tuple[str, int]] = []
        addresses = len(hosts_in(self._searched))
        settled = 0

        # **Two phases, one bar.** Counting only the sweep would leave the
        # bar at 100% while identification runs, which on a real /24 is
        # about 45 silent seconds: every candidate that is not a Sungrow
        # costs one Modbus read per unit id in `IDENTIFY_UNITS`, each with
        # its own timeout, before it can be ruled out.
        #
        # Weighted rather than counted, because the two phases are not the
        # same size and the number of candidates is unknown until the first
        # one ends. Connects are concurrent; a refused identification is five
        # sequential reads.
        sweeping = 0.7

        def _sweep_progress(done: int, _of: int) -> None:
            self.async_update_progress(
                sweeping * (settled + done) / (addresses * len(SWEEP_PORTS))
            )

        for port in SWEEP_PORTS:
            found = await async_sweep(
                self._searched, port=port, on_progress=_sweep_progress
            )
            # The one line that makes a failed search diagnosable afterwards:
            # which network was swept, on which port, and what answered --
            # the first thing anybody would ask, and the one thing that
            # cannot be recovered from the dialog.
            _LOGGER.debug(
                "Swept %s on port %s: %s answered",
                self._searched,
                port,
                ", ".join(found) or "nothing",
            )
            candidates.extend((host, port) for host in found)
            settled += addresses
            self._set_stage(
                "searching_checked",
                settled=settled,
                total=addresses * len(SWEEP_PORTS),
                answered=len({host for host, _ in candidates}),
            )

        # **A sweep that found nothing gets one slower second chance**, and
        # this is not defensive programming -- it is a measured failure.
        #
        # `async_port_open` gives each address one connect and `wait_for`
        # measures wall clock, so an address is ruled out on a stopwatch
        # rather than on an answer. With many sockets in flight and a
        # short budget, anything that slows the event loop takes the budget
        # away from connects that would have completed in six milliseconds.
        # Measured here: under an asyncio debug-mode loop -- which is exactly
        # what `hass --debug` runs -- a sweep of a /24 holding two live
        # inverters reported **nothing at all**, three runs out of three,
        # while the same sweep on a normal loop found both every time. A
        # Raspberry Pi doing something else is the same shape of problem.
        #
        # Retried only when *nothing* answered, because that is both the
        # cheapest moment to spend the time -- the alternative is telling
        # somebody their inverter does not exist -- and the case where a
        # false absence does the most damage. Half the concurrency and twice
        # the timeout, which was enough for three runs out of three under the
        # same debug loop that failed three out of three at the defaults.
        if not candidates:
            self._set_stage("searching_retry")
            for port in SWEEP_PORTS:
                found = await async_sweep(
                    self._searched,
                    port=port,
                    concurrency=max(1, CONCURRENCY // 2),
                    timeout=TIMEOUT * 2,
                )
                _LOGGER.debug(
                    "Re-swept %s on port %s slowly: %s answered",
                    self._searched,
                    port,
                    ", ".join(found) or "nothing",
                )
                candidates.extend((host, port) for host in found)

        # Addresses, not address-and-port pairs. One device answering on
        # both 502 and 503 is one thing that answered, and telling somebody
        # "2 answered but none was a Sungrow" when there is one box on their
        # wall is a worse lie than saying nothing.
        self._candidates = len({host for host, _ in candidates})
        wallbox_hosts = sorted(
            {host for host, port in candidates if port == WALLBOX_TLS_PORT}
        )
        unit_247_candidates = sorted(
            (h, p) for h, p in candidates if p in UNIT_247_PORTS
        )
        # Every port that answered at an address, for the stage line: the
        # identification itself only asks 502 and 503, but what the dialog
        # reports is what this address has open, which is what somebody
        # looking at their own network wants to compare against.
        open_ports: dict[str, list[int]] = {}
        for host, port in candidates:
            open_ports.setdefault(host, []).append(port)
        candidates = [(h, p) for h, p in candidates if p in SCAN_PORTS]

        # Wallboxes before any inverter is asked on 516: a wallbox refuses
        # connections in quick succession.
        self._wallboxes = {}
        for host in wallbox_hosts:
            if (wallbox := await probes.async_probe_wallbox(self.hass, host)) is None:
                continue
            self._wallboxes[host] = await probes.async_wallbox_row(
                wallbox, host, texts=texts
            )
        _LOGGER.debug(
            "Identified %s wallbox(es) on %s: %s",
            len(self._wallboxes),
            self._searched,
            ", ".join(sorted(self._wallboxes)) or "none",
        )
        # 516 last, inside TLS, where no wallbox answered: a WiNet-S may
        # serve its inverter there alone, with 502 off (`_async_identify`
        # skips an address already identified on a plain port).
        candidates += [
            (h, WALLBOX_TLS_PORT) for h in wallbox_hosts if h not in self._wallboxes
        ]

        def _identifying(host: str, index: int, of: int) -> None:
            self.async_update_progress(sweeping + (1 - sweeping) * (index - 1) / of)
            self._set_stage(
                "searching_asking",
                host=host,
                index=index,
                of=of,
                ports=", ".join(str(p) for p in sorted(set(open_ports[host]))),
            )

        self._found = await self._async_identify(candidates, on_candidate=_identifying)
        # Unit 247 last: on a plain port wherever one was open, and over TLS
        # on 516 wherever no wallbox answered there -- a current Logger1000
        # opens only 516. One device per address: an iHomeManager may answer
        # on more than one port, and the first is enough.
        self._unit_247 = {}
        tls_hosts = [
            h
            for h in wallbox_hosts
            if h not in self._wallboxes
            and self._found.get(h, {}).get(CONF_PORT) != WALLBOX_TLS_PORT
        ]
        tried = [(h, p, False) for h, p in unit_247_candidates]
        tried += [(h, WALLBOX_TLS_PORT, True) for h in tls_hosts]
        seen: set[str] = set()
        for host, port, tls in tried:
            if host in seen:
                continue
            if (
                who := await probes.async_probe_unit_247(self.hass, host, port, tls=tls)
            ) is None:
                continue
            seen.add(host)
            self._unit_247[f"{host}:{port}"] = await probes.async_unit_247_row(
                who, host, port, tls=tls, texts=texts
            )
        _LOGGER.debug(
            "Identified %s device(s) at unit 247 on %s: %s",
            len(self._unit_247),
            self._searched,
            ", ".join(sorted(self._unit_247)) or "none",
        )
        _LOGGER.debug(
            "Identified %s of %s candidate(s) on %s as Sungrow: %s",
            len(self._found),
            len(candidates),
            self._searched,
            ", ".join(sorted(self._found)) or "none",
        )
        self.async_update_progress(1.0)

    @callback
    def _set_stage(self, action: str, **values: object) -> None:
        """Say what is happening, and make the dialog show it.

        Home Assistant re-renders a progress step when its placeholders
        change -- but only when the step is entered again, which nothing does
        on its own while a task runs. So the flow is reconfigured from inside
        the task, which is what HACS's own device-code step does. Without it
        the first text stays on screen for the whole sweep.

        The flow can be gone by the time the task runs -- the owner closed
        the dialog mid-sweep -- so `UnknownFlow` is caught inside the task,
        where it is raised.
        """
        stage = (action, {key: str(value) for key, value in values.items()})
        if stage == self._stage:
            return
        self._stage = stage

        async def _async_show() -> None:
            with suppress(UnknownFlow):
                await self.hass.config_entries.flow.async_configure(
                    flow_id=self.flow_id
                )

        self.hass.async_create_task(_async_show(), eager_start=False)

    async def async_step_nothing_found(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Say what was looked at, and offer a way onwards from it.

        Home Assistant renders a menu as buttons, which is the only way to
        give a step somewhere to go other than forwards: a form with an error
        leaves the user staring at the same fields with no way back to the
        menu they came from.
        """
        return self.async_show_menu(
            step_id="nothing_found",
            menu_options=["search", "manual", "start_over"],
            description_placeholders={
                "scanned": self._searched,
                "count": str(self._candidates),
            },
        )

    async def async_step_start_over(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Return to the choice of *how to find* the inverter.

        Which is where the flow starts anyway: "back to the start" and the
        first screen are the same screen.
        """
        return await self.async_step_find()

    async def async_step_pick(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Let the user choose between the inverters that answered."""
        if user_input is not None:
            if user_input[CONF_HOST] == NOT_LISTED:
                return await self.async_step_manual()
            self._async_offer_the_rest(user_input[CONF_HOST])
            if user_input[CONF_HOST].startswith(UNIT_247_PREFIX):
                return await self._async_add_unit_247(
                    user_input[CONF_HOST].removeprefix(UNIT_247_PREFIX)
                )
            if user_input[CONF_HOST].startswith(WALLBOX_PREFIX):
                return await self._async_add_wallbox(
                    user_input[CONF_HOST].removeprefix(WALLBOX_PREFIX)
                )
            found = self._found[user_input[CONF_HOST]]
            if (
                claimed := await self._async_claim(
                    found["serial"], found, found.get("direct")
                )
            ) is not None:
                return claimed
            self._data = {**probes.endpoint(found), **found.get("kind", {})}
            self._title = found["model"] or DEFAULT_NAME
            self._role = found.get("role")
            # Only where there is more than one inverter to tell apart, and
            # counted by **serial**: two addresses of one machine are one
            # inverter, so a house with a cable and a dongle is not asked to
            # name anything. An offered inverter brings the search's count.
            self._others = max(
                len({entry["serial"] for entry in self._found.values()}),
                found.get("inverters", 1),
            )
            return await self.async_step_cluster()

        # In the order `_described` put them, not re-sorted by address: it
        # ranks a direct path above a dongle, which a plain `sorted()` here
        # would throw away.
        options = [
            SelectOptionDict(value=host, label=found["label"])
            for host, found in self._found.items()
        ]
        options.extend(
            SelectOptionDict(value=f"{WALLBOX_PREFIX}{host}", label=wallbox["label"])
            for host, wallbox in self._wallboxes.items()
        )
        options.extend(
            SelectOptionDict(value=f"{UNIT_247_PREFIX}{key}", label=device["label"])
            for key, device in self._unit_247.items()
        )
        # The search can identify a real inverter that is not the one the user
        # meant -- a neighbour's, on a shared network, or the second of two.
        # Without this the only way out of the list is to abandon the flow.
        texts = await flow_texts(self)
        options.append(SelectOptionDict(value=NOT_LISTED, label=texts("pick_none")))
        # **Devices, not rows.** Inverters are counted by serial, because one
        # inverter on a cable and a dongle -- or beside a Modbus proxy --
        # answers at two addresses and is one device; the list below still
        # shows a row per address, which `pick_addresses` says where the two
        # numbers differ. Told apart by kind, because "2 devices" when one is
        # a wallbox answers none of the questions somebody has here.
        inverters = len({entry["serial"] for entry in self._found.values()})
        ihomemanagers = sum(
            1
            for device in self._unit_247.values()
            if device[CONF_KIND] == KIND_IHOMEMANAGER
        )
        # Spelled out rather than built from the kind, so every sentence the
        # dialog can show is greppable from the table (`tests/test_flow_texts.py`).
        counted = (
            ("pick_inverter_one", "pick_inverter_many", inverters),
            ("pick_wallbox_one", "pick_wallbox_many", len(self._wallboxes)),
            ("pick_ihomemanager_one", "pick_ihomemanager_many", ihomemanagers),
            (
                "pick_logger_one",
                "pick_logger_many",
                len(self._unit_247) - ihomemanagers,
            ),
        )
        breakdown = ", ".join(
            texts(one if number == 1 else many, count=number)
            for one, many, number in counted
            if number
        )
        count = sum(number for *_, number in counted)
        summary = texts(
            "pick_found_one" if count == 1 else "pick_found_many",
            count=count,
            breakdown=breakdown,
        )
        if len(options) - 1 != count:
            summary += " " + texts("pick_addresses", rows=len(options) - 1)
        return self.async_show_form(
            step_id="pick",
            data_schema=probatio.Schema(
                {
                    probatio.Required(
                        CONF_HOST, default=options[0]["value"]
                    ): SelectSelector(
                        SelectSelectorConfig(
                            options=options, mode=SelectSelectorMode.LIST
                        )
                    )
                }
            ),
            # Built here as a whole, rows and all, so the page reads in one
            # language, the system's (`texts.py`).
            description_placeholders={
                "count": str(count),
                "pick": summary
                + "\n\n"
                + texts("pick_add_first")
                + (
                    "\n\n" + texts("search_same_dongle")
                    if any(entry.get("same_dongle") for entry in self._found.values())
                    else ""
                )
                + (
                    # The inverter entry gives a wallbox up to the entry at its
                    # own address. Only a dongle forwards one, so only there
                    # could somebody expect both.
                    "\n\n" + texts("search_wallbox_own_entry")
                    if self._wallboxes
                    and any(
                        entry.get("direct") is False for entry in self._found.values()
                    )
                    else ""
                )
                + (
                    "\n\n" + texts("search_through_ihomemanager")
                    if any(
                        device[CONF_KIND] == KIND_IHOMEMANAGER
                        and device[CONF_HOST] in self._found
                        for device in self._unit_247.values()
                    )
                    else ""
                ),
            },
            last_step=False,
        )

    @callback
    def _async_offer_the_rest(self, picked: str) -> None:
        """Offer every device the search found and the owner did not pick.

        A flow makes one entry, so each of the others becomes a discovery
        flow of its own: a *Discovered* card, confirmed without searching
        again. One per **serial** for inverters -- a cable and a dongle to
        one machine are one card, its first address the one `_described`
        ranked first -- and the picked inverter's other address is no card
        at all. Anything already set up or already offered is dropped by
        the discovery step itself, by unique id.

        Only from a search the owner started: a flow that is itself an
        offer has nothing else to hand on.
        """
        if self.source != SOURCE_USER:
            return
        picked_serial = (found := self._found.get(picked)) and found["serial"]
        serials = {entry["serial"] for entry in self._found.values()}
        offers: list[dict[str, Any]] = []
        seen: set[str] = {picked_serial} if picked_serial else set()
        for host, entry in self._found.items():
            if entry["serial"] in seen:
                continue
            seen.add(entry["serial"])
            offers.append(
                {
                    **entry,
                    "device": DEVICE_INVERTER,
                    "key": host,
                    "inverters": len(serials),
                }
            )
        offers.extend(
            {**wallbox, "device": DEVICE_WALLBOX, "key": host}
            for host, wallbox in self._wallboxes.items()
            if f"{WALLBOX_PREFIX}{host}" != picked
        )
        offers.extend(
            {**device, "device": DEVICE_UNIT_247, "key": key}
            for key, device in self._unit_247.items()
            if f"{UNIT_247_PREFIX}{key}" != picked
        )
        for offer in offers:
            discovery_flow.async_create_flow(
                self.hass,
                DOMAIN,
                {"source": SOURCE_INTEGRATION_DISCOVERY},
                {**offer, CONF_MODE: self._mode},
            )

    async def _async_wallbox_at(self, host: str) -> ConfigFlowResult | None:
        """Add the wallbox at a typed address, or None where none answers there."""
        if (wallbox := await probes.async_probe_wallbox(self.hass, host)) is None:
            return None
        model, serial = wallbox
        self._wallboxes = {host: {"model": model, "serial": serial}}
        return await self._async_add_wallbox(host, typed=True)

    async def _async_default_network(self) -> str:
        """Return the subnet worth searching, or "" if it cannot be known.

        Anything wider than the sweep limit is offered as a /24 around the
        address instead, because prefilling a form with 65534 addresses
        invites a very long wait.

        **A container bridge is skipped.** Home Assistant in Docker with
        bridge networking sits on `172.17.0.2/16` and reports exactly that; a
        /24 around it is `172.17.0.0/24`, which is the bridge and never the
        inverter. The
        container can still *reach* the inverter -- the bridge NATs, so it
        follows the host's routing -- so a search looks like it should work
        and sweeps 254 addresses of nothing. Measured in this project's own
        devcontainer, where it offered the bridge while the inverter was two
        networks away.

        There is no way to discover the right range from inside: the bridge
        hides the host's routing, and multicast does not cross it either, so
        mDNS finds nothing. So this returns **""** rather than a guess, and
        the form says why and asks. A wrong default that looks right is worse
        than an empty field, because it sends somebody to a dead end and
        tells them their inverter is not there.
        """
        fallbacks: list[str] = []
        for adapter in await network.async_get_adapters(self.hass):
            if not adapter["enabled"]:
                continue
            for address in adapter["ipv4"]:
                if _is_container_bridge(address["address"]):
                    continue
                candidate = network_of(address["address"], address["network_prefix"])
                if address["network_prefix"] >= 22:
                    return candidate
                fallbacks.append(network_of(address["address"], 24))
        return fallbacks[0] if fallbacks else ""

    async def _async_identify(
        self,
        candidates: list[tuple[str, int]],
        on_candidate: Callable[[str, int, int], None] | None = None,
    ) -> dict[str, dict[str, Any]]:
        """Ask each candidate what it is, keeping only the ones that answer.

        Takes address **and port** together, and every candidate in one call.
        Both matter: a sweep tries more than one port, and `_described`
        at the end is the only thing that can see that two addresses carry
        one serial -- so identifying them one at a time would describe a
        two-path inverter as two strangers.

        Every candidate unit, not just unit 1. Measured at a two-inverter
        house: the second answers on unit **2** at its own LAN port and times
        out on 1, because a cluster slave's own device address is 2 -- so
        asking only unit 1 would report that inverter absent. Only the rare
        case pays for it: an address with an inverter on unit 1 stops at the
        first unit.
        """
        found: dict[str, dict[str, Any]] = {}
        for index, (host, port) in enumerate(candidates, start=1):
            if on_candidate is not None:
                on_candidate(host, index, len(candidates))
            if host in found:
                # Already identified on an earlier port. `SCAN_PORTS` is
                # ordered so that is 502, the one Sungrow's own documentation
                # names.
                continue
            for unit_id in IDENTIFY_UNITS:
                try:
                    inverter, direct, battery = await probes.async_probe(
                        self.hass, host, port, unit_id, tls=port == WALLBOX_TLS_PORT
                    )
                except (ModbusError, HomeAssistantError):
                    # Something is listening on the Modbus port that is not a
                    # Sungrow inverter -- common enough to be unremarkable,
                    # and measured: one of five endpoints on one subnet
                    # refuses the serial register on every unit id.
                    continue
                serial = inverter.serial_number
                if serial is None:
                    # Answered and named nothing. Something is there and
                    # talking, so a later unit answering would be a different
                    # device, and reporting it as this address's identity
                    # would be wrong.
                    break
                found[host] = await probes.async_inverter_row(
                    inverter, host, port, unit_id, direct=direct, battery=battery
                )
                break
        local = await probes.async_local_addresses(self.hass)
        return _described(found, local, texts=await flow_texts(self))

    async def async_step_manual(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Take the connection details from the user, and add what is there.

        The typed port first, and only where nothing answers on it the other
        ports a Sungrow device may serve, so that the address alone is enough.
        An answer that cannot be used ends it: its error says more than the
        next port would.
        """
        errors: dict[str, str] = {}
        # The description ends in `{error}`, so it must be present on the
        # first showing too, or the frontend prints a formatjs error instead.
        placeholders: dict[str, str] = {"error": ""}

        if user_input is not None:
            added = await self._async_add_typed(
                user_input, errors, placeholders, patient=True
            )
            if added is None and errors["base"] in (
                "cannot_connect",
                "connection_dropped",
            ):
                added = await self._async_add_at_other_ports(user_input)
            if added is not None:
                return added

        return self.async_show_form(
            step_id="manual",
            data_schema=STEP_USER_DATA_SCHEMA,
            errors=errors,
            description_placeholders=placeholders,
        )

    async def _async_add_at_other_ports(
        self, typed: dict[str, Any]
    ) -> ConfigFlowResult | None:
        """Add what answers at the typed address on a port nobody typed, or None.

        The search's ports and its division of them: an inverter is asked for
        on `SCAN_PORTS`, unit 247 on every plain port. Only where a connection
        opens, because a closed port costs a second and a Modbus request to it
        ten.

        516 comes last, and the wallbox is asked there without that look: it
        refuses connections in quick succession. Then, where 516 is open, an
        inverter inside TLS: a WiNet-S may serve it there alone, with 502 off.
        """
        host, typed_port = typed[CONF_HOST], typed[CONF_PORT]
        for port in SWEEP_PORTS:
            if port in (typed_port, WALLBOX_TLS_PORT):
                continue
            if await async_port_open(host, port) and (
                added := await self._async_add_typed(
                    {**typed, CONF_PORT: port}, {}, {}, ask_inverter=port in SCAN_PORTS
                )
            ):
                return added
        if typed_port == WALLBOX_TLS_PORT:
            return None
        if (added := await self._async_wallbox_at(host)) is not None:
            return added
        if not await async_port_open(host, WALLBOX_TLS_PORT):
            return None
        return await self._async_add_typed(
            {**typed, CONF_PORT: WALLBOX_TLS_PORT}, {}, {}, wallbox_asked=True
        )

    async def _async_add_typed(
        self,
        typed: dict[str, Any],
        errors: dict[str, str],
        placeholders: dict[str, str],
        *,
        ask_inverter: bool = True,
        wallbox_asked: bool = False,
        patient: bool = False,
    ) -> ConfigFlowResult | None:
        """Add what answers at one address and port, or say why not in `errors`.

        Unit 247 is asked at the same place, after the inverter and never
        beside it: an iHomeManager takes one connection per port. Asked even
        where an inverter answered, because an iHomeManager may pass on the
        one behind it, and then the owner says which of the two they meant --
        before the inverter is claimed, or an entry it already has would be
        offered a move to the iHomeManager's address.

        On 516 everything is asked inside TLS, and a wallbox first, because it
        refuses connections in quick succession (unless the caller just asked).

        `patient`, for the port the owner typed: an inverter that dropped the
        session is asked again after a pause (#842), once unit 247 is ruled
        out, so an iHomeManager's address never waits for it.
        """
        host, port = typed[CONF_HOST], typed[CONF_PORT]
        unit_id = typed[CONF_UNIT_ID]
        lost: ModbusError | HomeAssistantError | None = None
        tls = port == WALLBOX_TLS_PORT
        inverter = None
        direct = battery = None
        if ask_inverter:
            if (
                tls
                and not wallbox_asked
                and (added := await self._async_wallbox_at(host)) is not None
            ):
                return added
            try:
                inverter, direct, battery = await probes.async_probe(
                    self.hass, host, port, unit_id, tls=tls
                )
            except (ModbusError, HomeAssistantError) as err:
                lost = err
                errors["base"] = "cannot_connect"
                placeholders["error"] = str(err)
            else:
                _judge_identity(inverter, errors, placeholders)
        who = await probes.async_probe_unit_247(self.hass, host, port, tls=tls)
        if who is not None:
            texts = await flow_texts(self)
            key = f"{host}:{port}"
            self._unit_247 = {
                key: await probes.async_unit_247_row(
                    who, host, port, tls=tls, texts=texts
                )
            }
            if inverter is None or errors:
                return await self._async_add_unit_247(key)
            row = await probes.async_inverter_row(
                inverter, host, port, unit_id, direct=direct, battery=battery
            )
            local = await probes.async_local_addresses(self.hass)
            self._found = _described({host: row}, local, texts=texts)
            self._wallboxes = {}
            return await self.async_step_pick()
        if patient and lost is not None:
            try:
                inverter, direct, battery = await probes.async_probe_after_drop(
                    self.hass, host, port, unit_id, lost, tls=tls
                )
            except (ModbusError, HomeAssistantError) as err:
                if isinstance(err, probes.SessionDroppedError):
                    errors["base"] = "connection_dropped"
                placeholders["error"] = str(err)
            else:
                errors.clear()
                placeholders["error"] = ""
                _judge_identity(inverter, errors, placeholders)
        if inverter is None or errors:
            return None
        serial = inverter.serial_number
        assert serial is not None
        typed = {**typed, **probes.endpoint(typed)}
        if (claimed := await self._async_claim(serial, typed, direct)) is not None:
            return claimed
        self._data = {**typed, **probes.kind_data(inverter)}
        self._title = probes.model_of(inverter) or DEFAULT_NAME
        # `_found` is what the later steps read about this address, so a typed
        # one carries the probe's findings as a searched one does.
        self._found = {
            host: {
                CONF_HOST: host,
                CONF_PORT: port,
                CONF_UNIT_ID: unit_id,
                "serial": serial,
                "model": probes.model_of(inverter),
                "direct": direct,
            }
        }
        return await self.async_step_cluster()
