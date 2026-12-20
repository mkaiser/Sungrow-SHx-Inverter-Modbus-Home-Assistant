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
from .flow_entity_ids import async_ask_entity_ids, flow_texts
from .id_changes import async_record_switch
from .migration import (
    IdSwitch,
    async_legacy_ids_live,
    async_measured_slot,
    async_plain_slot_taken,
    async_plan_id_switch,
    async_resolve_legacy_slot,
    async_switch_entity_ids,
    stored_legacy_slot,
)
from .texts import Texts


def _switch_placeholders(
    plan: IdSwitch, live: set[str], texts: Texts
) -> dict[str, str]:
    """Say what a planned id switch does, one line per kind of change."""

    def examples(moves: dict[str, str]) -> str:
        return "".join(
            f"\n  - `{current}` → `{target}`"
            for current, target in sorted(moves.items())[:3]
        )

    lines: list[str] = []
    if plan.renames:
        lines.append(
            "- "
            + texts("switch_renames", count=len(plan.renames))
            + examples(plan.renames)
        )
    if plan.joins:
        lines.append(
            "- " + texts("switch_joins", count=len(plan.joins)) + examples(plan.joins)
        )
    if plan.archives:
        lines.append(
            "- "
            + texts("switch_archives", count=len(plan.archives))
            + examples(plan.archives)
        )
    if plan.dropped:
        lines.append("- " + texts("switch_dropped", count=len(plan.dropped)))
    if plan.kept:
        lines.append(
            "- "
            + texts("switch_kept", count=len(plan.kept))
            + "".join(f"\n  - `{entity_id}`" for entity_id in sorted(plan.kept))
        )
    if not lines:
        lines.append("- " + texts("switch_nothing"))
    return {
        "changes": "\n".join(lines),
        "status": ("\n\n" + texts("switch_blocked", live=len(live)) if live else ""),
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
        #: *Add devices* ticked on the page that also asked the other-inverter
        #: question: promotion follows that question rather than being lost.
        self._then_promote = False
        self._slot: str | None = None
        #: The entity id style asked for, and what moving to it will do.
        self._switch_to = ENTITY_IDS_NEW
        self._switch: IdSwitch | None = None

    def _entity_id_style(self) -> str:
        """Return which ids this entry's entities are on now."""
        if self.config_entry.data.get(CONF_ENTITY_IDS) == ENTITY_IDS_MIGRATE:
            return ENTITY_IDS_MIGRATE
        return ENTITY_IDS_NEW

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
        if self._entity_id_style() == ENTITY_IDS_MIGRATE:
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
        # and is stored as it is.
        slot = await self._async_slot()
        live = (
            async_legacy_ids_live(self.hass, slot)
            if to_legacy and slot is not None
            else set()
        )

        errors: dict[str, str] = {}
        if user_input is not None and self._switch is not None:
            if live:
                errors["base"] = "legacy_package_still_loaded"
            else:
                async_switch_entity_ids(self.hass, self.config_entry, self._switch)
                await async_record_switch(self.hass, self.config_entry, self._switch)
                # `data`, as setup and promotion store it. The update reloads
                # the entry, which is what claims anything left unclaimed
                # (the raw sensors that exist with legacy ids only) and stops
                # creating them on the way back.
                self.hass.config_entries.async_update_entry(
                    self.config_entry,
                    data={
                        **self.config_entry.data,
                        CONF_ENTITY_IDS: self._switch_to,
                        CONF_LEGACY_SLOT: slot,
                    },
                )
                options = self._pending_options
                self._pending_options = None
                return self.async_create_entry(
                    data=options
                    if options is not None
                    else dict(self.config_entry.options)
                )

        self._switch = await async_plan_id_switch(
            self.hass, self.config_entry, to_legacy=to_legacy, suffix=slot
        )
        return self.async_show_form(
            step_id="entity_ids_legacy" if to_legacy else "entity_ids_modern",
            data_schema=probatio.Schema({}),
            errors=errors,
            description_placeholders=_switch_placeholders(
                self._switch, live, await flow_texts(self)
            ),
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
            return self.async_create_entry(data={**options, **user_input})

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
        self.hass.config_entries.async_update_entry(
            self.config_entry,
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
        # Updating `data` already schedules a reload, so this only has to end
        # the flow -- with whatever the options page collected on the way
        # here, or the entry's existing options when promotion was reached
        # any other way.
        return self.async_create_entry(
            data=self._pending_options
            if self._pending_options is not None
            else dict(self.config_entry.options)
        )
