"""The options page: its sections, and the evidence each one shows.

Built here, decided in `options_flow.py`.
"""

from __future__ import annotations

from typing import Any

import probatio

from homeassistant.components.sensor import SensorDeviceClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import callback
from homeassistant.data_entry_flow import SectionConfig, section
from homeassistant.helpers.selector import (
    BooleanSelector,
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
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
from sungrow_modbus.battery import family_of, stacks_for_capacity
from sungrow_modbus.string_inverter import TIER_COMPONENTS as SG_TIER_COMPONENTS
from sungrow_modbus.string_inverter.registers import COMPONENTS as SG_COMPONENTS

from . import cluster
from .config_flow_schemas import (
    _entity_id_style_selector,
    _testimony_schema,
    channel_2_field,
    cluster_fields,
)
from .const import (
    AUDIENCE_ADMINS,
    AUDIENCE_USERS,
    CAPABILITY_TEST_OPTIONS,
    CHANNEL_2_CHOICES,
    CHANNEL_2_NOISE,
    CHANNEL_2_NOT_SET,
    CONF_ADD_DEVICES,
    CONF_BATTERY_CAPACITY,
    CONF_BATTERY_CAPACITY_REPORTED,
    CONF_BATTERY_MAX_POWER,
    CONF_CAPABILITY_TEST_WALLBOX,
    CONF_ENTITY_IDS,
    CONF_EXTERNAL_SOURCES,
    CONF_INTERVALS,
    CONF_KIND,
    CONF_MAKE_SITE,
    CONF_METER_CHANNEL_2,
    CONF_PERMISSIONS,
    CONF_WALLBOX_MAX_AMPS,
    DEFAULT_CAPABILITY_TEST_WALLBOX,
    DEFAULT_PERMISSIONS,
    INTERVAL_MINIMUM,
    INTERVAL_NEVER,
    KIND_STRING_INVERTER,
    SECTION_ADVANCED,
    SECTION_CAPABILITY_TEST,
    SECTION_CLUSTER,
    SECTION_DIAGNOSIS,
    SECTION_EXTERNAL,
    SECTION_PERMISSIONS,
    SECTION_POLLING,
    SG_CAPABILITY_TEST_OPTIONS,
    capability_test_default,
)
from .coordinator import diagnostics_only
from .diagnosis_settings import tests_dongle_wallbox
from .options_flow_ids import SungrowIdSteps
from .route import ROUTE_DIRECT, async_direct
from .texts import Texts

#: How the diagnosis section opens, on every options page that has one: never
#: folded. What it asks -- who reports, how the device is attached -- goes into
#: every document, and an owner answers what is in front of them.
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


def carries_channel_2(entry: ConfigEntry) -> bool:
    """Whether this inverter's meter measures power on its channel 2 now."""
    runtime = getattr(entry, "runtime_data", None)
    if runtime is None or Capability.METER_CHANNEL_2 not in runtime.capabilities:
        return False
    try:
        power = runtime.inverter_coordinator.device.field(cluster.CHANNEL_2_POWER)
    except (AttributeError, KeyError):
        return False
    return isinstance(power, (int, float)) and abs(power) >= CHANNEL_2_NOISE


class SungrowOptionsPage(SungrowIdSteps):
    """Build the form an inverter's owner sees, and say what was measured."""

    @callback
    def _async_options_schema(self) -> probatio.Schema:
        """Build the one form, in the order somebody reads it.

        Polling first because it is what people come here for, and the
        diagnosis last because it is an offer rather than a setting. The
        sections between start collapsed: an open section is a claim that you
        probably want to change this, and most owners will never touch them.
        The diagnosis is open all the same, for the questions it asks
        (`DIAGNOSIS_SECTION`), and so is the cluster question until it has
        been answered (`_cluster_section`).
        """
        options = self.config_entry.options
        current = {**DEFAULT_INTERVALS, **options.get(CONF_INTERVALS, {})}

        schema: dict[Any, Any] = {}

        # Only where it means something: an entry that already has devices
        # would be offered a box that does nothing.
        if diagnostics_only(self.config_entry):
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
            fields |= channel_2_field(
                CHANNEL_2_CHOICES, options.get(CONF_METER_CHANNEL_2)
            )
        if self.config_entry.unique_id is not None:
            fields[probatio.Required(CONF_MAKE_SITE, default=False)] = BooleanSelector()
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
        return carries_channel_2(self.config_entry)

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
    # switched off (`const.capability_test_default`). Their descriptions
    # carry the consequences, because a checkbox label has no room for them
    # and this is the only place any is explained.

    def _capability_test_section(self) -> Any:
        """Return the permissions part B needs, on until switched off but the clock.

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
        fields: dict[Any, Any] = {
            probatio.Required(
                key,
                default=options.get(key, capability_test_default(key)),
            ): BooleanSelector()
            for key in CAPABILITY_TEST_OPTIONS
        }
        if tests_dongle_wallbox(self.config_entry):
            # The wallbox behind this entry's dongle, tested at the inverter:
            # the same two fields as a wallbox entry's, off until switched on.
            fields[
                probatio.Required(
                    CONF_CAPABILITY_TEST_WALLBOX,
                    default=options.get(
                        CONF_CAPABILITY_TEST_WALLBOX, DEFAULT_CAPABILITY_TEST_WALLBOX
                    ),
                )
            ] = BooleanSelector()
            fields[
                probatio.Optional(
                    CONF_WALLBOX_MAX_AMPS,
                    description={"suggested_value": options.get(CONF_WALLBOX_MAX_AMPS)},
                )
            ] = NumberSelector(
                NumberSelectorConfig(
                    mode=NumberSelectorMode.BOX,
                    min=6,
                    max=32,
                    step=1,
                    unit_of_measurement="A",
                )
            )
        return section(probatio.Schema(fields), {"collapsed": True})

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
    def _async_tier_table(self, current: dict[str, int], texts: Texts) -> str:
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
        return " ".join(parts)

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

        coordinator = runtime.inverter_coordinator
        device = coordinator.device
        model = device.model or texts("model_unidentified")

        # What setup measured, where it could (`entry_setup.async_route`): a
        # page must not put a read of its own on a link a diagnosis or a
        # capability test holds. Asked again only where setup got no answer.
        if coordinator.route is not None:
            direct: bool | None = coordinator.route == ROUTE_DIRECT
        else:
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

        stacks = False
        if Capability.SUNGROW_BATTERY in runtime.capabilities:
            family = family_of(device.field("battery_firmware_version"))
            model = model_for_capacity(capacity, family)
            stacks = stacks_for_capacity(capacity, family) is not None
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
            return texts(
                "battery_stacks" if stacks else "battery_bms",
                reported=reported,
                suggestion=suggestion,
            )
        return texts("battery_no_bms", reported=reported, fallback=FALLBACK_W)
