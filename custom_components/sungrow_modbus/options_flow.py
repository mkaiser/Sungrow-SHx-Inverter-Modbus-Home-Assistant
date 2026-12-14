"""The options flow: what can change after setup, and promoting a diagnostics entry.

Its own module beside `config_flow.py`, which holds the setup flow. The YAML
package's id question both put is `flow_entity_ids.py`.
"""

from __future__ import annotations

import logging
from typing import Any

import probatio

from homeassistant.components.sensor import SensorDeviceClass
from homeassistant.config_entries import ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.data_entry_flow import SectionConfig, section
from homeassistant.helpers.selector import (
    BooleanSelector,
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
)
from sungrow_modbus import (
    COMPONENTS,
    DEFAULT_INTERVALS,
    FALLBACK_W,
    TIER_COMPONENTS,
    Capability,
    model_for_capacity,
    power_from_bms,
)
from sungrow_modbus.addresses import DIRECT_ONLY_PROBE
from sungrow_modbus.battery import family_of
from sungrow_modbus.diagnosis_document import OTHER_INVERTER_YES
from sungrow_modbus.string_inverter import TIER_COMPONENTS as SG_TIER_COMPONENTS
from sungrow_modbus.string_inverter.registers import COMPONENTS as SG_COMPONENTS

from . import cluster
from .config_flow_schemas import (
    _entity_id_style_selector,
    _other_inverter_schema,
    _testimony_schema,
    battery_options,
    cluster_fields,
    others_field,
)
from .const import (
    AUDIENCE_ADMINS,
    AUDIENCE_USERS,
    CAPABILITY_TEST_OPTIONS,
    CAPABILITY_TEST_PERMISSION_DEFAULT,
    CHANNEL_2_CHOICES,
    CHANNEL_2_NOISE,
    CHANNEL_2_NOT_SET,
    CLUSTER_ASKED,
    CLUSTER_MASTER,
    CLUSTER_SLAVES,
    CONF_ADD_DEVICES,
    CONF_BATTERY_CAPACITY,
    CONF_BATTERY_CAPACITY_REPORTED,
    CONF_BATTERY_MAX_POWER,
    CONF_CAPABILITY_TEST_WALLBOX,
    CONF_CLUSTER,
    CONF_DIAGNOSIS_COMMENT,
    CONF_DIAGNOSIS_OTHER_INVERTER,
    CONF_DIAGNOSIS_OTHER_INVERTER_DETAIL,
    CONF_ENTITY_IDS,
    CONF_EXTERNAL_SOURCES,
    CONF_INTERVALS,
    CONF_KIND,
    CONF_LEGACY_SLOT,
    CONF_METER_CHANNEL_2,
    CONF_MODE,
    CONF_OTHERS,
    CONF_PERMISSIONS,
    CONF_PUBLISH_ADDRESS,
    CONF_REPORTER,
    CONF_WALLBOX_MANAGED_BY,
    CONF_WALLBOX_MAX_AMPS,
    CONF_WALLBOX_STANDALONE,
    DEFAULT_CAPABILITY_TEST_WALLBOX,
    DEFAULT_PERMISSIONS,
    DEFAULT_WALLBOX_STANDALONE,
    DOMAIN,
    ENTITY_IDS_MIGRATE,
    ENTITY_IDS_NEW,
    IHM_CAPABILITY_TEST_OPTIONS,
    INTERVAL_MINIMUM,
    INTERVAL_NEVER,
    KIND_IHOMEMANAGER,
    KIND_SITE,
    KIND_STRING_INVERTER,
    KIND_WALLBOX,
    MODE_DEVICES,
    MODE_DIAGNOSTICS,
    SECTION_ADVANCED,
    SECTION_CAPABILITY_TEST,
    SECTION_CLUSTER,
    SECTION_DIAGNOSIS,
    SECTION_EXTERNAL,
    SECTION_PERMISSIONS,
    SECTION_POLLING,
    SG_CAPABILITY_TEST_OPTIONS,
    UNIT_247_KINDS,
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
from .route import async_direct
from .texts import Texts

_LOGGER = logging.getLogger(__name__)


#: How the diagnosis section opens, on every options page that has one: never
#: folded. It holds *Publish the last two octets of the address*, on by
#: default, and that default is the owner's leave only because the box is in
#: front of them when they save -- folded, an owner who came to change a poll
#: interval would save it unseen.
DIAGNOSIS_SECTION: SectionConfig = {"collapsed": False}

#: What each poll tier reads, as a sentence of the polling section: a
#: hybrid's, and an SG's, whose tiers hold its own map's blocks.
TIER_SENTENCES = {
    "realtime": "tier_realtime",
    "fast": "tier_fast",
    "medium": "tier_medium",
    "slowest": "tier_slowest",
}
#: Spelled out, so each key is greppable from the table (`tests/test_flow_texts.py`).
SG_TIER_SENTENCES = {
    "realtime": "tier_realtime_sg",
    "fast": "tier_fast_sg",
    "medium": "tier_medium_sg",
    "slowest": "tier_slowest_sg",
}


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
    if not lines:
        lines.append("- " + texts("switch_nothing"))
    return {
        "changes": "\n".join(lines),
        "status": ("\n\n" + texts("switch_blocked", live=len(live)) if live else ""),
    }


class SungrowOptionsFlow(OptionsFlow):
    """Settings that can be changed after setup.

    Connection details are not here: changing the host or unit id means
    talking to a different device, which is a reconfigure rather than an
    option.
    """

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

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Everything worth changing after setup, on one page.

        One page rather than a menu of forms, so nobody has to guess which
        word holds the setting they want, and changing two settings is one
        trip through a dialog that closes when it is done.

        A config flow cannot show tabs -- the frontend has exactly seven step
        types and none of them is one -- but it can show **collapsible
        sections**, which is the same idea without the tab bar: every setting
        on one page, grouped, with the groups nobody is looking for folded
        away. `data_entry_flow.section` is the mechanism.

        Sections arrive nested, one dict per section key, which is why the
        merge below reads section by section rather than flattening.
        """
        if self.config_entry.data.get(CONF_KIND) == KIND_WALLBOX:
            return await self.async_step_wallbox()
        if self.config_entry.data.get(CONF_KIND) == KIND_IHOMEMANAGER:
            return await self.async_step_ihomemanager()
        if self.config_entry.data.get(CONF_KIND) in UNIT_247_KINDS:
            return self.async_abort(reason="unit_247_entry")
        if self.config_entry.data.get(CONF_KIND) == KIND_SITE:
            return await self.async_step_site()
        errors: dict[str, str] = {}
        if user_input is not None:
            intervals = {
                tier: int(value) for tier, value in user_input[SECTION_POLLING].items()
            }
            if all(value == INTERVAL_NEVER for value in intervals.values()):
                # The one refusal on this page. An entry polling nothing is
                # not a configuration, it is an entry that should be deleted.
                errors["base"] = "nothing_left_to_poll"
            elif (
                problem := cluster.problem(
                    (asked := user_input.get(SECTION_CLUSTER, {})).get(CLUSTER_MASTER),
                    asked.get(CLUSTER_SLAVES, []),
                )
            ) is not None:
                errors["base"] = problem
            else:
                if SECTION_CLUSTER in user_input:
                    # Before the rest of the page is built on this entry's
                    # options, which the answer may be added to.
                    cluster.async_store(
                        self.hass,
                        cluster.record(
                            asked.get(CLUSTER_MASTER),
                            asked.get(CLUSTER_SLAVES, []),
                            cluster.hybrid_entries(self.hass),
                        ),
                    )
                options: dict[str, Any] = {
                    **self.config_entry.options,
                    CONF_INTERVALS: intervals,
                    CONF_PERMISSIONS: {
                        **DEFAULT_PERMISSIONS,
                        **self.config_entry.options.get(CONF_PERMISSIONS, {}),
                        **user_input[SECTION_PERMISSIONS],
                    },
                    **user_input.get(SECTION_EXTERNAL, {}),
                    **user_input[SECTION_DIAGNOSIS],
                    **user_input[SECTION_CAPABILITY_TEST],
                    **battery_options(user_input.get(SECTION_ADVANCED, {})),
                }
                if (
                    SECTION_ADVANCED in user_input
                    and CONF_BATTERY_CAPACITY not in user_input[SECTION_ADVANCED]
                ):
                    # Emptied: the stored override goes, and the register is
                    # used again.
                    options.pop(CONF_BATTERY_CAPACITY, None)
                if (
                    user_input.get(CONF_ENTITY_IDS) == ENTITY_IDS_MIGRATE
                    and user_input[CONF_ENTITY_IDS] != self._entity_id_style()
                    and await self._async_slot() is None
                ):
                    # Refused on this page, where the explanation can sit
                    # beside the setting: legacy ids for an inverter whose
                    # YAML slot is unknown could be another inverter's.
                    errors["base"] = "legacy_slot_unknown"
                elif (
                    CONF_ENTITY_IDS in user_input
                    and user_input[CONF_ENTITY_IDS] != self._entity_id_style()
                ):
                    # Its own page, like promotion: it moves history, and the
                    # page says how much before anything moves.
                    self._pending_options = options
                    return await self.async_step_entity_ids(
                        {"to": user_input[CONF_ENTITY_IDS]}
                    )
                elif options.get(
                    CONF_DIAGNOSIS_OTHER_INVERTER
                ) == OTHER_INVERTER_YES and not options.get(
                    CONF_DIAGNOSIS_OTHER_INVERTER_DETAIL
                ):
                    # Only when the answer is yes *and* nothing has been said
                    # about it yet. Asking again on every visit would punish
                    # the people who answered, and the field is on this page
                    # to edit once it has a value -- there is nothing to
                    # reveal after the first time.
                    self._pending_options = options
                    self._then_promote = bool(user_input.get(CONF_ADD_DEVICES))
                    return await self.async_step_other_inverter()
                elif user_input.get(CONF_ADD_DEVICES):
                    # The promotion question is asked on its own page, and
                    # that is deliberate: it decides where years of history
                    # continue, and it does not belong folded into a section
                    # beside a poll interval.
                    self._pending_options = options
                    return await self.async_step_promote()
                else:
                    return self.async_create_entry(data=options)

        texts = await flow_texts(self)
        return self.async_show_form(
            step_id="init",
            data_schema=self._async_options_schema(),
            errors=errors,
            # Every section's own evidence, in one place. A form has one set
            # of placeholders and the sections share them, so each of these
            # is referenced from the section that needs it.
            description_placeholders={
                **self._async_tier_table(
                    {
                        **DEFAULT_INTERVALS,
                        **self.config_entry.options.get(CONF_INTERVALS, {}),
                    },
                    texts,
                ),
                "reported_load": self._async_load_now(texts),
                "measured": await self._async_diagnosis_measured(texts),
                "battery_status": self._async_battery_status(texts),
            },
        )

    @callback
    def _async_options_schema(self) -> probatio.Schema:
        """Build the one form, in the order somebody reads it.

        Polling first because it is what people come here for, and the
        diagnosis last because it is an offer rather than a setting. The
        sections between start collapsed: an open section is a claim that you
        probably want to change this, and most owners will never touch them.
        The diagnosis is open all the same, for the box it carries
        (`DIAGNOSIS_SECTION`).
        """
        options = self.config_entry.options
        current = {**DEFAULT_INTERVALS, **options.get(CONF_INTERVALS, {})}

        schema: dict[Any, Any] = {}

        # Only where it means something: an entry that already has devices
        # would be offered a box that does nothing.
        if self.config_entry.data.get(CONF_MODE, MODE_DEVICES) == MODE_DIAGNOSTICS:
            # The way across for an entry made while the two kinds were
            # offered. Ticking it leads to the entity-id question, which this
            # entry never had to answer.
            schema[probatio.Required(CONF_ADD_DEVICES, default=False)] = (
                BooleanSelector()
            )

        elif self.config_entry.data.get(CONF_KIND) != KIND_STRING_INVERTER:
            # Changing it renames the entities, which `async_step_entity_ids`
            # spells out before doing. Not on an SG: the YAML package never
            # read one, so there are no legacy ids to switch to.
            schema[
                probatio.Required(CONF_ENTITY_IDS, default=self._entity_id_style())
            ] = _entity_id_style_selector()

        schema[probatio.Required(SECTION_POLLING)] = section(
            self._async_polling_schema(current), {"collapsed": False}
        )
        schema[probatio.Required(SECTION_PERMISSIONS)] = self._permissions_section()
        if (cluster_section := self._cluster_section()) is not None:
            schema[probatio.Required(SECTION_CLUSTER)] = cluster_section
        serial = self.config_entry.unique_id
        # An SG has no battery, and its setup reads no external sources (the
        # correction is a hybrid entry's), so neither section is there for it.
        hybrid = self.config_entry.data.get(CONF_KIND) != KIND_STRING_INVERTER
        if hybrid and (serial is None or cluster.site_of(self.hass, serial) is None):
            # The Site asks this for the whole house, where there is one.
            schema[probatio.Required(SECTION_EXTERNAL)] = self._external_section()
        if hybrid:
            schema[probatio.Required(SECTION_ADVANCED)] = self._advanced_section()
        schema[probatio.Required(SECTION_DIAGNOSIS)] = self._diagnosis_section()
        schema[probatio.Required(SECTION_CAPABILITY_TEST)] = (
            self._capability_test_section()
        )
        return probatio.Schema(schema)

    def _permissions_section(self) -> Any:
        """Return the who-may-change-what ladder, one row per permission.

        Built from `DEFAULT_PERMISSIONS` rather than written out, so adding a
        permission is one line in `const.py` plus a string, and cannot be
        half-done: a permission this page never showed would silently keep its
        default forever.
        """
        permissions = {
            **DEFAULT_PERMISSIONS,
            **self.config_entry.options.get(CONF_PERMISSIONS, {}),
        }
        return section(
            probatio.Schema(
                {
                    probatio.Required(
                        permission,
                        default=permissions[permission],
                    ): SelectSelector(
                        SelectSelectorConfig(
                            mode=SelectSelectorMode.LIST,
                            translation_key="audience",
                            options=[AUDIENCE_ADMINS, AUDIENCE_USERS],
                        )
                    )
                    for permission in DEFAULT_PERMISSIONS
                }
            ),
            {"collapsed": True},
        )

    async def async_step_site(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change which inverters a Site adds up, and what else makes power.

        The one place that says so once there is a Site. Master and slaves
        must be filled: deleting the entry is how a cluster ends.
        """
        answer = self.config_entry.options[CONF_CLUSTER]
        master, slaves = answer[CLUSTER_MASTER], answer[CLUSTER_SLAVES]
        errors: dict[str, str] = {}
        if user_input is not None:
            master, slaves = user_input[CLUSTER_MASTER], user_input[CLUSTER_SLAVES]
            if (problem := cluster.problem(master, slaves)) is None:
                changed = cluster.record(
                    master,
                    slaves,
                    {
                        *answer[CLUSTER_ASKED],
                        *cluster.hybrid_entries(self.hass),
                    },
                )
                cluster.async_replace_others(self.hass, changed, self.config_entry)
                return self.async_create_entry(
                    data={
                        CONF_CLUSTER: changed,
                        CONF_OTHERS: user_input.get(CONF_OTHERS, []),
                    }
                )
            errors["base"] = problem
        labels = self._cluster_labels()
        for serial in cluster.members(answer):
            # A member that is not set up stays in the answer, and in view.
            labels.setdefault(serial, serial)
        return self.async_show_form(
            step_id="site",
            data_schema=probatio.Schema(
                {
                    **cluster_fields(labels, master, slaves, required=True),
                    **others_field(self.config_entry.options.get(CONF_OTHERS, [])),
                }
            ),
            errors=errors,
        )

    def _cluster_labels(self) -> dict[str, str]:
        """Return the hybrid inverters set up here, by serial."""
        return {
            serial: cluster.entry_label(self.hass, entry)
            for serial, entry in cluster.hybrid_entries(self.hass).items()
        }

    def _cluster_section(self) -> Any:
        """Return the setup's question about a cluster, or None.

        Only with two inverters, and only for one that is on no Site: the
        Site's own page has the answer then. Never asked, it opens with what
        the device addresses suggest and unfolded: the entry was set up
        before the question existed.
        """
        entries = cluster.hybrid_entries(self.hass)
        serial = self.config_entry.unique_id
        if serial not in entries or len(entries) < 2:
            return None
        if cluster.site_of(self.hass, serial) is not None:
            return None
        asked = cluster.known_answer(self.hass, serial) is not None
        master, slaves = (
            (None, [])
            if asked
            else cluster.suggestion(
                {one: cluster.unit_of(entry) for one, entry in entries.items()}
            )
        )
        return section(
            probatio.Schema(cluster_fields(self._cluster_labels(), master, slaves)),
            {"collapsed": asked},
        )

    def _external_section(self) -> Any:
        """Return the questions about a generator the Sungrow cannot see.

        The only entities in this integration whose existence an owner decides
        rather than a probe. A non-Sungrow inverter behind the same meter makes
        `load_power` low by exactly its output, and no register anywhere says
        so, which is why this is asked rather than measured.
        """
        options = self.config_entry.options
        fields: dict[Any, Any] = {
            probatio.Optional(
                CONF_EXTERNAL_SOURCES,
                default=list(options.get(CONF_EXTERNAL_SOURCES, ())),
            ): EntitySelector(
                EntitySelectorConfig(
                    domain="sensor",
                    device_class=SensorDeviceClass.POWER,
                    multiple=True,
                )
            ),
        }
        if self._channel_2_asked():
            fields[
                probatio.Required(
                    CONF_METER_CHANNEL_2,
                    default=options.get(CONF_METER_CHANNEL_2, CHANNEL_2_NOT_SET),
                )
            ] = SelectSelector(
                SelectSelectorConfig(
                    mode=SelectSelectorMode.LIST,
                    translation_key=CONF_METER_CHANNEL_2,
                    options=list(CHANNEL_2_CHOICES),
                )
            )
        return section(probatio.Schema(fields), {"collapsed": True})

    def _channel_2_asked(self) -> bool:
        """Whether to ask what the meter's channel 2 measures.

        Where it carries power now, beyond a meter's noise, or was answered
        before: almost no house has anything on it, and a question every
        owner must read for the few who have is a worse page. Not where the
        inverter has no channel 2 (`Capability.METER_CHANNEL_2`).
        """
        options = self.config_entry.options
        if options.get(CONF_METER_CHANNEL_2, CHANNEL_2_NOT_SET) != CHANNEL_2_NOT_SET:
            return True
        runtime = getattr(self.config_entry, "runtime_data", None)
        if runtime is None or Capability.METER_CHANNEL_2 not in runtime.capabilities:
            return False
        try:
            power = runtime.inverter_coordinator.device.field(
                "meter_channel_2_total_active_power"
            )
        except (AttributeError, KeyError):
            return False
        return isinstance(power, (int, float)) and abs(power) >= CHANNEL_2_NOISE

    def _advanced_section(self) -> Any:
        """Return what the integration cannot learn from the pack: ceiling, capacity.

        The ceiling is the one setting that changes what a number *is*. The
        capacity is shown twice, as register 5639 reads it (read-only) and as
        the owner's override, which feeds the battery charge sensors only.
        """
        options = self.config_entry.options
        return section(
            probatio.Schema(
                {
                    probatio.Required(
                        CONF_BATTERY_MAX_POWER,
                        default=options.get(CONF_BATTERY_MAX_POWER, 0),
                    ): probatio.All(
                        NumberSelector(
                            NumberSelectorConfig(
                                mode=NumberSelectorMode.BOX,
                                min=0,
                                max=50000,
                                step=100,
                                unit_of_measurement="W",
                            )
                        ),
                        probatio.Coerce(int),
                    ),
                    # What register 5639 says, shown and never stored: the
                    # form sends it back, so `async_step_init` drops it.
                    # Empty where the inverter reports no capacity.
                    probatio.Optional(
                        CONF_BATTERY_CAPACITY_REPORTED,
                        description={"suggested_value": self._reported_capacity()},
                    ): NumberSelector(
                        NumberSelectorConfig(
                            mode=NumberSelectorMode.BOX,
                            unit_of_measurement="kWh",
                            read_only=True,
                        )
                    ),
                    # Empty is no override, so no 0 has to mean "not set".
                    probatio.Optional(
                        CONF_BATTERY_CAPACITY,
                        description={
                            "suggested_value": options.get(CONF_BATTERY_CAPACITY)
                        },
                    ): probatio.All(
                        NumberSelector(
                            NumberSelectorConfig(
                                mode=NumberSelectorMode.BOX,
                                min=0.1,
                                max=1000,
                                step=0.01,
                                unit_of_measurement="kWh",
                            )
                        ),
                        probatio.Coerce(float),
                    ),
                }
            ),
            {"collapsed": True},
        )

    @callback
    def _reported_capacity(self) -> float | None:
        """Return register 5639's capacity in kWh, or None where it reports none.

        None where the entry is not loaded or the register has not been read
        too: the field is then empty, as it is for a pack that reports nothing.
        """
        runtime = getattr(self.config_entry, "runtime_data", None)
        if runtime is None:
            return None
        try:
            value = runtime.inverter_coordinator.device.field(
                "battery_capacity_high_precision"
            )
        except (AttributeError, KeyError):
            return None
        return None if value is None else float(value)

    # The testimony a diagnosis needs and no register can answer, plus the
    # switches that change what it reads. Saved here; *run* from the button
    # on the device page, or the `run_diagnosis` action, which is where a
    # progress bar and a download link can exist and a modal dialog cannot.

    def _diagnosis_section(self) -> Any:
        """Return the diagnosis's questions, which are an offer rather than a setting.

        Last on the page for that reason: nothing here changes how the
        integration behaves, and a person who never opens it loses nothing.
        """
        options = self.config_entry.options
        return section(_testimony_schema(options), DIAGNOSIS_SECTION)

    # What the capability test is allowed to do, which is a different question
    # from whether to run it. Running it is a button; these decide how far it
    # may go when somebody presses that button. Each is granted until
    # switched off (`CAPABILITY_TEST_PERMISSION_DEFAULT`). Their descriptions
    # carry the consequences, because a checkbox label has no room for them
    # and this is the only place any is explained.

    def _capability_test_section(self) -> Any:
        """Return the permissions part B needs, each on until switched off.

        They are separate flags rather than one level because they are not
        ordered: somebody who will allow a restart is not thereby somebody who
        will allow their export to be limited, or their PV cut.
        """
        options = self.config_entry.options
        if self.config_entry.data.get(CONF_KIND) == KIND_STRING_INVERTER:
            # An SG's own: its documented controls, not the hybrid's.
            return section(
                probatio.Schema(
                    {
                        probatio.Required(
                            key, default=options.get(key, default)
                        ): BooleanSelector()
                        for key, default in SG_CAPABILITY_TEST_OPTIONS
                    }
                ),
                {"collapsed": True},
            )
        return section(
            probatio.Schema(
                {
                    probatio.Required(
                        key,
                        default=options.get(key, CAPABILITY_TEST_PERMISSION_DEFAULT),
                    ): BooleanSelector()
                    for key in CAPABILITY_TEST_OPTIONS
                }
            ),
            {"collapsed": True},
        )

    async def async_step_wallbox(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Set what a wallbox at its own address may be tested with, and its report.

        No polling, permissions or ids: a wallbox entry has one coordinator and
        writes nothing outside its capability test. It is the only entry that
        may write to a wallbox: one read through an inverter's dongle stays
        read only (`wallbox_capability_test.consented`).
        """
        errors: dict[str, str] = {}
        inverters = self._inverter_entries()
        if user_input is not None:
            tests = user_input[SECTION_CAPABILITY_TEST]
            options: dict[str, Any] = {
                **self.config_entry.options,
                **user_input[SECTION_DIAGNOSIS],
                **tests,
            }
            if CONF_WALLBOX_MAX_AMPS not in tests:
                # An optional field left empty is a cap taken back.
                options.pop(CONF_WALLBOX_MAX_AMPS, None)
            if not tests.get(CONF_WALLBOX_MANAGED_BY):
                # Left empty, no inverter is named.
                options.pop(CONF_WALLBOX_MANAGED_BY, None)
            if options.get(CONF_WALLBOX_STANDALONE) and options.get(
                CONF_WALLBOX_MANAGED_BY
            ):
                # Two answers that contradict each other: one says nothing
                # drives the wallbox, the other names what does.
                errors["base"] = "wallbox_standalone_and_managed"
            else:
                return self.async_create_entry(data=options)
        current = self.config_entry.options
        return self.async_show_form(
            step_id="wallbox",
            errors=errors,
            data_schema=probatio.Schema(
                {
                    probatio.Required(SECTION_CAPABILITY_TEST): section(
                        probatio.Schema(
                            {
                                probatio.Required(
                                    CONF_CAPABILITY_TEST_WALLBOX,
                                    default=current.get(
                                        CONF_CAPABILITY_TEST_WALLBOX,
                                        DEFAULT_CAPABILITY_TEST_WALLBOX,
                                    ),
                                ): BooleanSelector(),
                                probatio.Required(
                                    CONF_WALLBOX_STANDALONE,
                                    default=current.get(
                                        CONF_WALLBOX_STANDALONE,
                                        DEFAULT_WALLBOX_STANDALONE,
                                    ),
                                ): BooleanSelector(),
                                probatio.Optional(
                                    CONF_WALLBOX_MANAGED_BY,
                                    description={
                                        "suggested_value": current.get(
                                            CONF_WALLBOX_MANAGED_BY
                                        )
                                    },
                                ): SelectSelector(
                                    SelectSelectorConfig(
                                        options=[
                                            SelectOptionDict(value=serial, label=title)
                                            for serial, title in inverters
                                        ],
                                        mode=SelectSelectorMode.DROPDOWN,
                                    )
                                ),
                                probatio.Optional(
                                    CONF_WALLBOX_MAX_AMPS,
                                    description={
                                        "suggested_value": current.get(
                                            CONF_WALLBOX_MAX_AMPS
                                        )
                                    },
                                ): NumberSelector(
                                    NumberSelectorConfig(
                                        mode=NumberSelectorMode.BOX,
                                        min=6,
                                        max=32,
                                        step=1,
                                        unit_of_measurement="A",
                                    )
                                ),
                            }
                        ),
                        {"collapsed": False},
                    ),
                    probatio.Required(SECTION_DIAGNOSIS): section(
                        probatio.Schema(
                            {
                                probatio.Optional(
                                    CONF_REPORTER,
                                    default=current.get(CONF_REPORTER, ""),
                                ): TextSelector(),
                                probatio.Optional(
                                    CONF_DIAGNOSIS_COMMENT,
                                    default=current.get(CONF_DIAGNOSIS_COMMENT, ""),
                                ): TextSelector(TextSelectorConfig(multiline=True)),
                                probatio.Required(
                                    CONF_PUBLISH_ADDRESS,
                                    default=current.get(CONF_PUBLISH_ADDRESS, True),
                                ): BooleanSelector(),
                            }
                        ),
                        DIAGNOSIS_SECTION,
                    ),
                }
            ),
        )

    async def async_step_ihomemanager(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Set what an iHomeManager's capability test may do, and its report.

        No polling, permissions or ids: its entry writes nothing outside its
        capability test, and has no YAML history.
        """
        if user_input is not None:
            return self.async_create_entry(
                data={
                    **self.config_entry.options,
                    **user_input[SECTION_CAPABILITY_TEST],
                    **user_input[SECTION_DIAGNOSIS],
                }
            )
        current = self.config_entry.options
        return self.async_show_form(
            step_id="ihomemanager",
            data_schema=probatio.Schema(
                {
                    probatio.Required(SECTION_CAPABILITY_TEST): section(
                        probatio.Schema(
                            {
                                probatio.Required(
                                    key, default=current.get(key, default)
                                ): BooleanSelector()
                                for key, default in IHM_CAPABILITY_TEST_OPTIONS
                            }
                        ),
                        {"collapsed": False},
                    ),
                    probatio.Required(SECTION_DIAGNOSIS): section(
                        probatio.Schema(
                            {
                                probatio.Optional(
                                    CONF_REPORTER,
                                    default=current.get(CONF_REPORTER, ""),
                                ): TextSelector(),
                                probatio.Optional(
                                    CONF_DIAGNOSIS_COMMENT,
                                    default=current.get(CONF_DIAGNOSIS_COMMENT, ""),
                                ): TextSelector(TextSelectorConfig(multiline=True)),
                                probatio.Required(
                                    CONF_PUBLISH_ADDRESS,
                                    default=current.get(CONF_PUBLISH_ADDRESS, True),
                                ): BooleanSelector(),
                            }
                        ),
                        DIAGNOSIS_SECTION,
                    ),
                }
            ),
        )

    def _inverter_entries(self) -> list[tuple[str, str]]:
        """Return (serial, title) of every inverter entry that could manage a wallbox.

        Every entry of this integration that is an inverter -- not a wallbox,
        not an iHomeManager, Logger or other unit-247 device, not a Site --
        with a serial
        to be named by. Which one manages the wallbox is the owner's to say:
        an inverter's EV charger block reads its factory state on houses with
        no wallbox at all, so nothing read here could choose for them.
        """
        return [
            (str(other.unique_id), other.title)
            for other in self.hass.config_entries.async_entries(DOMAIN)
            if other.entry_id != self.config_entry.entry_id
            and other.unique_id
            and other.data.get(CONF_KIND) != KIND_WALLBOX
            and other.data.get(CONF_KIND) not in UNIT_247_KINDS
        ]

    def _entity_id_style(self) -> str:
        """Return which ids this entry's entities are on now."""
        return str(self.config_entry.data.get(CONF_ENTITY_IDS, ENTITY_IDS_NEW))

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

    @callback
    def _async_polling_schema(self, current: dict[str, int]) -> probatio.Schema:
        """Return one interval field per tier.

        Nothing between 1 and 4 seconds is offered. The specification warns
        that writable registers must not be polled frequently through a
        WiNet-S, WiNet-S2 or Logger1000, and 5 seconds is already the YAML
        package's fastest tier -- going lower buys nothing and spends a
        connection the inverter has few of.
        """
        return probatio.Schema(
            {
                probatio.Required(
                    tier, default=current.get(tier, default)
                ): probatio.All(
                    NumberSelector(
                        NumberSelectorConfig(
                            mode=NumberSelectorMode.BOX,
                            min=INTERVAL_NEVER,
                            max=86400,
                            step=1,
                            unit_of_measurement="s",
                        )
                    ),
                    probatio.Coerce(int),
                    probatio.Any(INTERVAL_NEVER, probatio.Range(min=INTERVAL_MINIMUM)),
                )
                for tier, default in DEFAULT_INTERVALS.items()
            }
        )

    @callback
    def _async_tier_table(
        self, current: dict[str, int], texts: Texts
    ) -> dict[str, str]:
        """Return what each tier actually reads, as one plain sentence.

        It answers the question four bare numbers raise and cannot: what am
        I slowing down? Plain text, because Home Assistant renders a
        section's description without markdown, so a table would arrive as a
        row of pipes. What each tier holds is named in words rather than by
        its first registers, whose names exist in English only. An SG's are
        its own map's, which share the tiers' names and nothing else.
        """
        if self.config_entry.data.get(CONF_KIND) == KIND_STRING_INVERTER:
            components, tiers, sentences = (
                SG_COMPONENTS,
                SG_TIER_COMPONENTS,
                SG_TIER_SENTENCES,
            )
        else:
            components, tiers, sentences = COMPONENTS, TIER_COMPONENTS, TIER_SENTENCES
        parts = []
        for tier, sentence in sentences.items():
            count = sum(
                len(components[component].declared_fields) for component in tiers[tier]
            )
            interval = current.get(tier, DEFAULT_INTERVALS[tier])
            shown = (
                texts("poll_never")
                if interval == INTERVAL_NEVER
                else texts("poll_every", seconds=interval)
            )
            parts.append(texts(sentence, interval=shown, count=count))
        return {"tiers": " ".join(parts)}

    @callback
    def _async_load_now(self, texts: Texts) -> str:
        """Say what the inverter currently reports the house is using.

        Because that number is the evidence. Somebody reaches this page
        suspecting their load reading is wrong, and a negative value sitting
        on the screen while the sun is up is the symptom itself -- there is no
        clearer way to confirm the page is the right one than to show it.
        """
        runtime = getattr(self.config_entry, "runtime_data", None)
        if runtime is None:
            return texts("load_offline")

        device = runtime.inverter_coordinator.device
        try:
            reported = device.field("load_power")
        except (AttributeError, KeyError):
            reported = None
        if reported is None:
            return texts("load_none")
        if reported < 0:
            return texts("load_negative", load=f"{reported:.0f}")
        return texts("load_positive", load=f"{reported:.0f}")

    async def _async_diagnosis_measured(self, texts: Texts) -> str:
        """Say what the integration has already worked out for itself.

        So that nobody answers a question that has been measured. The
        transport is the one that matters, and what an owner adds is the half
        no register reaches -- whether a dongle is on its cable or its WiFi,
        which is not determinable and not guessed.

        It asks register 6100, not 13265, and the difference is a wrong
        answer rather than a detail. 13265 names the communication module
        that is *fitted*; 6100 says which path this endpoint actually is,
        because Sungrow does not forward the 6100 block through a dongle. A
        house can have both: a cable in the inverter's LAN port and a WiNet-S
        fitted. Keyed on 13265, such a house would be told it is behind a
        dongle, and this steers `diagnosis_transport`, which is published and
        feeds `doc/compatibility.md`.

        Three answers, not two, on the same reasoning as
        `capability_test._detect_transport`: a refusal is the transport
        answering, a lost read is not, and a guess is worse than a question
        because this prose exists to stop people answering from guesswork.
        """
        runtime = getattr(self.config_entry, "runtime_data", None)
        if runtime is None:
            return texts("diagnosis_offline")

        device = runtime.inverter_coordinator.device
        model = device.model or texts("model_unidentified")

        direct = await async_direct(device.async_read(DIRECT_ONLY_PROBE))

        if direct is True:
            key = "diagnosis_direct"
        elif direct is False:
            key = "diagnosis_dongle"
        else:
            key = "diagnosis_unknown"
        fitted = ""
        try:
            module = device.field("communication_module_firmware_version")
        except (AttributeError, KeyError):
            module = None
        if module:
            # Worth saying, and worth saying separately: an owner who knows a
            # dongle is screwed to the wall needs to see that we know too,
            # or a correct "its own LAN port" reads as a mistake.
            fitted = " " + texts("diagnosis_fitted", module=module)
        return texts(key, model=model) + fitted

    @callback
    def _async_battery_status(self, texts: Texts) -> str:
        """Say what the integration currently thinks the battery will take.

        Written as a statement about *this* installation rather than as
        general advice, because a number a user is asked to confirm is only
        confirmable if they can see what it is and where it came from.
        """
        runtime = getattr(self.config_entry, "runtime_data", None)
        if runtime is None:
            return texts("battery_offline")

        device = runtime.inverter_coordinator.device
        if Capability.BATTERY not in runtime.capabilities:
            return texts("battery_none")

        def value(name: str) -> float | None:
            try:
                raw = device.field(name)
            except (AttributeError, KeyError):
                return None
            return None if raw is None else float(raw)

        capacity = value("battery_capacity_high_precision")
        reported = (
            texts("battery_reports_capacity", capacity=capacity)
            if capacity
            else texts("battery_reports")
        )

        if Capability.SUNGROW_BATTERY in runtime.capabilities:
            model = model_for_capacity(
                capacity, family_of(device.field("battery_firmware_version"))
            )
            if model is not None:
                return texts(
                    "battery_sungrow",
                    reported=reported,
                    model=model.name,
                    conservative=model.conservative_w,
                    nominal=model.nominal_w,
                )

        suggestion = power_from_bms(
            value("bms_max_charging_current"), value("battery_voltage")
        )
        if suggestion is not None:
            return texts("battery_bms", reported=reported, suggestion=suggestion)
        return texts("battery_no_bms", reported=reported, fallback=FALLBACK_W)
