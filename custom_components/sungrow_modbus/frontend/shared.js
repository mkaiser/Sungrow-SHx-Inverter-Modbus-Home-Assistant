// Sungrow Modbus: what its modules share -- the texts and the language, the
// number and time formats, the styles of a card with buttons, and the helpers
// several cards call.
//
// Part of the integration's dashboard module, loaded by sungrow-modbus.js.
// From github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant (MIT).
// Keep this line with any copy -- doc/attribution.md.

// Exported for the test that holds the languages to the same keys.
export const TEXT = {
  en: {
    empty: "No Sungrow Modbus device found. Add the integration under Settings → Devices & services.",
    site: "Site", master: "Master", slave: "Slave", channel_2: "Meter channel 2",
    not_answering: "not answering",
    site_note: "Drawn from what you said in the Site's Configure, which changes it.",
    cluster_question: "**These inverters look like a master and its slave.** Say so under [Configure → Inverters that belong together]({link}), and this dashboard shows the whole house instead of each inverter on its own.",
    device_page: "Device page",
    flow_credit: "Power flow cards by flixlix",
    integration_page: "Integration",
    hold: "Hold {s} s to change",
    unlocked: "Unlocked, locks in {s} s",
    lock: "Lock",
    history_note: "On some inverters the yearly PV and PV export read too high; the lifetime totals are not affected.",
    strategy_description: "Inverter, battery and wallbox, built from what your house has.",
    lock_name: "Sungrow Modbus lock", flow_name: "Sungrow power flow",
    lock_description: "Guards any card against changes until it is held for a few seconds.",
    flow_description: "Power between PV, house, grid and battery, live.",
    solar: "PV", home: "House", grid: "Grid", battery: "Battery", car: "Car",
    import: "From the grid", export: "To the grid", charge: "Charging", discharge: "Discharging",
    energy_hint: "Home Assistant's Energy dashboard is not set up yet. It asks you to pick a sensor for each field; these are yours.",
    energy_fold: "Which sensors the Energy dashboard takes",
    energy_field: "In the Energy dashboard", energy_entity: "Your sensor", energy_now: "Now",
    energy_import: "Grid → Grid consumption", energy_export: "Grid → Return to grid", energy_grid_power: "Grid → Grid power",
    energy_solar: "Solar panels → Solar production energy", energy_solar_power: "Solar panels → Solar production power",
    energy_charge: "Home battery storage → Energy charged", energy_discharge: "Home battery storage → Energy discharged",
    energy_battery_power: "Home battery storage → Battery power", energy_soc: "Home battery storage → State of charge",
    energy_capacity: "Home battery storage → Battery capacity",
    energy_car: "Individual devices",
    energy_several: "Several inverters: add the solar panels of each, but the grid and the battery only from the inverter they are wired to. See the guide.",
    energy_add: "Add these for me", energy_confirm: "Yes, add them", energy_cancel: "Cancel",
    energy_ask: "This writes the sensors above into Home Assistant's Energy dashboard, which is empty now. Prices are not set. You can change everything there afterwards.",
    energy_added: "Added. The Energy dashboard fills with the first full hour.",
    energy_already: "The Energy dashboard is already set up, so nothing was changed.",
    energy_failed: "Not added: {error}", energy_check: "Added, but Home Assistant reports: {issues}",
    energy_setup: "Set it up",
    energy_guide: "Which sensors to pick",
    modes_hint: "One press for what you do often. Adding them makes these scripts, which are then yours to change, delete or use in automations:",
    modes_missing: "Not there yet:",
    modes_add: "Add these for me", modes_add_missing: "Add missing",
    modes_added: "Added.",
    modes_failed: "Not all were added: {error}",
    modes_not_loaded: "Saved, but Home Assistant does not load them: configuration.yaml needs the line script: !include scripts.yaml.",
    modes_unavailable: "Home Assistant runs without its script editor here, so the modes cannot be added.",
    modes_edit: "Hold a button to change its power, its duration or its name.",
    modes_restart: "Home Assistant ends a timed charge or discharge. If it restarts before that, press Self-consumption.",
    modes_more: "More blueprints: feed-in limit, negative export price", modes_more_import: "More blueprints: feed-in limit, grid import limit, negative export price",
    modes_guide: "What each does",
    mode_self_consumption: "Self-consumption", mode_self_consumption_does: "the normal mode",
    mode_hold_battery: "Hold battery", mode_hold_battery_does: "does not discharge, still charges from the sun",
    mode_charge_battery: "Charge battery", mode_charge_battery_does: "2000 W for one hour, from the grid if need be",
    mode_discharge_battery: "Discharge battery", mode_discharge_battery_does: "2000 W for one hour, into the grid if need be",
    mode_no_feed_in: "No feed-in", mode_no_feed_in_does: "nothing goes into the grid",
    mode_maximum_feed_in: "Maximum feed-in", mode_maximum_feed_in_does: "the inverter's own maximum, not a limit from your contract",
    tests_done: "{n} of {total} checks completed",
    tests_none: "No test has run yet.",
    tests_unavailable: "The results could not be read.",
    bucket_failed: "Failed", bucket_inconclusive: "Not clear yet", bucket_not_run: "Waiting", bucket_passed: "Passed",
    bucket_not_supported: "Not enforced or not available",
    kind_effect: "Control response", kind_readback: "Settings write & read", kind_plausibility: "Plausibility", kind_wallbox: "Wallbox",
    running: "Being measured now",
    disputed: "Two runs disagree",
    ev_commanded: "Asked for", ev_before: "Before", ev_during: "During", ev_after: "After", ev_observable: "Watched",
    ev_original: "Original", ev_written: "Written", ev_library_read: "Read back", ev_detail: "Detail", ev_verdict: "Verdict",
    ev_name: "Check", ev_run: "Run",
    waits_for: "Waits for",
    log: "Log, last 24 hours", log_empty: "Nothing recorded yet.", log_unavailable: "The log could not be read.",
    runs: "Runs ({n})", run: "Run {n}", put_back: "all {n} settings as before", not_put_back: "Not put back: {fields}",
    download: "Download the last diagnosis",
    send: "Send it on GitHub", send_anyway: "Send it anyway",
    worth_yes: "Please send us this diagnosis data", worth_no: "This diagnosis showed nothing new. Unless something else went wrong, you don't need to send it.",
    worth_unlocked: "The following features worked in the test on the installed firmware {firmware}. They are already unlocked on this inverter, until its firmware changes, you clear the test history, or a larger update of the integration (such as to 1.2) resets the test results. If you send us this diagnosis data, we can unlock them for everyone in the next release of the integration.",
    worth_unseen: "No diagnosis of firmware {firmware} has reached the project yet: yours would be the first.",
    worth_findings: "Checks with an unexpected result: {count}. That is what the project most needs to see.",
    worth_known: "Firmware {firmware} is known, and these results show nothing new on it.",
    worth_hidden: "Firmware {firmware} is known, and this read-only run shows nothing new on it. An extended test would tell the project more.",
    hidden_one: "1 control is not enabled, because no test has confirmed it on your firmware yet. You can run the test yourself, with an extended, continuous test:",
    hidden_hint: "Best in daylight while the house exports.",
    hidden_go: "Choose which tests may run under Allowed tests, further down",
    run_started: "Last run started {when}",
    continuous_since: "continuous since {when}",
    off_one: "1 test is switched off and is skipped",
    off: "{n} tests are switched off and are skipped",
    off_go: "Switch them on under Allowed tests",
    off_elsewhere: "Allowed tests are on this device's Diagnosis tab, under Settings.",
    experimental_why: "Experimental: watched on very few devices so far. A run that does it is worth sending.",
    hidden: "{n} controls are not enabled, because no test has confirmed them on your firmware yet. You can run the tests yourself, with an extended, continuous test:",
    download_failed: "The document is no longer there: it is kept until Home Assistant restarts. Download diagnostics on the device page has the results.",
    test_docs: "What the tests do",
    measuring: "Measuring now: {what}", auto_waits: "Continuous mode is on, and no run is in progress.", starting: "Starting",
    run_overall: "Overall", run_overall_value: "{n} of {total} checks", run_none: "no test kept yet", run_this: "This run",
    run_next: "Next attempt", next_running: "after this run", next_house: "as soon as conditions fit, checked every minute", next_last: "none, this is the last run", next_off: "none, nothing is waiting",
    start: "Start", start_anyway: "Start anyway", started: "Started.", action_failed: "That did not work: {error}",
    missing_extended: "Not started. The extended test needs these answers first (about {title}):",
    missing_read_only: "These answers about {title} are missing. The results are worth more with them:",
    missing_go: "Go to the questions", missing_elsewhere: "Answer them in the settings of {title}: Settings → Devices & services → Sungrow Modbus → Configure.",
    clear_history: "Clear test results", clear_history_note: "Forgets the kept test runs and what they measured. Running the tests again brings them back, in about a day and a night. Nothing on the device changes.",
    clear_readings: "Clear collected readings", clear_readings_note: "Forgets what the plausibility checks collected minute by minute. Collecting it again takes days. The test runs stay, and nothing on the device changes.",
    clear_confirm: "Yes, clear", clear_cancel: "Cancel", cleared: "Cleared.",
    answers_intro: "These answers help the maintainers judge the test results correctly: no register reports them.", answers_required: "* needed before an extended test",
    settings_saved: "Saved.", settings_failed: "Not saved: {error}", settings_more: "What this means",
    settings_running: "Fixed while a test runs.", settings_none: "Nothing to set for this device.",
    settings_unavailable: "The settings could not be read.",
    addresses: "Where it answers", address_unit: "unit {unit}", address_tls: "TLS",
    address_inverter: "Inverter", address_wallbox: "Wallbox", address_energybridge: "EnergyBridge",
    address_ihomemanager: "iHomeManager", address_logger: "Logger",
    address_micro_inverter: "Microinverter",
    update_title: "A newer Sungrow dashboard is available",
    update_reload: "The integration was updated. Reload to see the new dashboard.",
    update_text: "This dashboard was taken over and stays as it is. New since then:",
    reload: "Reload", add_beside: "Add it beside this one", replace: "Hold {s} s to replace this one",
    replace_note: "Replacing first downloads this dashboard as a file. Your own changes are then gone from it.",
    dismiss: "Dismiss", update_failed: "That did not work: {error}",
    steps_title: "Interactive diagnosis", steps_wanted: "wanted", steps_running: "running", steps_done: "done {when}",
    steps_start: "Start", steps_again: "Run again", steps_finish: "Done", steps_cancel: "Cancel",
    steps_refused: "Not started: {error}", steps_no_reading: "no reading yet",
    steps_gaps: "Reads without an answer: {n}", steps_elapsed: "{elapsed} of {limit}",
    steps_yes: "yes", steps_no: "no",
    steps_ended_time: "The time ran out before Done was pressed.", steps_ended_cancelled: "Cancelled.",
    steps_ended_restart: "Home Assistant restarted while it ran.", steps_ended_lost: "The device stopped answering.",
    steps_document: "Kept for this firmware; the next diagnosis document carries it.",
  },
  de: {
    empty: "Kein Sungrow-Modbus-Gerät gefunden. Die Integration wird unter Einstellungen → Geräte & Dienste hinzugefügt.",
    site: "Anlage", master: "Master", slave: "Slave", channel_2: "Zählerkanal 2",
    not_answering: "antwortet nicht",
    site_note: "Gezeichnet nach deinen Angaben unter Konfigurieren der Anlage. Dort änderst du sie.",
    cluster_question: "**Diese Wechselrichter sehen nach Master und Slave aus.** Gib es unter [Konfigurieren → Zusammengehörige Wechselrichter]({link}) an, dann zeigt dieses Dashboard das ganze Haus statt jeden Wechselrichter für sich.",
    device_page: "Geräteseite",
    flow_credit: "Leistungsflusskarten von flixlix",
    integration_page: "Integration",
    hold: "{s} s halten zum Ändern",
    unlocked: "Entsperrt, sperrt in {s} s",
    lock: "Sperren",
    history_note: "Bei manchen Wechselrichtern sind die Jahreswerte für PV und PV-Einspeisung zu hoch; die Gesamtzähler sind davon nicht betroffen.",
    strategy_description: "Wechselrichter, Batterie und Wallbox, gebaut aus dem, was das Haus hat.",
    lock_name: "Sungrow-Modbus-Sperre", flow_name: "Sungrow-Leistungsfluss",
    lock_description: "Schützt eine Karte vor Änderungen, bis sie einige Sekunden gehalten wird.",
    flow_description: "Leistung zwischen PV, Haus, Netz und Batterie, live.",
    solar: "PV", home: "Haus", grid: "Netz", battery: "Batterie", car: "Auto",
    import: "Vom Netz", export: "Ins Netz", charge: "Lädt", discharge: "Entlädt",
    energy_hint: "Das Energie-Dashboard von Home Assistant ist noch nicht eingerichtet. Es fragt für jedes Feld nach einem Sensor; das sind deine.",
    energy_fold: "Welche Sensoren das Energie-Dashboard braucht",
    energy_field: "Im Energie-Dashboard", energy_entity: "Dein Sensor", energy_now: "Jetzt",
    energy_import: "Stromnetz → Netzverbrauch", energy_export: "Stromnetz → Netzeinspeisung", energy_grid_power: "Stromnetz → Netzleistung",
    energy_solar: "Solarmodule → Solarproduktion (Energie)", energy_solar_power: "Solarmodule → Solarproduktion (Leistung)",
    energy_charge: "Batteriespeicher → In die Batterie geladen", energy_discharge: "Batteriespeicher → Aus der Batterie entladen",
    energy_battery_power: "Batteriespeicher → Batterieleistung", energy_soc: "Batteriespeicher → Ladestand",
    energy_capacity: "Batteriespeicher → Batteriekapazität",
    energy_car: "Einzelne Geräte",
    energy_several: "Mehrere Wechselrichter: die Solarmodule von jedem hinzufügen, Netz und Batterie aber nur von dem Wechselrichter, an dem sie hängen. Siehe Anleitung.",
    energy_add: "Für mich eintragen", energy_confirm: "Ja, eintragen", energy_cancel: "Abbrechen",
    energy_ask: "Das schreibt die Sensoren oben in das Energie-Dashboard von Home Assistant, das jetzt leer ist. Preise werden nicht gesetzt. Alles lässt sich dort danach ändern.",
    energy_added: "Eingetragen. Das Energie-Dashboard füllt sich mit der ersten vollen Stunde.",
    energy_already: "Das Energie-Dashboard ist schon eingerichtet, es wurde nichts geändert.",
    energy_failed: "Nicht eingetragen: {error}", energy_check: "Eingetragen, aber Home Assistant meldet: {issues}",
    energy_setup: "Einrichten",
    energy_guide: "Welche Sensoren",
    modes_hint: "Ein Druck für das, was du oft brauchst. Beim Hinzufügen entstehen diese Skripte. Sie gehören dann dir: Du kannst sie ändern, löschen oder in Automationen verwenden.",
    modes_missing: "Noch nicht da:",
    modes_add: "Für mich hinzufügen", modes_add_missing: "Fehlende hinzufügen",
    modes_added: "Hinzugefügt.",
    modes_failed: "Nicht alle wurden hinzugefügt: {error}",
    modes_not_loaded: "Gespeichert, aber Home Assistant lädt sie nicht: In configuration.yaml fehlt die Zeile script: !include scripts.yaml.",
    modes_unavailable: "Home Assistant läuft hier ohne seinen Skript-Editor, deshalb lassen sich die Modi nicht hinzufügen.",
    modes_edit: "Halte eine Schaltfläche gedrückt, um Leistung, Dauer oder Namen zu ändern.",
    modes_restart: "Home Assistant beendet zeitlich begrenztes Laden und Entladen. Startet es vorher neu, drücke Eigenverbrauch.",
    modes_more: "Weitere Blueprints: Einspeisebegrenzung, negativer Einspeisepreis", modes_more_import: "Weitere Blueprints: Einspeisebegrenzung, Netzbezugsbegrenzung, negativer Einspeisepreis",
    modes_guide: "Was sie tun",
    mode_self_consumption: "Eigenverbrauch", mode_self_consumption_does: "der normale Modus",
    mode_hold_battery: "Batterie halten", mode_hold_battery_does: "entlädt nicht, lädt weiter von der Sonne",
    mode_charge_battery: "Batterie laden", mode_charge_battery_does: "2000 W für eine Stunde, bei Bedarf aus dem Netz",
    mode_discharge_battery: "Batterie entladen", mode_discharge_battery_does: "2000 W für eine Stunde, bei Bedarf ins Netz",
    mode_no_feed_in: "Keine Einspeisung", mode_no_feed_in_does: "nichts geht ins Netz",
    mode_maximum_feed_in: "Maximale Einspeisung", mode_maximum_feed_in_does: "das Maximum des Wechselrichters, keine Grenze aus deinem Vertrag",
    tests_done: "{n} von {total} Prüfungen abgeschlossen",
    tests_none: "Noch kein Test gelaufen.",
    tests_unavailable: "Die Ergebnisse konnten nicht gelesen werden.",
    bucket_failed: "Fehlgeschlagen", bucket_inconclusive: "Noch nicht eindeutig", bucket_not_run: "Wartet", bucket_passed: "Bestanden",
    bucket_not_supported: "Nicht erzwungen oder nicht vorhanden",
    kind_effect: "Reaktion auf Befehle", kind_readback: "Einstellungen schreiben & lesen", kind_plausibility: "Plausibilität der Messwerte", kind_wallbox: "Wallbox",
    running: "Wird gerade gemessen",
    disputed: "Zwei Läufe widersprechen sich",
    ev_commanded: "Verlangt", ev_before: "Vorher", ev_during: "Währenddessen", ev_after: "Nachher", ev_observable: "Beobachtet",
    ev_original: "Ursprünglich", ev_written: "Geschrieben", ev_library_read: "Zurückgelesen", ev_detail: "Einzelheit", ev_verdict: "Ergebnis",
    ev_name: "Prüfung", ev_run: "Lauf",
    waits_for: "Wartet auf",
    log: "Protokoll, letzte 24 Stunden", log_empty: "Noch nichts aufgezeichnet.", log_unavailable: "Das Protokoll konnte nicht gelesen werden.",
    runs: "Läufe ({n})", run: "Lauf {n}", put_back: "alle {n} Einstellungen wie vorher", not_put_back: "Nicht zurückgesetzt: {fields}",
    download: "Letzte Diagnose herunterladen",
    send: "Auf GitHub einsenden", send_anyway: "Trotzdem einsenden",
    worth_yes: "Bitte schick uns diese Diagnosedaten", worth_no: "Diese Diagnose hat keine neuen Besonderheiten aufgezeigt. Wenn es keine weiteren Fehler gibt, musst du sie nicht schicken.",
    worth_unlocked: "Nachfolgende Funktionen haben auf der installierten Firmware {firmware} im Test funktioniert. Auf diesem Wechselrichter sind sie damit schon freigeschaltet, bis sich seine Firmware ändert, du den Testverlauf löschst oder ein größeres Update der Integration (etwa auf 1.2) die Testergebnisse zurücksetzt. Wenn du die Diagnosedaten schickst, können wir sie in der nächsten Version der Integration für alle freischalten.",
    worth_unseen: "Von Firmware {firmware} hat das Projekt noch keine Diagnose. Deine wäre die erste.",
    worth_findings: "{count} Prüfungen hatten ein unerwartetes Ergebnis. Genau solche Ergebnisse braucht das Projekt am dringendsten.",
    worth_known: "Firmware {firmware} ist schon bekannt, und deine Ergebnisse zeigen nichts Neues.",
    worth_hidden: "Firmware {firmware} ist schon bekannt, und dieser Lauf hat nur gelesen. Ein erweiterter Test würde dem Projekt mehr verraten.",
    hidden_one: "1 Steuerung ist nicht aktiviert, weil für deine Firmware noch kein bestätigter Test vorliegt. Du kannst den Test selbst durchführen, mit einem erweiterten, kontinuierlichen Test:",
    hidden_hint: "Am besten bei Tageslicht, während das Haus einspeist.",
    hidden_go: "Welche Tests laufen dürfen, stellst du weiter unten unter Erlaubte Tests ein",
    run_started: "Letzter Lauf gestartet {when}",
    continuous_since: "kontinuierlich seit {when}",
    off_one: "1 Test ist ausgeschaltet und wird übersprungen",
    off: "{n} Tests sind ausgeschaltet und werden übersprungen",
    off_go: "Unter Erlaubte Tests einschalten",
    off_elsewhere: "Die erlaubten Tests stehen im Diagnose-Tab dieses Geräts unter Einstellungen.",
    experimental_why: "Experimentell: bisher an sehr wenigen Geräten beobachtet. Ein Lauf damit ist das Einsenden wert.",
    hidden: "{n} Steuerungen sind nicht aktiviert, weil für deine Firmware noch keine bestätigten Tests vorliegen. Du kannst die Tests selbst durchführen, mit einem erweiterten, kontinuierlichen Test:",
    download_failed: "Das Dokument ist nicht mehr da: es bleibt bis zum Neustart von Home Assistant. Diagnosedaten herunterladen auf der Geräteseite enthält die Ergebnisse.",
    test_docs: "Was die Tests tun",
    measuring: "Wird gerade gemessen: {what}", auto_waits: "Der kontinuierliche Modus ist an, gerade läuft kein Test.", starting: "Startet",
    run_overall: "Insgesamt", run_overall_value: "{n} von {total} Prüfungen", run_none: "noch kein Test aufbewahrt", run_this: "Dieser Lauf",
    run_next: "Nächster Versuch", next_running: "nach diesem Lauf", next_house: "sobald die Bedingungen passen, jede Minute geprüft", next_last: "keiner, das ist der letzte Lauf", next_off: "keiner, es wartet nichts",
    start: "Starten", start_anyway: "Trotzdem starten", started: "Gestartet.", action_failed: "Das hat nicht geklappt: {error}",
    missing_extended: "Nicht gestartet. Der erweiterte Test braucht zuerst diese Angaben (zu {title}):",
    missing_read_only: "Diese Angaben zu {title} fehlen. Mit ihnen sind die Ergebnisse mehr wert:",
    missing_go: "Zu den Fragen", missing_elsewhere: "Beantworte sie in den Einstellungen von {title}: Einstellungen → Geräte & Dienste → Sungrow Modbus → Konfigurieren.",
    clear_history: "Testergebnisse löschen", clear_history_note: "Vergisst die aufbewahrten Testläufe und ihre Messungen. Neue Läufe bringen sie zurück, in etwa einem Tag und einer Nacht. Am Gerät ändert sich nichts.",
    clear_readings: "Gesammelte Messwerte löschen", clear_readings_note: "Vergisst, was die Plausibilitätsprüfungen Minute für Minute gesammelt haben. Das neu zu sammeln dauert Tage. Die Testläufe bleiben, und am Gerät ändert sich nichts.",
    clear_confirm: "Ja, löschen", clear_cancel: "Abbrechen", cleared: "Gelöscht.",
    answers_intro: "Diese Angaben helfen den Maintainern, die Testergebnisse richtig zu beurteilen: kein Register verrät sie.", answers_required: "* vor einem erweiterten Test nötig",
    settings_saved: "Gespeichert.", settings_failed: "Nicht gespeichert: {error}", settings_more: "Was das bedeutet",
    settings_running: "Während ein Test läuft nicht änderbar.", settings_none: "Für dieses Gerät gibt es nichts einzustellen.",
    settings_unavailable: "Die Einstellungen konnten nicht gelesen werden.",
    addresses: "Wo es antwortet", address_unit: "Unit {unit}", address_tls: "TLS",
    address_inverter: "Wechselrichter", address_wallbox: "Wallbox", address_energybridge: "EnergyBridge",
    address_ihomemanager: "iHomeManager", address_logger: "Logger",
    address_micro_inverter: "Mikrowechselrichter",
    update_title: "Es gibt ein neueres Sungrow-Dashboard",
    update_reload: "Die Integration wurde aktualisiert. Neu laden zeigt das neue Dashboard.",
    update_text: "Dieses Dashboard wurde übernommen und bleibt, wie es ist. Seitdem neu:",
    reload: "Neu laden", add_beside: "Daneben hinzufügen", replace: "{s} s halten zum Ersetzen",
    replace_note: "Vor dem Ersetzen wird dieses Dashboard als Datei heruntergeladen. Eigene Änderungen sind danach darin nicht mehr enthalten.",
    dismiss: "Ausblenden", update_failed: "Das hat nicht geklappt: {error}",
    steps_title: "Interaktive Diagnose", steps_wanted: "gesucht", steps_running: "läuft", steps_done: "erledigt {when}",
    steps_start: "Start", steps_again: "Noch einmal", steps_finish: "Fertig", steps_cancel: "Abbrechen",
    steps_refused: "Nicht gestartet: {error}", steps_no_reading: "noch kein Wert",
    steps_gaps: "Lesungen ohne Antwort: {n}", steps_elapsed: "{elapsed} von {limit}",
    steps_yes: "ja", steps_no: "nein",
    steps_ended_time: "Die Zeit lief ab, bevor Fertig gedrückt wurde.", steps_ended_cancelled: "Abgebrochen.",
    steps_ended_restart: "Home Assistant wurde währenddessen neu gestartet.", steps_ended_lost: "Das Gerät antwortete nicht mehr.",
    steps_document: "Für diese Firmware aufbewahrt; das nächste Diagnose-Dokument enthält es.",
  },
};

// Where the documentation is read; const.py's DOCS_URL names the same place.
export const DOCS = "https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/blob/main/doc";

// The profile's number format, which need not be its language's. An array is
// tried in order, as Home Assistant's own formatter does.
const NUMBER_LOCALES = {
  comma_decimal: ["en-US", "en"],
  decimal_comma: ["de", "es", "it"],
  space_comma: ["fr", "sv", "cs"],
  quote_decimal: ["de-CH"],
  system: undefined,
};
export const formatNumber = (hass, value, options = {}) => {
  const format = hass.locale?.number_format;
  const locale = format in NUMBER_LOCALES ? NUMBER_LOCALES[format] : hass.locale?.language;
  return value.toLocaleString(locale, { ...options, ...(format === "none" ? { useGrouping: false } : {}) });
};

// A moment as the profile shows it: in the server's time zone where it asks for
// that. `options` are `toLocaleString`'s, such as `{ timeStyle: "short" }`.
export const formatWhen = (hass, iso, options) => {
  if (!iso) return "";
  return new Date(iso).toLocaleString(hass.locale?.language, {
    ...options,
    ...(hass.locale?.time_zone === "server" ? { timeZone: hass.config.time_zone } : {}),
  });
};

export const language = (hass) => {
  const lang = (hass?.locale?.language || hass?.language || navigator.language || "en").split("-")[0];
  return lang in TEXT ? lang : "en";
};
export const text = (value, lang) => (typeof value === "string" ? value : value?.[lang] ?? value?.en ?? "");
export const say = (key, lang, values = {}) =>
  TEXT[lang][key].replace(/\{(\w+)\}/g, (_, name) => String(values[name] ?? ""));

// The flow's entities, with an energy manager's standing in for the grid and
// the house where it holds the meter: an inverter it drives reads its import
// and export as unavailable then (`Derived.grid_unmeasured`). `manager_*` are
// the iHomeManager's, found only where there is one. The power's grid becomes
// one signed sensor, positive on import (8157); the day's is left to its
// counters, so the house is the flow's to work out.
export const standIn = (e, hass, kind = "power") => {
  const own = [e.import, e.export].filter(Boolean);
  if (!own.length || !own.every((id) => hass?.states?.[id]?.state === "unavailable")) return e;
  if (kind === "energy") {
    return e.manager_import || e.manager_export ? { ...e, import: e.manager_import, export: e.manager_export, home: undefined } : e;
  }
  return e.manager_grid ? { ...e, import: undefined, export: undefined, grid: e.manager_grid, home: e.manager_home ?? e.home } : e;
};

// Call `done` once `target` was held for `seconds()`; `bar` fills meanwhile.
// Returns what cancels a hold in progress.
export const onHold = (target, bar, seconds, done) => {
  let timer;
  const cancel = () => {
    clearTimeout(timer);
    timer = undefined;
    bar.classList.remove("holding");
  };
  const start = () => {
    cancel();
    bar.style.setProperty("--hold", `${seconds()}s`);
    // Next frame, so the bar starts from empty.
    requestAnimationFrame(() => timer && bar.classList.add("holding"));
    timer = setTimeout(() => {
      cancel();
      done();
    }, seconds() * 1000);
  };
  target.addEventListener("pointerdown", (event) => event.button === 0 && start());
  for (const name of ["pointerup", "pointerleave", "pointercancel", "keyup"]) target.addEventListener(name, cancel);
  target.addEventListener("contextmenu", (event) => event.preventDefault());
  target.addEventListener("keydown", (event) => {
    if ((event.key === "Enter" || event.key === " ") && !event.repeat) {
      event.preventDefault();
      start();
    }
  });
  return cancel;
};

// What a user chose for themselves, kept in Home Assistant, not the browser.
const USER_DATA = "sungrow_modbus_dashboard";
export const getChoices = async (hass) => {
  try {
    return (await hass.callWS({ type: "frontend/get_user_data", key: USER_DATA })).value ?? {};
  } catch (err) {
    console.warn("sungrow-modbus: could not read the user's choices", err);
    return {};
  }
};
export const setChoice = async (hass, choice) =>
  hass.callWS({ type: "frontend/set_user_data", key: USER_DATA, value: { ...(await getChoices(hass)), ...choice } });

export const el = (tag, className, content) => {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (content !== undefined) node.textContent = content;
  return node;
};

export const DOMAIN = "sungrow_modbus";

// The look of a card with buttons and what a press said (run.js,
// energy-setup.js, interactive.js).
export const FORM_STYLE = `
  .content { padding: 12px 16px; display: grid; gap: 10px; }
  [hidden] { display: none !important; }
  .note { color: var(--secondary-text-color); font-size: 13px; overflow-wrap: anywhere; }
  .said:empty { display: none; }
  .said { font-weight: 500; }
  .error { color: var(--error-color); }
  .buttons { display: flex; flex-wrap: wrap; gap: 8px; }
  button {
    font: inherit; border: 1px solid var(--primary-color); border-radius: 12px; padding: 6px 14px; cursor: pointer;
    background: none; color: var(--primary-color);
  }
  button:disabled { opacity: 0.5; cursor: default; }
  button.main { background: var(--primary-color); color: var(--text-primary-color, #fff); }
  button.danger { border-color: var(--error-color); color: var(--error-color); }
  ul { margin: 0; padding-inline-start: 20px; font-size: 13px; }
`;

// Configure's texts are loaded with its dialog, so asked for here. Once for all
// cards: a second question while the first is open is answered without them.
let texts;
let textsOf;
export const loadTexts = (hass, lang) => {
  if (textsOf !== lang) {
    textsOf = lang;
    texts = (async () => ({
      options: await hass.loadBackendTranslation("options", DOMAIN),
      selector: await hass.loadBackendTranslation("selector", DOMAIN),
      exceptions: await hass.loadBackendTranslation("exceptions", DOMAIN),
    }))();
    texts.catch(() => (textsOf = undefined));
  }
  return texts;
};

// What the server refused with, in the reader's language where it has one.
export const errorText = async (hass, err) => {
  if (err?.translation_domain === DOMAIN) {
    const { exceptions } = await loadTexts(hass, language(hass));
    const path = `component.${DOMAIN}.exceptions.${err.translation_key}.message`;
    const said = exceptions(path, err.translation_placeholders);
    if (said) return said;
  }
  return String(err?.message ?? err);
};

// What `sensor.diagnosis_step` starts with while continuous mode waits.
export const WAITING = "continuous mode";
// Its earlier start, still in the recorded history the log is drawn from.
const WAITING_BEFORE = ["auto repeat: ", "waiting for changed test conditions"];
export const isWaiting = (state) => state.startsWith(`${WAITING}: `) || WAITING_BEFORE.some((before) => state.startsWith(before));
// The same sensor's state, read: whether a run is in flight, and at what.
export const readStep = (state) => {
  if (!state || ["unknown", "unavailable", "never run", "stopped", "finished"].includes(state)) return { running: false, waiting: false, what: "" };
  if (isWaiting(state)) return { running: false, waiting: true, what: "" };
  if (state.startsWith("failed:")) return { running: false, waiting: false, what: state };
  return { running: true, waiting: false, what: state.startsWith("starting the ") ? "" : state.replace(/^(wallbox )?capability test: /, "").replaceAll("_", " ") };
};

// The check a step belongs to, by its ledger name. The table before the names:
// "discharging 4712 W to make the house export" is not the check "discharging
// start threshold", which is its own step. Names longest first: one may start another.
export const checkOf = (state, names, steps) => {
  const step = state?.match(/test: (.*)$/)?.[1];
  const own = step && names.find((name) => step.startsWith(name));
  return own ?? (step && steps.find(([start]) => step.startsWith(start))?.[1]);
};

// Asks the settings card of an entry to show its questions.
export const SHOW_ANSWERS = "sungrow-modbus-show-answers";

// Asks the settings card of a device to show its allowed tests.
export const SHOW_TESTS = "sungrow-modbus-show-tests";
