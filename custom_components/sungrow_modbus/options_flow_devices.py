"""The options of an entry that is no inverter: a Site, a wallbox, an iHomeManager."""

from __future__ import annotations

from typing import Any

import probatio

from homeassistant.config_entries import SOURCE_IGNORE, ConfigFlowResult
from homeassistant.data_entry_flow import section
from homeassistant.helpers.selector import (
    BooleanSelector,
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

from . import cluster, wallbox_manager
from .config_flow_schemas import channel_2_field, cluster_fields, others_field
from .const import (
    CHANNEL_2_GENERATOR,
    CLUSTER_ASKED,
    CLUSTER_INDEPENDENT,
    CLUSTER_MASTER,
    CLUSTER_SLAVES,
    CONF_CAPABILITY_TEST_WALLBOX,
    CONF_CLUSTER,
    CONF_DIAGNOSIS_COMMENT,
    CONF_KIND,
    CONF_METER_CHANNEL_2,
    CONF_OTHERS,
    CONF_PUBLISH_ADDRESS,
    CONF_REPORTER,
    CONF_WALLBOX_MANAGED_BY,
    CONF_WALLBOX_MAX_AMPS,
    CONF_WALLBOX_STANDALONE,
    DEFAULT_CAPABILITY_TEST_WALLBOX,
    DEFAULT_WALLBOX_STANDALONE,
    DIAGNOSIS_ONLY_KINDS,
    DOMAIN,
    IHM_CAPABILITY_TEST_OPTIONS,
    KIND_WALLBOX,
    SECTION_CAPABILITY_TEST,
    SECTION_DIAGNOSIS,
    SITE_CHANNEL_2_CHOICES,
)
from .options_flow_page import DIAGNOSIS_SECTION, SungrowOptionsPage, carries_channel_2


class SungrowDevicePages(SungrowOptionsPage):
    """One short page per kind of device."""

    async def async_step_site(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change which inverters a Site adds up, and what else makes power.

        The one place that says so once there is a Site. It needs the meter's
        inverter and one generator more: deleting the entry is how it ends.
        """
        options = self.config_entry.options
        answer = options[CONF_CLUSTER]
        master, slaves = answer[CLUSTER_MASTER], answer[CLUSTER_SLAVES]
        alone = answer.get(CLUSTER_INDEPENDENT, [])
        others = options.get(CONF_OTHERS, [])
        channel_2 = options.get(CONF_METER_CHANNEL_2)
        asked = cluster.hybrid_entries(self.hass).get(master)
        ask_channel_2 = channel_2 is not None or (
            asked is not None and carries_channel_2(asked)
        )
        errors: dict[str, str] = {}
        if user_input is not None:
            master, slaves = user_input[CLUSTER_MASTER], user_input[CLUSTER_SLAVES]
            alone = user_input.get(CLUSTER_INDEPENDENT, [])
            others = user_input.get(CONF_OTHERS, [])
            channel_2 = user_input.get(CONF_METER_CHANNEL_2)
            problem = cluster.problem(
                master,
                slaves,
                alone,
                elsewhere=bool(others) or channel_2 == CHANNEL_2_GENERATOR,
            )
            if problem is None:
                changed = cluster.record(
                    master,
                    slaves,
                    {
                        *answer[CLUSTER_ASKED],
                        *cluster.hybrid_entries(self.hass),
                    },
                    alone,
                )
                cluster.async_replace_others(self.hass, changed, self.config_entry)
                return self.async_create_entry(
                    data={
                        CONF_CLUSTER: changed,
                        CONF_OTHERS: others,
                        **({CONF_METER_CHANNEL_2: channel_2} if channel_2 else {}),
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
                    **cluster_fields(labels, master, slaves, alone, required=True),
                    **others_field(others),
                    **(
                        channel_2_field(SITE_CHANNEL_2_CHOICES, channel_2)
                        if ask_channel_2
                        else {}
                    ),
                }
            ),
            errors=errors,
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
        # What the readings say about who controls it, as a translated
        # warning; an answer refused on submit says that instead.
        found = wallbox_manager.finding(self.hass, self.config_entry)
        if found is not None and not errors:
            errors["base"] = found.text
        return self.async_show_form(
            step_id="wallbox",
            errors=errors,
            description_placeholders={"manager": found.manager if found else ""},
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
        not an iHomeManager, Logger, other unit-247 device or microinverter,
        not a Site --
        with a serial to be named by. A discovery card somebody ignored is an
        entry too, and no inverter. Which one manages the wallbox is the owner's to say:
        an inverter's EV charger block reads its factory state on houses with
        no wallbox at all, so nothing read here could choose for them.
        """
        return [
            (str(other.unique_id), other.title)
            for other in self.hass.config_entries.async_entries(DOMAIN)
            if other.entry_id != self.config_entry.entry_id
            and other.source != SOURCE_IGNORE
            and other.unique_id
            and other.data.get(CONF_KIND) != KIND_WALLBOX
            and other.data.get(CONF_KIND) not in DIAGNOSIS_ONLY_KINDS
        ]
