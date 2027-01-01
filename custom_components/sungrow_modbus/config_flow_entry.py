"""The setup flow's last part: a device is known, and becomes an entry.

Whether it is set up already and moves, which cluster it is in, what it is
called and whose entity ids it takes over. How it was found is
`config_flow_search.py` and `config_flow.py`.
"""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
from typing import Any

import probatio

from homeassistant.config_entries import (
    SOURCE_IGNORE,
    SOURCE_INTEGRATION_DISCOVERY,
    SOURCE_USER,
    ConfigEntry,
    ConfigEntryState,
    ConfigFlow,
    ConfigFlowResult,
)
from homeassistant.const import CONF_HOST, CONF_NAME, CONF_PORT
from homeassistant.core import callback
from homeassistant.util import slugify
from sungrow_modbus.discovery import IHOMEMANAGER_UNIT

from . import cluster, config_flow_probes as probes, wallbox_manager
from .config_flow_schemas import cluster_fields
from .const import (
    CLUSTER_ASKED,
    CLUSTER_INDEPENDENT,
    CLUSTER_MASTER,
    CLUSTER_SLAVES,
    CONF_CLUSTER,
    CONF_CLUSTER_ASKED,
    CONF_DIAGNOSIS_TRANSPORT,
    CONF_ENTITY_IDS,
    CONF_HOST_TYPED,
    CONF_KIND,
    CONF_LEGACY_SLOT,
    CONF_MODE,
    CONF_TLS,
    CONF_UNIT_ID,
    DASHBOARD_GUIDE_URL,
    DEFAULT_NAME,
    DIAGNOSIS_ISSUE_URL,
    DOMAIN,
    ENERGY_DASHBOARD_GUIDE_URL,
    ENTITY_IDS_NEW,
    KIND_MICRO_INVERTER,
    KIND_SITE,
    KIND_STRING_INVERTER,
    KIND_WALLBOX,
    MODE_DEVICES,
    ROLE_MASTER,
    ROLE_SLAVE,
    WALLBOX_TLS_PORT,
    WALLBOX_TLS_UNIT,
)
from .flow_entity_ids import async_ask_entity_ids, flow_texts
from .migration import (
    async_measured_slot,
    async_plain_slot_taken,
    async_resolve_legacy_slot,
)


class SungrowEntrySteps(ConfigFlow):
    """Turn the device the flow identified into an entry."""

    def __init__(self) -> None:
        """Start with no connection details and no id choice."""
        self._data: dict[str, Any] = {}
        self._title = DEFAULT_NAME
        self._found: dict[str, dict[str, Any]] = {}
        #: Wallboxes the sweep found at their own address, by host. Kept apart
        #: from `_found`, which is inverters: a wallbox has no inverter
        #: serial, no role and no path to describe.
        self._wallboxes: dict[str, dict[str, Any]] = {}
        #: The wallbox entry waiting for its owner's word, where an
        #: iHomeManager drives a charger here.
        self._wallbox_entry: dict[str, Any] = {}
        #: iHomeManagers and Loggers the sweep found, by `host:port`.
        self._unit_247: dict[str, dict[str, Any]] = {}
        self._searched = ""
        #: Every range swept in this flow, so the picker can stop offering
        #: one that already found nothing and the form can say what was
        #: covered. A user on their third attempt otherwise has no idea.
        self._tried: list[str] = []
        self._candidates = 0
        #: The sweep in flight, so the progress step can wait on it. A sweep
        #: of a quiet /24 spends its whole time on connect timeouts, which is
        #: exactly when a silent dialog looks broken.
        self._sweep_task: asyncio.Task[None] | None = None
        #: What the sweep is doing, rendered under the bar. Held here rather
        #: than passed, because the progress step is re-entered to show it
        #: and has no other way to know.
        self._stage: tuple[str, dict[str, str]] = ("searching", {})
        self._role: str | None = None
        #: Whether the user was asked for a name and gave one.
        self._named = False
        #: How many distinct inverters the search found, by serial. Decides
        #: whether the name is worth asking about at all.
        self._others = 1
        #: What this entry is for. Decided in the first step, because it
        #: decides whether the migration question is asked at all.
        self._mode = MODE_DEVICES
        #: The entry to move, the endpoint to move it to, and whether that
        #: endpoint is the inverter's own LAN port -- set when this flow finds
        #: an inverter that is already set up somewhere else.
        self._move: tuple[ConfigEntry, dict[str, Any], bool | None] | None = None
        #: The owner's answer about the master/slave cluster this inverter is
        #: in, as `cluster.py` stores it.
        self._cluster: cluster.Record | None = None
        #: What an mDNS record announced: host, kind, model and the serial it
        #: named, if any. A hint until the device answers over Modbus.
        self._discovered: dict[str, Any] = {}
        #: What a search handed this flow to offer: one device it found and
        #: the owner did not pick (`_async_offer_the_rest`).
        self._offered: dict[str, Any] = {}

    async def _async_take_unique_id(self, unique_id: str) -> None:
        """Set the flow's unique id, ahead of any card offering the same device.

        A flow the owner started from *Add integration* goes on past a
        discovery card waiting for the same device -- a WiNet-S announcing the
        inverter, a search's offer -- instead of ending in "already in
        progress": the owner asked for this device now, and the card is only
        an offer. Home Assistant drops the card itself once this flow creates
        the entry. A card's own flow keeps the default and gives way to
        whichever flow holds the device first.
        """
        await self.async_set_unique_id(
            unique_id, raise_on_progress=self.source != SOURCE_USER
        )

    async def _async_claim(
        self, serial: str, endpoint: Mapping[str, Any], direct: bool | None
    ) -> ConfigFlowResult | None:
        """Take this inverter for the flow, or offer to move its entry here.

        The serial is the unique id, so one inverter is never set up twice.
        Found again at the **same** endpoint, that is the end of it. Found at
        another -- its own LAN port after a dongle, a new address -- it is the
        owner's choice which path to use, and moving the entry keeps every
        entity id and all of their history: they belong to the inverter, not
        to the address it was reached through.

        **An ignored card is no entry to move.** It holds no endpoint and is
        never set up, so moving it would end the flow with nothing running.
        The owner's own flow goes on and creates the entry, which Home
        Assistant puts in the ignored one's place; a discovery leaves it
        ignored.
        """
        await self._async_take_unique_id(serial)
        existing = self.hass.config_entries.async_entry_for_domain_unique_id(
            DOMAIN, serial
        )
        if existing is not None and existing.source == SOURCE_IGNORE:
            self._abort_if_unique_id_configured()
            return None
        if existing is None:
            return None
        if probes.endpoint(existing.data) == probes.endpoint(endpoint):
            return self.async_abort(reason="already_configured")
        self._move = (existing, probes.endpoint(endpoint), direct)
        return await self.async_step_move()

    async def async_step_move(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Say what moving the entry changes, and move it when confirmed.

        Sub-devices are found again on the new endpoint at the reload. The
        SBR follows by itself -- unit 200 on a cable, 2 through a dongle --
        but a wallbox the dongle was carrying is not reachable through the
        inverter's own LAN port, so that is said before, not discovered
        after. The owner's transport answer for the diagnosis described the old
        path, so it goes.

        **Leaving a Modbus proxy is said too.** This step is where a DHCP
        sighting of an inverter that is already set up *through* a proxy
        arrives: the sighting carries the inverter's own address, which no
        check before here can match against the proxy's, so the offer looks
        like any other new path. Accepting it takes the entry off the proxy
        and onto the inverter's scarce sessions, which is a real change and
        not one anybody would infer from two addresses.
        """
        assert self._move is not None
        entry, endpoint, direct = self._move
        if user_input is not None:
            options = {
                key: value
                for key, value in entry.options.items()
                if key != CONF_DIAGNOSIS_TRANSPORT
            }
            loaded = entry.state is ConfigEntryState.LOADED
            self.hass.config_entries.async_update_entry(
                entry, data={**entry.data, **endpoint}, options=options
            )
            if not loaded:
                # The update listener reloads a loaded entry. One whose old
                # address had stopped answering never got that far, and is
                # the usual reason somebody is here.
                self.hass.config_entries.async_schedule_reload(entry.entry_id)
            return self.async_abort(
                reason="connection_moved",
                description_placeholders={"title": entry.title},
            )
        local = await probes.async_local_addresses(self.hass)
        leaves_proxy = (
            entry.data.get(CONF_HOST) in local and endpoint.get(CONF_HOST) not in local
        )
        # What the move costs, as translated warnings rather than sentences in
        # a placeholder (`texts.py`); submitting still moves.
        lost = [
            *(["wallbox_lost"] if probes.loses_wallbox(entry, direct) else []),
            *(["proxy_left"] if leaves_proxy else []),
        ]
        return self.async_show_form(
            step_id="move",
            errors={"base": "_".join(lost)} if lost else {},
            description_placeholders={
                "title": entry.title,
                **probes.where(entry.data, "old_"),
                **probes.where(endpoint, "new_"),
            },
        )

    async def _async_add_wallbox(
        self, host: str, *, typed: bool = False
    ) -> ConfigFlowResult:
        """Create an entry for a wallbox found at its own address.

        Identified by its **own** serial, because there is no inverter here
        to borrow one from. Found again at another address it is the same
        wallbox: the entry follows it. This is the path preferred for a
        wallbox with an address of its own: an inverter entry that read the
        same wallbox through its dongle gives it up when this entry is set up
        (`entry_subdevices.async_wallbox`).
        """
        wallbox = self._wallboxes[host]
        await self._async_take_unique_id(wallbox["serial"])
        chosen = {CONF_HOST_TYPED: True} if typed else {}
        self._abort_if_unique_id_configured(updates={CONF_HOST: host, **chosen})
        self._wallbox_entry = {
            "title": wallbox["model"],
            "data": {
                CONF_HOST: host,
                CONF_PORT: WALLBOX_TLS_PORT,
                CONF_UNIT_ID: WALLBOX_TLS_UNIT,
                CONF_KIND: KIND_WALLBOX,
                **chosen,
            },
        }
        if wallbox_manager.ihomemanager_with_charger(self.hass) is not None:
            return await self.async_step_wallbox_beside_ihomemanager()
        return self.async_create_entry(**self._wallbox_entry)

    async def async_step_wallbox_beside_ihomemanager(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Say first that an iHomeManager here probably uses the wallbox too."""
        if user_input is not None:
            return self.async_create_entry(**self._wallbox_entry)
        return self.async_show_form(
            step_id="wallbox_beside_ihomemanager",
            description_placeholders={
                "manager": wallbox_manager.ihomemanager_with_charger(self.hass) or "",
                "model": self._wallbox_entry["title"],
            },
        )

    async def _async_add_unit_247(self, key: str) -> ConfigFlowResult:
        """Create an entry for an iHomeManager or a Logger.

        Neither documents a serial, so the entry is named by what it is and
        where it answers: kind, host and port. Found again at the same place
        it is the same entry. An iHomeManager's shows its readings and its
        diagnosis; a Logger's, never measured, only its diagnosis.
        """
        device = self._unit_247[key]
        # By its connection too: an entry moved by *Reconfigure* keeps the
        # unique id of the place it was first found.
        self._async_abort_entries_match(
            {name: device[name] for name in (CONF_KIND, CONF_HOST, CONF_PORT)}
        )
        unique_id = f"{device[CONF_KIND]}-{device[CONF_HOST]}-{device[CONF_PORT]}"
        await self._async_take_unique_id(unique_id)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title=device["model"],
            data={
                CONF_HOST: device[CONF_HOST],
                CONF_PORT: device[CONF_PORT],
                CONF_UNIT_ID: IHOMEMANAGER_UNIT,
                CONF_KIND: device[CONF_KIND],
                CONF_TLS: device[CONF_TLS],
            },
        )

    async def async_step_entity_ids(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask whether to take over the YAML package's entity ids.

        Only asked when there is something to take over. A user who never ran
        `modbus_sungrow.yaml` has no history to preserve and no decision to
        make, so they are not shown a question about a package they have never
        heard of — the entry is created with device-scoped ids directly.
        """
        # The YAML package reads only hybrids, so an SG or a microinverter has
        # no history there.
        if self._data.get(CONF_KIND) in (KIND_STRING_INVERTER, KIND_MICRO_INVERTER):
            return self._async_create(ENTITY_IDS_NEW)

        # Which of the YAML package's inverter slots this device was, decided
        # here because this is when the evidence is best: the package may
        # still be running, and the migration's next instruction is to remove
        # it. Stored as it comes back, `None` included, because `None` is a
        # statement -- a numbered slot existed and nothing ties this inverter
        # to one -- and the claim at setup reads it as "claim nothing".
        slot = await async_resolve_legacy_slot(self.hass, self.unique_id)
        self._data[CONF_LEGACY_SLOT] = slot
        proven = await async_measured_slot(self.hass, self.unique_id) is not None
        if (
            slot == ""
            and not proven
            and self._others > 1
            and (self._role == ROLE_SLAVE or async_plain_slot_taken(self.hass))
        ):
            # One set of old ids and two inverters. They were the master's,
            # or the other inverter has them already: either way this one has
            # nothing to take over, and asking would offer it their history.
            self._data[CONF_LEGACY_SLOT] = None
            return self._async_create(ENTITY_IDS_NEW)
        if slot is None:
            return await self.async_step_slot_unknown()
        asked = await async_ask_entity_ids(
            self,
            step_id="entity_ids",
            slot=slot,
            name=self._title,
            # Beside another inverter, an unproven slot is the owner's to
            # decide, and no answer is suggested.
            sure=proven or self._others < 2,
            user_input=user_input,
        )
        if isinstance(asked, str):
            return self._async_create(asked)
        return asked

    async def async_step_slot_unknown(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Say why the YAML package's ids are not offered, then go on without.

        Not a question: the only other answer would be a guess about whose
        history this inverter gets. The page says how to make it answerable
        -- the package running again for one setup -- and submitting sets the
        entry up with device-scoped ids.
        """
        if user_input is not None:
            return self._async_create(ENTITY_IDS_NEW)
        return self.async_show_form(
            step_id="slot_unknown", data_schema=probatio.Schema({})
        )

    async def async_step_cluster(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask which inverters belong together, and how.

        Asked because only the owner knows it for certain: a WiNet-S hides the
        device address that tells a slave, and no register names the cluster.
        Asked once for every inverter the search found or that is set up, and
        only where there are two; the next one set up finds the answer.
        """
        assert self.unique_id is not None
        if self._data.get(CONF_KIND) is not None:
            return await self.async_step_name()
        labels, units = self._cluster_candidates()
        # An inverter typed in by its address needs a name of its own too,
        # beside one of the same model.
        self._others = max(self._others, len(labels))
        if (known := cluster.known_answer(self.hass, self.unique_id)) is not None:
            self._cluster = known
            self._role_from_cluster()
            return await self.async_step_name()
        if len(labels) < 2:
            return await self.async_step_name()

        errors: dict[str, str] = {}
        master, slaves = cluster.suggestion(units)
        alone: list[str] = []
        if user_input is not None:
            master = user_input.get(CLUSTER_MASTER)
            slaves = user_input.get(CLUSTER_SLAVES, [])
            alone = user_input.get(CLUSTER_INDEPENDENT, [])
            if (problem := cluster.problem(master, slaves, alone)) is None:
                self._cluster = cluster.record(master, slaves, labels, alone)
                self._role_from_cluster()
                return await self.async_step_name()
            errors["base"] = problem
        return self.async_show_form(
            step_id="cluster",
            data_schema=probatio.Schema(cluster_fields(labels, master, slaves, alone)),
            errors=errors,
            description_placeholders={"count": str(len(labels))},
            last_step=False,
        )

    async def async_step_import(self, answer: cluster.Record) -> ConfigFlowResult:
        """Create the Site of a cluster the owner named (`cluster.async_store`).

        From the answer alone, with nothing to show: the question was put in
        an inverter's setup or options. The answer again, for the same
        master, has its Site already.
        """
        if any(
            site.options[CONF_CLUSTER][CLUSTER_MASTER] == answer[CLUSTER_MASTER]
            for site in cluster.site_entries(self.hass)
        ):
            return self.async_abort(reason="already_configured")
        texts = await flow_texts(self)
        return self.async_create_entry(
            title=texts("site_title"),
            data={CONF_KIND: KIND_SITE},
            options={CONF_CLUSTER: answer},
        )

    def _cluster_candidates(self) -> tuple[dict[str, str], dict[str, int]]:
        """Return a label and the highest device address seen, by serial.

        By name, address and serial: two of one model read alike without. An
        inverter answers at
        two addresses where it has a dongle; only its own port gives its real
        device address, which is never below the dongle's 1.
        """
        labels: dict[str, str] = {}
        units: dict[str, int] = {}
        for entry in self._found.values():
            if entry.get("kind"):
                continue
            serial = entry["serial"]
            labels.setdefault(
                serial,
                cluster.label(
                    entry.get("model") or self._title,
                    entry[CONF_HOST],
                    serial,
                    entry.get("role_note"),
                ),
            )
            units[serial] = max(units.get(serial, 0), int(entry[CONF_UNIT_ID]))
        for serial, configured in cluster.hybrid_entries(self.hass).items():
            labels[serial] = cluster.entry_label(self.hass, configured)
            units[serial] = max(units.get(serial, 0), cluster.unit_of(configured))
        return labels, units

    def _role_from_cluster(self) -> None:
        """Take the role the suggested name carries from the owner's answer."""
        assert self._cluster is not None
        if not self._cluster[CLUSTER_SLAVES]:
            # A meter's inverter that nothing follows is nobody's master.
            self._role = None
        elif self.unique_id == self._cluster[CLUSTER_MASTER]:
            self._role = ROLE_MASTER
        elif self.unique_id in self._cluster[CLUSTER_SLAVES]:
            self._role = ROLE_SLAVE
        else:
            self._role = None

    async def async_step_name(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask what to call this inverter, where there is more than one.

        Asked rather than derived, and only where it matters. With one
        inverter the model is a perfectly good name and a question about it
        is noise. With two, the model is the **same string** for both, and
        Home Assistant appends `_2` to whichever was set up second:
        `sensor.sh10rt_total_pv_input_power_2`. That suffix records click order and
        nothing else.

        Deriving something better fixes uniqueness and not legibility. The
        serial's last four, the address tail, `inv 2` as the YAML package
        does -- `sensor.sh10rt_0234_total_pv_input_power` is unique, permanent, and
        still does not say which roof. Only the owner knows that it is the
        one over the garage.

        The answer becomes the device name, and therefore the entity ids, and
        therefore what years of history are keyed to. So it is asked once,
        here, before anything is created -- a rename afterwards leaves every
        id already made exactly where it was.
        """
        if self._others < 2:
            return await self.async_step_entity_ids()

        if user_input is not None:
            chosen = user_input.get(CONF_NAME, "").strip()
            if chosen:
                self._title = chosen
                self._named = True
            return await self.async_step_entity_ids()

        return self.async_show_form(
            step_id="name",
            data_schema=probatio.Schema(
                {probatio.Optional(CONF_NAME, default=self._suggested_name()): str}
            ),
            description_placeholders={
                "count": str(self._others),
                "model": self._title,
                "suggestion": self._suggested_name(),
                "example": (
                    f"sensor.{slugify(self._suggested_name())}_total_pv_input_power"
                ),
            },
            last_step=False,
        )

    def _suggested_name(self) -> str:
        """Return the name to offer, which is the most the wire can say.

        The model, plus the role where a **direct** connection made it
        readable -- through a WiNet-S every inverter presents as unit 1
        whatever it is configured as, so a dongle path gets the model alone
        rather than a guess.

        It is a starting point and not an answer: two inverters in a cluster
        are genuinely "master" and "slave", and that is worth offering, but
        nothing on the wire knows which one is over the garage.

        Numbered where an entry has the name already, as a second slave of
        one model would: Home Assistant would append its `_2` to every id.
        """
        name = self._title
        if self._role == ROLE_SLAVE:
            name = f"{name} slave"
        elif self._role == ROLE_MASTER:
            name = f"{name} master"
        taken = {slugify(entry.title) for entry in self._async_current_entries()}
        number = 1
        offered = name
        while slugify(offered) in taken:
            number += 1
            offered = f"{name} {number}"
        return offered

    @callback
    def _async_still_waiting(self) -> str:
        """Name the devices a search found that are still to be added.

        They are cards on the page behind this dialog, and nothing else in
        it says that one of two inverters is not done yet. Names only: the
        sentence around them is the translation's (`texts.py`).
        """
        return ", ".join(
            sorted(
                flow["context"]["title_placeholders"]["name"]
                for flow in self.hass.config_entries.flow.async_progress_by_handler(
                    DOMAIN
                )
                if flow["flow_id"] != self.flow_id
                and flow["context"]["source"] == SOURCE_INTEGRATION_DISCOVERY
                and flow["context"].get("unique_id") != self.unique_id
                and "title_placeholders" in flow["context"]
            )
        )

    def _async_create(self, entity_ids: str) -> ConfigFlowResult:
        """Create the entry with the id style already decided."""
        data = {**self._data, CONF_ENTITY_IDS: entity_ids, CONF_MODE: self._mode}
        # Stored only where the name question was actually asked and answered.
        # An entry without it keeps a `DeviceInfo` carrying no name, so a
        # single-inverter house is not given an id derived from a name it was
        # never shown.
        if self._named:
            data[CONF_NAME] = self._title
        options: dict[str, Any] = {}
        if self._cluster is not None:
            if self.unique_id not in cluster.members(self._cluster):
                options[CONF_CLUSTER_ASKED] = self._cluster[CLUSTER_ASKED]
            cluster.async_store(self.hass, self._cluster)
        waiting = self._async_still_waiting()
        return self.async_create_entry(
            title=self._title,
            data=data,
            options=options,
            # The last screen of the wizard, and the only place left to say
            # what happens next -- including the ask for a reading. The
            # diagnosis is a button somebody has to find and press, and the
            # document arrives in a notification they have no reason to be
            # watching.
            # `async_create_entry` renders this as markdown on the success
            # dialog; the key is `config.create_entry.<description>`.
            description="waiting" if waiting else "default",
            # hassfest refuses a URL inside a translation string.
            description_placeholders={
                "names": waiting,
                "diagnosis_issue_url": DIAGNOSIS_ISSUE_URL,
                "dashboard_url": DASHBOARD_GUIDE_URL,
                "energy_dashboard_url": ENERGY_DASHBOARD_GUIDE_URL,
            },
        )
