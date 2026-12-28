"""The options flow's questions with a page of their own.

Which entity ids an entry is on and moving between them, promoting a diagnostics
entry, and the other inverter a diagnosis asks after. What the one page collected
is held here while they are put.
"""

from __future__ import annotations

from typing import Any

import probatio

from homeassistant.config_entries import ConfigFlowResult, OptionsFlow

from . import cluster
from .config_flow_schemas import _other_inverter_schema
from .const import (
    CLUSTER_SLAVES,
    CONF_CLUSTER,
    CONF_CLUSTER_ASKED,
    CONF_DIAGNOSIS_OTHER_INVERTER_DETAIL,
    CONF_ENTITY_IDS,
    CONF_KIND,
    CONF_LEGACY_SLOT,
    CONF_MODE,
    ENTITY_IDS_MIGRATE,
    ENTITY_IDS_NEW,
    KIND_STRING_INVERTER,
    MODE_DEVICES,
)
from .flow_entity_ids import async_ask_entity_ids
from .id_changes import async_record_switch
from .migration import (
    IdSwitch,
    RecorderSilentError,
    async_legacy_ids_live,
    async_measured_slot,
    async_plain_slot_taken,
    async_plan_id_switch,
    async_renamed_off_legacy_ids,
    async_resolve_legacy_slot,
    async_switch_entity_ids,
    stored_legacy_slot,
)


def _switch_placeholders(plan: IdSwitch) -> dict[str, str]:
    """Say what a planned id switch does: a count and examples per kind.

    Values only; every kind's sentence is the translation's, so the page
    speaks one language (`texts.py`), and a kind with nothing in it reads 0.
    """

    def examples(moves: dict[str, str]) -> str:
        return "".join(
            f"\n  - `{current}` → `{target}`"
            for current, target in sorted(moves.items())[:3]
        )

    return {
        "renames": str(len(plan.renames)),
        "renames_examples": examples(plan.renames),
        "joins": str(len(plan.joins)),
        "joins_examples": examples(plan.joins),
        "archives": str(len(plan.archives)),
        "archives_examples": examples(plan.archives),
        "dropped": str(len(plan.dropped)),
        "kept": str(len(plan.kept)),
        "kept_examples": "".join(
            f"\n  - `{entity_id}`" for entity_id in sorted(plan.kept)
        ),
    }


class SungrowIdSteps(OptionsFlow):
    """Ask what the one page cannot, and write its options with the answer."""

    def __init__(self) -> None:
        """Start with nothing collected."""
        #: What the one page collected, held while the promotion question is
        #: put. Options are only written when a flow *ends*, so an entry
        #: promoted on the way out would otherwise lose everything typed
        #: beside the checkbox that promoted it.
        self._pending_options: dict[str, Any] | None = None
        #: The cluster answers of the one page, held as its options are and
        #: kept where they are written (`_async_save`).
        self._pending_cluster: list[cluster.Record] = []
        #: *Add devices* ticked on the page that also asked the other-inverter
        #: question: promotion follows that question rather than being lost.
        self._then_promote = False
        self._slot: str | None = None
        #: The entity id style asked for, and what moving to it will do.
        self._switch_to = ENTITY_IDS_NEW
        self._switch: IdSwitch | None = None
        #: The slot `_switch` was planned for, which is the one stored with it.
        self._switch_slot: str | None = None

    def _async_save(
        self, options: dict[str, Any], data: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """End the flow: keep the page's cluster answers, then write its options.

        With `data`, the entry's data is written in the same update as the
        options. Written apart, each update calls the listener, and each call
        finds the entry built from other inputs and sets it up again: two
        rounds of probes, back to back, on a device with few sessions.

        Here and nowhere earlier. Keeping an answer makes or changes a Site
        and removes any other that counts the same inverter
        (`cluster.async_store`), and the page that asked can still be refused
        and every page after it closed: a Site would then exist, or be gone,
        beside options that were never saved.

        "None of them" is remembered on the inverters' own options, this
        entry's among them, so that key is read back: `options` was built
        before it was written and would put the entry's old one over it.
        """
        answers, self._pending_cluster = self._pending_cluster, []
        for answer in answers:
            cluster.async_store(self.hass, answer)
        asked = self.config_entry.options.get(CONF_CLUSTER_ASKED)
        if answers and asked is not None:
            options = {**options, CONF_CLUSTER_ASKED: asked}
        if data is not None:
            # The flow's own update of the options, on the way out, then finds
            # them as they are and calls nobody.
            self.hass.config_entries.async_update_entry(
                self.config_entry, data=data, options=options
            )
        return self.async_create_entry(data=options)

    def _entity_id_style(self) -> str:
        """Return which ids this entry's entities are on now.

        Not the stored answer alone: naming the device can have renamed them
        all, and the page then has to offer the way back as a change.
        """
        if self._keeps_legacy_ids() and not async_renamed_off_legacy_ids(
            self.hass, self.config_entry
        ):
            return ENTITY_IDS_MIGRATE
        return ENTITY_IDS_NEW

    def _keeps_legacy_ids(self) -> bool:
        """Whether the owner chose the YAML package's ids."""
        return self.config_entry.data.get(CONF_ENTITY_IDS) == ENTITY_IDS_MIGRATE

    async def _async_slot(self) -> str | None:
        """Return the entry's YAML slot, measuring again where none is known.

        Stored and known wins. An entry on legacy ids with no stored slot
        predates the slot and holds the unsuffixed ids: that is what it
        claimed, and measuring could find another slot and leave its entities
        where they are. Any other absent slot -- a diagnostics entry, whose
        setup never asked, or an entry that never claimed -- and one stored as
        undetermined is measured, since the package may be running now; the
        page that told the owner it could not be determined said that is how
        to fix it.
        """
        slot: str | None = self.config_entry.data.get(CONF_LEGACY_SLOT)
        if self._keeps_legacy_ids():
            slot = stored_legacy_slot(self.config_entry)
        if slot is None:
            slot = await async_resolve_legacy_slot(
                self.hass, self.config_entry.unique_id
            )
            if slot == "" and (
                async_plain_slot_taken(self.hass, self.config_entry.entry_id)
                or await self._async_master_s_slot()
            ):
                return None
        return slot

    async def _async_master_s_slot(self) -> bool:
        """Whether the unsuffixed ids are this inverter's master's, as in setup.

        The package's plain file read one inverter, and in a cluster that was
        the master, unless a recorded serial says it was this one.
        """
        serial = self.config_entry.unique_id
        if serial is None or (site := cluster.site_of(self.hass, serial)) is None:
            return False
        return (
            serial in site.options[CONF_CLUSTER][CLUSTER_SLAVES]
            and await async_measured_slot(self.hass, serial) is None
        )

    async def async_step_entity_ids(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Move this entry's entities between legacy and modern ids.

        The setup flow's question, answerable again without removing the
        entry and losing every setting on the page.

        Reached from the options page with `{"to": ...}`; the confirmation
        comes back empty. What will happen is planned before the page is
        shown, so the counts on it are the ones the switch then carries out.
        """
        if user_input is not None and "to" in user_input:
            self._switch_to = user_input["to"]
            self._switch = None
            user_input = None
        to_legacy = self._switch_to == ENTITY_IDS_MIGRATE

        # The init page refused legacy ids for an undetermined slot, so
        # `None` reaches here only towards modern ids, where it claims nothing
        # and is stored as it is. A confirmation keeps the slot its plan was
        # made for: measured again, the package may have gone meanwhile, and
        # an undetermined slot would be stored beside the renames just made.
        confirming = user_input is not None and self._switch is not None
        slot = self._switch_slot if confirming else await self._async_slot()
        live = (
            async_legacy_ids_live(self.hass, slot)
            if to_legacy and slot is not None
            else set()
        )

        # Said before anything is pressed, and the move refused while so.
        errors = {"base": "legacy_package_still_loaded"} if live else {}
        if user_input is not None and self._switch is not None and not live:
            async_switch_entity_ids(self.hass, self.config_entry, self._switch)
            await async_record_switch(self.hass, self.config_entry, self._switch)
            # `data`, as setup and promotion store it. The update reloads
            # the entry, which is what claims anything left unclaimed
            # (the raw sensors that exist with legacy ids only) and stops
            # creating them on the way back.
            options = self._pending_options
            self._pending_options = None
            return self._async_save(
                options if options is not None else dict(self.config_entry.options),
                data={
                    **self.config_entry.data,
                    CONF_ENTITY_IDS: self._switch_to,
                    CONF_LEGACY_SLOT: slot,
                },
            )

        try:
            self._switch = await async_plan_id_switch(
                self.hass, self.config_entry, to_legacy=to_legacy, suffix=slot
            )
            self._switch_slot = slot
        except RecorderSilentError:
            # A plan made without the answer renames into ids the recorder
            # holds, which it refuses with a log line. Nothing was changed.
            return self.async_abort(reason="recorder_silent")
        return self.async_show_form(
            step_id="entity_ids_legacy" if to_legacy else "entity_ids_modern",
            data_schema=probatio.Schema({}),
            errors=errors,
            description_placeholders=_switch_placeholders(self._switch),
        )

    async def async_step_entity_ids_legacy(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Confirm a move to legacy ids; the page has its own text."""
        return await self.async_step_entity_ids(user_input or {})

    async def async_step_entity_ids_modern(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Confirm a move to modern ids; the page has its own text."""
        return await self.async_step_entity_ids(user_input or {})

    async def async_step_other_inverter(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask what the other inverter is, on the way out of the options page.

        The same pattern as `async_step_promote`: options are only written
        when a flow *ends*, so everything typed on the page is held in
        `_pending_options` while this question is put, and written with it.
        Losing a page of answers to a follow-up question would be a poor
        trade for the question.
        """
        options = self._pending_options or dict(self.config_entry.options)
        if user_input is not None:
            if self._then_promote:
                self._then_promote = False
                self._pending_options = {**options, **user_input}
                return await self.async_step_promote()
            self._pending_options = None
            return self._async_save({**options, **user_input})

        return self.async_show_form(
            step_id="other_inverter",
            data_schema=_other_inverter_schema(
                options.get(CONF_DIAGNOSIS_OTHER_INVERTER_DETAIL, "")
            ),
        )

    async def async_step_promote(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Turn a diagnostics-only entry into a full one.

        This is where the question the diagnostics path skipped finally gets
        put, and it is put here rather than at setup for a reason: it decides
        which entity ids years of recorder history attach to, and somebody who
        came to send a reading should never have had to answer it to get
        past a dialog.

        Asked only where there is something to take over. A user who never
        ran `modbus_sungrow.yaml` has no history and no decision, so the
        entry is simply promoted.
        """
        # The YAML package reads only hybrids, so an SG has no history there.
        if self.config_entry.data.get(CONF_KIND) == KIND_STRING_INVERTER:
            return await self._async_promote(ENTITY_IDS_NEW)

        # Prefer what the entry already settled. A diagnostics entry has
        # nothing stored -- its setup skips the id question -- so measure,
        # while the YAML package may well still be installed here, since a
        # diagnostics entry never asked anybody to remove it.
        slot = await self._async_slot()
        self._slot = slot
        if slot is None:
            return await self.async_step_slot_unknown()

        asked = await async_ask_entity_ids(
            self,
            step_id="promote",
            slot=slot,
            name=self.config_entry.title,
            user_input=user_input,
        )
        if isinstance(asked, str):
            return await self._async_promote(asked)
        return asked

    async def async_step_slot_unknown(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Say why the YAML package's ids are not offered, then promote without."""
        if user_input is not None:
            return await self._async_promote(ENTITY_IDS_NEW)
        return self.async_show_form(
            step_id="slot_unknown", data_schema=probatio.Schema({})
        )

    async def _async_promote(self, entity_ids: str) -> ConfigFlowResult:
        """Rewrite the entry's data and let the reload build the entities.

        `data` rather than `options`, because what an entry is *for* is not a
        preference: it decides whether platforms are forwarded at all, and it
        is the same field the setup flow wrote.
        """
        # With whatever the options page collected on the way here, or the
        # entry's existing options when promotion was reached any other way.
        # The one update reloads the entry.
        return self._async_save(
            self._pending_options
            if self._pending_options is not None
            else dict(self.config_entry.options),
            data={
                **self.config_entry.data,
                CONF_MODE: MODE_DEVICES,
                CONF_ENTITY_IDS: entity_ids,
                # Written here as well as by the setup flow, because a
                # promoted entry's claim happens after this and reads it from
                # `data`. `None` is stored as `None`: it claims nothing, where
                # the single-inverter slot could be another device's history.
                CONF_LEGACY_SLOT: self._slot,
            },
        )
