"""The options flow: what can change after setup.

The page an inverter's owner saves, and which page another kind of entry gets.
The form is `options_flow_page.py`, the other kinds' pages are
`options_flow_devices.py`, and the questions that follow are
`options_flow_ids.py`. The setup flow is `config_flow.py`.
"""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigFlowResult
from sungrow_modbus import DEFAULT_INTERVALS
from sungrow_modbus.diagnosis_document import OTHER_INVERTER_YES

from . import cluster
from .config_flow_schemas import battery_options
from .const import (
    CHANNEL_2_GENERATOR,
    CLUSTER_INDEPENDENT,
    CLUSTER_MASTER,
    CLUSTER_SLAVES,
    CONF_ADD_DEVICES,
    CONF_BATTERY_CAPACITY,
    CONF_DIAGNOSIS_OTHER_INVERTER,
    CONF_DIAGNOSIS_OTHER_INVERTER_DETAIL,
    CONF_DIAGNOSIS_PROXY,
    CONF_DIAGNOSIS_TRANSPORT,
    CONF_ENTITY_IDS,
    CONF_EXTERNAL_SOURCES,
    CONF_INTERVALS,
    CONF_KIND,
    CONF_MAKE_SITE,
    CONF_METER_CHANNEL_2,
    CONF_PERMISSIONS,
    CONF_WALLBOX_MAX_AMPS,
    DEFAULT_PERMISSIONS,
    ENTITY_IDS_MIGRATE,
    INTERVAL_NEVER,
    KIND_IHOMEMANAGER,
    KIND_MICRO_INVERTER,
    KIND_SITE,
    KIND_WALLBOX,
    SECTION_ADVANCED,
    SECTION_CAPABILITY_TEST,
    SECTION_CLUSTER,
    SECTION_DIAGNOSIS,
    SECTION_EXTERNAL,
    SECTION_PERMISSIONS,
    SECTION_POLLING,
    UNIT_247_KINDS,
)
from .diagnosis_settings import tests_dongle_wallbox
from .flow_entity_ids import flow_texts
from .options_flow_devices import SungrowDevicePages

#: The diagnosis section's choices that can be left empty. The form then leaves
#: the key out, where an emptied text field sends "".
CLEARABLE_ANSWERS = (
    CONF_DIAGNOSIS_TRANSPORT,
    CONF_DIAGNOSIS_PROXY,
    CONF_DIAGNOSIS_OTHER_INVERTER,
)


class SungrowOptionsFlow(SungrowDevicePages):
    """Settings that can be changed after setup.

    Connection details are not here: changing the host or unit id means
    talking to a different device, which is a reconfigure rather than an
    option.
    """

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
        if self.config_entry.data.get(CONF_KIND) == KIND_MICRO_INVERTER:
            return self.async_abort(reason="micro_inverter_entry")
        if self.config_entry.data.get(CONF_KIND) == KIND_SITE:
            return await self.async_step_site()
        errors: dict[str, str] = {}
        if user_input is not None:
            external = dict(user_input.get(SECTION_EXTERNAL, {}))
            make_site = external.pop(CONF_MAKE_SITE, False)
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
                    asked.get(CLUSTER_INDEPENDENT, []),
                )
            ) is not None:
                errors["base"] = problem
            elif (
                make_site
                and not external.get(CONF_EXTERNAL_SOURCES)
                and external.get(CONF_METER_CHANNEL_2) != CHANNEL_2_GENERATOR
            ):
                errors["base"] = "site_needs_generator"
            else:
                # Held, not stored: an answer makes, changes or removes a
                # Site, and this page can still be refused and the pages
                # after it closed (`_async_save`).
                self._pending_cluster = []
                if SECTION_CLUSTER in user_input:
                    self._pending_cluster.append(
                        cluster.record(
                            asked.get(CLUSTER_MASTER),
                            asked.get(CLUSTER_SLAVES, []),
                            cluster.hybrid_entries(self.hass),
                            asked.get(CLUSTER_INDEPENDENT, []),
                        )
                    )
                serial = self.config_entry.unique_id
                if make_site and serial and not asked.get(CLUSTER_MASTER):
                    # What is named in this section moves there by itself
                    # (`cluster.async_adopt_external`). Asked of this one only,
                    # so another hybrid set up later is still asked about.
                    self._pending_cluster.append(cluster.record(serial, (), (serial,)))
                options: dict[str, Any] = {
                    **self.config_entry.options,
                    CONF_INTERVALS: intervals,
                    CONF_PERMISSIONS: {
                        **DEFAULT_PERMISSIONS,
                        **self.config_entry.options.get(CONF_PERMISSIONS, {}),
                        **user_input[SECTION_PERMISSIONS],
                    },
                    **external,
                    **user_input[SECTION_DIAGNOSIS],
                    **user_input[SECTION_CAPABILITY_TEST],
                    **battery_options(user_input.get(SECTION_ADVANCED, {})),
                }
                if (
                    tests_dongle_wallbox(self.config_entry)
                    and CONF_WALLBOX_MAX_AMPS not in user_input[SECTION_CAPABILITY_TEST]
                ):
                    # An optional field left empty is a cap taken back, as on
                    # a wallbox entry's page.
                    options.pop(CONF_WALLBOX_MAX_AMPS, None)
                if (
                    SECTION_ADVANCED in user_input
                    and CONF_BATTERY_CAPACITY not in user_input[SECTION_ADVANCED]
                ):
                    # Emptied: the stored override goes, and the register is
                    # used again.
                    options.pop(CONF_BATTERY_CAPACITY, None)
                for answer in CLEARABLE_ANSWERS:
                    if answer not in user_input[SECTION_DIAGNOSIS]:
                        # Cleared: the answer is taken back, not kept unseen
                        # and published.
                        options.pop(answer, None)
                if options.get(CONF_DIAGNOSIS_OTHER_INVERTER) != OTHER_INVERTER_YES:
                    options.pop(CONF_DIAGNOSIS_OTHER_INVERTER_DETAIL, None)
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
                    return self._async_save(options)

        texts = await flow_texts(self)
        return self.async_show_form(
            step_id="init",
            # Refused, the page keeps what was typed on it.
            data_schema=self.add_suggested_values_to_schema(
                self._async_options_schema(), user_input
            ),
            errors=errors,
            # Every section's own evidence, in one place. A form has one set
            # of placeholders and the sections share them. A section that
            # states what this inverter reports is a paragraph built here as a
            # whole, so it reads in one language, the system's (`texts.py`).
            description_placeholders={
                "polling": texts(
                    "section_polling",
                    tiers=self._async_tier_table(
                        {
                            **DEFAULT_INTERVALS,
                            **self.config_entry.options.get(CONF_INTERVALS, {}),
                        },
                        texts,
                    ),
                ),
                "external": texts(
                    "section_external", reported_load=self._async_load_now(texts)
                ),
                "diagnosis": texts(
                    "section_diagnosis",
                    measured=await self._async_diagnosis_measured(texts),
                ),
                "advanced": texts(
                    "section_advanced",
                    battery_status=self._async_battery_status(texts),
                ),
            },
        )
