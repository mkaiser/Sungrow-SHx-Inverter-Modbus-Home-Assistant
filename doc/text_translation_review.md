# The texts, for review

**700 texts**: everything in `strings.json` that is not an entity name, by its
path -- the setup and options flows, repairs, actions and error messages.
Each is shown in English and with its German, which lives in
`scripts/generate/tables/german_texts.json` and ships in
`translations/de.json`. The entity names are in
[entity_names.md](../doc/entity_names.md).

A `{placeholder}` is filled in by the integration and stays as written; backticks
and bold are kept.


## Setup flow (99)

### `config.flow_title`

> **EN** {name}

> **DE** {name}

### `config.abort.already_configured`

> **EN** Device is already configured

> **DE** Das Gerät ist bereits konfiguriert

### `config.abort.already_in_progress`

> **EN** This device is already being offered. Finish or close that dialog first.

> **DE** Dieses Gerät wird schon angeboten. Schließe zuerst diesen Dialog ab.

### `config.abort.connection_moved`

> **EN** “{title}” now uses the new connection. It has been reloaded; its entities, their history and its settings are unchanged.

> **DE** „{title}“ verwendet jetzt die neue Verbindung. Der Eintrag wurde neu geladen; seine Entitäten, deren Verlauf und seine Einstellungen sind unverändert.

### `config.abort.connection_unchanged`

> **EN** That is the connection this entry already uses. Nothing was changed.

> **DE** Das ist bereits die Verbindung dieses Eintrags. Es wurde nichts geändert.

### `config.abort.ihomemanager_not_reached`

> **EN** The iHomeManager at {host} did not answer over Modbus on any of its ports (502 to 505). Its Modbus TCP is off until you open it in the iSolarCloud app: **iHomeManager settings → Forwarding channel settings**, port 502, 503 or 504, SSL off. Each port takes one connection, so if another integration uses one, open a second.

> **DE** Der iHomeManager unter {host} hat auf keinem seiner Ports (502 bis 505) über Modbus geantwortet. Sein Modbus TCP ist aus, bis du es in der iSolarCloud-App öffnest: **iHomeManager settings → Forwarding channel settings**, Port 502, 503 oder 504, SSL aus. Jeder Port nimmt nur eine Verbindung an: Nutzt eine andere Integration einen davon, öffne einen zweiten.

### `config.abort.not_identified`

> **EN** The device at {host} did not answer as a Sungrow device over Modbus. A Sungrow accepts very few Modbus connections: if another integration, a second Home Assistant or the YAML package is still polling it, stop that and try again, or use **Add integration → Search my network**.

> **DE** Das Gerät unter {host} hat über Modbus nicht als Sungrow-Gerät geantwortet. Ein Sungrow nimmt nur sehr wenige Modbus-Verbindungen an: Fragt eine andere Integration, ein zweites Home Assistant oder das YAML-Paket es noch ab, beende das und versuche es erneut, oder nutze **Integration hinzufügen → Mein Netzwerk durchsuchen**.

### `config.abort.not_supported`

> **EN** This announcement does not name a Sungrow device that can be set up from it. A WiNet-S naming no inverter behind it has nothing to add.

> **DE** Diese Ankündigung nennt kein Sungrow-Gerät, das sich daraus einrichten lässt. Ein WiNet-S, der keinen Wechselrichter hinter sich nennt, hat nichts hinzuzufügen.

### `config.abort.wrong_device`

> **EN** That address answers as a different inverter ({model}), not the one behind “{title}”. Nothing was changed. Each inverter keeps its own entry; to add that one, use Add integration.

> **DE** Diese Adresse meldet sich als anderer Wechselrichter ({model}), nicht als der hinter „{title}“. Es wurde nichts geändert. Jeder Wechselrichter behält seinen eigenen Eintrag; um jenen hinzuzufügen, wähle „Integration hinzufügen“.

### `config.abort.site_entry`

> **EN** A *Site* has no connection of its own: it adds up the inverters beside it. Which ones is under **Configure**.

> **DE** Eine *Anlage* hat keine eigene Verbindung: Sie zählt die Wechselrichter neben ihr zusammen. Welche, steht unter **Konfigurieren**.

### `config.abort.wrong_wallbox`

> **EN** That address answers as a different wallbox, not the one behind “{title}”. Nothing was changed. Each wallbox keeps its own entry; to add that one, use Add integration.

> **DE** Diese Adresse meldet sich als andere Wallbox, nicht als die hinter „{title}“. Es wurde nichts geändert. Jede Wallbox behält ihren eigenen Eintrag; um jene hinzuzufügen, wähle „Integration hinzufügen“.

### `config.error.cannot_connect`

> **EN** Failed to connect: {error}

> **DE** Verbindung fehlgeschlagen: {error}

### `config.error.connection_dropped`

> **EN** The device takes the connection and then closes it without an answer, three times in about half a minute. A Sungrow allows only a few connections at once, so another program may be holding them: the YAML package, evcc, a second Home Assistant, a heat pump or an energy manager. Stop it, wait two minutes and try again. If several programs have to read the inverter, put a Modbus proxy in front of it. ({error})

> **DE** Das Gerät nimmt die Verbindung an und schließt sie dann ohne Antwort, dreimal innerhalb von etwa einer halben Minute. Ein Sungrow erlaubt nur wenige Verbindungen gleichzeitig, vielleicht belegt sie also ein anderes Programm: das YAML-Paket, evcc, ein zweites Home Assistant, eine Wärmepumpe oder ein Energiemanager. Beende es, warte zwei Minuten und versuche es noch einmal. Müssen mehrere Programme den Wechselrichter lesen, schalte einen Modbus-Proxy davor. ({error})

### `config.error.no_serial_number`

> **EN** The device answered but reported no serial number.

> **DE** Das Gerät hat geantwortet, aber keine Seriennummer gemeldet.

### `config.error.unrecognized_inverter`

> **EN** The device answered with an unknown model code ({code}). Please open an issue with this code so the model can be added.

> **DE** Das Gerät hat mit einem unbekannten Modellcode ({code}) geantwortet. Bitte eröffne ein Issue mit diesem Code, damit das Modell ergänzt werden kann.

### `config.error.legacy_package_still_loaded`

> **EN** The legacy YAML package is still running, so its entities still hold their IDs. Remove `modbus_sungrow.yaml` from your configuration — or comment out the line that includes it — then restart Home Assistant and try again. Or choose Start fresh.

> **DE** Das veraltete YAML-Paket läuft noch, daher belegen seine Entitäten weiterhin ihre IDs. Entferne `modbus_sungrow.yaml` aus deiner Konfiguration – oder kommentiere die Zeile aus, die es einbindet –, starte Home Assistant neu und versuche es erneut. Oder wähle „Neu beginnen“.

### `config.error.network_too_large`

> **EN** That range holds {hosts} addresses, more than the limit of {limit}. Sweeping it would take minutes and flood the network. Narrow it to the subnet the inverter is on, usually a /24.

> **DE** Dieser Bereich umfasst {hosts} Adressen, mehr als die Grenze von {limit}. Ihn zu durchsuchen würde Minuten dauern und das Netzwerk überfluten. Grenze ihn auf das Subnetz ein, in dem der Wechselrichter ist, meist ein /24.

### `config.error.invalid_network`

> **EN** Not a network range: {error}

> **DE** Kein Netzwerkbereich: {error}

### `config.error.cluster_no_master`

> **EN** Other inverters are picked, but not the one with the grid meter. Pick it, or empty all fields.

> **DE** Es sind andere Wechselrichter ausgewählt, aber nicht der mit dem Netzzähler. Wähle ihn aus oder leere alle Felder.

### `config.error.cluster_no_slave`

> **EN** Only the inverter with the grid meter is picked. Pick at least one more, or empty all fields.

> **DE** Es ist nur der Wechselrichter mit dem Netzzähler ausgewählt. Wähle mindestens einen weiteren oder leere alle Felder.

### `config.error.cluster_master_is_slave`

> **EN** One inverter is picked in more than one field. It can only be in one of them.

> **DE** Ein Wechselrichter ist in mehreren Feldern ausgewählt. Er kann nur in einem davon stehen.

### `config.error.unit_247_not_there`

> **EN** No device of this entry's kind answered there, so nothing was changed. An iHomeManager takes one connection per port: if another program holds this one, try another of its ports (502, 503 or 504).

> **DE** Dort hat kein Gerät der Art dieses Eintrags geantwortet, daher wurde nichts geändert. Ein iHomeManager nimmt pro Port eine Verbindung an: Belegt ein anderes Programm diesen, versuche einen anderen seiner Ports (502, 503 oder 504).

### `config.error.wallbox_not_there`

> **EN** No wallbox answered there, so nothing was changed. A wallbox takes very few connections: if another program reads it, stop that and try again in two minutes.

> **DE** Dort hat keine Wallbox geantwortet, daher wurde nichts geändert. Eine Wallbox nimmt nur sehr wenige Verbindungen an: Liest ein anderes Programm sie aus, beende das und versuche es in zwei Minuten erneut.

### `config.error.ids_whose`

> **EN** These IDs belonged to one inverter, and there is more than one here. Home Assistant cannot tell which. Take them over only if this is the inverter the package read: otherwise its history continues with another inverter's readings.

> **DE** Diese IDs gehörten zu einem Wechselrichter, und hier gibt es mehr als einen. Home Assistant kann nicht erkennen, zu welchem. Übernimm sie nur, wenn das Paket diesen hier gelesen hat: Sonst läuft sein Verlauf mit den Messwerten eines anderen weiter.

### `config.error.wallbox_lost`

> **EN** The wallbox goes quiet. It is read through the WiNet-S today, and the inverter's own LAN port does not reach it. If the wallbox has a network connection of its own, add it as an entry of its own: Add integration, then Search my network.

> **DE** Die Wallbox verstummt. Sie wird heute über den WiNet-S gelesen, und der eigene LAN-Anschluss des Wechselrichters erreicht sie nicht. Hat die Wallbox einen eigenen Netzwerkanschluss, füge sie als eigenen Eintrag hinzu: Integration hinzufügen, dann Mein Netzwerk durchsuchen.

### `config.error.proxy_left`

> **EN** This moves off a Modbus proxy. The current address is Home Assistant's own, so the inverter is reached today through a proxy that shares its single Modbus port: everything that polls the inverter goes through one connection, and nothing has to wait for a session. The new address is the inverter itself. After the move this entry opens its own connection, and anything else still polling the inverter — the YAML package, evcc, another integration — competes with it for the few sessions a Sungrow grants.

> **DE** Damit entfällt ein Modbus-Proxy. Die aktuelle Adresse ist die von Home Assistant selbst: Der Wechselrichter wird heute über einen Proxy erreicht, der dessen einzigen Modbus-Port teilt. Alles, was den Wechselrichter abfragt, läuft über eine Verbindung, und nichts muss auf eine Sitzung warten. Die neue Adresse ist der Wechselrichter selbst. Nach dem Umstellen öffnet dieser Eintrag eine eigene Verbindung, und alles andere, was den Wechselrichter weiterhin abfragt — das YAML-Paket, evcc, eine andere Integration — konkurriert mit ihm um die wenigen Sitzungen, die ein Sungrow gewährt.

### `config.error.wallbox_lost_proxy_left`

> **EN** The wallbox goes quiet. It is read through the WiNet-S today, and the inverter's own LAN port does not reach it. If the wallbox has a network connection of its own, add it as an entry of its own: Add integration, then Search my network. This moves off a Modbus proxy. The current address is Home Assistant's own, so the inverter is reached today through a proxy that shares its single Modbus port: everything that polls the inverter goes through one connection, and nothing has to wait for a session. The new address is the inverter itself. After the move this entry opens its own connection, and anything else still polling the inverter — the YAML package, evcc, another integration — competes with it for the few sessions a Sungrow grants.

> **DE** Die Wallbox verstummt. Sie wird heute über den WiNet-S gelesen, und der eigene LAN-Anschluss des Wechselrichters erreicht sie nicht. Hat die Wallbox einen eigenen Netzwerkanschluss, füge sie als eigenen Eintrag hinzu: Integration hinzufügen, dann Mein Netzwerk durchsuchen. Damit entfällt ein Modbus-Proxy. Die aktuelle Adresse ist die von Home Assistant selbst: Der Wechselrichter wird heute über einen Proxy erreicht, der dessen einzigen Modbus-Port teilt. Alles, was den Wechselrichter abfragt, läuft über eine Verbindung, und nichts muss auf eine Sitzung warten. Die neue Adresse ist der Wechselrichter selbst. Nach dem Umstellen öffnet dieser Eintrag eine eigene Verbindung, und alles andere, was den Wechselrichter weiterhin abfragt — das YAML-Paket, evcc, eine andere Integration — konkurriert mit ihm um die wenigen Sitzungen, die ein Sungrow gewährt.

### `config.error.ids_history_unknown`

> **EN** Home Assistant's recorder did not answer, so it could not be checked whether the legacy YAML package `modbus_sungrow.yaml` left history here. If you ran that package, keep its IDs or move them; if you never did, choose **Start fresh**.

> **DE** Der Recorder von Home Assistant hat nicht geantwortet. Deshalb ließ sich nicht prüfen, ob das alte YAML-Paket `modbus_sungrow.yaml` hier Verlaufsdaten hinterlassen hat. Wenn du das Paket verwendet hast, behalte seine IDs oder verschiebe sie; wenn nicht, wähle **Neu beginnen**.

### `config.step.entity_ids.title`

> **EN** Existing entities found

> **DE** Bestehende Entitäten gefunden

### `config.step.entity_ids.description`

> **EN** Home Assistant found **{count} entities** from the legacy YAML package `modbus_sungrow.yaml`, such as `{example}`. Your recorder history, your statistics and every dashboard card are stored against those entity IDs.
>
> **Move to new IDs, with their history** gives the entities this inverter's own IDs, such as `{new_example}`, and brings their history and statistics along. Where the inverter has an area, Home Assistant puts the area's name in front. Dashboards, automations and the Energy dashboard keep the old IDs until you change them there; a repair lists every old ID beside its new one.
>
> **Keep the old IDs** takes those IDs over. History and statistics carry on and your dashboards keep working unchanged.
>
> **Start fresh** gives this inverter new IDs without any history. The old history stays under the old IDs, and your dashboards keep pointing at it.
>
> Nothing is copied and nothing is deleted, and the entities are identical in every other respect.
>
> An AI assistant (Claude Code, Codex, Gemini CLI, …) can walk you through the rest of the move: ask it to follow [the migration skill]({migration_skill}). It reads first and asks before every change.
>
> Before the last page the inverter is read once in full. That can take half a minute, and this window shows no progress meanwhile.

> **DE** Home Assistant hat **{count} Entitäten** aus dem veralteten YAML-Paket `modbus_sungrow.yaml` gefunden, zum Beispiel `{example}`. Dein Recorder-Verlauf, deine Statistiken und jede Dashboard-Karte sind an diese Entitäts-IDs gebunden.
>
> **Auf neue IDs umziehen, mit Verlauf** gibt den Entitäten eigene IDs dieses Wechselrichters, zum Beispiel `{new_example}`, und nimmt Verlauf und Statistiken mit. Hat der Wechselrichter einen Bereich, stellt Home Assistant dessen Namen voran. Dashboards, Automationen und das Energie-Dashboard behalten die alten IDs, bis du sie dort änderst; eine Reparatur listet jede alte ID neben ihrer neuen.
>
> **Die alten IDs behalten** übernimmt diese IDs. Verlauf und Statistiken laufen weiter und deine Dashboards funktionieren unverändert.
>
> **Neu beginnen** gibt diesem Wechselrichter neue IDs ohne Verlauf. Der alte Verlauf bleibt unter den alten IDs, und deine Dashboards zeigen weiterhin darauf.
>
> Es wird nichts kopiert und nichts gelöscht, und in jeder anderen Hinsicht sind die Entitäten identisch.
>
> Ein KI-Assistent (Claude Code, Codex, Gemini CLI, …) führt dich durch den Rest des Umzugs: lass ihn [dem Migrations-Skill]({migration_skill}) folgen. Er liest zuerst und fragt vor jeder Änderung.
>
> Vor der letzten Seite wird der Wechselrichter einmal ganz ausgelesen. Das kann eine halbe Minute dauern, und dieses Fenster zeigt solange keinen Fortschritt.

### `config.step.entity_ids.data.entity_ids`

> **EN** Entity IDs

> **DE** Entitäts-IDs

### `config.step.entity_ids.data_description.entity_ids`

> **EN** This can be changed later without losing anything.

> **DE** Das lässt sich später ändern, ohne dass etwas verloren geht.

### `config.step.slot_unknown.title`

> **EN** Existing entities found

> **DE** Bestehende Entitäten gefunden

### `config.step.slot_unknown.description`

> **EN** This house ran the YAML package for more than one inverter, and Home Assistant cannot tell which of them this one was. The package's serial sensors are what say so, and neither the running package nor the recorded history has this inverter's serial.
>
> So the YAML package's entity IDs are not offered: taking the wrong set would give this inverter another inverter's history. **Submit** sets it up with its own IDs, such as `sensor.sh10rt_total_pv_input_power`.
>
> To keep its old IDs, put the YAML package back for one restart, so this inverter's serial is recorded, then remove it and restart again. **Configure** can then switch this inverter to its old IDs; the serial stays on record for the recorder's retention, ten days unless you changed it.

> **DE** In diesem Haus lief das YAML-Paket für mehr als einen Wechselrichter, und Home Assistant kann nicht erkennen, welcher davon dieser war. Das sagen die Seriennummer-Sensoren des Pakets, und weder das laufende Paket noch der aufgezeichnete Verlauf kennt die Seriennummer dieses Wechselrichters.
>
> Deshalb werden die Entitäts-IDs des YAML-Pakets nicht angeboten: Mit dem falschen Satz bekäme dieser Wechselrichter den Verlauf eines anderen. **OK** richtet ihn mit eigenen IDs ein, zum Beispiel `sensor.sh10rt_total_pv_input_power`.
>
> Um die alten IDs zu behalten, aktiviere das YAML-Paket für einen Neustart wieder, damit die Seriennummer dieses Wechselrichters aufgezeichnet wird, entferne es dann und starte erneut. Mit **Konfigurieren** lässt sich dieser Wechselrichter danach auf seine alten IDs umstellen; die Seriennummer bleibt für die Aufbewahrungsdauer des Recorders gespeichert, zehn Tage, sofern du sie nicht geändert hast.

### `config.step.find.title`

> **EN** Where is the inverter?

> **DE** Wo ist der Wechselrichter?

### `config.step.find.description`

> **EN** Searching is usually easier: many people cannot say what their inverter's IP address is without going to look at the router. The search only probes addresses on the range you confirm.

> **DE** Die Suche ist meist einfacher: Viele können die IP-Adresse ihres Wechselrichters nicht nennen, ohne erst im Router nachzusehen. Die Suche prüft nur Adressen in dem Bereich, den du bestätigst.

### `config.step.find.menu_options.search`

> **EN** Search my network for it

> **DE** Mein Netzwerk danach durchsuchen

### `config.step.find.menu_options.manual`

> **EN** I know the address

> **DE** Ich kenne die Adresse

### `config.step.manual.title`

> **EN** The device's address

> **DE** Adresse des Geräts

### `config.step.manual.description`

> **EN** The inverter's IP address, and the Modbus TCP port and device address it answers on. The defaults are right for almost every installation: port 502, device address 1.
>
> An iHomeManager, a Sungrow Logger or a wallbox with an address of its own is added here too: its address is enough. If nothing answers on the port given here, the other ports a Sungrow device uses are tried, which can take up to a minute.
>
> If the inverter is behind a WiNet-S dongle, this is the dongle's address rather than the inverter's own. Give the address a reservation in your router first. If it moves anyway, **Reconfigure** on the entry points it at the new one.{error}

> **DE** Die IP-Adresse des Wechselrichters sowie der Modbus-TCP-Port und die Geräteadresse, unter denen er antwortet. Die Standardwerte passen für fast jede Installation: Port 502, Geräteadresse 1.
>
> Auch ein iHomeManager, ein Sungrow Logger oder eine Wallbox mit eigener Adresse wird hier hinzugefügt: Die Adresse genügt. Antwortet auf dem hier angegebenen Port nichts, werden die anderen Ports versucht, die Sungrow-Geräte verwenden; das kann bis zu einer Minute dauern.
>
> Befindet sich der Wechselrichter hinter einem WiNet-S-Dongle, ist dies die Adresse des Dongles, nicht die des Wechselrichters selbst. Richte für die Adresse zuerst eine Reservierung im Router ein. Ändert sie sich trotzdem, richtet **Neu konfigurieren** am Eintrag ihn auf die neue aus.{error}

### `config.step.manual.data.host`

> **EN** IP address or hostname

> **DE** IP-Adresse oder Hostname

### `config.step.manual.data.port`

> **EN** Port

> **DE** Port

### `config.step.manual.data.unit_id`

> **EN** Device address

> **DE** Geräteadresse

### `config.step.manual.data_description.host`

> **EN** As your router lists it.

> **DE** So, wie dein Router sie anzeigt.

### `config.step.manual.data_description.port`

> **EN** 502 unless somebody changed it. A Sungrow Logger uses 503. An iHomeManager answers on 502, 503 or 504, with one connection per port.

> **DE** 502, sofern es niemand geändert hat. Ein Sungrow Logger verwendet 503. Ein iHomeManager antwortet auf 502, 503 oder 504, mit einer Verbindung pro Port.

### `config.step.manual.data_description.unit_id`

> **EN** 1 for a single inverter. A second inverter in a master/slave cluster answers on 2, and its own address is the one to give here.

> **DE** 1 bei einem einzelnen Wechselrichter. Ein zweiter Wechselrichter in einem Master/Slave-Verbund antwortet auf 2, und seine eigene Adresse ist hier anzugeben.

### `config.step.cluster.title`

> **EN** Do these inverters belong together?

> **DE** Gehören diese Wechselrichter zusammen?

### `config.step.cluster.description`

> **EN** {count} inverters are known here. Those that feed the same house behind one grid meter can be added up: name them, and a *Site* appears beside them with the PV, house load and consumption of the whole house. On its own, the inverter with the grid meter leaves out of its house load what the others make.
>
> - Joined by Sungrow's own communication cable, they are a **master**, which has the grid meter, and its **slaves**.
> - Without that cable, name the one with the grid meter, and the others as **on their own**.
>
> Leave everything empty if each has a grid meter of its own. What is filled in was measured: a slave's device address is not 1. A WiNet-S hides that address, so there may be nothing filled in. You are asked once; **Configure** on the *Site* changes it later.

> **DE** {count} Wechselrichter sind hier bekannt. Speisen sie hinter einem gemeinsamen Netzzähler dasselbe Haus, lassen sie sich zusammenzählen: Gib sie an, dann erscheint neben ihnen eine *Anlage* mit PV, Hauslast und Verbrauch des ganzen Hauses. In der Hauslast des Wechselrichters mit dem Netzzähler allein fehlt, was die anderen erzeugen.
>
> - Über Sungrows eigene Kommunikationsleitung verbunden, sind es ein **Master**, an dem der Netzzähler hängt, und seine **Slaves**.
> - Ohne diese Leitung gibst du den mit dem Netzzähler an und die anderen als **für sich arbeitend**.
>
> Lass alles leer, wenn jeder einen eigenen Netzzähler hat. Was ausgefüllt ist, wurde gemessen: Die Geräteadresse eines Slaves ist nicht 1. Ein WiNet-S verbirgt diese Adresse, dann ist womöglich nichts ausgefüllt. Du wirst einmal gefragt; später ändert es **Konfigurieren** an der *Anlage*.

### `config.step.cluster.data.master`

> **EN** Inverter with the grid meter (master)

> **DE** Wechselrichter mit dem Netzzähler (Master)

### `config.step.cluster.data.slaves`

> **EN** Slaves

> **DE** Slaves

### `config.step.cluster.data.independent`

> **EN** Other Sungrow hybrids on their own

> **DE** Weitere Sungrow-Hybride, die für sich arbeiten

### `config.step.cluster.data_description.master`

> **EN** The inverter the grid meter is wired to. With slaves, that is the master.

> **DE** Der Wechselrichter, an dem der Netzzähler hängt. Mit Slaves ist das der Master.

### `config.step.cluster.data_description.slaves`

> **EN** Every inverter that follows this master over Sungrow's own communication cable.

> **DE** Jeder Wechselrichter, der diesem Master über Sungrows eigene Kommunikationsleitung folgt.

### `config.step.cluster.data_description.independent`

> **EN** Every other Sungrow hybrid behind the same grid meter that works without that cable, such as one added later. Not one with a grid meter of its own.

> **DE** Jeder weitere Sungrow-Hybrid hinter demselben Netzzähler, der ohne diese Leitung arbeitet, etwa ein später ergänzter. Keiner mit eigenem Netzzähler.

### `config.step.name.title`

> **EN** What should this inverter be called?

> **DE** Wie soll dieser Wechselrichter heißen?

### `config.step.name.description`

> **EN** Home Assistant knows **{count}** inverters here, so each needs a name of its own. Where it is works well: *Roof*, *Garage*, *Barn*.
>
> The name starts every entity ID, such as `{example}`. Changing it later changes what you see, not the IDs. Home Assistant shows the name once more on its last page, where it can stay as it is.
>
> Before the last page the inverter is read once in full. That can take half a minute, and this window shows no progress meanwhile.

> **DE** Home Assistant kennt hier **{count}** Wechselrichter, daher braucht jeder einen eigenen Namen. Gut eignet sich der Standort: *Dach*, *Garage*, *Scheune*.
>
> Mit dem Namen beginnt jede Entitäts-ID, zum Beispiel `{example}`. Eine spätere Änderung ändert die Anzeige, nicht die IDs. Home Assistant zeigt den Namen auf seiner letzten Seite noch einmal; dort kann er so bleiben.
>
> Vor der letzten Seite wird der Wechselrichter einmal ganz ausgelesen. Das kann eine halbe Minute dauern, und dieses Fenster zeigt solange keinen Fortschritt.

### `config.step.name.data.name`

> **EN** Name

> **DE** Name

### `config.step.name.data_description.name`

> **EN** Suggested from what the inverter reports.

> **DE** Vorgeschlagen aus dem, was der Wechselrichter meldet.

### `config.step.nothing_found.title`

> **EN** No Sungrow device found

> **DE** Kein Sungrow-Gerät gefunden

### `config.step.nothing_found.description`

> **EN** Searched: **{scanned}**. Devices there with an open Modbus port: {count}; none answered as a Sungrow device.
>
> **Is your inverter in that range?** Its address is in your router's list of devices or in the iSolarCloud app. If it starts with other numbers, search that range.
>
> If the range is right:
> - something else may be holding the inverter's Modbus connection. It accepts very few at once: stop the YAML package, another integration or a second Home Assistant that polls it, and search again;
> - the inverter may answer on an unusual port, for example through a Modbus proxy. Then enter the address yourself.
> - a Sungrow microinverter (S450S to S1600S) answers only in daylight, and only once Modbus TCP is switched on in the iSolarCloud app's local access.

> **DE** Durchsucht: **{scanned}**. Geräte mit offenem Modbus-Port dort: {count}; keines hat sich als Sungrow-Gerät gemeldet.
>
> **Ist dein Wechselrichter in diesem Bereich?** Seine Adresse steht in der Geräteliste deines Routers oder in der iSolarCloud-App. Beginnt sie mit anderen Zahlen, durchsuche jenen Bereich.
>
> Stimmt der Bereich:
> - Vielleicht belegt etwas anderes die Modbus-Verbindung des Wechselrichters. Er nimmt nur sehr wenige gleichzeitig an: Beende das YAML-Paket, eine andere Integration oder ein zweites Home Assistant, das ihn abfragt, und suche noch einmal.
> - Vielleicht antwortet er auf einem ungewöhnlichen Port, etwa über einen Modbus-Proxy. Dann gib die Adresse selbst ein.
> - Ein Sungrow-Mikrowechselrichter (S450S bis S1600S) antwortet nur bei Tageslicht, und erst, wenn Modbus TCP im lokalen Zugriff der iSolarCloud-App eingeschaltet ist.

### `config.step.nothing_found.menu_options.search`

> **EN** Search a different range

> **DE** Anderen Bereich durchsuchen

### `config.step.nothing_found.menu_options.manual`

> **EN** Enter the address myself

> **DE** Adresse selbst eingeben

### `config.step.nothing_found.menu_options.start_over`

> **EN** Back to the start

> **DE** Zurück zum Anfang

### `config.step.pick.title`

> **EN** Devices found

> **DE** Geräte gefunden

### `config.step.pick.description`

> **EN** {pick}

> **DE** {pick}

### `config.step.pick.data.host`

> **EN** Device

> **DE** Gerät

### `config.step.search.title`

> **EN** Search my network

> **DE** Mein Netzwerk durchsuchen

### `config.step.search.description`

> **EN** Home Assistant tries every address in this range and asks whatever answers what it is. Only Sungrow devices are listed.
>
> Filled in is the network **Home Assistant** is in. If your inverters are in another one, such as a second router's, a guest or device network or the far end of a VPN, type that range instead.
>
> A `/24` (254 addresses) takes one to two minutes. Much larger ranges are refused.

> **DE** Home Assistant probiert jede Adresse in diesem Bereich aus und fragt jedes Gerät, das antwortet, was es ist. Aufgelistet werden nur Sungrow-Geräte.
>
> Eingetragen ist das Netzwerk, in dem **Home Assistant** ist. Sind deine Wechselrichter in einem anderen, etwa hinter einem zweiten Router, in einem Gäste- oder Gerätenetz oder am anderen Ende eines VPN, gib stattdessen dessen Bereich ein.
>
> Ein `/24` (254 Adressen) dauert ein bis zwei Minuten. Deutlich größere Bereiche werden abgelehnt.

### `config.step.search.data.network`

> **EN** Network range

> **DE** Netzwerkbereich

### `config.step.search.data_description.network`

> **EN** The range the inverter is in, for example 192.168.178.0/24 (FRITZ!Box) or 192.168.1.0/24. Take the inverter's or the router's address, replace the last number with 0 and add /24.

> **DE** Der Bereich, in dem der Wechselrichter ist, zum Beispiel 192.168.178.0/24 (FRITZ!Box) oder 192.168.1.0/24. Nimm die Adresse des Wechselrichters oder des Routers, ersetze die letzte Zahl durch 0 und hänge /24 an.

### `config.step.reconfigure.title`

> **EN** Change the connection

> **DE** Verbindung ändern

### `config.step.reconfigure.description`

> **EN** This entry reaches its inverter at **{host}:{port}**, device address {unit}. Give the other way to reach the **same** inverter -- its own LAN port after a cable is laid, the WiNet-S dongle, or a new address.
>
> The new connection is checked first: it has to answer with this inverter's serial number. Entity IDs, history and settings stay as they are.{error}

> **DE** Dieser Eintrag erreicht seinen Wechselrichter unter **{host}:{port}**, Geräteadresse {unit}. Gib den anderen Weg zum **selben** Wechselrichter an – seinen eigenen LAN-Port nach dem Verlegen eines Kabels, den WiNet-S-Dongle oder eine neue Adresse.
>
> Die neue Verbindung wird zuerst geprüft: Sie muss mit der Seriennummer dieses Wechselrichters antworten. Entitäts-IDs, Verlauf und Einstellungen bleiben, wie sie sind.{error}

### `config.step.reconfigure.data_description.port`

> **EN** 502 unless somebody changed it. A Sungrow Logger uses 503.

> **DE** 502, sofern es niemand geändert hat. Ein Sungrow Logger verwendet 503.

### `config.step.move.title`

> **EN** Use the new connection?

> **DE** Neue Verbindung verwenden?

### `config.step.move.description`

> **EN** This inverter is already set up as **{title}**, reached at **{old_host}:{old_port}**, device address {old_unit}. It also answers at **{new_host}:{new_port}**, device address {new_unit}.
>
> **Submit** switches the entry to **{new_host}:{new_port}** and reloads it. Its entity IDs, their history and its settings stay as they are; the battery and wallbox are looked for again on the new connection. Your answer about how the diagnosis reaches the inverter is cleared, because it described the old connection.
>
> To keep the current connection, close this dialog.

> **DE** Dieser Wechselrichter ist bereits als **{title}** eingerichtet und wird unter **{old_host}:{old_port}**, Geräteadresse {old_unit} erreicht. Er antwortet auch unter **{new_host}:{new_port}**, Geräteadresse {new_unit}.
>
> **OK** stellt den Eintrag auf **{new_host}:{new_port}** um und lädt ihn neu. Seine Entitäts-IDs, deren Verlauf und seine Einstellungen bleiben, wie sie sind; Batterie und Wallbox werden an der neuen Verbindung erneut gesucht. Deine Antwort darauf, wie die Diagnose den Wechselrichter erreicht, wird gelöscht, weil sie die alte Verbindung beschrieb.
>
> Um die aktuelle Verbindung zu behalten, schließe diesen Dialog.

### `config.step.discovery_confirm.title`

> **EN** Sungrow device found

> **DE** Sungrow-Gerät gefunden

### `config.step.discovery_confirm.description`

> **EN** A **{model}** announced itself on your network at **{host}**, through {via}.
>
> Setting it up first asks the device over Modbus what it is: the announcement is only a hint. If the YAML package or another integration is still polling it, stop that first.

> **DE** Ein **{model}** hat sich in deinem Netzwerk unter **{host}** angekündigt, über {via}.
>
> Beim Einrichten wird das Gerät zuerst über Modbus gefragt, was es ist: Die Ankündigung ist nur ein Hinweis. Fragt das YAML-Paket oder eine andere Integration es noch ab, beende das zuerst.

### `config.step.offered_confirm.title`

> **EN** Found by your search

> **DE** Von deiner Suche gefunden

### `config.step.offered_confirm.description`

> **EN** Your search found this device too:
>
> **{label}**
>
> It is read only once you go on. If the YAML package or another integration is still polling it, stop that first.

> **DE** Deine Suche hat auch dieses Gerät gefunden:
>
> **{label}**
>
> Es wird erst ausgelesen, wenn du fortfährst. Fragt das YAML-Paket oder eine andere Integration es noch ab, beende das zuerst.

### `config.step.wallbox_beside_ihomemanager.title`

> **EN** An iHomeManager may use this wallbox too

> **DE** Vielleicht nutzt auch ein iHomeManager diese Wallbox

### `config.step.wallbox_beside_ihomemanager.description`

> **EN** **{manager}** reports a charger, so it probably controls the **{model}**. With an entry of its own here, Home Assistant keeps a connection to the wallbox open as well. In one house the iHomeManager then no longer regulated the charging power properly, until that entry was disabled. We don't know yet whether this happens everywhere.
>
> The iHomeManager's own entry already shows the charger's status and power. Go on only if you want the wallbox's other readings, and disable the entry again if charging no longer works as it should.

> **DE** **{manager}** meldet ein Ladegerät und steuert daher wahrscheinlich die **{model}**. Mit einem eigenen Eintrag hier hält auch Home Assistant eine Verbindung zur Wallbox offen. In einem Haus hat der iHomeManager die Ladeleistung dann nicht mehr richtig geregelt, bis dieser Eintrag deaktiviert war. Ob das überall so ist, wissen wir noch nicht.
>
> Der Eintrag des iHomeManagers zeigt Status und Leistung des Ladegeräts schon an. Fahre nur fort, wenn du die übrigen Werte der Wallbox möchtest, und deaktiviere den Eintrag wieder, wenn das Laden nicht mehr funktioniert, wie es soll.

### `config.step.dhcp_confirm.title`

> **EN** Sungrow device found

> **DE** Sungrow-Gerät gefunden

### `config.step.dhcp_confirm.description`

> **EN** A device with Sungrow's network address prefix asked your router for an address: **{host}**. An inverter's own LAN port and a WiNet-S look like this.
>
> Setting it up first asks the device over Modbus what it is: the sighting is only a hint. If the YAML package or another integration is still polling it, stop that first.

> **DE** Ein Gerät mit Sungrows Netzwerk-Adresspräfix hat deinen Router nach einer Adresse gefragt: **{host}**. So sehen der eigene LAN-Anschluss eines Wechselrichters und ein WiNet-S aus.
>
> Beim Einrichten wird das Gerät zuerst über Modbus gefragt, was es ist: Die Sichtung ist nur ein Hinweis. Fragt das YAML-Paket oder eine andere Integration es noch ab, beende das zuerst.

### `config.step.reconfigure_unit_247.title`

> **EN** Change the connection

> **DE** Verbindung ändern

### `config.step.reconfigure_unit_247.description`

> **EN** **{title}** is read at **{host}**, port **{port}**. Give the **same** device's new address or port.
>
> The device reports no serial number, so only its kind is checked there, not that it is the same one. Entity IDs, history and settings stay as they are.

> **DE** **{title}** wird unter **{host}**, Port **{port}** gelesen. Gib die neue Adresse oder den neuen Port **desselben** Geräts an.
>
> Das Gerät meldet keine Seriennummer, daher wird dort nur seine Art geprüft, nicht, ob es dasselbe ist. Entitäts-IDs, Verlauf und Einstellungen bleiben, wie sie sind.

### `config.step.reconfigure_unit_247.data_description.port`

> **EN** An iHomeManager answers on 502, 503 or 504; a Sungrow Logger on 502 to 505, or on 516.

> **DE** Ein iHomeManager antwortet auf 502, 503 oder 504, ein Sungrow Logger auf 502 bis 505 oder auf 516.

### `config.step.reconfigure_wallbox.title`

> **EN** Change the wallbox's address

> **DE** Adresse der Wallbox ändern

### `config.step.reconfigure_wallbox.description`

> **EN** **{title}** is read at **{host}**. Give another address of the **same** wallbox, such as its LAN address instead of its WLAN one; its serial number is checked there.
>
> The entry then stays at the address you give, even if the wallbox announces another one. Entity IDs, history and settings stay as they are.

> **DE** **{title}** wird unter **{host}** gelesen. Gib eine andere Adresse **derselben** Wallbox an, etwa ihre LAN- statt ihrer WLAN-Adresse; ihre Seriennummer wird dort geprüft.
>
> Der Eintrag bleibt dann bei der Adresse, die du angibst, auch wenn die Wallbox eine andere ankündigt. Entitäts-IDs, Verlauf und Einstellungen bleiben, wie sie sind.

### `config.step.reconfigure_wallbox.data_description.host`

> **EN** As your router lists it. Reserve it in the router first.

> **DE** So, wie dein Router sie anzeigt. Reserviere sie zuerst im Router.

### `config.step.search_not_detected.title`

> **EN** Search my network

> **DE** Mein Netzwerk durchsuchen

### `config.step.search_not_detected.description`

> **EN** Home Assistant tries every address in this range and asks whatever answers what it is. Only Sungrow devices are listed.
>
> **Home Assistant cannot tell which network to search**: it runs in a container that sees only its own virtual network. The inverter can still be reached; type the range it is in.
>
> A `/24` (254 addresses) takes one to two minutes. Much larger ranges are refused.

> **DE** Home Assistant probiert jede Adresse in diesem Bereich aus und fragt jedes Gerät, das antwortet, was es ist. Aufgelistet werden nur Sungrow-Geräte.
>
> **Home Assistant kann nicht erkennen, welches Netzwerk zu durchsuchen ist**: Es läuft in einem Container, der nur sein eigenes virtuelles Netzwerk sieht. Der Wechselrichter ist trotzdem erreichbar; gib den Bereich ein, in dem er ist.
>
> Ein `/24` (254 Adressen) dauert ein bis zwei Minuten. Deutlich größere Bereiche werden abgelehnt.

### `config.step.search_tried.title`

> **EN** Search my network

> **DE** Mein Netzwerk durchsuchen

### `config.step.search_tried.description`

> **EN** Home Assistant tries every address in this range and asks whatever answers what it is. Only Sungrow devices are listed.
>
> Searched already, without finding a Sungrow device: **{tried}**. Type the range your inverter is in.
>
> A `/24` (254 addresses) takes one to two minutes. Much larger ranges are refused.

> **DE** Home Assistant probiert jede Adresse in diesem Bereich aus und fragt jedes Gerät, das antwortet, was es ist. Aufgelistet werden nur Sungrow-Geräte.
>
> Schon durchsucht, ohne ein Sungrow-Gerät zu finden: **{tried}**. Gib den Bereich ein, in dem dein Wechselrichter ist.
>
> Ein `/24` (254 Adressen) dauert ein bis zwei Minuten. Deutlich größere Bereiche werden abgelehnt.

### `config.progress.searching`

> **EN** Searching {network}.
>
> Ports 502, 503, 504, 505 and 516 are all tried, so you do not have to know which one your equipment uses. This can take several minutes, depending on how many devices (Sungrow and others) have to be tested.

> **DE** {network} wird durchsucht.
>
> Die Ports 502, 503, 504, 505 und 516 werden alle versucht, du musst also nicht wissen, welchen deine Geräte verwenden. Das kann einige Minuten dauern, je nachdem, wie viele Geräte (Sungrow und andere) geprüft werden müssen.

### `config.progress.searching_checked`

> **EN** Searching {network}.
>
> Checked {settled} of {total} addresses; {answered} answered so far.
>
> Ports 502, 503, 504, 505 and 516 are all tried, so you do not have to know which one your equipment uses. This can take several minutes, depending on how many devices (Sungrow and others) have to be tested.

> **DE** {network} wird durchsucht.
>
> {settled} von {total} Adressen geprüft; bisher haben {answered} geantwortet.
>
> Die Ports 502, 503, 504, 505 und 516 werden alle versucht, du musst also nicht wissen, welchen deine Geräte verwenden. Das kann einige Minuten dauern, je nachdem, wie viele Geräte (Sungrow und andere) geprüft werden müssen.

### `config.progress.searching_retry`

> **EN** Searching {network}.
>
> Nothing answered. Trying again more slowly, because a busy moment can make a sweep miss a device that is there.
>
> Ports 502, 503, 504, 505 and 516 are all tried, so you do not have to know which one your equipment uses. This can take several minutes, depending on how many devices (Sungrow and others) have to be tested.

> **DE** {network} wird durchsucht.
>
> Nichts hat geantwortet. Es wird langsamer noch einmal versucht, weil ein Gerät, das da ist, in einem geschäftigen Moment beim Durchsuchen übersehen werden kann.
>
> Die Ports 502, 503, 504, 505 und 516 werden alle versucht, du musst also nicht wissen, welchen deine Geräte verwenden. Das kann einige Minuten dauern, je nachdem, wie viele Geräte (Sungrow und andere) geprüft werden müssen.

### `config.progress.searching_asking`

> **EN** Searching {network}.
>
> Testing {host} for Sungrow devices ({index} of {of}). Open ports there: {ports}.
>
> Ports 502, 503, 504, 505 and 516 are all tried, so you do not have to know which one your equipment uses. This can take several minutes, depending on how many devices (Sungrow and others) have to be tested.

> **DE** {network} wird durchsucht.
>
> {host} wird auf Sungrow-Geräte geprüft ({index} von {of}). Offene Ports dort: {ports}.
>
> Die Ports 502, 503, 504, 505 und 516 werden alle versucht, du musst also nicht wissen, welchen deine Geräte verwenden. Das kann einige Minuten dauern, je nachdem, wie viele Geräte (Sungrow und andere) geprüft werden müssen.

### `config.create_entry.default`

> **EN** **This inverter is set up.** Its entities are on its device page.
>
> - **Dashboard**: **Settings → Dashboards → Add dashboard**, then *Sungrow Modbus* under *Community dashboards* ([guide]({dashboard_url})).
> - **Energy dashboard**: several sensors have names that look right and are not; [the guide]({energy_dashboard_url}) says which to pick.
> - **Help this project**: a reading from your inverter improves the support for it. It takes a few minutes and changes nothing. Answer the questions under **Configure** first, then press **Diagnosis: start** on the device page. When a notification says it is done, send the file from **Download diagnostics** in [a diagnosis issue]({diagnosis_issue_url}). Your serial number is replaced in it.

> **DE** **Dieser Wechselrichter ist eingerichtet.** Seine Entitäten sind auf seiner Geräteseite.
>
> - **Dashboard**: **Einstellungen → Dashboards → Dashboard hinzufügen**, dann *Sungrow Modbus* unter *Community-Dashboards* ([Anleitung]({dashboard_url})).
> - **Energie-Dashboard**: Mehrere Sensoren haben Namen, die richtig aussehen und es nicht sind; [die Anleitung]({energy_dashboard_url}) sagt, welche du brauchst.
> - **Hilf diesem Projekt**: Eine Messung von deinem Wechselrichter verbessert seine Unterstützung. Sie dauert ein paar Minuten und ändert nichts. Beantworte zuerst die Fragen unter **Konfigurieren**, dann drücke **Diagnose: starten** auf der Geräteseite. Sobald eine Benachrichtigung meldet, dass sie fertig ist, schicke die Datei aus **Diagnosedaten herunterladen** in [einem Diagnose-Issue]({diagnosis_issue_url}). Deine Seriennummer ist darin ersetzt.

### `config.create_entry.waiting`

> **EN** **Still to be added: {names}.** Close this window and press **Add** on their cards under *Discovered*.
>
> **This inverter is set up.** Its entities are on its device page.
>
> - **Dashboard**: **Settings → Dashboards → Add dashboard**, then *Sungrow Modbus* under *Community dashboards* ([guide]({dashboard_url})).
> - **Energy dashboard**: several sensors have names that look right and are not; [the guide]({energy_dashboard_url}) says which to pick.
> - **Help this project**: a reading from your inverter improves the support for it. It takes a few minutes and changes nothing. Answer the questions under **Configure** first, then press **Diagnosis: start** on the device page. When a notification says it is done, send the file from **Download diagnostics** in [a diagnosis issue]({diagnosis_issue_url}). Your serial number is replaced in it.

> **DE** **Noch hinzuzufügen: {names}.** Schließe dieses Fenster und drücke **Hinzufügen** auf ihren Karten unter *Entdeckt*.
>
> **Dieser Wechselrichter ist eingerichtet.** Seine Entitäten sind auf seiner Geräteseite.
>
> - **Dashboard**: **Einstellungen → Dashboards → Dashboard hinzufügen**, dann *Sungrow Modbus* unter *Community-Dashboards* ([Anleitung]({dashboard_url})).
> - **Energie-Dashboard**: Mehrere Sensoren haben Namen, die richtig aussehen und es nicht sind; [die Anleitung]({energy_dashboard_url}) sagt, welche du brauchst.
> - **Hilf diesem Projekt**: Eine Messung von deinem Wechselrichter verbessert seine Unterstützung. Sie dauert ein paar Minuten und ändert nichts. Beantworte zuerst die Fragen unter **Konfigurieren**, dann drücke **Diagnose: starten** auf der Geräteseite. Sobald eine Benachrichtigung meldet, dass sie fertig ist, schicke die Datei aus **Diagnosedaten herunterladen** in [einem Diagnose-Issue]({diagnosis_issue_url}). Deine Seriennummer ist darin ersetzt.


## Device names (1)

### `device.site.name`

> **EN** Site

> **DE** Anlage


## Select states (108)

### `entity.select.battery_forced_charge_discharge.state.stop`

> **EN** Stop

> **DE** Stopp

### `entity.select.battery_forced_charge_discharge.state.charge`

> **EN** Forced charge

> **DE** Zwangsladung

### `entity.select.battery_forced_charge_discharge.state.discharge`

> **EN** Forced discharge

> **DE** Zwangsentladung

### `entity.select.diagnosis_mode.state.read_only`

> **EN** Read-only

> **DE** Nur lesend

### `entity.select.diagnosis_mode.state.extended`

> **EN** Extended test

> **DE** Erweiterter Test

### `entity.select.ems_mode.state.self_consumption`

> **EN** Self-consumption

> **DE** Eigenverbrauch

### `entity.select.ems_mode.state.forced`

> **EN** Forced (compulsory)

> **DE** Zwangsbetrieb

### `entity.select.ems_mode.state.external_ems`

> **EN** External EMS

> **DE** Externes EMS

### `entity.select.ems_mode.state.vpp`

> **EN** VPP

> **DE** VPP

### `entity.select.ev_charger_mode.state.fast`

> **EN** Fast charge

> **DE** Schnellladen

### `entity.select.ev_charger_mode.state.pv_surplus`

> **EN** PV surplus

> **DE** PV-Überschuss

### `entity.select.ev_charger_mode.state.user_defined`

> **EN** User defined

> **DE** Benutzerdefiniert

### `entity.select.forced_charging_days.state.weekdays`

> **EN** Weekdays

> **DE** Werktage

### `entity.select.forced_charging_days.state.every_day`

> **EN** Every day

> **DE** Jeden Tag

### `entity.select.load_adjustment_mode.state.timing`

> **EN** Timing

> **DE** Zeitsteuerung

### `entity.select.load_adjustment_mode.state.on_off`

> **EN** On/off

> **DE** Ein/Aus

### `entity.select.load_adjustment_mode.state.power_optimised`

> **EN** Power optimised

> **DE** Leistungsoptimiert

### `entity.select.load_adjustment_mode.state.disabled`

> **EN** Disabled

> **DE** Deaktiviert

### `entity.sensor.connection.state.direct`

> **EN** Direct, no dongle

> **DE** Direkt, ohne Dongle

### `entity.sensor.connection.state.winet`

> **EN** Via WiNet-S

> **DE** Über WiNet-S

### `entity.sensor.connection.state.module`

> **EN** Via a communication module

> **DE** Über ein Kommunikationsmodul

### `entity.sensor.diagnosis_what_follows.state.repeats`

> **EN** Another run follows while checks are open

> **DE** Ein weiterer Lauf folgt, solange Prüfungen offen sind

### `entity.sensor.diagnosis_what_follows.state.last_run`

> **EN** This is the last run, nothing follows

> **DE** Das ist der letzte Lauf, danach folgt nichts

### `entity.sensor.diagnosis_what_follows.state.waiting`

> **EN** Waiting, the next run starts by itself

> **DE** Wartet, der nächste Lauf startet von selbst

### `entity.sensor.diagnosis_what_follows.state.watching`

> **EN** No more runs, only watching the readings

> **DE** Keine weiteren Läufe, nur die Messwerte werden beobachtet

### `entity.sensor.diagnosis_what_follows.state.nothing`

> **EN** Nothing is running

> **DE** Es läuft nichts

### `entity.sensor.energybridge_switch_status.state.open`

> **EN** Open

> **DE** Offen

### `entity.sensor.energybridge_switch_status.state.closed`

> **EN** Closed

> **DE** Geschlossen

### `entity.sensor.ihm_charge_command.state.charge`

> **EN** Charge

> **DE** Laden

### `entity.sensor.ihm_charge_command.state.discharge`

> **EN** Discharge

> **DE** Entladen

### `entity.sensor.ihm_charge_command.state.stop`

> **EN** Stop

> **DE** Stopp

### `entity.sensor.ihm_charger_enabled.state.on`

> **EN** On

> **DE** An

### `entity.sensor.ihm_charger_enabled.state.off`

> **EN** Off

> **DE** Aus

### `entity.sensor.ihm_charger_status.state.idle`

> **EN** Idle

> **DE** Frei

### `entity.sensor.ihm_charger_status.state.standby`

> **EN** Standby

> **DE** Bereit

### `entity.sensor.ihm_charger_status.state.charging`

> **EN** Charging

> **DE** Lädt

### `entity.sensor.ihm_charger_status.state.charging_completed`

> **EN** Charging completed

> **DE** Laden abgeschlossen

### `entity.sensor.ihm_ems_mode.state.ai`

> **EN** AI

> **DE** KI

### `entity.sensor.ihm_ems_mode.state.self_consumption`

> **EN** Self-consumption

> **DE** Eigenverbrauch

### `entity.sensor.ihm_ems_mode.state.time_plan`

> **EN** Time plan

> **DE** Zeitplan

### `entity.sensor.ihm_ems_mode.state.vpp`

> **EN** VPP

> **DE** Virtuelles Kraftwerk

### `entity.sensor.ihm_ems_mode.state.compulsory`

> **EN** Compulsory

> **DE** Zwangsmodus

### `entity.sensor.ihm_feed_in_limitation.state.on`

> **EN** On

> **DE** An

### `entity.sensor.ihm_feed_in_limitation.state.off`

> **EN** Off

> **DE** Aus

### `entity.sensor.ihm_grid_draw_permitted.state.on`

> **EN** On

> **DE** An

### `entity.sensor.ihm_grid_draw_permitted.state.off`

> **EN** Off

> **DE** Aus

### `entity.sensor.micro_operating_state.state.running`

> **EN** Running

> **DE** Läuft

### `entity.sensor.micro_operating_state.state.running_power_limited`

> **EN** Running, power limited

> **DE** Läuft, Leistung begrenzt

### `entity.sensor.micro_operating_state.state.stopped`

> **EN** Stopped

> **DE** Gestoppt

### `entity.sensor.micro_operating_state.state.standby`

> **EN** Standby

> **DE** Standby

### `entity.sensor.micro_operating_state.state.starting`

> **EN** Starting

> **DE** Startet

### `entity.sensor.micro_power_limitation.state.off`

> **EN** Off

> **DE** Aus

### `entity.sensor.micro_power_limitation.state.on`

> **EN** On

> **DE** An

### `entity.sensor.sg_power_limitation.state.on`

> **EN** On

> **DE** An

### `entity.sensor.sg_power_limitation.state.off`

> **EN** Off

> **DE** Aus

### `entity.sensor.sg_work_state.state.run`

> **EN** Run

> **DE** Normalbetrieb

### `entity.sensor.sg_work_state.state.stop`

> **EN** Stop

> **DE** Gestoppt

### `entity.sensor.sg_work_state.state.key_stop`

> **EN** Key stop

> **DE** Per Taste gestoppt

### `entity.sensor.sg_work_state.state.emergency_stop`

> **EN** Emergency stop

> **DE** Not-Aus

### `entity.sensor.sg_work_state.state.standby`

> **EN** Standby

> **DE** Standby

### `entity.sensor.sg_work_state.state.initial_standby`

> **EN** Initial standby

> **DE** Standby vor dem Start

### `entity.sensor.sg_work_state.state.starting`

> **EN** Starting

> **DE** Startet

### `entity.sensor.sg_work_state.state.alarm_run`

> **EN** Alarm run

> **DE** Betrieb mit Warnung

### `entity.sensor.sg_work_state.state.derating_run`

> **EN** Derating run

> **DE** Betrieb mit gedrosselter Leistung

### `entity.sensor.sg_work_state.state.dispatch_run`

> **EN** Dispatch run

> **DE** Betrieb nach Fernvorgabe

### `entity.sensor.sg_work_state.state.fault`

> **EN** Fault

> **DE** Störung

### `entity.sensor.sg_work_state.state.communicate_fault`

> **EN** Communicate fault

> **DE** Kommunikationsstörung

### `entity.sensor.sg_work_state.state.uninitialized`

> **EN** Uninitialized

> **DE** Nicht initialisiert

### `entity.sensor.sungrow_inverter_state.state.running`

> **EN** Running

> **DE** Normalbetrieb

### `entity.sensor.sungrow_inverter_state.state.stop`

> **EN** Stop

> **DE** Gestoppt

### `entity.sensor.sungrow_inverter_state.state.key_stop`

> **EN** Key stop

> **DE** Per Taste gestoppt

### `entity.sensor.sungrow_inverter_state.state.emergency_stop`

> **EN** Emergency Stop

> **DE** Not-Aus

### `entity.sensor.sungrow_inverter_state.state.standby`

> **EN** Standby

> **DE** Standby

### `entity.sensor.sungrow_inverter_state.state.initial_standby`

> **EN** Initial standby

> **DE** Standby vor dem Start

### `entity.sensor.sungrow_inverter_state.state.microgrid_operation`

> **EN** Microgrid Operation

> **DE** Microgrid-Betrieb

### `entity.sensor.sungrow_inverter_state.state.starting`

> **EN** Starting

> **DE** Startet

### `entity.sensor.sungrow_inverter_state.state.off_grid_charge`

> **EN** Off-grid Charge

> **DE** Laden im Inselbetrieb

### `entity.sensor.sungrow_inverter_state.state.derating_running`

> **EN** Derating Running

> **DE** Betrieb mit gedrosselter Leistung

### `entity.sensor.sungrow_inverter_state.state.fault`

> **EN** Fault

> **DE** Störung

### `entity.sensor.sungrow_inverter_state.state.update_failed`

> **EN** Update Failed

> **DE** Update fehlgeschlagen

### `entity.sensor.sungrow_inverter_state.state.running_in_maintain_mode`

> **EN** Running in maintain mode

> **DE** Wartungsbetrieb

### `entity.sensor.sungrow_inverter_state.state.running_in_compulsory_forced_mode`

> **EN** Running in compulsory (forced) mode

> **DE** Zwangsbetrieb

### `entity.sensor.sungrow_inverter_state.state.running_off_grid`

> **EN** Running (off-grid)

> **DE** Inselbetrieb

### `entity.sensor.sungrow_inverter_state.state.uninitialized`

> **EN** Uninitialized

> **DE** Nicht initialisiert

### `entity.sensor.sungrow_inverter_state.state.afci_self_test_shutdown`

> **EN** AFCI self-test shutdown

> **DE** Abschaltung durch AFCI-Selbsttest

### `entity.sensor.sungrow_inverter_state.state.intelligent_station_building_status`

> **EN** Intelligent Station Building Status

> **DE** Intelligente Anlagenerstellung

### `entity.sensor.sungrow_inverter_state.state.safe_mode`

> **EN** Safe Mode

> **DE** Sicherer Modus

### `entity.sensor.sungrow_inverter_state.state.open_loop`

> **EN** Open loop

> **DE** Offener Regelkreis

### `entity.sensor.sungrow_inverter_state.state.communicate_fault`

> **EN** Communicate fault

> **DE** Kommunikationsstörung

### `entity.sensor.sungrow_inverter_state.state.restarting`

> **EN** Restarting

> **DE** Startet neu

### `entity.sensor.sungrow_inverter_state.state.running_in_external_ems_mode`

> **EN** Running in External EMS mode

> **DE** Betrieb mit externem EMS

### `entity.sensor.sungrow_inverter_state.state.emergency_charging_operation`

> **EN** Emergency Charging Operation

> **DE** Notladebetrieb

### `entity.sensor.sungrow_inverter_state.state.dispatch_running`

> **EN** Dispatch Running

> **DE** Betrieb nach Fernvorgabe

### `entity.sensor.sungrow_inverter_state.state.warn_running`

> **EN** Warn Running

> **DE** Betrieb mit Warnung

### `entity.sensor.wallbox_charging_status.state.idle`

> **EN** Idle

> **DE** Frei

### `entity.sensor.wallbox_charging_status.state.standby`

> **EN** Standby

> **DE** Bereit

### `entity.sensor.wallbox_charging_status.state.charging`

> **EN** Charging

> **DE** Lädt

### `entity.sensor.wallbox_charging_status.state.suspended_by_the_charge_point`

> **EN** Suspended by the charge point

> **DE** Von der Wallbox pausiert

### `entity.sensor.wallbox_charging_status.state.suspended_by_the_vehicle`

> **EN** Suspended by the vehicle

> **DE** Vom Auto pausiert

### `entity.sensor.wallbox_charging_status.state.completed`

> **EN** Completed

> **DE** Abgeschlossen

### `entity.sensor.wallbox_charging_status.state.reserved`

> **EN** Reserved

> **DE** Reserviert

### `entity.sensor.wallbox_charging_status.state.disabled`

> **EN** Disabled

> **DE** Deaktiviert

### `entity.sensor.wallbox_charging_status.state.fault`

> **EN** Fault

> **DE** Störung

### `entity.sensor.wallbox_phase_mode.state.three_phase`

> **EN** Three phase

> **DE** Dreiphasig

### `entity.sensor.wallbox_phase_mode.state.single_phase`

> **EN** Single phase

> **DE** Einphasig

### `entity.sensor.wallbox_start_mode.state.stopped`

> **EN** Stopped

> **DE** Gestoppt

### `entity.sensor.wallbox_start_mode.state.start_with_ems`

> **EN** Start with EMS

> **DE** Start durch EMS

### `entity.sensor.wallbox_start_mode.state.start_by_swiping`

> **EN** Start by swiping

> **DE** Start mit Karte


## Selector options (210)

### `selector.meter_channel_2.options.not_set`

> **EN** Not set

> **DE** Nicht festgelegt

### `selector.meter_channel_2.options.generator`

> **EN** Another inverter

> **DE** Ein anderer Wechselrichter

### `selector.meter_channel_2.options.load`

> **EN** A load in the house

> **DE** Ein Verbraucher im Haus

### `selector.meter_channel_2.options.member`

> **EN** An inverter picked above

> **DE** Ein oben ausgewählter Wechselrichter

### `selector.entity_ids.options.move`

> **EN** Move to new IDs, with their history (recommended)

> **DE** Auf neue IDs umziehen, mit Verlauf (empfohlen)

### `selector.entity_ids.options.migrate`

> **EN** Keep the old IDs, with their history

> **DE** Die alten IDs behalten, mit Verlauf

### `selector.entity_ids.options.new`

> **EN** Start fresh, leaving the old history behind

> **DE** Neu beginnen, ohne den alten Verlauf

### `selector.audience.options.admins`

> **EN** Administrators only

> **DE** Nur Administratoren

### `selector.audience.options.users`

> **EN** Any user who can control this device

> **DE** Jeder Benutzer, der dieses Gerät steuern darf

### `selector.diagnosis_transport.options.direct_lan`

> **EN** A cable straight into the inverter's own LAN port

> **DE** Ein Kabel direkt am eigenen LAN-Port des Wechselrichters

### `selector.diagnosis_transport.options.winet_lan`

> **EN** A WiNet-S or WiNet-S2 dongle, on its Ethernet socket

> **DE** Ein WiNet-S- oder WiNet-S2-Dongle an seiner Ethernet-Buchse

### `selector.diagnosis_transport.options.winet_wlan`

> **EN** A WiNet-S or WiNet-S2 dongle, over WiFi

> **DE** Ein WiNet-S- oder WiNet-S2-Dongle über WLAN

### `selector.diagnosis_transport.options.winet`

> **EN** A WiNet-S or WiNet-S2 dongle, but I am not sure which medium

> **DE** Ein WiNet-S- oder WiNet-S2-Dongle, aber ich bin nicht sicher, über welches Medium

### `selector.diagnosis_transport.options.logger`

> **EN** A Logger1000 or Logger3000

> **DE** Ein Logger1000 oder Logger3000

### `selector.diagnosis_transport.options.rs485`

> **EN** The inverter's RS485 port, through a Modbus gateway or server

> **DE** Der RS485-Anschluss des Wechselrichters, über ein Modbus-Gateway oder einen Modbus-Server

### `selector.diagnosis_transport.options.unsure`

> **EN** Not sure

> **DE** Nicht sicher

### `selector.diagnosis_proxy.options.yes`

> **EN** Yes — modbus-proxy, evcc's proxy, or a Home Assistant add-on

> **DE** Ja – modbus-proxy, der Proxy von evcc oder ein Home-Assistant-Add-on

### `selector.diagnosis_proxy.options.no`

> **EN** No, this talks straight to the inverter

> **DE** Nein, er spricht direkt mit dem Wechselrichter

### `selector.diagnosis_proxy.options.unknown`

> **EN** I do not know what that is

> **DE** Ich weiß nicht, was das ist

### `selector.diagnosis_other_inverter.options.yes`

> **EN** Yes — there is another inverter that is not a Sungrow

> **DE** Ja – es gibt einen weiteren Wechselrichter, der kein Sungrow ist

### `selector.diagnosis_other_inverter.options.no`

> **EN** No — the Sungrow is the only inverter here

> **DE** Nein – der Sungrow ist hier der einzige Wechselrichter

### `selector.entity_id_style.options.migrate`

> **EN** The YAML package's IDs, such as sensor.total_dc_power

> **DE** Die IDs des YAML-Pakets, etwa sensor.total_dc_power

### `selector.entity_id_style.options.new`

> **EN** Device-scoped IDs, such as sensor.sh10rt_total_pv_input_power

> **DE** Gerätebezogene IDs, etwa sensor.sh10rt_total_pv_input_power

### `selector.flow_text.options.search_same_dongle`

> **EN** Two rows here are one WiNet-S, by its network cable and by its WiFi. Either works the same.

> **DE** Zwei Zeilen hier sind ein und derselbe WiNet-S, über sein Netzwerkkabel und über sein WLAN. Beide funktionieren gleich.

### `selector.flow_text.options.search_wallbox_own_entry`

> **EN** **The wallbox has an address of its own.** Once you add it, it is read there, and the inverter behind the WiNet-S no longer reads it.

> **DE** **Die Wallbox hat eine eigene Adresse.** Sobald sie hinzugefügt ist, wird sie dort gelesen, und der Wechselrichter hinter dem WiNet-S liest sie nicht mehr.

### `selector.flow_text.options.pick_found_one`

> **EN** **One Sungrow device has been found**: {breakdown}.

> **DE** **Ein Sungrow-Gerät wurde gefunden**: {breakdown}.

### `selector.flow_text.options.pick_found_many`

> **EN** **{count} Sungrow devices have been found**: {breakdown}.

> **DE** **{count} Sungrow-Geräte wurden gefunden**: {breakdown}.

### `selector.flow_text.options.pick_addresses`

> **EN** The list has {rows} rows, because some can be reached in more than one way. Rows with the same serial are **one** device: take the first of them, unless you know why not.

> **DE** Die Liste hat {rows} Zeilen, weil manche auf mehr als einem Weg erreichbar sind. Zeilen mit derselben Seriennummer sind **ein** Gerät: Nimm die erste davon, wenn nichts dagegen spricht.

### `selector.flow_text.options.pick_inverter_one`

> **EN** 1 inverter

> **DE** 1 Wechselrichter

### `selector.flow_text.options.pick_inverter_many`

> **EN** {count} inverters

> **DE** {count} Wechselrichter

### `selector.flow_text.options.pick_wallbox_one`

> **EN** 1 wallbox

> **DE** 1 Wallbox

### `selector.flow_text.options.pick_wallbox_many`

> **EN** {count} wallboxes

> **DE** {count} Wallboxen

### `selector.flow_text.options.pick_ihomemanager_one`

> **EN** 1 iHomeManager

> **DE** 1 iHomeManager

### `selector.flow_text.options.pick_ihomemanager_many`

> **EN** {count} iHomeManagers

> **DE** {count} iHomeManager

### `selector.flow_text.options.pick_logger_one`

> **EN** 1 Sungrow Logger

> **DE** 1 Sungrow Logger

### `selector.flow_text.options.pick_logger_many`

> **EN** {count} Sungrow Loggers

> **DE** {count} Sungrow Logger

### `selector.flow_text.options.model_unidentified`

> **EN** an unidentified model

> **DE** ein nicht erkanntes Modell

### `selector.flow_text.options.load_offline`

> **EN** The inverter is not connected, so its load reading cannot be shown.

> **DE** Der Wechselrichter ist nicht verbunden, deshalb lässt sich sein Lastwert nicht anzeigen.

### `selector.flow_text.options.load_none`

> **EN** The inverter has not reported a load figure yet.

> **DE** Der Wechselrichter hat noch keinen Lastwert gemeldet.

### `selector.flow_text.options.load_negative`

> **EN** Right now this inverter reports a house load of {load} W. A negative load is what an unmetered generator looks like: the house appears to be using less than nothing because something is producing that the inverter cannot see.

> **DE** Gerade meldet dieser Wechselrichter einen Hausverbrauch von {load} W. Eine negative Last ist das, wonach ein ungemessener Generator aussieht: Das Haus scheint weniger als nichts zu verbrauchen, weil etwas erzeugt, das der Wechselrichter nicht sieht.

### `selector.flow_text.options.load_positive`

> **EN** Right now this inverter reports a house load of {load} W, which does not include anything it cannot see.

> **DE** Gerade meldet dieser Wechselrichter einen Hausverbrauch von {load} W, und darin ist nichts enthalten, was er nicht sieht.

### `selector.flow_text.options.diagnosis_offline`

> **EN** The inverter is not connected, so nothing has been measured yet.

> **DE** Der Wechselrichter ist nicht verbunden, deshalb wurde noch nichts gemessen.

### `selector.flow_text.options.diagnosis_direct`

> **EN** Already measured, so you do not need to tell us: this is {model}, reached through its own LAN port — register 6100 answers, which no communication module forwards.

> **DE** Schon gemessen, du musst es uns also nicht sagen: Das ist {model}, erreicht über seinen eigenen LAN-Anschluss — Register 6100 antwortet, und das leitet kein Kommunikationsmodul weiter.

### `selector.flow_text.options.diagnosis_dongle`

> **EN** Already measured, so you do not need to tell us: this is {model}, reached through a communication module, so a WiNet-S, WiNet-S2 or Logger is in the path — register 6100 was refused. Whether it is using its Ethernet socket or its WiFi is not determinable over Modbus, and that is the part only you can tell us.

> **DE** Schon gemessen, du musst es uns also nicht sagen: Das ist {model}, erreicht über ein Kommunikationsmodul, also ist ein WiNet-S, WiNet-S2 oder Logger im Weg — Register 6100 wurde abgelehnt. Ob es seine Ethernet-Buchse oder sein WLAN nutzt, ist über Modbus nicht feststellbar, und das ist der Teil, den nur du uns sagen kannst.

### `selector.flow_text.options.diagnosis_unknown`

> **EN** Already measured, so you do not need to tell us: this is {model}, and the route could not be measured — register 6100 neither answered nor was refused, which is what a busy link looks like. A cable answers it and a dongle refuses it, so this one is for you to tell us.

> **DE** Schon gemessen, du musst es uns also nicht sagen: Das ist {model}, und der Weg ließ sich nicht messen — Register 6100 hat weder geantwortet noch abgelehnt, und so sieht eine ausgelastete Verbindung aus. Ein Kabel beantwortet es, ein Dongle lehnt es ab, also ist das eine Frage für dich.

### `selector.flow_text.options.diagnosis_fitted`

> **EN** A communication module is fitted and names itself {module}, which is a different question from which path this endpoint is: a house can have a dongle and a cable at once.

> **DE** Ein Kommunikationsmodul ist eingebaut und nennt sich {module}, und das ist eine andere Frage als die, welcher Weg dieser Endpunkt ist: Ein Haus kann einen Dongle und ein Kabel gleichzeitig haben.

### `selector.flow_text.options.battery_offline`

> **EN** The inverter is not connected, so nothing can be read from it.

> **DE** Der Wechselrichter ist nicht verbunden, deshalb lässt sich nichts von ihm lesen.

### `selector.flow_text.options.battery_none`

> **EN** No battery is connected, so this setting does nothing.

> **DE** Es ist kein Akku angeschlossen, diese Einstellung bewirkt also nichts.

### `selector.flow_text.options.battery_reports_capacity`

> **EN** Your battery reports {capacity} kWh

> **DE** Dein Akku meldet {capacity} kWh

### `selector.flow_text.options.battery_reports`

> **EN** Your battery

> **DE** Dein Akku

### `selector.flow_text.options.battery_sungrow`

> **EN** {reported}, which matches a Sungrow {model}. Its datasheet gives {conservative} W conservatively ({nominal} W nominal), and that is what is used.

> **DE** {reported}, und das passt zu einem Sungrow {model}. Sein Datenblatt nennt vorsichtig {conservative} W ({nominal} W nominal), und das wird verwendet.

### `selector.flow_text.options.battery_stacks`

> **EN** {reported}, which is several Sungrow stacks in parallel. Stacks in parallel add capacity, not current, so no datasheet figure applies: their BMS reports a maximum charge current that works out to about {suggestion} W at the pack's current voltage, and that is what is used.

> **DE** {reported}, und das sind mehrere Sungrow-Stapel parallel. Parallele Stapel addieren die Kapazität, nicht den Strom, also gilt kein Datenblattwert: ihr BMS meldet einen maximalen Ladestrom, der bei der aktuellen Spannung des Akkus etwa {suggestion} W ergibt, und das wird verwendet.

### `selector.flow_text.options.battery_bms`

> **EN** {reported}, which is not a Sungrow SBR or SBH. Its BMS reports a maximum charge current that works out to about {suggestion} W at the pack's current voltage — which reads high at a high state of charge, so treat it as a starting point.

> **DE** {reported}, und das ist kein Sungrow SBR oder SBH. Sein BMS meldet einen maximalen Ladestrom, der bei der aktuellen Spannung des Akkus etwa {suggestion} W ergibt — bei hohem Ladestand ist das zu hoch, nimm es also als Ausgangspunkt.

### `selector.flow_text.options.battery_no_bms`

> **EN** {reported}, and its BMS does not report a maximum charge current, so there is nothing to derive one from. Without a value here the integration falls back to {fallback} W, which is the YAML package's default rather than a recommendation.

> **DE** {reported}, und sein BMS meldet keinen maximalen Ladestrom, es gibt also nichts, woraus sich einer ableiten ließe. Ohne einen Wert hier nimmt die Integration {fallback} W, den Standardwert des YAML-Pakets und keine Empfehlung.

### `selector.flow_text.options.wallbox_left_output_current`

> **EN** Charging current setpoint: {amps} A (holding 21203)

> **DE** Ladestrom-Sollwert: {amps} A (Holding 21203)

### `selector.flow_text.options.wallbox_left_phase_three`

> **EN** Phase setting: three phase (holding 21204)

> **DE** Phaseneinstellung: dreiphasig (Holding 21204)

### `selector.flow_text.options.wallbox_left_phase_single`

> **EN** Phase setting: single phase (holding 21204)

> **DE** Phaseneinstellung: einphasig (Holding 21204)

### `selector.flow_text.options.wallbox_left_enabled`

> **EN** Charger enabled (holding 21211). In the app: the charger's *Systemparameter*, *Ladegerät aktivieren*

> **DE** Ladestation aktiviert (Holding 21211). In der App: *Systemparameter* der Ladestation, *Ladegerät aktivieren*

### `selector.flow_text.options.wallbox_left_disabled`

> **EN** Charger disabled (holding 21211). In the app: the charger's *Systemparameter*, *Ladegerät aktivieren*

> **DE** Ladestation deaktiviert (Holding 21211). In der App: *Systemparameter* der Ladestation, *Ladegerät aktivieren*

### `selector.flow_text.options.wallbox_left_started`

> **EN** Start/stop at start (holding 21212). In the app: *Start* on the charger's page

> **DE** Start/Stopp auf Start (Holding 21212). In der App: *Start* auf der Seite der Ladestation

### `selector.flow_text.options.wallbox_left_stopped`

> **EN** Start/stop at stop (holding 21212). In the app: *Stop* on the charger's page

> **DE** Start/Stopp auf Stopp (Holding 21212). In der App: *Stopp* auf der Seite der Ladestation

### `selector.flow_text.options.wallbox_left_charging_on`

> **EN** Wallbox charge on (the inverter's 33540). In the app: start charging on the charger's page

> **DE** Wallbox laden an (33540 des Wechselrichters). In der App: Laden starten auf der Seite der Ladestation

### `selector.flow_text.options.wallbox_left_charging_off`

> **EN** Wallbox charge off (the inverter's 33540). In the app: stop charging on the charger's page

> **DE** Wallbox laden aus (33540 des Wechselrichters). In der App: Laden stoppen auf der Seite der Ladestation

### `selector.flow_text.options.wallbox_left_mode_fast`

> **EN** Wallbox charge mode: fast charge (the inverter's 33541). In the app: the charging mode

> **DE** Wallbox-Lademodus: Schnellladen (33541 des Wechselrichters). In der App: der Lademodus

### `selector.flow_text.options.wallbox_left_mode_pv_surplus`

> **EN** Wallbox charge mode: PV surplus (the inverter's 33541). In the app: the charging mode

> **DE** Wallbox-Lademodus: PV-Überschuss (33541 des Wechselrichters). In der App: der Lademodus

### `selector.flow_text.options.wallbox_left_mode_quantity_and_time`

> **EN** Wallbox charge mode: quantity and time (the inverter's 33541). In the app: the charging mode

> **DE** Wallbox-Lademodus: Menge und Zeit (33541 des Wechselrichters). In der App: der Lademodus

### `selector.flow_text.options.wallbox_left_mode_user_defined`

> **EN** Wallbox charge mode: user defined (the inverter's 33541). In the app: the charging mode

> **DE** Wallbox-Lademodus: benutzerdefiniert (33541 des Wechselrichters). In der App: der Lademodus

### `selector.flow_text.options.wallbox_left_user_current`

> **EN** Wallbox user-defined current: {amps} A (the inverter's 33545). In the app: the user-defined charging current

> **DE** Wallbox benutzerdefinierter Ladestrom: {amps} A (33545 des Wechselrichters). In der App: der benutzerdefinierte Ladestrom

### `selector.flow_text.options.wallbox_left_register`

> **EN** Register {register}: {word}

> **DE** Register {register}: {word}

### `selector.flow_text.options.pick_none`

> **EN** None of these — let me choose

> **DE** Keins davon — ich wähle selbst

### `selector.flow_text.options.row_serial`

> **EN** serial {serial}

> **DE** Seriennummer {serial}

### `selector.flow_text.options.row_wallbox_at`

> **EN** {model} (wallbox) at {host}

> **DE** {model} (Wallbox) unter {host}

### `selector.flow_text.options.row_unit_247_at`

> **EN** {model} at {host}, port {port}

> **DE** {model} unter {host}, Port {port}

### `selector.flow_text.options.row_diagnosis_only`

> **EN** (diagnosis only)

> **DE** (nur Diagnose)

### `selector.flow_text.options.row_route_direct`

> **EN** own LAN port

> **DE** eigener LAN-Anschluss

### `selector.flow_text.options.row_route_dongle`

> **EN** via WiNet-S or Logger

> **DE** über WiNet-S oder Logger

### `selector.flow_text.options.row_route_unknown`

> **EN** route unknown

> **DE** Weg unbekannt

### `selector.flow_text.options.row_proxy_local`

> **EN** Home Assistant's own address, so a Modbus proxy

> **DE** die eigene Adresse von Home Assistant, also ein Modbus-Proxy

### `selector.flow_text.options.row_proxy_hypervisor`

> **EN** {prefix} is {hypervisor}'s, which issues it to a port it invented, so what answers here is a host relaying: a Modbus proxy

> **DE** {prefix} gehört {hypervisor}, das ihn an einen erfundenen Anschluss vergibt; hier antwortet also ein weiterleitender Rechner: ein Modbus-Proxy

### `selector.flow_text.options.row_proxy_locally_administered`

> **EN** {prefix} is a locally administered prefix -- software invented this address rather than a maker issuing it, so what answers here is a host relaying, not a Sungrow port: a Modbus proxy

> **DE** {prefix} ist ein lokal verwaltetes Präfix -- Software hat diese Adresse erfunden, kein Hersteller hat sie vergeben; hier antwortet also ein weiterleitender Rechner, kein Sungrow-Anschluss: ein Modbus-Proxy

### `selector.flow_text.options.row_foreign_prefix`

> **EN** the hardware at this address is {prefix}, not Sungrow's AC:19:9F, so something here is relaying: a Modbus proxy, or a forwarded port

> **DE** die Hardware unter dieser Adresse ist {prefix}, nicht Sungrows AC:19:9F; hier leitet also etwas weiter: ein Modbus-Proxy oder eine Portweiterleitung

### `selector.flow_text.options.row_same_inverter`

> **EN** same inverter as {other}

> **DE** derselbe Wechselrichter wie {other}

### `selector.flow_text.options.role_slave_measured`

> **EN** slave (device address {address})

> **DE** Slave (Geräteadresse {address})

### `selector.flow_text.options.role_master_beside_slave`

> **EN** master (beside a slave)

> **DE** Master (neben einem Slave)

### `selector.flow_text.options.role_master_has_battery`

> **EN** probably master (has the battery)

> **DE** wahrscheinlich Master (hat die Batterie)

### `selector.flow_text.options.role_slave_no_battery`

> **EN** probably slave (no battery)

> **DE** wahrscheinlich Slave (keine Batterie)

### `selector.flow_text.options.role_address_1`

> **EN** master or on its own

> **DE** Master oder allein

### `selector.flow_text.options.notice_title_started`

> **EN** Diagnosis started: {title}

> **DE** Diagnose gestartet: {title}

### `selector.flow_text.options.notice_title_finished`

> **EN** Diagnosis finished: {title}

> **DE** Diagnose beendet: {title}

### `selector.flow_text.options.notice_title_stopped`

> **EN** Diagnosis stopped: {title}

> **DE** Diagnose gestoppt: {title}

### `selector.flow_text.options.notice_title_unanswered`

> **EN** Diagnosis questions unanswered: {title}

> **DE** Fragen der Diagnose unbeantwortet: {title}

### `selector.flow_text.options.notice_start_read_only`

> **EN** A read-only diagnosis is running. It only reads; nothing on the device changes.

> **DE** Eine rein lesende Diagnose läuft. Sie liest nur, am Gerät ändert sich nichts.

### `selector.flow_text.options.notice_start_extended`

> **EN** An extended test is running: the diagnosis, then one capability test. It writes each setting, reads it back and puts your original value back, checked by reading it again.

> **DE** Ein erweiterter Test läuft: die Diagnose, dann ein Funktionstest. Er schreibt jede Einstellung, liest sie zurück und stellt deinen ursprünglichen Wert wieder her, geprüft durch erneutes Lesen.

### `selector.flow_text.options.notice_start_auto_repeat`

> **EN** The extended test runs in continuous mode: whenever the house can answer a check still missing, a capability test starts, and leaves out what earlier runs established. The next one waits 5 minutes if that settled something, and 30 to 60 if not. Each writes its settings and puts your original values back. **Diagnosis: current step** shows what it waits for; Switch **Diagnosis: mode, continuous** off and the current run is the last; **Diagnosis: stop** ends it at once, and so does a restart.

> **DE** Der erweiterte Test läuft kontinuierlich: Sobald das Haus eine noch fehlende Prüfung beantworten kann, startet ein Funktionstest und lässt aus, was frühere Läufe schon geklärt haben. Der nächste wartet 5 Minuten, wenn das etwas geklärt hat, sonst 30 bis 60. Jeder schreibt seine Einstellungen und stellt deine ursprünglichen Werte wieder her. **Diagnose: aktueller Schritt** zeigt, worauf er wartet; Schalte **Diagnose: Modus, kontinuierlich** aus, und der aktuelle Lauf ist der letzte; **Diagnose: stoppen** beendet ihn sofort, ein Neustart auch.

### `selector.flow_text.options.notice_start_background`

> **EN** It runs in the background: you can leave this page. A notification tells you when it has finished. **Please do not restart Home Assistant meanwhile** — the test would still put everything back, but the run is lost. **Diagnosis: stop** ends a run early; every value it changed is still put back.

> **DE** Das läuft im Hintergrund, du kannst diese Seite verlassen. Eine Benachrichtigung sagt dir, wenn es fertig ist. **Bitte starte Home Assistant währenddessen nicht neu** — der Test würde trotzdem alles zurückstellen, aber der Lauf ist verloren. **Diagnose: stoppen** beendet einen Lauf vorzeitig; jeder geänderte Wert wird trotzdem zurückgestellt.

### `selector.flow_text.options.notice_start_tells`

> **EN** A notification tells you when it has finished.

> **DE** Eine Benachrichtigung sagt dir, wenn sie fertig ist.

### `selector.flow_text.options.notice_title_recording`

> **EN** Diagnosis recording: {title}

> **DE** Diagnose-Aufzeichnung: {title}

### `selector.flow_text.options.notice_recording_stopped`

> **EN** The recording has stopped and is kept. To send it, run **Diagnosis: start** (read-only is enough) or use **Download diagnostics** on the device page: the document carries the whole recording. **Diagnosis: recording, clear** deletes it.

> **DE** Die Aufzeichnung ist gestoppt und bleibt erhalten. Zum Senden **Diagnose: starten** ausführen (nur lesend genügt) oder auf der Geräteseite **Diagnosedaten herunterladen** wählen: Das Dokument enthält die ganze Aufzeichnung. **Diagnose: Aufzeichnung löschen** löscht sie.

### `selector.flow_text.options.notice_recording_full`

> **EN** The recording reached its size limit and has stopped. Nothing was lost. Run **Diagnosis: start** (read-only is enough) or use **Download diagnostics** to hand it over, then **Diagnosis: recording, clear** to start a new one.

> **DE** Die Aufzeichnung hat ihre Größengrenze erreicht und ist gestoppt. Es ging nichts verloren. Mit **Diagnose: starten** (nur lesend genügt) oder **Diagnosedaten herunterladen** übergeben, dann mit **Diagnose: Aufzeichnung löschen** eine neue beginnen.

### `selector.flow_text.options.notice_wallbox_extended`

> **EN** An extended test is running: the diagnosis, then the wallbox capability test. Most checks need a car charging; one that has none to judge is recorded as waiting. Every setting it changes is put back and read again.

> **DE** Ein erweiterter Test läuft: die Diagnose, dann der Funktionstest der Wallbox. Die meisten Prüfungen brauchen ein ladendes Auto; fehlt es, wird die Prüfung als wartend vermerkt. Jede geänderte Einstellung wird zurückgestellt und erneut gelesen.

### `selector.flow_text.options.notice_wallbox_auto_repeat`

> **EN** The wallbox capability test runs in continuous mode: whenever a check still missing can be answered (most need a car charging), a run starts, at most every 15 minutes, and leaves out what earlier runs established. **A charge in progress is interrupted** by some checks. **Diagnosis: current step** shows what it waits for; Switch **Diagnosis: mode, continuous** off and the current run is the last; **Diagnosis: stop** ends it at once, and so does a restart.

> **DE** Der Funktionstest der Wallbox läuft kontinuierlich: Sobald eine noch fehlende Prüfung beantwortet werden kann (die meisten brauchen ein ladendes Auto), startet ein Lauf, höchstens alle 15 Minuten, und lässt aus, was frühere Läufe schon geklärt haben. Einige Prüfungen **unterbrechen einen laufenden Ladevorgang**. **Diagnose: aktueller Schritt** zeigt, worauf er wartet; Schalte **Diagnose: Modus, kontinuierlich** aus, und der aktuelle Lauf ist der letzte; **Diagnose: stoppen** beendet ihn sofort, ein Neustart auch.

### `selector.flow_text.options.notice_wallbox_background`

> **EN** It runs in the background: you can leave this page. **Diagnosis: stop** ends a run early; every value it changed is still put back.

> **DE** Das läuft im Hintergrund, du kannst diese Seite verlassen. **Diagnose: stoppen** beendet einen Lauf vorzeitig; jeder geänderte Wert wird trotzdem zurückgestellt.

### `selector.flow_text.options.left_may_be_stopped`

> **EN** Start/stop: the device may still be stopped

> **DE** Start/Stopp: Das Gerät ist möglicherweise noch gestoppt

### `selector.flow_text.options.summary_wallbox`

> **EN** - **{model}**, read at its own address over TLS.
> - {count} values decoded.
> - Published as `{stand_in}` — a stand-in, not its serial number.

> **DE** - **{model}**, unter ihrer eigenen Adresse über TLS gelesen.
> - {count} Werte dekodiert.
> - Veröffentlicht als `{stand_in}` — ein Platzhalter, nicht die Seriennummer.

### `selector.flow_text.options.summary_micro_inverter`

> **EN** - **{model}**, read raw at unit {unit}: {answered} registers answered.
> - Published as `{stand_in}` — a stand-in, not its serial number.
> - {masked} other text field(s) masked, in case one is a serial number.

> **DE** - **{model}**, roh an Unit {unit} gelesen: {answered} Register haben geantwortet.
> - Veröffentlicht als `{stand_in}` — ein Platzhalter, nicht die Seriennummer.
> - {masked} weitere Textfelder maskiert, falls eines eine Seriennummer ist.

### `selector.flow_text.options.summary_unit_247`

> **EN** - **{name}** at unit 247, port {port}.
> - {count} values decoded.
> - {masked} undocumented text field(s) masked, in case one is a serial number.

> **DE** - **{name}** an Unit 247, Port {port}.
> - {count} Werte dekodiert.
> - {masked} undokumentierte Textfelder maskiert, falls eines eine Seriennummer ist.

### `selector.flow_text.options.summary_probed`

> **EN** - **{probes} registers probed**, {answered} answered with a value.

> **DE** - **{probes} Register abgefragt**, {answered} haben mit einem Wert geantwortet.

### `selector.flow_text.options.summary_reached_direct`

> **EN** - Reached direct to the inverter's LAN port.

> **DE** - Direkt über den LAN-Anschluss des Wechselrichters erreicht.

### `selector.flow_text.options.summary_reached_direct_module_fitted`

> **EN** - Reached direct to the inverter's LAN port, with a communication module fitted as well but not in the path.

> **DE** - Direkt über den LAN-Anschluss des Wechselrichters erreicht; ein Kommunikationsmodul steckt auch, liegt aber nicht auf dem Weg.

### `selector.flow_text.options.summary_reached_module`

> **EN** - Reached through a communication module (WiNet-S, WiNet-S2 or Logger).

> **DE** - Über ein Kommunikationsmodul erreicht (WiNet-S, WiNet-S2 oder Logger).

### `selector.flow_text.options.summary_reached_module_unnamed`

> **EN** - Reached through a communication module (WiNet-S, WiNet-S2 or Logger), which did not name itself.

> **DE** - Über ein Kommunikationsmodul erreicht (WiNet-S, WiNet-S2 oder Logger), das sich nicht zu erkennen gab.

### `selector.flow_text.options.summary_reached_not_determined`

> **EN** - Route not determined: register 6100 got no answer, so the route could not be told.

> **DE** - Weg nicht bestimmt: Register 6100 hat nicht geantwortet, daher ließ sich der Weg nicht erkennen.

### `selector.flow_text.options.summary_reached_unknown`

> **EN** - Reached by an unknown route.

> **DE** - Auf unbekanntem Weg erreicht.

### `selector.flow_text.options.summary_reached_other`

> **EN** - Reached {verdict}.

> **DE** - Erreicht: {verdict}.

### `selector.flow_text.options.summary_stand_in`

> **EN** - Published as `{stand_in}` — a stand-in, not your serial number.

> **DE** - Veröffentlicht als `{stand_in}` — ein Platzhalter, nicht deine Seriennummer.

### `selector.flow_text.options.summary_firmware`

> **EN** - Firmware `{version}`.

> **DE** - Firmware `{version}`.

### `selector.flow_text.options.summary_no_firmware`

> **EN** - No firmware version: the firmware block did not provide one.

> **DE** - Keine Firmwareversion: Der Firmware-Block hat keine geliefert.

### `selector.flow_text.options.summary_no_firmware_identity`

> **EN** - No firmware version: the identity block did not provide one.

> **DE** - Keine Firmwareversion: Der Identitäts-Block hat keine geliefert.

### `selector.flow_text.options.summary_decoded`

> **EN** - {count} register values decoded.

> **DE** - {count} Registerwerte dekodiert.

### `selector.flow_text.options.summary_other_inverter`

> **EN** - A non-Sungrow inverter is also present: {detail}.

> **DE** - Ein Wechselrichter eines anderen Herstellers ist auch vorhanden: {detail}.

### `selector.flow_text.options.summary_other_inverter_unspecified`

> **EN** - A non-Sungrow inverter is also present, of a make not specified.

> **DE** - Ein Wechselrichter eines anderen Herstellers ist auch vorhanden, Marke nicht angegeben.

### `selector.flow_text.options.summary_register_dump`

> **EN** - Raw band sweep included in the document.

> **DE** - Roh-Abtastung der Registerbereiche im Dokument enthalten.

### `selector.flow_text.options.summary_block_reads_all`

> **EN** - Block read test: all {total} of the poll's reads answered.

> **DE** - Blocklesetest: alle {total} Lesevorgänge der Abfrage haben geantwortet.

### `selector.flow_text.options.summary_block_reads_all_intermittent`

> **EN** - Block read test: all {total} of the poll's reads answered, {intermittent} only some of the time.

> **DE** - Blocklesetest: alle {total} Lesevorgänge der Abfrage haben geantwortet, {intermittent} davon nur zeitweise.

### `selector.flow_text.options.summary_block_reads_never`

> **EN** - Block read test: {never} of {total} reads never answered.

> **DE** - Blocklesetest: {never} von {total} Lesevorgängen haben nie geantwortet.

### `selector.flow_text.options.summary_block_reads_never_intermittent`

> **EN** - Block read test: {never} of {total} reads never answered, {intermittent} only some of the time.

> **DE** - Blocklesetest: {never} von {total} Lesevorgängen haben nie geantwortet, {intermittent} nur zeitweise.

### `selector.flow_text.options.summary_battery_pack`

> **EN** - A Sungrow battery answered, and its own registers are in.

> **DE** - Eine Sungrow-Batterie hat geantwortet, ihre eigenen Register sind enthalten.

### `selector.flow_text.options.summary_wallbox_answered`

> **EN** - A wallbox answered, and its registers are in.

> **DE** - Eine Wallbox hat geantwortet, ihre Register sind enthalten.

### `selector.flow_text.options.summary_features`

> **EN** - **Feature sets**

> **DE** - **Funktionsgruppen**

### `selector.flow_text.options.summary_features_confirmed`

> **EN** - confirmed: {names}

> **DE** - bestätigt: {names}

### `selector.flow_text.options.summary_features_wrong_scale`

> **EN** - wrong scale: {names}

> **DE** - falsche Skalierung: {names}

### `selector.flow_text.options.summary_features_write_refused`

> **EN** - write refused: {names}

> **DE** - Schreiben abgelehnt: {names}

### `selector.flow_text.options.summary_features_inconclusive`

> **EN** - inconclusive: {names}

> **DE** - nicht eindeutig: {names}

### `selector.flow_text.options.summary_features_switched_off`

> **EN** - switched off for this run (*Allowed tests* on the Diagnosis tab): {names}

> **DE** - für diesen Lauf ausgeschaltet (*Erlaubte Tests* im Diagnose-Tab): {names}

### `selector.flow_text.options.summary_features_readable`

> **EN** - readable: {names}

> **DE** - lesbar: {names}

### `selector.flow_text.options.summary_features_not_available`

> **EN** - not available: {names}

> **DE** - nicht verfügbar: {names}

### `selector.flow_text.options.summary_features_not_read`

> **EN** - not read: {names}

> **DE** - nicht gelesen: {names}

### `selector.flow_text.options.summary_string_inverter`

> **EN** - **{model}**, read by the string inverter map, measured only on the models diagnosed so far: the raw words are the evidence.

> **DE** - **{model}**, mit der Karte für String-Wechselrichter gelesen, die nur an den bisher diagnostizierten Modellen gemessen ist: Die Rohwörter sind der Beleg.

### `selector.flow_text.options.summary_string_inverter_counts`

> **EN** - {values} values decoded, {answered} raw addresses answered.

> **DE** - {values} Werte dekodiert, {answered} Roh-Adressen haben geantwortet.

### `selector.flow_text.options.summary_feature_forced_charge_discharge`

> **EN** Forced charge and discharge

> **DE** Zwangsladung/-entladung

### `selector.flow_text.options.summary_feature_battery_soc_limits`

> **EN** Battery state-of-charge limits

> **DE** Ladezustand-Grenzen der Batterie

### `selector.flow_text.options.summary_feature_battery_power_limits`

> **EN** Battery power limits

> **DE** Leistungsgrenzen der Batterie

### `selector.flow_text.options.summary_feature_battery_start_power`

> **EN** Battery start thresholds

> **DE** Lade- und Entladestartleistung

### `selector.flow_text.options.summary_feature_export_limit`

> **EN** Feed-in limit

> **DE** Einspeiselimit

### `selector.flow_text.options.summary_feature_feed_in_ratio`

> **EN** Feed-in ratio

> **DE** Einspeiselimit prozentual

### `selector.flow_text.options.summary_feature_pv_cut`

> **EN** Cut PV generation

> **DE** PV-Erzeugung abschalten

### `selector.flow_text.options.summary_feature_global_mpp_scan`

> **EN** Global MPP scan

> **DE** Globaler MPP-Scan

### `selector.flow_text.options.summary_feature_forced_charging_schedule`

> **EN** Forced-charging schedule

> **DE** Zwangsladung Zeitplan

### `selector.flow_text.options.summary_feature_discharge_schedule`

> **EN** Discharge schedules

> **DE** Entladung Zeitpläne

### `selector.flow_text.options.summary_feature_site_import_limit`

> **EN** Site import limit

> **DE** Bezugslimit des Standorts

### `selector.flow_text.options.summary_feature_ems_heartbeat`

> **EN** External EMS heartbeat

> **DE** Heartbeat externes EMS

### `selector.flow_text.options.summary_feature_clock`

> **EN** Inverter clock

> **DE** Uhr des Wechselrichters

### `selector.flow_text.options.summary_feature_forced_startup`

> **EN** Low-SoC standby

> **DE** Standby bei leerem Akku

### `selector.flow_text.options.summary_feature_backup_mode`

> **EN** Backup mode

> **DE** Backup-Modus

### `selector.flow_text.options.summary_feature_load_adjustment`

> **EN** Load control

> **DE** Laststeuerung

### `selector.flow_text.options.summary_feature_start_stop`

> **EN** Stop and start

> **DE** Stoppen und Starten

### `selector.flow_text.options.notice_wallbox_no_leave`

> **EN** The capability test did not run: it writes to the wallbox only once you switch it on in this entry's options (**Configure**).

> **DE** Der Funktionstest lief nicht: Er schreibt erst auf die Wallbox, wenn du ihn in den Optionen dieses Eintrags einschaltest (**Konfigurieren**).

### `selector.flow_text.options.notice_wallbox_running`

> **EN** The diagnosis is running.

> **DE** Die Diagnose läuft.

### `selector.flow_text.options.notice_wallbox_nothing`

> **EN** Nothing will run.

> **DE** Es wird nichts laufen.

### `selector.flow_text.options.notice_wallbox_runs`

> **EN** Capability test: {count} run(s) kept.

> **DE** Funktionstest: {count} Läufe aufbewahrt.

### `selector.flow_text.options.notice_download`

> **EN** Download the document

> **DE** Dokument herunterladen

### `selector.flow_text.options.notice_link`

> **EN** {link} — this link stops working at {time}. After that, press **Diagnosis: start** again for a fresh one.

> **DE** {link} — dieser Link funktioniert bis {time}. Danach gibt **Diagnose: starten** einen neuen.

### `selector.flow_text.options.notice_expired`

> **EN** The download link in this notification has expired. Press **Diagnosis: start** again for a fresh one.

> **DE** Der Link in dieser Benachrichtigung ist abgelaufen. **Diagnose: starten** gibt einen neuen.

### `selector.flow_text.options.notice_never_expires`

> **EN** **Download diagnostics** on the device page carries the same document and never expires.

> **DE** **Diagnosedaten herunterladen** auf der Geräteseite enthält dasselbe Dokument und läuft nie ab.

### `selector.flow_text.options.notice_send`

> **EN** It carries a stand-in rather than the real serial number, and the device's address only where it is a home-network one (such as 192.168.1.20), which says nothing about where you live. To send it, attach it to [a diagnosis issue]({url}). Each installation has one: if you have yours already, comment there.

> **DE** Es enthält einen Platzhalter statt der echten Seriennummer und die Adresse des Geräts nur, wenn sie eine aus dem Heimnetz ist (etwa 192.168.1.20), die nichts darüber verrät, wo du wohnst. Zum Einsenden hängst du es an [ein Diagnose-Issue]({url}) an. Jede Anlage hat eines: Gibt es deines schon, kommentiere dort.

### `selector.flow_text.options.notice_switched_off`

> **EN** **Switched off for this run:** {steps}. Switch them on under *Allowed tests* on the Diagnosis tab if you want them tested.

> **DE** **Für diesen Lauf ausgeschaltet:** {steps}. Unter *Erlaubte Tests* im Diagnose-Tab kannst du sie einschalten, wenn sie getestet werden sollen.

### `selector.flow_text.options.notice_send_why`

> **EN** What varies between installations is the thing no specification has told this project reliably.

> **DE** Was sich zwischen Anlagen unterscheidet, hat diesem Projekt noch keine Spezifikation verlässlich gesagt.

### `selector.flow_text.options.notice_unlocked`

> **EN** **This run watched {controls} work on your inverter.** No test in this release had confirmed that on firmware {firmware}, so they appear here once no test is running and continuous mode has ended. Send this document in [a diagnosis issue]({url}): it brings them to every inverter on this firmware.

> **DE** **Dieser Lauf hat gesehen, dass {controls} an deinem Wechselrichter funktioniert.** Auf Firmware {firmware} hatte das bisher kein Test dieser Version bestätigt; sie erscheinen hier, sobald kein Test läuft und der kontinuierliche Modus beendet ist. Schicke dieses Dokument in [einem Diagnose-Issue]({url}): Dann bekommt sie jeder Wechselrichter mit dieser Firmware.

### `selector.flow_text.options.notice_unseen`

> **EN** **No diagnosis of firmware {firmware} has reached this project yet**, so this document is the first. Please send it.

> **DE** **Von Firmware {firmware} hat dieses Projekt noch keine Diagnose**, dieses Dokument wäre die erste. Bitte schicke es.

### `selector.flow_text.options.notice_findings`

> **EN** **{count} check(s) found something unexpected.** The *Results* on the Diagnosis tab name them, and they are what this project most needs to see.

> **DE** **{count} Prüfung(en) haben etwas Unerwartetes gefunden.** Die *Ergebnisse* im Tab Diagnose nennen sie, und genau die braucht dieses Projekt am meisten.

### `selector.flow_text.options.notice_hidden`

> **EN** {count} control(s) stay hidden on this firmware until a test watches them work: {controls}. The extended test can unlock them, best run in daylight with export.

> **DE** {count} Steuerung(en) sind auf dieser Firmware nicht aktiviert, bis ein Test bestätigt, dass sie funktionieren: {controls}. Ein erweiterter, kontinuierlicher Test kann sie freischalten, am besten bei Tageslicht und Einspeisung.

### `selector.flow_text.options.notice_known`

> **EN** Firmware {firmware} is known to this project, and this run found nothing new on it: there is no need to send the document.

> **DE** Firmware {firmware} kennt dieses Projekt schon, und dieser Lauf hat darauf nichts Neues gefunden: Das Dokument muss nicht geschickt werden.

### `selector.flow_text.options.notice_refused`

> **EN** **An extended test is refused until these are answered**, because a capability test's findings are read against the house they were taken in and no register reports any of this:

> **DE** **Ein erweiterter Test wird abgelehnt, bis diese Fragen beantwortet sind**, denn was ein Funktionstest findet, lässt sich nur zusammen mit dem Haus verstehen, in dem er lief, und kein Register meldet davon etwas:

### `selector.flow_text.options.notice_no_guess`

> **EN** Each has an answer for every house -- *not sure*, *I do not know*, *no* -- so none of them asks you to guess.

> **DE** Jede hat für jedes Haus eine Antwort — *nicht sicher*, *weiß ich nicht*, *nein* — keine verlangt also zu raten.

### `selector.flow_text.options.notice_name_missing`

> **EN** The diagnosis will run and write its document. One question is unanswered, and it is the one that decides whether anybody can come back to you about what it finds:

> **DE** Die Diagnose läuft und schreibt ihr Dokument. Eine Frage ist unbeantwortet, und sie entscheidet, ob sich jemand wegen der Ergebnisse bei dir melden kann:

### `selector.flow_text.options.notice_anonymous`

> **EN** Leaving it empty contributes anonymously, which is a choice this project offers; it is not required.

> **DE** Bleibt sie leer, trägst du anonym bei. Das bietet dieses Projekt bewusst an; sie ist nicht nötig.

### `selector.flow_text.options.notice_suggested`

> **EN** Not required, and worth having: **{question}** -- an anonymous reading cannot be asked a follow-up question.

> **DE** Nicht nötig, aber hilfreich: **{question}** — bei einer anonymen Messung kann niemand nachfragen.

### `selector.flow_text.options.notice_answer_where`

> **EN** Answer them under **Settings → Devices & services → Sungrow Modbus → Configure**, in *Contribute a capability diagnosis*. Saving the options reloads this entry, so answer them before a long run rather than during one.

> **DE** Beantworte sie unter **Einstellungen → Geräte & Dienste → Sungrow Modbus → Konfigurieren**, im Abschnitt *Eine Funktionsdiagnose beisteuern*. Das Speichern lädt diesen Eintrag neu, also besser vor einem langen Lauf als währenddessen.

### `selector.flow_text.options.site_title`

> **EN** Site

> **DE** Anlage

### `selector.flow_text.options.poll_every`

> **EN** every {seconds} s

> **DE** alle {seconds} s

### `selector.flow_text.options.poll_never`

> **EN** never

> **DE** nie

### `selector.flow_text.options.tier_realtime`

> **EN** Realtime, {interval}: house load, power flow and running state ({count} registers).

> **DE** Echtzeit, {interval}: Hauslast, Leistungsfluss und Betriebszustand ({count} Register).

### `selector.flow_text.options.tier_fast`

> **EN** Fast, {interval}: PV, grid, phase and battery power, alarms and the battery and EMS settings ({count} registers).

> **DE** Schnell, {interval}: PV-, Netz-, Phasen- und Batterieleistung, Alarme sowie die Batterie- und EMS-Einstellungen ({count} Register).

### `selector.flow_text.options.tier_medium`

> **EN** Medium, {interval}: battery level, temperatures, energy counters, charge and discharge schedules, wallbox ({count} registers).

> **DE** Mittel, {interval}: Batterieladestand, Temperaturen, Energiezähler, Lade- und Entladezeitpläne, Wallbox ({count} Register).

### `selector.flow_text.options.tier_slowest`

> **EN** Slowest, {interval}: ratings, firmware and monthly and yearly totals ({count} registers).

> **DE** Langsamste, {interval}: Nennwerte, Firmware sowie Monats- und Jahressummen ({count} Register).

### `selector.flow_text.options.tier_realtime_sg`

> **EN** Realtime, {interval}: PV and AC power, MPPT 1 to 3, the phases, running state and the day's and total generation ({count} registers).

> **DE** Echtzeit, {interval}: PV- und AC-Leistung, MPPT 1 bis 3, die Phasen, Betriebszustand sowie Tages- und Gesamterzeugung ({count} Register).

### `selector.flow_text.options.tier_fast_sg`

> **EN** Fast, {interval}: the meter's grid power, house load, import and export ({count} registers).

> **DE** Schnell, {interval}: Netzleistung, Hauslast, Bezug und Einspeisung vom Zähler ({count} Register).

### `selector.flow_text.options.tier_medium_sg`

> **EN** Medium, {interval}: MPPT 4 to 12 and this month's generation ({count} registers).

> **DE** Mittel, {interval}: MPPT 4 bis 12 und die Erzeugung dieses Monats ({count} Register).

### `selector.flow_text.options.tier_slowest_sg`

> **EN** Slowest, {interval}: precise generation and grid frequency, the power limitation and start/stop state ({count} registers).

> **DE** Langsamste, {interval}: genaue Erzeugung und Netzfrequenz, die Leistungsbegrenzung und der Start/Stopp-Zustand ({count} Register).

### `selector.flow_text.options.connection_direct`

> **EN** direct, no dongle

> **DE** direkt, ohne Dongle

### `selector.flow_text.options.connection_winet`

> **EN** via WiNet-S

> **DE** über WiNet-S

### `selector.flow_text.options.connection_module`

> **EN** via a communication module

> **DE** über ein Kommunikationsmodul

### `selector.flow_text.options.search_through_ihomemanager`

> **EN** **An inverter at the iHomeManager's address is one it passes on**, and its readings there may be incomplete. Add the inverter at its own address instead, where it has one.

> **DE** **Ein Wechselrichter an der Adresse des iHomeManagers wird von diesem durchgereicht**, und seine Messwerte können dort unvollständig sein. Füge den Wechselrichter stattdessen an seiner eigenen Adresse hinzu, wenn er eine hat.

### `selector.flow_text.options.wallbox_manager_inverter`

> **EN** **{manager}** has a wallbox at its *Charger access port*, and none is linked to it here, so it probably controls this one. It would then overwrite this wallbox's own settings within seconds, and a test of them would measure nothing. If it does, switch *No inverter manages this wallbox* off and name it under *Which inverter manages this wallbox?*. If its wallbox is another one, you can ignore this.

> **DE** **{manager}** hat eine Wallbox an seinem *Charger access port*, und hier ist keine mit ihm verknüpft; wahrscheinlich steuert er also diese. Dann überschreibt er die eigenen Einstellungen dieser Wallbox innerhalb von Sekunden, und ein Test davon würde nichts messen. Trifft das zu, schalte *Kein Wechselrichter verwaltet diese Wallbox* aus und gib ihn unter *Welcher Wechselrichter verwaltet diese Wallbox?* an. Gehört ihm eine andere Wallbox, kannst du das ignorieren.

### `selector.flow_text.options.wallbox_manager_ihomemanager`

> **EN** **{manager}** reports a charger, so it probably controls this wallbox. It may then overwrite this wallbox's own settings, and a test of them would measure nothing. If it does, leave *No inverter manages this wallbox* off. If its charger is another one, you can ignore this.

> **DE** **{manager}** meldet ein Ladegerät und steuert daher wahrscheinlich diese Wallbox. Dann überschreibt er womöglich ihre eigenen Einstellungen, und ein Test davon würde nichts messen. Trifft das zu, lass *Kein Wechselrichter verwaltet diese Wallbox* ausgeschaltet. Ist es ein anderes Ladegerät, kannst du das ignorieren.

### `selector.flow_text.options.wallbox_manager_ihomemanager_proven`

> **EN** **{manager}** controls this wallbox: while a car charged, its charger power matched this wallbox's own. It overwrites this wallbox's own settings, so a test of them would measure nothing: switch *No inverter manages this wallbox* off.

> **DE** **{manager}** steuert diese Wallbox: Während ein Auto lud, stimmte seine Ladeleistung mit der eigenen dieser Wallbox überein. Er überschreibt ihre eigenen Einstellungen, ein Test davon würde also nichts messen: Schalte *Kein Wechselrichter verwaltet diese Wallbox* aus.

### `selector.flow_text.options.wallbox_manager_detached`

> **EN** **{manager}** is linked to this wallbox as the inverter that manages it, but its *Charger access port* is Off, so it controls no wallbox. If the wallbox was detached on purpose, clear *Which inverter manages this wallbox?*, and switch *No inverter manages this wallbox* on if nothing else controls it. To attach it again, set the port back in iSolarCloud (installer account, *Energy management parameters*).

> **DE** **{manager}** ist mit dieser Wallbox als der Wechselrichter verknüpft, der sie verwaltet, aber sein *Charger access port* steht auf Aus: Er steuert keine Wallbox. Wurde die Wallbox absichtlich getrennt, leere *Welcher Wechselrichter verwaltet diese Wallbox?* und schalte *Kein Wechselrichter verwaltet diese Wallbox* ein, wenn nichts anderes sie steuert. Um sie wieder zu koppeln, stelle den Port in iSolarCloud zurück (Installateurskonto, *Energy management parameters*).

### `selector.flow_text.options.section_polling`

> **EN** Registers are read in four groups, each fetched as one cycle at the interval you set. {tiers} A Sungrow accepts very few Modbus connections, so if something else polls it (the YAML package, another Home Assistant, EVCC, a logger), slowing a group down or setting it to 0 (never read, its entities not created) is the cheapest fix for dropouts. The minimum is 5 seconds. Changing anything here reloads the integration.

> **DE** Die Register werden in vier Gruppen gelesen, jede als ein Zyklus im von dir eingestellten Intervall. {tiers} Ein Sungrow nimmt nur sehr wenige Modbus-Verbindungen an. Wenn also etwas anderes ihn abfragt (das YAML-Paket, ein anderes Home Assistant, EVCC, ein Logger), ist das Verlangsamen einer Gruppe oder das Setzen auf 0 (nie lesen, ihre Entitäten werden nicht angelegt) die günstigste Abhilfe gegen Aussetzer. Das Minimum sind 5 Sekunden. Jede Änderung hier lädt die Integration neu.

### `selector.flow_text.options.section_external`

> **EN** This inverter works out your house load from its own production and its grid meter, so a second inverter behind that meter makes the load read low by exactly what it makes. {reported_load} Pick the entities that report the other inverter's power, and two corrected sensors are added. For energy in kWh, add it as a solar source on the Energy dashboard, or have a Site made below. A second Sungrow hybrid that is set up here belongs under "Inverters that belong together" instead. A source that reports unavailable overnight makes the corrected sensors unknown overnight too, rather than assuming zero.

> **DE** Dieser Wechselrichter ermittelt deine Hauslast aus seiner eigenen Erzeugung und seinem Netzzähler, ein zweiter Wechselrichter hinter diesem Zähler lässt die Last daher um genau dessen Erzeugung zu niedrig erscheinen. {reported_load} Wähle die Entitäten, die die Leistung des anderen Wechselrichters melden, dann werden zwei korrigierte Sensoren hinzugefügt. Für Energie in kWh füge ihn als Solarquelle im Energie-Dashboard hinzu oder lass unten eine Anlage anlegen. Ein zweiter Sungrow-Hybrid, der hier eingerichtet ist, gehört stattdessen unter „Zusammengehörige Wechselrichter“. Eine Quelle, die über Nacht „nicht verfügbar“ meldet, macht die korrigierten Sensoren über Nacht ebenfalls unbekannt, statt Null anzunehmen.

### `selector.flow_text.options.section_advanced`

> **EN** Battery charge power: {battery_status} Leave it at 0 to let the integration work it out. Otherwise take your datasheet's recommended charge current times the low end of the voltage range, not the nominal voltage (25 A at 355 V is about 8875 W), and round down. Battery capacity: the first box shows what your inverter reports and cannot be changed; it is empty where the inverter reports none, as it does for some third-party packs. Fill in the second to use your own value instead.

> **DE** Batterie-Ladeleistung: {battery_status} Auf 0 lassen, damit die Integration sie selbst ermittelt. Andernfalls nimm den vom Datenblatt empfohlenen Ladestrom mal das untere Ende des Spannungsbereichs, nicht die Nennspannung (25 A bei 355 V sind etwa 8875 W), und runde ab. Batteriekapazität: Das erste Feld zeigt, was dein Wechselrichter meldet, und lässt sich nicht ändern; es ist leer, wo der Wechselrichter keine meldet, wie bei manchen Fremdakkus. Fülle das zweite aus, um stattdessen deinen eigenen Wert zu verwenden.

### `selector.flow_text.options.section_diagnosis`

> **EN** Which registers an inverter answers is measured, not looked up, and a reading from yours is what improves support for it. {measured} Everything below is optional and answers what no register can; an empty field records that the question was not answered. Saving keeps your answers. To run the diagnosis, choose "Read-only" in "Diagnosis: mode" on the device page and press "Diagnosis: start": it reads and never writes, and replaces the serial number with a stand-in.

> **DE** Welche Register ein Wechselrichter beantwortet, wird gemessen, nicht nachgeschlagen, und eine Messung von deinem verbessert die Unterstützung dafür. {measured} Alles unten ist optional und beantwortet, was kein Register kann; ein leeres Feld hält fest, dass die Frage nicht beantwortet wurde. Speichern behält deine Antworten. Um die Diagnose auszuführen, wähle auf der Geräteseite in „Diagnose: Modus“ „Nur lesend“ und drücke „Diagnose: starten“: Sie liest und schreibt nie und ersetzt die Seriennummer durch einen Platzhalter.

### `selector.flow_text.options.pick_add_first`

> **EN** **Pick the one to add first.** The others then wait under **Settings → Devices & services** as *Discovered*; no second search is needed.

> **DE** **Wähle das Gerät, das du zuerst hinzufügen möchtest.** Die übrigen warten danach unter **Einstellungen → Geräte & Dienste** als *Entdeckt*; eine zweite Suche ist nicht nötig.

### `selector.other_inverter.fields.name.name`

> **EN** Name

> **DE** Name

### `selector.other_inverter.fields.name.description`

> **EN** What the dashboard calls it.

> **DE** So nennt ihn das Dashboard.

### `selector.other_inverter.fields.power.name`

> **EN** Power now

> **DE** Aktuelle Leistung

### `selector.other_inverter.fields.power.description`

> **EN** Its AC output. On a Sungrow: Total active power. While a sensor is unavailable, so are the sums that need it, so pick ones that report 0 at night.

> **DE** Seine AC-Leistung. Bei einem Sungrow: Gesamte Wirkleistung. Solange ein Sensor nicht verfügbar ist, sind es auch die Summen, die ihn brauchen. Wähle also welche, die nachts 0 melden.

### `selector.other_inverter.fields.daily_energy.name`

> **EN** Energy today

> **DE** Energie heute

### `selector.other_inverter.fields.daily_energy.description`

> **EN** Starts at 0 at midnight. On a Sungrow: Daily PV generation. Without it, today's PV, consumption and self-consumption leave this inverter out.

> **DE** Beginnt um Mitternacht bei 0. Bei einem Sungrow: Tägliche PV-Erzeugung. Ohne diesen Sensor fehlt der Wechselrichter in PV-Erzeugung, Verbrauch und Eigenverbrauch des Tages.

### `selector.other_inverter.fields.total_energy.name`

> **EN** Energy in total

> **DE** Energie gesamt

### `selector.other_inverter.fields.total_energy.description`

> **EN** What it has made since it was installed. On a Sungrow: Total PV generation. The Site's totals rise once by that amount when you add it.

> **DE** Was er seit der Installation erzeugt hat. Bei einem Sungrow: Gesamte PV-Erzeugung. Die Gesamtwerte der Anlage steigen einmalig um diesen Betrag, wenn du ihn hinzufügst.


## Repairs (60)

### `issues.energy_sum_restart.title`

> **EN** The Energy dashboard shows a negative hour for {name}

> **DE** Das Energie-Dashboard zeigt eine negative Stunde für {name}

### `issues.energy_sum_restart.fix_flow.step.confirm.title`

> **EN** Continue these energy sums

> **DE** Diese Energiesummen fortsetzen

### `issues.energy_sum_restart.fix_flow.step.confirm.description`

> **EN** The YAML package's last statistics are older than the short-term statistics Home Assistant keeps (ten days unless you changed that), so at the integration's first start Home Assistant started each of these counters' running sums again at 0. The Energy dashboard shows that hour as minus everything the counter had built up:
>
> {sensors}
>
> Submitting shifts each of these series from that hour on by its jump, with Home Assistant's own statistics adjustment, so it continues where the YAML package left off. Your recorded readings are not changed, only the long-term sums. The energy produced during the gap stays in no hour, because nothing measured it.
>
> Take a backup first if you want to be able to go back. Nothing is changed until you submit.

> **DE** Die letzten Statistiken des YAML-Pakets sind älter als die Kurzzeitstatistiken, die Home Assistant aufbewahrt (zehn Tage, sofern du das nicht geändert hast), daher hat Home Assistant beim ersten Start der Integration die laufenden Summen dieser Zähler wieder bei 0 begonnen. Das Energie-Dashboard zeigt diese Stunde als minus alles, was der Zähler bis dahin aufgebaut hatte:
>
> {sensors}
>
> „OK“ verschiebt jede dieser Reihen ab dieser Stunde um ihren Sprung, mit der Statistikanpassung von Home Assistant selbst, sodass sie dort weitergeht, wo das YAML-Paket aufgehört hat. Deine aufgezeichneten Messwerte bleiben unverändert, nur die Langzeitsummen ändern sich. Die während der Lücke erzeugte Energie steht in keiner Stunde, weil niemand sie gemessen hat.
>
> Erstelle vorher eine Sicherung, wenn du zurückkehren können willst. Vor dem Absenden wird nichts geändert.

### `issues.split_history.title`

> **EN** Part of {name}'s history is still under another id

> **DE** Ein Teil des Verlaufs von {name} steht noch unter einer anderen ID

### `issues.split_history.fix_flow.step.confirm.title`

> **EN** Join the history

> **DE** Den Verlauf zusammenfügen

### `issues.split_history.fix_flow.step.confirm.description`

> **EN** An update of the YAML package once gave these sensors a new entity, with `_2` after its id, and the years before it stayed under the old id. If the old id was used again later, those months are under it too. The integration took over the newer one, so these periods are missing from its history:
>
> {series}
>
> Submitting copies them into the sensor's own long-term statistics, before its first hour and into its gaps, so the Energy dashboard and the statistics cards show one line. No hour the sensor recorded itself is replaced, and the old series stays where it is. A counter's running sum is counted again from its hourly values, leaving out hours no house could have used, and the sum after each period is moved by a fixed amount to follow on.
>
> The detailed history of the last days, which Home Assistant deletes after a while anyway, is not joined. A copy to InfluxDB finds these pairs in **Download diagnostics** (`id_changes`).
>
> Take a backup first if you want to be able to go back. Nothing is changed until you submit. If you do not want it, choose *Ignore* on this repair.

> **DE** Ein Update des YAML-Pakets hat diesen Sensoren einmal eine neue Entität gegeben, mit `_2` hinter der ID, und die Jahre davor sind unter der alten ID geblieben. Wurde die alte ID später wieder benutzt, stehen auch diese Monate unter ihr. Die Integration hat die neuere übernommen, daher fehlen diese Zeiträume in ihrem Verlauf:
>
> {series}
>
> „OK“ kopiert sie in die eigene Langzeitstatistik des Sensors, vor seine erste Stunde und in seine Lücken, sodass das Energie-Dashboard und die Statistikkarten eine durchgehende Linie zeigen. Keine Stunde, die der Sensor selbst aufgezeichnet hat, wird ersetzt, und die alte Reihe bleibt, wo sie ist. Die laufende Summe eines Zählers wird aus seinen Stundenwerten neu gezählt, ohne Stunden, die kein Haus verbraucht haben kann, und die Summe nach jedem Zeitraum wird um einen festen Betrag verschoben, damit sie anschließt.
>
> Der genaue Verlauf der letzten Tage, den Home Assistant nach einer Weile ohnehin löscht, wird nicht angefügt. Eine Kopie nach InfluxDB findet diese Paare in **Diagnosedaten herunterladen** (`id_changes`).
>
> Erstelle vorher eine Sicherung, wenn du zurückkehren können willst. Vor dem Absenden wird nichts geändert. Wenn du das nicht willst, wähle bei dieser Reparatur *Ignorieren*.

### `issues.capability_test_unfinished.title`

> **EN** A capability test on {name} did not finish

> **DE** Ein Funktionstest an {name} wurde nicht abgeschlossen

### `issues.capability_test_unfinished.fix_flow.step.confirm.title`

> **EN** Put these settings back

> **DE** Diese Einstellungen zurücksetzen

### `issues.capability_test_unfinished.fix_flow.step.confirm.description`

> **EN** The capability test changes a setting, checks it, and changes it back. This one did not get to the changing-back part — Home Assistant was restarted, the entry was reloaded, or the inverter stopped answering partway through.
>
> These settings may still be holding the test's values rather than yours:
>
> {registers}
>
> Fixing this writes each of them back and reads it again to check it took.
>
> If anything refuses the write, nothing is hidden — you will be told which and this will stay here. The usual cause is something else polling the inverter at the same time.

> **DE** Der Funktionstest ändert eine Einstellung, prüft sie und ändert sie zurück. Dieser kam nicht bis zum Zurückändern – Home Assistant wurde neu gestartet, der Eintrag neu geladen oder der Wechselrichter hörte mittendrin auf zu antworten.
>
> Diese Einstellungen enthalten womöglich noch die Werte des Tests statt deiner:
>
> {registers}
>
> Die Behebung schreibt jede davon zurück und liest sie erneut, um zu prüfen, dass es geklappt hat.
>
> Verweigert etwas das Schreiben, wird nichts verschwiegen – du erfährst, was, und die Reparatur bleibt bestehen. Die übliche Ursache ist, dass gleichzeitig etwas anderes den Wechselrichter abfragt.

### `issues.capability_test_unfinished.fix_flow.step.not_restored.title`

> **EN** Some settings would not go back

> **DE** Einige Einstellungen ließen sich nicht zurücksetzen

### `issues.capability_test_unfinished.fix_flow.step.not_restored.description`

> **EN** The settings below, each with the value it should go back to, were written back and the inverter refused, or did not answer:
>
> {registers}
>
> The rest went back and are no longer listed.
>
> **Try again** writes only these. If the inverter refuses the same value again, it will not take it now: a battery's live limit can be lower than a value set earlier, for example. Through a WiNet-S a refused write cannot be read back, so whether the setting changed at all is not known; the Sungrow app, or a read over the inverter's own port, shows what it holds.
>
> **Keep the current value** leaves these settings as the inverter holds them now, as if you had set them yourself, and stops this repair asking about them.

> **DE** Diese Einstellungen, jeweils mit dem Wert, auf den sie zurück sollen, wurden zurückgeschrieben, und der Wechselrichter hat abgelehnt oder nicht geantwortet:
>
> {registers}
>
> Der Rest wurde zurückgesetzt und steht nicht mehr in der Liste.
>
> **Erneut versuchen** schreibt nur diese. Lehnt der Wechselrichter denselben Wert erneut ab, nimmt er ihn derzeit nicht an: Die aktuelle Grenze einer Batterie kann zum Beispiel niedriger sein als ein früher gesetzter Wert. Über einen WiNet-S lässt sich ein abgelehnter Schreibbefehl nicht zurücklesen, ob sich die Einstellung überhaupt geändert hat, ist also nicht bekannt; die Sungrow-App oder ein Lesen über den eigenen Anschluss des Wechselrichters zeigt, was er hält.
>
> **Aktuellen Wert behalten** lässt diese Einstellungen so, wie der Wechselrichter sie jetzt hält, als hättest du sie selbst gesetzt, und diese Reparatur fragt nicht mehr danach.

### `issues.capability_test_unfinished.fix_flow.step.not_restored.menu_options.confirm_again`

> **EN** Try again

> **DE** Erneut versuchen

### `issues.capability_test_unfinished.fix_flow.step.not_restored.menu_options.keep`

> **EN** Keep the current value

> **DE** Aktuellen Wert behalten

### `issues.capability_test_unfinished.fix_flow.abort.restore_failed`

> **EN** Could not put everything back: {error}
>
> This repair stays open so you can try again.

> **DE** Es konnte nicht alles zurückgesetzt werden: {error}
>
> Diese Reparatur bleibt offen, damit du es erneut versuchen kannst.

### `issues.capability_test_unfinished.fix_flow.abort.not_seen_running`

> **EN** Could not put everything back: every setting went back, but the inverter was not seen running again. Check it is running, then try again: the start is sent again.
>
> This repair stays open so you can try again.

> **DE** Es konnte nicht alles zurückgesetzt werden: alle Einstellungen sind zurückgesetzt, aber der Wechselrichter wurde nicht wieder laufend gesehen. Prüfe, ob er läuft, und versuche es dann erneut: der Startbefehl wird erneut gesendet.
>
> Diese Reparatur bleibt offen, damit du es erneut versuchen kannst.

### `issues.wallbox_capability_test_unfinished.title`

> **EN** A wallbox test on {name} did not put everything back

> **DE** Ein Wallbox-Test an {name} hat nicht alles zurückgesetzt

### `issues.wallbox_capability_test_unfinished.fix_flow.step.confirm.title`

> **EN** Put the wallbox's settings back

> **DE** Die Einstellungen der Wallbox zurücksetzen

### `issues.wallbox_capability_test_unfinished.fix_flow.step.confirm.description`

> **EN** A capability test of this wallbox could not put these settings back, so your car may not charge as you set it. Submitting writes them back, then checks the wallbox again, and that a car that was charging charges again, which can take a quarter of an hour:
>
> {settings}
>
> If the wallbox was left disabled it answers no write: then switch *Ladegerät aktivieren* on in the app first. You can also set these in the app as listed.

> **DE** Ein Funktionstest dieser Wallbox konnte diese Einstellungen nicht zurücksetzen, daher lädt dein Auto womöglich nicht wie eingestellt. „OK“ schreibt sie zurück und prüft dann die Wallbox erneut und ob ein Auto, das geladen hat, wieder lädt; das kann eine Viertelstunde dauern:
>
> {settings}
>
> Wurde die Wallbox deaktiviert zurückgelassen, nimmt sie keinen Schreibbefehl an: dann zuerst *Ladegerät aktivieren* in der App einschalten. Du kannst sie auch in der App wie aufgeführt einstellen.

### `issues.wallbox_capability_test_unfinished.fix_flow.abort.restore_failed`

> **EN** Could not put everything back: {error}. A disabled wallbox answers no write, and the car may need replugging. Set these in the app as listed, then try again; this repair stays open until the wallbox reads as it should and a car that was charging charges again or is unplugged.

> **DE** Es konnte nicht alles zurückgesetzt werden: {error}. Eine deaktivierte Ladestation nimmt keinen Schreibbefehl an, und das Auto muss eventuell neu eingesteckt werden. Stelle diese Werte in der App wie aufgeführt ein und versuche es dann erneut; diese Reparatur bleibt offen, bis die Ladestation wieder richtig meldet und ein Auto, das geladen hat, wieder lädt oder abgesteckt ist.

### `issues.wallbox_capability_test_unfinished.fix_flow.abort.restore_refused`

> **EN** Could not put everything back. A disabled wallbox answers no write, and the car may need replugging. Set these in the app as listed, then try again; this repair stays open until the wallbox reads as it should and a car that was charging charges again or is unplugged.

> **DE** Es konnte nicht alles zurückgesetzt werden. Eine deaktivierte Ladestation nimmt keinen Schreibbefehl an, und das Auto muss eventuell neu eingesteckt werden. Stelle diese Werte in der App wie aufgeführt ein und versuche es dann erneut; diese Reparatur bleibt offen, bis die Ladestation wieder richtig meldet und ein Auto, das geladen hat, wieder lädt oder abgesteckt ist.

### `issues.capability_test_left_stopped.title`

> **EN** {name} may still be stopped after a capability test

> **DE** {name} ist nach einem Funktionstest womöglich noch gestoppt

### `issues.capability_test_left_stopped.fix_flow.step.confirm.title`

> **EN** Start the inverter

> **DE** Den Wechselrichter starten

### `issues.capability_test_left_stopped.fix_flow.step.confirm.description`

> **EN** **Check whether your inverter is generating.** A capability test stopped it, and it has not been seen running since: it did not start in time, it stopped answering, or Home Assistant was restarted or the entry reloaded before the start.
>
> After dark with an empty battery it may only be waiting in standby for the sun. Once it is seen running again, this repair goes away by itself, or lists only the settings still to put back.
>
> Submitting starts the inverter, then puts back what the test changed and reads it again to check it took. Still to put back:
>
> {registers}
>
> If anything refuses, you will be told which and this will stay here.

> **DE** **Prüfe, ob dein Wechselrichter erzeugt.** Ein Funktionstest hat ihn gestoppt, und seitdem wurde er nicht wieder laufend gesehen: Er ist nicht rechtzeitig gestartet, er hat nicht mehr geantwortet, oder Home Assistant wurde vor dem Start neu gestartet oder der Eintrag neu geladen.
>
> Im Dunkeln mit leerer Batterie wartet er womöglich nur im Standby auf die Sonne. Sobald er wieder laufend gesehen wird, verschwindet diese Reparatur von selbst oder nennt nur noch die Einstellungen, die zurückzusetzen sind.
>
> Absenden startet den Wechselrichter, setzt dann zurück, was der Test geändert hat, und liest es zur Kontrolle erneut. Noch zurückzusetzen:
>
> {registers}
>
> Verweigert etwas, erfährst du, was, und die Reparatur bleibt bestehen.

### `issues.capability_test_left_stopped.fix_flow.step.not_restored.title`

> **EN** Some settings would not go back

> **DE** Einige Einstellungen ließen sich nicht zurücksetzen

### `issues.capability_test_left_stopped.fix_flow.step.not_restored.description`

> **EN** The settings below, each with the value it should go back to, were written back and the inverter refused, or did not answer:
>
> {registers}
>
> The rest went back and are no longer listed.
>
> **Try again** writes only these. If the inverter refuses the same value again, it will not take it now: a battery's live limit can be lower than a value set earlier, for example. Through a WiNet-S a refused write cannot be read back, so whether the setting changed at all is not known; the Sungrow app, or a read over the inverter's own port, shows what it holds.
>
> **Keep the current value** leaves these settings as the inverter holds them now, as if you had set them yourself, and stops this repair asking about them.

> **DE** Diese Einstellungen, jeweils mit dem Wert, auf den sie zurück sollen, wurden zurückgeschrieben, und der Wechselrichter hat abgelehnt oder nicht geantwortet:
>
> {registers}
>
> Der Rest wurde zurückgesetzt und steht nicht mehr in der Liste.
>
> **Erneut versuchen** schreibt nur diese. Lehnt der Wechselrichter denselben Wert erneut ab, nimmt er ihn derzeit nicht an: Die aktuelle Grenze einer Batterie kann zum Beispiel niedriger sein als ein früher gesetzter Wert. Über einen WiNet-S lässt sich ein abgelehnter Schreibbefehl nicht zurücklesen, ob sich die Einstellung überhaupt geändert hat, ist also nicht bekannt; die Sungrow-App oder ein Lesen über den eigenen Anschluss des Wechselrichters zeigt, was er hält.
>
> **Aktuellen Wert behalten** lässt diese Einstellungen so, wie der Wechselrichter sie jetzt hält, als hättest du sie selbst gesetzt, und diese Reparatur fragt nicht mehr danach.

### `issues.capability_test_left_stopped.fix_flow.step.not_restored.menu_options.confirm_again`

> **EN** Try again

> **DE** Erneut versuchen

### `issues.capability_test_left_stopped.fix_flow.step.not_restored.menu_options.keep`

> **EN** Keep the current value

> **DE** Aktuellen Wert behalten

### `issues.capability_test_left_stopped.fix_flow.abort.restore_failed`

> **EN** Could not finish: {error}
>
> **Check whether your inverter is running.** This repair stays open so you can try again.

> **DE** Es konnte nicht abgeschlossen werden: {error}
>
> **Prüfe, ob dein Wechselrichter läuft.** Diese Reparatur bleibt offen, damit du es erneut versuchen kannst.

### `issues.capability_test_left_stopped.fix_flow.abort.not_seen_running`

> **EN** Could not finish: every setting went back, but the inverter was not seen running again. Check it is running, then try again: the start is sent again.
>
> **Check whether your inverter is running.** This repair stays open so you can try again.

> **DE** Es konnte nicht abgeschlossen werden: alle Einstellungen sind zurückgesetzt, aber der Wechselrichter wurde nicht wieder laufend gesehen. Prüfe, ob er läuft, und versuche es dann erneut: der Startbefehl wird erneut gesendet.
>
> **Prüfe, ob dein Wechselrichter läuft.** Diese Reparatur bleibt offen, damit du es erneut versuchen kannst.

### `issues.capability_test_writing.title`

> **EN** A capability test is changing settings on {name}

> **DE** Ein Funktionstest ändert Einstellungen an {name}

### `issues.capability_test_writing.description`

> **EN** The capability test of {by}, running since {since}, has written test values to this device and will put your settings back when it ends. **Do not restart Home Assistant, update an integration or reload this entry until this notice is gone.** Home Assistant cannot postpone a restart, and one now leaves the test's values in place until you confirm the repair that appears afterwards.
>
> To end the test early, press *Diagnosis: stop*: it puts every setting back first. This notice goes away by itself when the test has finished.

> **DE** Der Funktionstest von {by}, seit {since} im Gange, hat Testwerte auf dieses Gerät geschrieben und setzt deine Einstellungen zurück, wenn er endet. **Starte Home Assistant nicht neu, aktualisiere keine Integration und lade diesen Eintrag nicht neu, bis dieser Hinweis verschwunden ist.** Home Assistant kann einen Neustart nicht aufschieben, und einer jetzt lässt die Werte des Tests stehen, bis du die danach erscheinende Reparatur bestätigst.
>
> Um den Test vorzeitig zu beenden, drücke *Diagnose: stoppen*: Er setzt zuerst jede Einstellung zurück. Dieser Hinweis verschwindet von selbst, wenn der Test beendet ist.

### `issues.sg_capability_test_unfinished.title`

> **EN** A capability test on {name} did not put everything back

> **DE** Ein Funktionstest an {name} hat nicht alles zurückgesetzt

### `issues.sg_capability_test_unfinished.fix_flow.step.confirm.title`

> **EN** Put the string inverter's settings back

> **DE** Einstellungen des String-Wechselrichters zurücksetzen

### `issues.sg_capability_test_unfinished.fix_flow.step.confirm.description`

> **EN** A capability test of this string inverter could not put these back:
>
> {settings}
>
> Submitting writes them back and reads each one again; a stopped inverter is started and waited for. You can also set them in the app.

> **DE** Ein Funktionstest dieses String-Wechselrichters konnte diese Werte nicht zurücksetzen:
>
> {settings}
>
> „OK“ schreibt sie zurück und liest jeden erneut; ein gestoppter Wechselrichter wird gestartet und abgewartet. Du kannst sie auch in der App einstellen.

### `issues.sg_capability_test_unfinished.fix_flow.abort.restore_failed`

> **EN** Could not put everything back: {error}

> **DE** Es konnte nicht alles zurückgesetzt werden: {error}

### `issues.sg_capability_test_unfinished.fix_flow.abort.restore_refused`

> **EN** Could not put everything back: some registers would not take the write. Check that nothing else is polling the inverter, then try again.

> **DE** Es konnte nicht alles zurückgesetzt werden: einige Register haben den Schreibbefehl nicht angenommen. Prüfe, dass nichts anderes den Wechselrichter abfragt, und versuche es dann erneut.

### `issues.ihomemanager_capability_test_unfinished.title`

> **EN** A capability test on {name} did not put everything back

> **DE** Ein Funktionstest an {name} hat nicht alles zurückgesetzt

### `issues.ihomemanager_capability_test_unfinished.fix_flow.step.confirm.title`

> **EN** Put the iHomeManager's settings back

> **DE** Einstellungen des iHomeManagers zurücksetzen

### `issues.ihomemanager_capability_test_unfinished.fix_flow.step.confirm.description`

> **EN** A capability test of this iHomeManager could not put these back:
>
> {settings}
>
> Submitting writes them back and reads each one again. You can also set them in the iSolarCloud app.

> **DE** Ein Funktionstest dieses iHomeManagers konnte diese Werte nicht zurücksetzen:
>
> {settings}
>
> „OK“ schreibt sie zurück und liest jeden erneut. Du kannst sie auch in der iSolarCloud-App einstellen.

### `issues.ihomemanager_capability_test_unfinished.fix_flow.abort.restore_failed`

> **EN** Could not put everything back: {error}

> **DE** Es konnte nicht alles zurückgesetzt werden: {error}

### `issues.ihomemanager_capability_test_unfinished.fix_flow.abort.restore_refused`

> **EN** Could not put everything back: some registers would not take the write. Check that nothing else is polling the inverter, then try again.

> **DE** Es konnte nicht alles zurückgesetzt werden: einige Register haben den Schreibbefehl nicht angenommen. Prüfe, dass nichts anderes den Wechselrichter abfragt, und versuche es dann erneut.

### `issues.site_inverter_missing.title`

> **EN** {title}: an inverter is not set up

> **DE** {title}: Ein Wechselrichter ist nicht eingerichtet

### `issues.site_inverter_missing.description`

> **EN** **{title}** adds up inverters that are not all set up in this integration. Missing: **{missing}**.
>
> Until it is there, most of the sums are unavailable, because a sum without it would be wrong.
>
> - To count it, set it up: **Settings → Devices & services**, as a *Discovered* card or with **Add integration**. It joins by itself.
> - If it is gone for good, take it out under **Configure** on **{title}**, or delete **{title}** if only one inverter is left.

> **DE** **{title}** zählt Wechselrichter zusammen, die nicht alle in dieser Integration eingerichtet sind. Es fehlt: **{missing}**.
>
> Solange er fehlt, sind die meisten Summen nicht verfügbar, weil eine Summe ohne ihn falsch wäre.
>
> - Soll er mitzählen, richte ihn ein: **Einstellungen → Geräte & Dienste**, als Karte unter *Entdeckt* oder mit **Integration hinzufügen**. Er kommt von selbst dazu.
> - Ist er endgültig weg, nimm ihn bei **{title}** unter **Konfigurieren** heraus, oder lösche **{title}**, wenn nur ein Wechselrichter übrig ist.

### `issues.ids_changed.title`

> **EN** {count} entity ids of {name} changed

> **DE** {count} Entitäts-IDs von {name} haben sich geändert

### `issues.ids_changed.fix_flow.step.confirm.title`

> **EN** Entity ids changed

> **DE** Entitäts-IDs geändert

### `issues.ids_changed.fix_flow.step.confirm.description`

> **EN** Home Assistant's own history follows these entities to their new ids, or stays under the old id where the new one continues a series of its own. **Nothing outside Home Assistant does**: InfluxDB, and with it Grafana, Prometheus, MQTT statestream and Node-RED, keep the old ids and start a new series under each new one.
>
> {ids}
>
> Every one of the {count}, old id and new, is in this entry's **Download diagnostics** (`id_changes`). The [guide for InfluxDB and Grafana]({guide}) says how to move a series across by hand; an AI assistant (Claude Code, Codex, Gemini CLI, …) can do it if you ask it to follow [the InfluxDB skill]({influx_skill}), and [the migration skill]({migration_skill}) for the rest of the move. Both read first and ask before every change. [entity_ids.md]({table}) lists every new id beside the YAML package's.
>
> Submitting only takes this notice down; the list stays in the download.

> **DE** Der eigene Verlauf von Home Assistant folgt diesen Entitäten zu ihren neuen IDs, oder bleibt unter der alten ID, wo die neue eine eigene Reihe fortsetzt. **Außerhalb von Home Assistant folgt nichts**: InfluxDB, und damit Grafana, Prometheus, MQTT Statestream und Node-RED, behalten die alten IDs und beginnen unter jeder neuen eine neue Reihe.
>
> {ids}
>
> Alle {count}, alte und neue ID, stehen in **Diagnosedaten herunterladen** dieses Eintrags (`id_changes`). Die [Anleitung für InfluxDB und Grafana]({guide}) beschreibt, wie man eine Reihe von Hand hinüberzieht; ein KI-Assistent (Claude Code, Codex, Gemini CLI, …) erledigt das, wenn du ihn [dem InfluxDB-Skill]({influx_skill}) folgen lässt, und [dem Migrations-Skill]({migration_skill}) für den Rest des Umzugs. Beide lesen zuerst und fragen vor jeder Änderung. [entity_ids.md]({table}) listet jede neue ID neben der des YAML-Pakets.
>
> „OK“ nimmt nur diesen Hinweis herunter; die Liste bleibt im Download.

### `issues.wallbox_manager_inverter.title`

> **EN** Check what controls {name}

> **DE** Prüfe, was {name} steuert

### `issues.wallbox_manager_inverter.description`

> **EN** **{manager}** has a wallbox at its *Charger access port*, and none is linked to it here, so it probably controls this one. It would then overwrite this wallbox's own settings within seconds, and a test of them would measure nothing. If it does, switch *No inverter manages this wallbox* off and name it under *Which inverter manages this wallbox?*. If its wallbox is another one, you can ignore this.

> **DE** **{manager}** hat eine Wallbox an seinem *Charger access port*, und hier ist keine mit ihm verknüpft; wahrscheinlich steuert er also diese. Dann überschreibt er die eigenen Einstellungen dieser Wallbox innerhalb von Sekunden, und ein Test davon würde nichts messen. Trifft das zu, schalte *Kein Wechselrichter verwaltet diese Wallbox* aus und gib ihn unter *Welcher Wechselrichter verwaltet diese Wallbox?* an. Gehört ihm eine andere Wallbox, kannst du das ignorieren.

### `issues.wallbox_manager_ihomemanager.title`

> **EN** Check what controls {name}

> **DE** Prüfe, was {name} steuert

### `issues.wallbox_manager_ihomemanager.description`

> **EN** **{manager}** reports a charger, so it probably controls this wallbox. It may then overwrite this wallbox's own settings, and a test of them would measure nothing. If it does, leave *No inverter manages this wallbox* off. If its charger is another one, you can ignore this.

> **DE** **{manager}** meldet ein Ladegerät und steuert daher wahrscheinlich diese Wallbox. Dann überschreibt er womöglich ihre eigenen Einstellungen, und ein Test davon würde nichts messen. Trifft das zu, lass *Kein Wechselrichter verwaltet diese Wallbox* ausgeschaltet. Ist es ein anderes Ladegerät, kannst du das ignorieren.

### `issues.wallbox_manager_ihomemanager_proven.title`

> **EN** Check what controls {name}

> **DE** Prüfe, was {name} steuert

### `issues.wallbox_manager_ihomemanager_proven.description`

> **EN** **{manager}** controls this wallbox: while a car charged, its charger power matched this wallbox's own. It overwrites this wallbox's own settings, so a test of them would measure nothing: switch *No inverter manages this wallbox* off.

> **DE** **{manager}** steuert diese Wallbox: Während ein Auto lud, stimmte seine Ladeleistung mit der eigenen dieser Wallbox überein. Er überschreibt ihre eigenen Einstellungen, ein Test davon würde also nichts messen: Schalte *Kein Wechselrichter verwaltet diese Wallbox* aus.

### `issues.wallbox_manager_detached.title`

> **EN** Check what controls {name}

> **DE** Prüfe, was {name} steuert

### `issues.wallbox_manager_detached.description`

> **EN** **{manager}** is linked to this wallbox as the inverter that manages it, but its *Charger access port* is Off, so it controls no wallbox. If the wallbox was detached on purpose, clear *Which inverter manages this wallbox?*, and switch *No inverter manages this wallbox* on if nothing else controls it. To attach it again, set the port back in iSolarCloud (installer account, *Energy management parameters*).

> **DE** **{manager}** ist mit dieser Wallbox als der Wechselrichter verknüpft, der sie verwaltet, aber sein *Charger access port* steht auf Aus: Er steuert keine Wallbox. Wurde die Wallbox absichtlich getrennt, leere *Welcher Wechselrichter verwaltet diese Wallbox?* und schalte *Kein Wechselrichter verwaltet diese Wallbox* ein, wenn nichts anderes sie steuert. Um sie wieder zu koppeln, stelle den Port in iSolarCloud zurück (Installateurskonto, *Energy management parameters*).

### `issues.wallbox_beside_ihomemanager.title`

> **EN** {name} is probably used by an iHomeManager too

> **DE** {name} wird wahrscheinlich auch von einem iHomeManager genutzt

### `issues.wallbox_beside_ihomemanager.description`

> **EN** **{manager}** reports a charger, so it probably controls this wallbox, and Home Assistant keeps a connection to the wallbox open as well. In one house the iHomeManager then no longer regulated the charging power properly, until the wallbox's entry was disabled. We don't know yet whether this happens everywhere.
>
> If charging works as it should, you can ignore this. If not, disable the entry of this wallbox under *Settings → Devices & services → Sungrow Modbus*. The entry of **{manager}** still shows the charger's status and power.

> **DE** **{manager}** meldet ein Ladegerät und steuert daher wahrscheinlich diese Wallbox, und auch Home Assistant hält eine Verbindung zur Wallbox offen. In einem Haus hat der iHomeManager die Ladeleistung dann nicht mehr richtig geregelt, bis der Eintrag der Wallbox deaktiviert war. Ob das überall so ist, wissen wir noch nicht.
>
> Funktioniert das Laden, wie es soll, kannst du das ignorieren. Wenn nicht, deaktiviere den Eintrag dieser Wallbox unter *Einstellungen → Geräte & Dienste → Sungrow Modbus*. Der Eintrag von **{manager}** zeigt Status und Leistung des Ladegeräts weiterhin an.

### `issues.silent_blocks.title`

> **EN** {name} does not answer some of its registers

> **DE** {name} beantwortet einige seiner Register nicht

### `issues.silent_blocks.description`

> **EN** {name} never answered these blocks, three polls running, while it answered everything else: {blocks}. Sungrow Modbus no longer asks them, so they cannot slow down or interrupt the other reads (or other clients behind a Modbus proxy). Their entities stay unavailable; everything else works.
>
> This firmware ({firmware}) has not been measured yet. A diagnosis of this inverter helps the project: run it from the Sungrow dashboard's Diagnosis view (read-only is enough) and send the file to the diagnosis thread. The next release then knows this firmware and does not ask these blocks at all.
>
> The blocks are asked again after a restart or reload.

> **DE** {name} hat diese Blöcke drei Abfragen lang nie beantwortet, alles andere aber schon: {blocks}. Sungrow Modbus fragt sie nicht mehr ab, damit sie die übrigen Abfragen (und andere Clients hinter einem Modbus-Proxy) nicht bremsen oder unterbrechen. Ihre Entitäten bleiben nicht verfügbar; alles andere funktioniert.
>
> Diese Firmware ({firmware}) wurde noch nicht vermessen. Eine Diagnose dieses Wechselrichters hilft dem Projekt: Starte sie in der Ansicht „Diagnose“ des Sungrow-Dashboards (nur lesend genügt) und schicke die Datei in den Diagnose-Thread. Das nächste Release kennt diese Firmware dann und fragt diese Blöcke gar nicht erst ab.
>
> Nach einem Neustart oder Neuladen werden die Blöcke wieder abgefragt.

### `issues.export_limit_left_changed.title`

> **EN** {name}: check the export limit, a write may have left it changed

> **DE** {name}: Einspeisebegrenzung prüfen, ein Schreibvorgang hat sie möglicherweise verändert

### `issues.export_limit_left_changed.description`

> **EN** Before its first write of the export limit, Sungrow Modbus measures how this firmware takes the value, with one write that it puts back. This time it could not put everything back, or could not read the result:
>
> {reason}
>
> Check the export power limit (register 13074) and the feed-in limitation switch (register 13087) of {name}, in Home Assistant or in the app, and set them to what you want. Nothing else was written, and {entity_id} was not set.
>
> This goes away once a later write of the export limit goes through cleanly, or when Home Assistant restarts.

> **DE** Vor dem ersten Schreiben der Einspeisebegrenzung misst Sungrow Modbus, wie diese Firmware den Wert übernimmt: mit einem Schreibvorgang, der anschließend zurückgenommen wird. Diesmal ließ sich nicht alles zurücksetzen oder das Ergebnis nicht lesen:
>
> {reason}
>
> Bitte die Einspeisebegrenzung (Register 13074) und den Schalter für die Einspeisebegrenzung (Register 13087) von {name} prüfen, in Home Assistant oder in der App, und auf den gewünschten Wert setzen. Sonst wurde nichts geschrieben, und {entity_id} wurde nicht gesetzt.
>
> Der Hinweis verschwindet, sobald ein späteres Schreiben der Einspeisebegrenzung sauber durchläuft, oder beim Neustart von Home Assistant.


## Options flow (156)

### `options.step.init.title`

> **EN** Sungrow Modbus options

> **DE** Sungrow-Modbus-Optionen

### `options.step.init.description`

> **EN** Everything this integration lets you change, in one place. Open a section to see it; what you do not open stays as it is.
>
> Connection details are not here — changing the host or the unit id means talking to a different device, which is **Reconfigure** rather than an option.

> **DE** Alles, was diese Integration dich ändern lässt, an einem Ort. Öffne einen Abschnitt, um ihn zu sehen; was du nicht öffnest, bleibt, wie es ist.
>
> Verbindungsdaten sind nicht hier – Host oder Geräteadresse zu ändern heißt, mit einem anderen Gerät zu sprechen, das ist **Neu konfigurieren** und keine Option.

### `options.step.init.data.add_devices`

> **EN** Add this endpoint's devices now

> **DE** Die Geräte dieses Endpunkts jetzt hinzufügen

### `options.step.init.data_description.add_devices`

> **EN** This entry was set up for diagnostics only, so it has no entities. Ticking this asks the one question that was skipped — whether to take over the YAML package's entity ids — and then creates them.

> **DE** Dieser Eintrag wurde nur für die Diagnose eingerichtet und hat deshalb keine Entitäten. Das Anhaken stellt die eine übersprungene Frage – ob die Entitäts-IDs des YAML-Pakets übernommen werden sollen – und legt sie dann an.

### `options.step.init.data_description.entity_ids`

> **EN** Which IDs this inverter's entities have. Changing it moves them, with their history and statistics; the next page says exactly what moves before anything does.

> **DE** Welche IDs die Entitäten dieses Wechselrichters haben. Eine Änderung verschiebt sie samt Verlauf und Statistiken; die nächste Seite sagt genau, was sich verschiebt, bevor etwas passiert.

### `options.step.init.sections.polling.name`

> **EN** Polling

> **DE** Abfrage

### `options.step.init.sections.polling.description`

> **EN** {polling}

> **DE** {polling}

### `options.step.init.sections.polling.data.realtime`

> **EN** Realtime group

> **DE** Echtzeit-Gruppe

### `options.step.init.sections.polling.data.fast`

> **EN** Fast group

> **DE** Schnelle Gruppe

### `options.step.init.sections.polling.data.medium`

> **EN** Medium group

> **DE** Mittlere Gruppe

### `options.step.init.sections.polling.data.slowest`

> **EN** Slowest group

> **DE** Langsamste Gruppe

### `options.step.init.sections.polling.data_description.realtime`

> **EN** Seconds between reads, or 0 for never.

> **DE** Sekunden zwischen den Lesevorgängen, oder 0 für nie.

### `options.step.init.sections.polling.data_description.fast`

> **EN** Seconds between reads, or 0 for never.

> **DE** Sekunden zwischen den Lesevorgängen, oder 0 für nie.

### `options.step.init.sections.polling.data_description.medium`

> **EN** Seconds between reads, or 0 for never.

> **DE** Sekunden zwischen den Lesevorgängen, oder 0 für nie.

### `options.step.init.sections.polling.data_description.slowest`

> **EN** Seconds between reads, or 0 for never.

> **DE** Sekunden zwischen den Lesevorgängen, oder 0 für nie.

### `options.step.init.sections.permissions.name`

> **EN** Permissions

> **DE** Berechtigungen

### `options.step.init.sections.permissions.description`

> **EN** Who may call the start and stop actions, and who may press the capability test's button. Administrators only is the default: a stopped inverter stays stopped until somebody starts it. Users means users who can already change this device; read-only logins never can, and automations and scripts are not affected. Every other setting is an entity, and Home Assistant decides who may change it: make an account read-only under Settings → People to keep a person from changing any of them.

> **DE** Wer die Aktionen Start und Stopp aufrufen darf und wer die Schaltfläche des Funktionstests drücken darf. Standard ist nur Administratoren: Ein gestoppter Wechselrichter bleibt gestoppt, bis ihn jemand startet. Benutzer bedeutet Benutzer, die dieses Gerät bereits ändern dürfen; Konten mit reinem Lesezugriff können das nie, und Automationen und Skripte sind nicht betroffen. Jede andere Einstellung ist eine Entität, und Home Assistant entscheidet, wer sie ändern darf: Mache ein Konto unter Einstellungen → Personen schreibgeschützt, um einer Person jede Änderung zu verwehren.

### `options.step.init.sections.permissions.data.start_stop`

> **EN** Start and stop the inverter

> **DE** Den Wechselrichter starten und stoppen

### `options.step.init.sections.permissions.data.capability_test`

> **EN** Run the capability test

> **DE** Den Funktionstest ausführen

### `options.step.init.sections.permissions.data_description.start_stop`

> **EN** Who may call the start and stop actions on this inverter.

> **DE** Wer die Aktionen Start und Stopp für diesen Wechselrichter aufrufen darf.

### `options.step.init.sections.permissions.data_description.capability_test`

> **EN** Administrators only by default. The capability test changes settings on the inverter and puts them back, and — where you have allowed it above — stops and restarts it. Opening it to users means users who can already change this device; a read-only login still cannot.

> **DE** Standardmäßig nur Administratoren. Der Funktionstest ändert Einstellungen am Wechselrichter und setzt sie zurück und – wo du es oben erlaubt hast – stoppt und startet ihn neu. Ihn für Benutzer zu öffnen bedeutet Benutzer, die dieses Gerät bereits ändern dürfen; ein Konto mit reinem Lesezugriff kann es weiterhin nicht.

### `options.step.init.sections.cluster.name`

> **EN** Inverters that belong together

> **DE** Zusammengehörige Wechselrichter

### `options.step.init.sections.cluster.description`

> **EN** Inverters that feed the same house behind one grid meter can be added up. Name them, and a Site appears beside them with the PV, house load and consumption of the whole house. A master and its slaves are joined by Sungrow's own communication cable; a hybrid behind the same meter without that cable works on its own. Configure on the Site changes the answer afterwards. Leave all fields empty if this inverter stands alone.

> **DE** Wechselrichter, die hinter einem gemeinsamen Netzzähler dasselbe Haus speisen, lassen sich zusammenzählen. Gib sie an, dann erscheint neben ihnen eine „Anlage“ mit PV, Hauslast und Verbrauch des ganzen Hauses. Ein Master und seine Slaves sind über Sungrows eigene Kommunikationsleitung verbunden; ein Hybrid hinter demselben Zähler ohne diese Leitung arbeitet für sich. Danach ändert „Konfigurieren“ an der Anlage die Antwort. Lass alle Felder leer, wenn dieser Wechselrichter für sich steht.

### `options.step.init.sections.cluster.data.master`

> **EN** Inverter with the grid meter (master)

> **DE** Wechselrichter mit dem Netzzähler (Master)

### `options.step.init.sections.cluster.data.slaves`

> **EN** Slaves

> **DE** Slaves

### `options.step.init.sections.cluster.data.independent`

> **EN** Other Sungrow hybrids on their own

> **DE** Weitere Sungrow-Hybride, die für sich arbeiten

### `options.step.init.sections.cluster.data_description.master`

> **EN** The inverter the grid meter is wired to. With slaves, that is the master.

> **DE** Der Wechselrichter, an dem der Netzzähler hängt. Mit Slaves ist das der Master.

### `options.step.init.sections.cluster.data_description.slaves`

> **EN** Every inverter that follows this master over Sungrow's own communication cable.

> **DE** Jeder Wechselrichter, der diesem Master über Sungrows eigene Kommunikationsleitung folgt.

### `options.step.init.sections.cluster.data_description.independent`

> **EN** Every other Sungrow hybrid behind the same grid meter that works without that cable, such as one added later. Not one with a grid meter of its own.

> **DE** Jeder weitere Sungrow-Hybrid hinter demselben Netzzähler, der ohne diese Leitung arbeitet, etwa ein später ergänzter. Keiner mit eigenem Netzzähler.

### `options.step.init.sections.external.name`

> **EN** Another inverter on the same supply

> **DE** Ein weiterer Wechselrichter an derselben Einspeisung

### `options.step.init.sections.external.description`

> **EN** {external}

> **DE** {external}

### `options.step.init.sections.external.data.external_sources`

> **EN** Power sensors for the other generation

> **DE** Leistungssensoren für die andere Erzeugung

### `options.step.init.sections.external.data.meter_channel_2`

> **EN** What is on the meter's channel 2?

> **DE** Was hängt an Kanal 2 des Zählers?

### `options.step.init.sections.external.data.make_site`

> **EN** Show the whole house on a Site

> **DE** Das ganze Haus als Anlage zeigen

### `options.step.init.sections.external.data_description.external_sources`

> **EN** Only power sensors are listed. Pick every one that reports generation this Sungrow cannot see, of inverters behind the same grid meter only: one with a grid meter of its own would make the load read too high. Leave empty to switch the correction off.

> **DE** Nur Leistungssensoren werden aufgelistet. Wähle jeden, der Erzeugung meldet, die dieser Sungrow nicht sehen kann, aber nur von Wechselrichtern hinter demselben Netzzähler: Einer mit eigenem Netzzähler würde die Last zu hoch erscheinen lassen. Leer lassen, um die Korrektur auszuschalten.

### `options.step.init.sections.external.data_description.meter_channel_2`

> **EN** Your meter's second channel measures power, and nothing the inverter reports says what it is on. Another inverter: an array whose output runs through that clamp, such as an AC-coupled one; its output is added to the two corrected sensors, as the power sensors above are, without an integration for it. A load in the house: nothing to correct, as the house load already holds it. Not set: nothing changes.

> **DE** Der zweite Kanal deines Zählers misst Leistung, und nichts, was der Wechselrichter meldet, sagt, woran er hängt. Ein anderer Wechselrichter: eine Anlage, deren Leistung durch diese Messzange läuft, etwa eine AC-gekoppelte; ihre Leistung wird zu den beiden korrigierten Sensoren addiert wie die Leistungssensoren oben, ohne eine Integration dafür. Ein Verbraucher im Haus: nichts zu korrigieren, die Hauslast enthält ihn schon. Nicht festgelegt: nichts ändert sich.

### `options.step.init.sections.external.data_description.make_site`

> **EN** Adds a Site beside this inverter, with the PV, house load and consumption of the whole house, in kWh too. What you name here moves to it, and so do the two corrected sensors with their history; under Configure on the Site you then add the other inverter's energy sensors. Deleting the Site brings it all back here.

> **DE** Fügt neben diesem Wechselrichter eine „Anlage“ hinzu, mit PV, Hauslast und Verbrauch des ganzen Hauses, auch in kWh. Was du hier angibst, zieht dorthin um, ebenso die beiden korrigierten Sensoren mit ihrem Verlauf; unter „Konfigurieren“ an der Anlage gibst du dann die Energiesensoren des anderen Wechselrichters an. Löschst du die Anlage, kommt alles hierher zurück.

### `options.step.init.sections.advanced.name`

> **EN** Battery

> **DE** Batterie

### `options.step.init.sections.advanced.description`

> **EN** {advanced}

> **DE** {advanced}

### `options.step.init.sections.advanced.data.battery_max_power`

> **EN** Maximum battery charge power (W)

> **DE** Maximale Batterie-Ladeleistung (W)

### `options.step.init.sections.advanced.data.battery_capacity_reported`

> **EN** Capacity the inverter reports (kWh)

> **DE** Vom Wechselrichter gemeldete Kapazität (kWh)

### `options.step.init.sections.advanced.data.battery_capacity`

> **EN** Battery capacity override (kWh)

> **DE** Batteriekapazität überschreiben (kWh)

### `options.step.init.sections.advanced.data_description.battery_max_power`

> **EN** 0 means work it out: a Sungrow pack is identified from the capacity it reports and looked up against its datasheet, and any other pack that reports a BMS charge current gets that instead. Set a value to override either.

> **DE** 0 heißt selbst ermitteln: Ein Sungrow-Pack wird anhand der gemeldeten Kapazität erkannt und im Datenblatt nachgeschlagen, und jeder andere Pack, der einen BMS-Ladestrom meldet, bekommt stattdessen diesen. Setze einen Wert, um beides zu überschreiben.

### `options.step.init.sections.advanced.data_description.battery_capacity_reported`

> **EN** Read from the inverter when this page opened. Shown for comparison, never saved.

> **DE** Beim Öffnen dieser Seite vom Wechselrichter gelesen. Nur zum Vergleich, wird nie gespeichert.

### `options.step.init.sections.advanced.data_description.battery_capacity`

> **EN** Leave empty to use the capacity the inverter reports. Fill it in if the inverter reports none, or to use your battery's usable capacity from its datasheet. Used for the three battery charge sensors only; it never changes how a Sungrow pack is recognised or how much power the integration lets you set.

> **DE** Leer lassen, um die vom Wechselrichter gemeldete Kapazität zu verwenden. Ausfüllen, wenn der Wechselrichter keine meldet, oder um die nutzbare Kapazität aus dem Datenblatt deines Akkus zu verwenden. Wirkt nur auf die drei Sensoren für die Batterieladung; es ändert nie, wie ein Sungrow-Pack erkannt wird oder wie viel Leistung die Integration dich einstellen lässt.

### `options.step.init.sections.diagnosis.name`

> **EN** Contribute a capability diagnosis

> **DE** Eine Funktionsdiagnose beisteuern

### `options.step.init.sections.diagnosis.description`

> **EN** {diagnosis}

> **DE** {diagnosis}

### `options.step.init.sections.diagnosis.data.reporter`

> **EN** Your name or handle

> **DE** Dein Name oder Pseudonym

### `options.step.init.sections.diagnosis.data.diagnosis_transport`

> **EN** How this inverter is connected

> **DE** Wie dieser Wechselrichter angebunden ist

### `options.step.init.sections.diagnosis.data.diagnosis_proxy`

> **EN** Is a Modbus proxy in the path?

> **DE** Befindet sich ein Modbus-Proxy im Pfad?

### `options.step.init.sections.diagnosis.data.diagnosis_pollers`

> **EN** Anything else polling this inverter?

> **DE** Fragt noch etwas anderes diesen Wechselrichter ab?

### `options.step.init.sections.diagnosis.data.diagnosis_other_inverter`

> **EN** Is there another inverter here that is not a Sungrow?

> **DE** Gibt es hier einen weiteren Wechselrichter, der kein Sungrow ist?

### `options.step.init.sections.diagnosis.data.diagnosis_battery`

> **EN** Battery make and model

> **DE** Hersteller und Modell der Batterie

### `options.step.init.sections.diagnosis.data.diagnosis_comment`

> **EN** Anything else worth knowing

> **DE** Sonst noch etwas Wissenswertes

### `options.step.init.sections.diagnosis.data.diagnosis_register_dump`

> **EN** Also sweep the raw register bands (about five minutes)

> **DE** Auch die rohen Registerbereiche durchsuchen (etwa fünf Minuten)

### `options.step.init.sections.diagnosis.data.register_dump`

> **EN** Include a raw register dump in diagnostics

> **DE** Rohen Registerauszug in die Diagnose aufnehmen

### `options.step.init.sections.diagnosis.data_description.reporter`

> **EN** Credited in the published reading, and who gets asked if a row raises a question. Leave empty to contribute anonymously.

> **DE** Wird in der veröffentlichten Messung genannt und gefragt, wenn eine Zeile Fragen aufwirft. Leer lassen, um anonym beizutragen.

### `options.step.init.sections.diagnosis.data_description.diagnosis_transport`

> **EN** Cable against dongle is measured already. What only you know is whether a dongle (WiNet-S or WiNet-S2) is on its Ethernet socket or its WiFi — it does not tell us which, so "not sure" is a real answer and better than a guess.

> **DE** Kabel gegenüber Dongle ist bereits gemessen. Nur du weißt, ob ein Dongle (WiNet-S oder WiNet-S2) an seiner Ethernet-Buchse oder per WLAN hängt – er verrät es uns nicht, daher ist "nicht sicher" eine echte Antwort und besser als eine Vermutung.

### `options.step.init.sections.diagnosis.data_description.diagnosis_proxy`

> **EN** modbus-proxy, evcc's proxy, a Home Assistant add-on. A proxy holds one connection and lends it out, so it changes what a dropped register means — and it rebuilds every frame, which can hide or create the frame quirks this project tracks.

> **DE** modbus-proxy, der Proxy von evcc, ein Home-Assistant-Add-on. Ein Proxy hält eine Verbindung und verleiht sie weiter, was die Bedeutung eines ausgefallenen Registers verändert – und er baut jeden Frame neu auf, was die Frame-Eigenheiten, die dieses Projekt verfolgt, verbergen oder erzeugen kann.

### `options.step.init.sections.diagnosis.data_description.diagnosis_pollers`

> **EN** This Home Assistant is recorded automatically. What matters here is anything else: another Home Assistant, the YAML package, evcc, a logger. An inverter grants very few connections, and two clients competing for one looks exactly like a broken register.

> **DE** Dieses Home Assistant wird automatisch erfasst. Wichtig ist hier alles andere: ein anderes Home Assistant, das YAML-Paket, evcc, ein Logger. Ein Wechselrichter gewährt sehr wenige Verbindungen, und zwei Clients, die um eine konkurrieren, sehen genau wie ein defektes Register aus.

### `options.step.init.sections.diagnosis.data_description.diagnosis_other_inverter`

> **EN** Your Sungrow does not measure how much your house is using — it works it out from its own output plus what the grid meter says is coming in. A second inverter feeding the same meter therefore makes every load figure too low, by exactly what that inverter is producing, while everything else reads normally. No register can tell us: the Sungrow cannot see it. Say yes and we will ask what it is.

> **DE** Dein Sungrow misst nicht, wie viel dein Haus verbraucht – er errechnet es aus seiner eigenen Leistung plus dem, was der Netzzähler als Bezug meldet. Ein zweiter Wechselrichter am selben Zähler macht daher jeden Lastwert um genau dessen Erzeugung zu niedrig, während alles andere normal aussieht. Kein Register kann uns das sagen: Der Sungrow sieht ihn nicht. Antworte mit Ja, dann fragen wir, was es ist.

### `options.step.init.sections.diagnosis.data_description.diagnosis_battery`

> **EN** No register reports it. "SBR096" or "Pylontech Force H1, 14.4 kWh" is more useful than a capacity the inverter already reports.

> **DE** Kein Register meldet das. "SBR096" oder "Pylontech Force H1, 14,4 kWh" ist nützlicher als eine Kapazität, die der Wechselrichter ohnehin meldet.

### `options.step.init.sections.diagnosis.data_description.diagnosis_comment`

> **EN** Anything unusual about the installation — a cluster, a second inverter, a wallbox, a firmware update you remember.

> **DE** Alles Ungewöhnliche an der Anlage – ein Verbund, ein zweiter Wechselrichter, eine Wallbox, ein Firmware-Update, an das du dich erinnerst.

### `options.step.init.sections.diagnosis.data_description.diagnosis_register_dump`

> **EN** On, and worth turning off if you are in a hurry. Without it a diagnosis reads the registers this integration already knows about and takes a couple of seconds. With it, it also sweeps 2197 addresses across eighteen bands, including the ones no specification documents — which is how every undocumented register this project knows was found. That is slow because an address with nothing behind it goes quiet rather than refusing, so each empty one costs a full timeout: about five minutes on a direct cable, and considerably longer through a WiNet-S or a VPN. Your inverter keeps being polled throughout, and the diagnosis button on the device page shows how far along it is.

> **DE** An, und besser auszuschalten, wenn du es eilig hast. Ohne sie liest die Diagnose die Register, die diese Integration bereits kennt, und braucht ein paar Sekunden. Mit ihr durchsucht sie zusätzlich 2197 Adressen in achtzehn Bereichen, auch die, die keine Spezifikation dokumentiert – so wurde jedes undokumentierte Register gefunden, das dieses Projekt kennt. Das ist langsam, weil eine Adresse ohne Inhalt verstummt statt abzulehnen, sodass jede leere ein volles Timeout kostet: etwa fünf Minuten am direkten Kabel und deutlich länger über ein WiNet-S oder ein VPN. Dein Wechselrichter wird die ganze Zeit weiter abgefragt, und die Diagnose-Schaltfläche auf der Geräteseite zeigt den Fortschritt.

### `options.step.init.sections.diagnosis.data_description.register_dump`

> **EN** Not the sweep above: this one adds every mapped register's raw value to Download diagnostics on the device page, which describes this setup without the serial number, and with no address but a home-network one. Only useful when a value looks wrong and the decoding itself is in question. Producing it is a second full read of the register map on top of normal polling, which is slow over a WiNet-S dongle, so leave it off unless you have been asked for it.

> **DE** Nicht der Durchlauf darüber: Dies fügt den Rohwert jedes abgebildeten Registers zu „Diagnosedaten herunterladen“ auf der Geräteseite hinzu, die diese Einrichtung ohne Seriennummer und ohne Adresse außer einer aus dem Heimnetz beschreibt. Nur nützlich, wenn ein Wert falsch aussieht und die Dekodierung selbst in Frage steht. Ihn zu erzeugen ist ein zweiter vollständiger Lesedurchlauf der Registerkarte zusätzlich zur normalen Abfrage, was über einen WiNet-S-Dongle langsam ist, lass es also aus, außer jemand hat danach gefragt.

### `options.step.init.sections.capability_test.name`

> **EN** What the capability test may do

> **DE** Was der Funktionstest darf

### `options.step.init.sections.capability_test.description`

> **EN** An extended test, started on the device page with "Diagnosis: start", writes each setting, reads it straight back against Sungrow's specification and puts your value back: the only way to catch a value written at ten times what you asked. Anything that could not be put back becomes a repair that restores it. The switches below go further, and each is on until you switch it off, except the last, which moves the inverter's clock: pressing Start in an extended mode is your consent. What you switch off stays off.

> **DE** Ein erweiterter Test, auf der Geräteseite mit „Diagnose: starten“ gestartet, schreibt jede Einstellung, liest sie sofort gegen Sungrows Spezifikation zurück und setzt deinen Wert wieder ein: die einzige Möglichkeit, einen Wert zu finden, der mit dem Zehnfachen des Gewünschten geschrieben wurde. Alles, was nicht zurückgesetzt werden konnte, wird zu einer Reparatur, die es wiederherstellt. Die Schalter unten gehen weiter, und jeder ist an, bis du ihn ausschaltest, außer dem letzten, der die Uhr des Wechselrichters verstellt: Starten in einem erweiterten Modus ist deine Zustimmung. Was du ausschaltest, bleibt aus.

### `options.step.init.sections.capability_test.data.capability_test_restart`

> **EN** Stop and restart the inverter

> **DE** Wechselrichter stoppen und neu starten

### `options.step.init.sections.capability_test.data.capability_test_export_limit`

> **EN** Switch feed-in limitation on

> **DE** Einspeisebegrenzung einschalten

### `options.step.init.sections.capability_test.data.capability_test_pv_cut`

> **EN** Cut PV generation for about a minute

> **DE** PV-Erzeugung etwa eine Minute abschalten

### `options.step.init.sections.capability_test.data.capability_test_charge_window`

> **EN** Set a forced-charging window around now

> **DE** Zwangslade-Fenster um jetzt setzen

### `options.step.init.sections.capability_test.data.capability_test_discharge_window`

> **EN** Move the discharge windows away from now

> **DE** Entladefenster von jetzt weg verschieben

### `options.step.init.sections.capability_test.data.capability_test_import_limit`

> **EN** Limit grid import during a short forced charge

> **DE** Netzbezug während kurzer Zwangsladung begrenzen

### `options.step.init.sections.capability_test.data.capability_test_ems_heartbeat`

> **EN** Charge under External EMS until its heartbeat runs out

> **DE** Laden im Modus „Externes EMS“, bis der Heartbeat abläuft

### `options.step.init.sections.capability_test.data.capability_test_clock`

> **EN** Experimental: set the inverter's clock a minute ahead and back

> **DE** Experimentell: Uhr des Wechselrichters eine Minute vor- und zurückstellen

### `options.step.init.sections.capability_test.data.capability_test_sg_limitation`

> **EN** Switch the power limitation on and change it

> **DE** Leistungsbegrenzung einschalten und ändern

### `options.step.init.sections.capability_test.data.capability_test_sg_start_stop`

> **EN** Stop the string inverter and start it again

> **DE** String-Wechselrichter stoppen und wieder starten

### `options.step.init.sections.capability_test.data.capability_test_wallbox`

> **EN** Experimental: test the wallbox's charging at the inverter while a car charges

> **DE** Experimentell: das Laden der Wallbox am Wechselrichter testen, während ein Auto lädt

### `options.step.init.sections.capability_test.data.wallbox_max_amps`

> **EN** Highest charging current in the test

> **DE** Höchster Ladestrom im Test

### `options.step.init.sections.capability_test.data_description.capability_test_restart`

> **EN** On unless you switch it off. With this on, the test writes the stop register, waits for the inverter to report itself stopped, starts it again and times all three transitions, so each model's figures are on record.
>
> While it is stopped you generate nothing, the battery neither charges nor discharges, and anything on a backup circuit loses power. Measured so far: stopped within about 2 seconds, running again after 3 to 4 minutes in daylight and over 6 at night, generating up to 20 seconds later. The inverter is never left stopped: the start is retried on fresh connections, it is started again if Home Assistant shuts down mid-test, and if all of that fails you get a repair that starts it.

> **DE** An, sofern du es nicht ausschaltest. Mit dieser Einstellung schreibt der Test das Stoppregister, wartet, bis sich der Wechselrichter als gestoppt meldet, startet ihn wieder und misst alle drei Übergänge, damit die Zahlen jedes Modells festgehalten sind.
>
> Während er gestoppt ist, erzeugst du nichts, die Batterie lädt und entlädt nicht, und alles am Backup-Ausgang verliert die Versorgung. Bisher gemessen: gestoppt nach etwa 2 Sekunden, wieder in Betrieb nach 3 bis 4 Minuten bei Tageslicht und über 6 nachts, Erzeugung bis zu 20 Sekunden später. Der Wechselrichter bleibt nie gestoppt: Der Start wird über frische Verbindungen wiederholt, er wird erneut gestartet, wenn Home Assistant mitten im Test herunterfährt, und schlägt all das fehl, bekommst du eine Reparatur, die ihn startet.

### `options.step.init.sections.capability_test.data_description.capability_test_export_limit`

> **EN** On unless you switch it off. Where you already limit feed-in, the test uses that and this changes nothing. With this on it may also switch the limit on for about a minute where you do not.
>
> It is the one setting whose failed restore costs you something ongoing rather than just accuracy: an export limit that did not get switched back means you feed in less than you could. If that happens you get a repair here that switches it back.

> **DE** An, sofern du es nicht ausschaltest. Wo du die Einspeisung bereits begrenzt, nutzt der Test diese Begrenzung und das ändert nichts. Mit dieser Einstellung darf er die Begrenzung dort, wo du keine hast, für etwa eine Minute einschalten.
>
> Es ist die eine Einstellung, deren fehlgeschlagene Wiederherstellung dich etwas Dauerhaftes kostet statt nur Genauigkeit: Eine nicht zurückgeschaltete Einspeisebegrenzung heißt, du speist weniger ein, als du könntest. Passiert das, bekommst du hier eine Reparatur, die sie zurückschaltet.

### `options.step.init.sections.capability_test.data_description.capability_test_pv_cut`

> **EN** On unless you switch it off. With this on, and where your inverter answers register 31211, the test writes the code that stops PV generation, checks that DC power falls to zero, and allows PV again. Generation stops for about half a minute and takes up to a minute more to come back while the inverter searches for its operating point again; the battery and the grid cover the house meanwhile.
>
> This register is not in Sungrow's documentation, which is why the **Cut PV generation** switch is offered only on firmware where this check has passed. A run on yours is how your firmware gets on that list.

> **DE** An, sofern du es nicht ausschaltest. Mit dieser Einstellung und wo dein Wechselrichter Register 31211 beantwortet, schreibt der Test den Code, der die PV-Erzeugung stoppt, prüft, dass die DC-Leistung auf null fällt, und erlaubt PV wieder. Die Erzeugung stoppt für etwa eine halbe Minute und braucht bis zu eine Minute mehr, um zurückzukommen, während der Wechselrichter seinen Arbeitspunkt neu sucht; Batterie und Netz versorgen das Haus in der Zwischenzeit.
>
> Dieses Register steht nicht in Sungrows Dokumentation, weshalb der Schalter **PV-Erzeugung abschalten** nur für Firmware angeboten wird, auf der diese Prüfung bestanden wurde. Ein Lauf auf deiner ist der Weg, wie deine Firmware auf diese Liste kommt.

### `options.step.init.sections.capability_test.data_description.capability_test_charge_window`

> **EN** On unless you switch it off. With this on, and where your inverter has the forced-charging schedule and it is off, the test writes a window around the inverter's own clock with a target a few percent above the battery, switches the schedule on, checks that the battery starts charging, and switches it off again. The battery charges for a minute or two, from the grid if there is no sun. Every word of the schedule is put back afterwards. Skipped where your own schedule is on.

> **DE** An, sofern du es nicht ausschaltest. Mit dieser Einstellung und wo dein Wechselrichter den Zwangslade-Zeitplan hat und dieser aus ist, schreibt der Test ein Fenster um die eigene Uhr des Wechselrichters mit einem Ziel einige Prozent über der Batterie, schaltet den Zeitplan ein, prüft, dass die Batterie zu laden beginnt, und schaltet ihn wieder aus. Die Batterie lädt ein bis zwei Minuten, aus dem Netz, wenn keine Sonne scheint. Jedes Wort des Zeitplans wird danach zurückgesetzt. Übersprungen, wo dein eigener Zeitplan an ist.

### `options.step.init.sections.capability_test.data_description.capability_test_discharge_window`

> **EN** On unless you switch it off. With this on, and where your inverter answers the discharge schedules (registers 33151-33187), the test moves every weekday and weekend discharge window away from now, checks that the battery stops discharging, and puts every window back. For a minute or two the house imports instead of using the battery.
>
> These registers are not in Sungrow's documentation, which is why they are offered only as readings. A run on yours is the evidence that writing them does what it should.

> **DE** An, sofern du es nicht ausschaltest. Mit dieser Einstellung und wo dein Wechselrichter die Entladezeitpläne beantwortet (Register 33151–33187), verschiebt der Test jedes Entladefenster an Werktagen und am Wochenende von jetzt weg, prüft, dass die Batterie nicht mehr entlädt, und setzt jedes Fenster zurück. Ein bis zwei Minuten bezieht das Haus Strom, statt die Batterie zu nutzen.
>
> Diese Register stehen nicht in Sungrows Dokumentation, weshalb sie nur als Messwerte angeboten werden. Ein Lauf auf deiner ist der Beleg, dass Schreiben darauf tut, was es soll.

### `options.step.init.sections.capability_test.data_description.capability_test_import_limit`

> **EN** On unless you switch it off. With this on, and where your inverter answers register 32998, the grid import limit, the test force-charges the battery, sets the limit halfway between what the house then imports and what it would import without the charge, checks that grid import comes down to it, and puts your limit back. It then writes three limits at the ends of the range once each, to record which ones the inverter refuses. The battery charges for about two minutes, from the grid if there is no sun.
>
> This register is not in Sungrow's documentation, which is why it is offered only as a reading. A run on yours is the evidence that writing it does what it should.

> **DE** An, sofern du es nicht ausschaltest. Mit dieser Einstellung und wo dein Wechselrichter Register 32998 beantwortet, das Netzbezugslimit, lädt der Test die Batterie zwangsweise, setzt das Limit auf die Mitte zwischen dem, was das Haus dann bezieht, und dem, was es ohne die Ladung beziehen würde, prüft, dass der Netzbezug darauf sinkt, und setzt dein Limit zurück. Danach schreibt er drei Limits an den Enden des Bereichs je einmal, um festzuhalten, welche der Wechselrichter ablehnt. Die Batterie lädt etwa zwei Minuten, aus dem Netz, wenn keine Sonne scheint.
>
> Dieses Register steht nicht in Sungrows Dokumentation, weshalb es nur als Messwert angeboten wird. Ein Lauf auf deiner ist der Beleg, dass Schreiben darauf tut, was es soll.

### `options.step.init.sections.capability_test.data_description.capability_test_ems_heartbeat`

> **EN** On unless you switch it off. With this on, the test puts the inverter in External EMS mode, charges the battery and sets the heartbeat, register 13080, to 40 seconds. It then writes nothing more and checks that the inverter ends the charge by itself when the heartbeat runs out. The battery charges for about 40 seconds, from the grid if there is no sun; the charge is then stopped in any case and your EMS mode put back. Skipped where the inverter is already in External EMS or VPP, because another controller is running it.
>
> The **External EMS heartbeat** can be set only on firmware where this was watched; elsewhere it is only a reading. A run on yours is how your firmware gets on that list.

> **DE** An, sofern du es nicht ausschaltest. Mit dieser Einstellung versetzt der Test den Wechselrichter in den Modus „Externes EMS“, lädt die Batterie und setzt den Heartbeat, Register 13080, auf 40 Sekunden. Danach schreibt er nichts mehr und prüft, dass der Wechselrichter die Ladung von selbst beendet, wenn der Heartbeat abläuft. Die Batterie lädt etwa 40 Sekunden, aus dem Netz, wenn keine Sonne scheint; danach wird die Ladung in jedem Fall gestoppt und dein EMS-Modus zurückgesetzt. Übersprungen, wo der Wechselrichter schon in „Externes EMS“ oder „VPP“ läuft, weil ihn dann eine andere Steuerung führt.
>
> Der **Heartbeat externes EMS** lässt sich nur auf Firmware einstellen, auf der das beobachtet wurde; sonst ist er nur ein Messwert. Ein Lauf auf deiner ist der Weg, wie deine Firmware auf diese Liste kommt.

### `options.step.init.sections.capability_test.data_description.capability_test_clock`

> **EN** Off until you switch it on. With this on, the test sets the inverter's own clock a minute ahead for about 15 seconds, checks that it runs on from there, and then gives it back exactly the offset it had. The inverter's schedules and its daily counters run on that clock, so nothing is written in the hour either side of its midnight.
>
> **Set clock to Home Assistant time** is offered only on an inverter where this was watched.

> **DE** Aus, bis du es einschaltest. Mit dieser Einstellung stellt der Test die eigene Uhr des Wechselrichters für etwa 15 Sekunden eine Minute vor, prüft, dass sie von dort weiterläuft, und gibt ihr dann genau die Abweichung zurück, die sie vorher hatte. Die Zeitpläne und Tageszähler des Wechselrichters laufen nach dieser Uhr, deshalb wird in der Stunde vor und nach ihrer Mitternacht nichts geschrieben.
>
> **Uhr auf Home-Assistant-Zeit stellen** gibt es nur an einem Wechselrichter, an dem das beobachtet wurde.

### `options.step.init.sections.capability_test.data_description.capability_test_sg_limitation`

> **EN** On unless you switch it off. Only on an SG string inverter. With this on, the test switches the power limitation on, writes a setting and reads it back; in daylight it also limits the output to about half of what it makes for half a minute and watches it follow. Your switch and setting are put back afterwards, the setting first.

> **DE** An, sofern du es nicht ausschaltest. Nur bei einem SG-String-Wechselrichter. Damit schaltet der Test die Leistungsbegrenzung ein, schreibt einen Wert und liest ihn zurück; bei Tageslicht begrenzt er die Leistung außerdem eine halbe Minute auf etwa die Hälfte dessen, was er gerade erzeugt, und beobachtet, ob sie folgt. Dein Schalter und dein Wert werden danach zurückgeschrieben, der Wert zuerst.

### `options.step.init.sections.capability_test.data_description.capability_test_sg_start_stop`

> **EN** Off unless you switch it on. Only on an SG string inverter, and only while it is running in daylight. With this on, the test sends the stop command, waits until the inverter reports stopped, then starts it again and waits until it feeds in again. Generation pauses for a few minutes. If it is not seen running, the test keeps sending the start and tells you in Repairs.

> **DE** Aus, sofern du es nicht einschaltest. Nur bei einem SG-String-Wechselrichter und nur, während er bei Tageslicht läuft. Damit sendet der Test den Stoppbefehl, wartet, bis der Wechselrichter gestoppt meldet, startet ihn wieder und wartet, bis er wieder einspeist. Die Erzeugung pausiert einige Minuten. Läuft er danach nicht, sendet der Test weiter den Start und meldet es unter Reparaturen.

### `options.step.init.sections.capability_test.data_description.capability_test_wallbox`

> **EN** Off until you switch it on. Offered where this inverter reads a Sungrow wallbox behind its WiNet-S, which means the inverter manages it. With this on, an extended test with a car charging writes the **inverter's** EV charger settings, never the wallbox's own: user-defined mode, a charging current of 6, 8 and 10 A (never above the highest charging current below), 5 A for the inverter to refuse, and a stop and start. It watches what the car draws and puts the inverter's settings back, the charge included. **A charge in progress changes current and is stopped for about 15 seconds.** Without a car charging this part waits; in *continuous mode* it starts by itself when a car charges, until each question has an answer. The wallbox controls on the inverter are offered only on firmware where this was watched; a run on yours is how your firmware gets on that list.

> **DE** Aus, bis du es einschaltest. Angeboten, wo dieser Wechselrichter eine Sungrow-Wallbox hinter seinem WiNet-S liest; dann verwaltet der Wechselrichter sie. Eingeschaltet schreibt ein erweiterter Test bei ladendem Auto die Ladeeinstellungen **des Wechselrichters**, nie die eigenen der Wallbox: benutzerdefinierter Modus, ein Ladestrom von 6, 8 und 10 A (nie über dem höchsten Ladestrom unten), 5 A, die der Wechselrichter ablehnen soll, und ein Stopp und Start. Er beobachtet, was das Auto zieht, und setzt die Einstellungen des Wechselrichters zurück, die Ladung eingeschlossen. **Eine laufende Ladung ändert ihren Strom und wird für etwa 15 Sekunden gestoppt.** Ohne ladendes Auto wartet dieser Teil; im *kontinuierlichen Modus* startet er von selbst, wenn ein Auto lädt, bis jede Frage eine Antwort hat. Die Wallbox-Steuerungen am Wechselrichter werden nur auf Firmware angeboten, auf der das beobachtet wurde; ein Lauf auf deiner bringt deine Firmware auf diese Liste.

### `options.step.init.sections.capability_test.data_description.wallbox_max_amps`

> **EN** The most current the wallbox test may offer a car, never more than the wallbox's own rating. Left empty it is 10 A. Set it to what your installation and your car can take.

> **DE** Der höchste Strom, den der Wallbox-Test einem Auto anbieten darf, nie mehr als die Nennleistung der Wallbox. Leer sind es 10 A. Stelle ein, was deine Installation und dein Auto vertragen.

### `options.step.promote.title`

> **EN** Set up the devices

> **DE** Die Geräte einrichten

### `options.step.promote.description`

> **EN** Home Assistant found **{count} entities** from the legacy YAML package `modbus_sungrow.yaml`, such as `{example}`. Your recorder history, your statistics and every dashboard card are stored against those entity IDs.
>
> **Move to new IDs, with their history** gives the entities this inverter's own IDs, such as `{new_example}`, and brings their history and statistics along. Where the inverter has an area, Home Assistant puts the area's name in front. Dashboards, automations and the Energy dashboard keep the old IDs until you change them there; a repair lists every old ID beside its new one.
>
> **Keep the old IDs** takes those IDs over. History and statistics carry on and your dashboards keep working unchanged.
>
> **Start fresh** gives this inverter new IDs without any history. The old history stays under the old IDs, and your dashboards keep pointing at it.
>
> Nothing is copied and nothing is deleted, and the entities are identical in every other respect.
>
> An AI assistant (Claude Code, Codex, Gemini CLI, …) can walk you through the rest of the move: ask it to follow [the migration skill]({migration_skill}). It reads first and asks before every change.

> **DE** Home Assistant hat **{count} Entitäten** aus dem veralteten YAML-Paket `modbus_sungrow.yaml` gefunden, zum Beispiel `{example}`. Dein Recorder-Verlauf, deine Statistiken und jede Dashboard-Karte sind an diese Entitäts-IDs gebunden.
>
> **Auf neue IDs umziehen, mit Verlauf** gibt den Entitäten eigene IDs dieses Wechselrichters, zum Beispiel `{new_example}`, und nimmt Verlauf und Statistiken mit. Hat der Wechselrichter einen Bereich, stellt Home Assistant dessen Namen voran. Dashboards, Automationen und das Energie-Dashboard behalten die alten IDs, bis du sie dort änderst; eine Reparatur listet jede alte ID neben ihrer neuen.
>
> **Die alten IDs behalten** übernimmt diese IDs. Verlauf und Statistiken laufen weiter und deine Dashboards funktionieren unverändert.
>
> **Neu beginnen** gibt diesem Wechselrichter neue IDs ohne Verlauf. Der alte Verlauf bleibt unter den alten IDs, und deine Dashboards zeigen weiterhin darauf.
>
> Es wird nichts kopiert und nichts gelöscht, und in jeder anderen Hinsicht sind die Entitäten identisch.
>
> Ein KI-Assistent (Claude Code, Codex, Gemini CLI, …) führt dich durch den Rest des Umzugs: lass ihn [dem Migrations-Skill]({migration_skill}) folgen. Er liest zuerst und fragt vor jeder Änderung.

### `options.step.slot_unknown.title`

> **EN** Set up the devices

> **DE** Die Geräte einrichten

### `options.step.other_inverter.title`

> **EN** What is the other inverter?

> **DE** Welcher ist der andere Wechselrichter?

### `options.step.other_inverter.description`

> **EN** The make, and its size if you know it — *Fronius Symo 8.2*, or *5 kW string inverter on the south roof*. The size is the useful part: it says how large the gap in the load figures is.
>
> This goes into the document, so leave out serial numbers, addresses and names. You can leave it blank.

> **DE** Der Hersteller und, falls bekannt, die Größe – *Fronius Symo 8.2* oder *5-kW-String-Wechselrichter auf dem Süddach*. Die Größe ist der nützliche Teil: Sie sagt, wie groß die Lücke in den Lastwerten ist.
>
> Das gelangt in das Dokument, lass deshalb Seriennummern, Adressen und Namen weg. Du kannst es leer lassen.

### `options.step.other_inverter.data.diagnosis_other_inverter_detail`

> **EN** The other inverter

> **DE** Der andere Wechselrichter

### `options.step.entity_ids_legacy.title`

> **EN** Move to the YAML package's entity IDs

> **DE** Zu den Entitäts-IDs des YAML-Pakets wechseln

### `options.step.entity_ids_legacy.description`

> **EN** The entities take the IDs `modbus_sungrow.yaml` gave them, such as `sensor.total_dc_power` — the IDs existing dashboards and years of history are stored against.
>
> - **{renames}** move, history and statistics with them:{renames_examples}
> - **{joins}** continue the YAML package's history under its ids; what was recorded under the current ids stays there:{joins_examples}
> - **{archives}** ids already hold older history, which is renamed aside first, not deleted:{archives_examples}
> - **{dropped}** raw sensors exist with legacy ids only and are removed; their history stays where it is.
> - **{kept}** stay where they are: on an id you chose yourself, or because another entity holds the one they would move to:{kept_examples}
>
> Nothing is copied and nothing is deleted. Names, areas and other settings you gave the entities stay with them. Dashboards, automations and scripts that use the old IDs are not rewritten, so check them afterwards.

> **DE** Die Entitäten erhalten die IDs, die `modbus_sungrow.yaml` ihnen gab, etwa `sensor.total_dc_power` – die IDs, an die bestehende Dashboards und jahrelanger Verlauf gebunden sind.
>
> - **{renames}** ziehen um, Verlauf und Statistiken mit ihnen:{renames_examples}
> - **{joins}** führen den Verlauf des YAML-Pakets unter dessen IDs fort; was unter den aktuellen IDs aufgezeichnet wurde, bleibt dort:{joins_examples}
> - **{archives}** IDs enthalten bereits älteren Verlauf, der zuerst beiseite umbenannt wird, nicht gelöscht:{archives_examples}
> - **{dropped}** Rohsensoren gibt es nur unter alten IDs; sie werden entfernt, ihr Verlauf bleibt, wo er ist.
> - **{kept}** bleiben, wo sie sind: auf einer selbst gewählten ID, oder weil eine andere Entität die ID hält, auf die sie umziehen würden:{kept_examples}
>
> Es wird nichts kopiert und nichts gelöscht. Namen, Bereiche und andere Einstellungen, die du den Entitäten gegeben hast, bleiben bei ihnen. Dashboards, Automationen und Skripte, die die alten IDs verwenden, werden nicht umgeschrieben, prüfe sie also danach.

### `options.step.entity_ids_modern.title`

> **EN** Move to device-scoped entity IDs

> **DE** Zu gerätebezogenen Entitäts-IDs wechseln

### `options.step.entity_ids_modern.description`

> **EN** The entities take IDs named after this device, such as `sensor.sh10rt_total_pv_input_power`. Their history and statistics move with them.
>
> - **{renames}** move, history and statistics with them:{renames_examples}
> - **{joins}** continue the YAML package's history under its ids; what was recorded under the current ids stays there:{joins_examples}
> - **{archives}** ids already hold older history, which is renamed aside first, not deleted:{archives_examples}
> - **{dropped}** raw sensors exist with legacy ids only and are removed; their history stays where it is.
> - **{kept}** stay where they are: on an id you chose yourself, or because another entity holds the one they would move to:{kept_examples}
>
> Nothing is copied and nothing is deleted. Names, areas and other settings you gave the entities stay with them. Dashboards, automations and scripts that use the old IDs are not rewritten, so check them afterwards.
>
> You can move back here at any time.

> **DE** Die Entitäten erhalten IDs, die nach diesem Gerät benannt sind, etwa `sensor.sh10rt_total_pv_input_power`. Ihr Verlauf und ihre Statistiken ziehen mit.
>
> - **{renames}** ziehen um, Verlauf und Statistiken mit ihnen:{renames_examples}
> - **{joins}** führen den Verlauf des YAML-Pakets unter dessen IDs fort; was unter den aktuellen IDs aufgezeichnet wurde, bleibt dort:{joins_examples}
> - **{archives}** IDs enthalten bereits älteren Verlauf, der zuerst beiseite umbenannt wird, nicht gelöscht:{archives_examples}
> - **{dropped}** Rohsensoren gibt es nur unter alten IDs; sie werden entfernt, ihr Verlauf bleibt, wo er ist.
> - **{kept}** bleiben, wo sie sind: auf einer selbst gewählten ID, oder weil eine andere Entität die ID hält, auf die sie umziehen würden:{kept_examples}
>
> Es wird nichts kopiert und nichts gelöscht. Namen, Bereiche und andere Einstellungen, die du den Entitäten gegeben hast, bleiben bei ihnen. Dashboards, Automationen und Skripte, die die alten IDs verwenden, werden nicht umgeschrieben, prüfe sie also danach.
>
> Du kannst jederzeit hierher zurückwechseln.

### `options.step.wallbox.title`

> **EN** Wallbox settings

> **DE** Wallbox-Einstellungen

### `options.step.wallbox.description`

> **EN** A wallbox read at its own address. If it moves, or has a better address, **Reconfigure** on the entry points it there.

> **DE** Eine Wallbox, die unter ihrer eigenen Adresse gelesen wird. Ändert sich die Adresse oder gibt es eine bessere, richtet **Neu konfigurieren** am Eintrag ihn darauf aus.

### `options.step.wallbox.sections.capability_test.name`

> **EN** What the wallbox capability test may do

> **DE** Was der Wallbox-Funktionstest darf

### `options.step.wallbox.sections.capability_test.description`

> **EN** An extended test, started on the device page with "Diagnosis: start", writes the wallbox's settings, reads each one back, watches what the car draws and puts your value back. It writes nothing until you switch it on here.

> **DE** Ein erweiterter Test, auf der Geräteseite mit „Diagnose: starten“ gestartet, schreibt die Einstellungen der Wallbox, liest jede zurück, beobachtet, was das Auto zieht, und setzt deinen Wert zurück. Er schreibt nichts, bis du ihn hier einschaltest.

### `options.step.wallbox.sections.capability_test.data.capability_test_wallbox`

> **EN** Experimental: write to the wallbox while a car charges

> **DE** Experimentell: auf die Wallbox schreiben, während ein Auto lädt

### `options.step.wallbox.sections.capability_test.data.wallbox_standalone`

> **EN** No inverter manages this wallbox

> **DE** Kein Wechselrichter verwaltet diese Wallbox

### `options.step.wallbox.sections.capability_test.data.wallbox_managed_by`

> **EN** Which inverter manages this wallbox?

> **DE** Welcher Wechselrichter verwaltet diese Wallbox?

### `options.step.wallbox.sections.capability_test.data.wallbox_max_amps`

> **EN** Highest charging current in the test

> **DE** Höchster Ladestrom im Test

### `options.step.wallbox.sections.capability_test.data_description.capability_test_wallbox`

> **EN** Off until you switch it on. A wallbox a hybrid inverter manages (its EV charger in iSolarCloud) ignores writes to its own settings, so where the inverter is set up here too, the test writes the **inverter's** EV charger settings instead: user-defined mode, a charging current of 6, 8 and 10 A (never above the highest charging current below), 5 A for the inverter to refuse, and a stop and start. It watches what the car draws and puts the inverter's settings back, the charge included. **A charge in progress changes current and is stopped for about 15 seconds.** A wallbox with no inverter set up here is not written. The checks wait for a car to charge, so a run is a few minutes of a charging session, repeated every 15 minutes in *continuous mode* until each question has an answer.

> **DE** Aus, bis du es einschaltest. Eine Wallbox, die ein Hybrid-Wechselrichter verwaltet (sein E-Auto-Ladegerät in iSolarCloud), ignoriert Schreibzugriffe auf ihre eigenen Einstellungen. Ist der Wechselrichter hier ebenfalls eingerichtet, schreibt der Test deshalb stattdessen die Ladeeinstellungen **des Wechselrichters**: benutzerdefinierter Modus, ein Ladestrom von 6, 8 und 10 A (nie über dem höchsten Ladestrom unten), 5 A, die der Wechselrichter ablehnen soll, und ein Stopp und Start. Er beobachtet, was das Auto zieht, und setzt die Einstellungen des Wechselrichters zurück, die Ladung eingeschlossen. **Eine laufende Ladung ändert ihren Strom und wird für etwa 15 Sekunden gestoppt.** Auf eine Wallbox ohne hier eingerichteten Wechselrichter wird nicht geschrieben. Die Prüfungen warten auf ein ladendes Auto; ein Lauf sind also einige Minuten einer Ladung, im *kontinuierlichen Modus* alle 15 Minuten wiederholt, bis jede Frage eine Antwort hat.

### `options.step.wallbox.sections.capability_test.data_description.wallbox_standalone`

> **EN** Off until you switch it on, and your answer rather than a guess. Where an inverter manages the wallbox (its EV charger in iSolarCloud) it rewrites the wallbox's own output current within seconds, so writing those registers measures nothing -- the test writes that inverter's settings instead. Switch this on only for a wallbox nothing else drives, and the test may then write the wallbox's own registers: its charging current, its phases and a stop and start. What the integration itself makes of this is on the device page, as the `management` attribute of *Diagnosis: test summary*: "managed" means it saw the setting move while a car charged, "standalone" that it held still through a charge, and "unknown" that no car has charged since Home Assistant started. "probably managed" and "detached" come from the inverters and iHomeManagers set up here, and so does "managed" once an iHomeManager's charger power matched this wallbox's own while a car charged.

> **DE** Aus, bis du es einschaltest, und deine Antwort statt einer Vermutung. Verwaltet ein Wechselrichter die Wallbox (sein E-Auto-Ladegerät in iSolarCloud), überschreibt er ihren eigenen Ladestrom innerhalb von Sekunden; diese Register zu schreiben misst dann nichts, und der Test schreibt stattdessen die Einstellungen dieses Wechselrichters. Schalte dies nur für eine Wallbox ein, die nichts anderes steuert -- dann darf der Test ihre eigenen Register schreiben: Ladestrom, Phasen sowie Stopp und Start. Was die Integration selbst erkennt, steht auf der Geräteseite im Attribut `management` von *Diagnose: Testübersicht*: "managed" heißt, die Einstellung hat sich während einer Ladung geändert, "standalone", dass sie eine Ladung lang unverändert blieb, und "unknown", dass seit dem Start von Home Assistant kein Auto geladen hat. "probably managed" und "detached" kommen von den hier eingerichteten Wechselrichtern und iHomeManagern, ebenso "managed", sobald die Ladeleistung eines iHomeManagers während einer Ladung mit der eigenen dieser Wallbox übereinstimmte.

### `options.step.wallbox.sections.capability_test.data_description.wallbox_managed_by`

> **EN** The inverter whose EV charger this wallbox is in iSolarCloud. Needed only where that inverter is set up here over its own LAN cable: behind a WiNet-S the inverter finds the wallbox on its bus by itself, over the cable it never sees it. Named here, the inverter's EV charger controls appear on its device, and the wallbox test writes that inverter's settings rather than the wallbox's. Leave it empty for a wallbox no inverter manages.

> **DE** Der Wechselrichter, dessen E-Auto-Ladegerät diese Wallbox in iSolarCloud ist. Nur nötig, wo dieser Wechselrichter hier über sein eigenes LAN-Kabel eingerichtet ist: Hinter einem WiNet-S findet der Wechselrichter die Wallbox selbst auf seinem Bus, über das Kabel sieht er sie nie. Hier angegeben, erscheinen die E-Auto-Ladegerät-Steuerungen auf seinem Gerät, und der Wallbox-Test schreibt die Einstellungen dieses Wechselrichters statt die der Wallbox. Leer lassen für eine Wallbox, die kein Wechselrichter verwaltet.

### `options.step.wallbox.sections.capability_test.data_description.wallbox_max_amps`

> **EN** The most current any wallbox test may offer a car, never more than the wallbox's own rating. Left empty it is 10 A, and the checks that go beyond that wait: an offer above the rating, and the silence test, which needs a cap no higher than the setting your wallbox had. Set it to what your installation and your car can take.

> **DE** Der höchste Strom, den ein Wallbox-Test einem Auto anbieten darf, nie mehr als die Nennleistung der Wallbox. Leer sind es 10 A, und die Prüfungen darüber hinaus warten: ein Angebot über der Nennleistung und der Stille-Test, der eine Grenze nicht über der Einstellung braucht, die deine Wallbox hatte. Stelle ein, was deine Installation und dein Auto vertragen.

### `options.step.wallbox.sections.diagnosis.name`

> **EN** Contribute a wallbox diagnosis

> **DE** Eine Wallbox-Diagnose beisteuern

### `options.step.wallbox.sections.diagnosis.description`

> **EN** Everything below is optional. To run the diagnosis, choose "Read-only" in "Diagnosis: mode" on the device page and press "Diagnosis: start": it reads and never writes, and replaces the serial number with a stand-in.

> **DE** Alles unten ist optional. Um die Diagnose auszuführen, wähle auf der Geräteseite in „Diagnose: Modus“ „Nur lesend“ und drücke „Diagnose: starten“: Sie liest nur, schreibt nie und ersetzt die Seriennummer durch einen Platzhalter.

### `options.step.wallbox.sections.diagnosis.data.reporter`

> **EN** Your name or handle

> **DE** Dein Name oder Pseudonym

### `options.step.wallbox.sections.diagnosis.data.diagnosis_comment`

> **EN** Anything else worth knowing

> **DE** Sonst noch etwas Wissenswertes

### `options.step.wallbox.sections.diagnosis.data_description.reporter`

> **EN** Credited in the published reading, and who gets asked if a row raises a question. Leave empty to contribute anonymously.

> **DE** Wird in der veröffentlichten Messung genannt und gefragt, wenn eine Zeile Fragen aufwirft. Leer lassen, um anonym beizutragen.

### `options.step.wallbox.sections.diagnosis.data_description.diagnosis_comment`

> **EN** Anything unusual about the installation: how the wallbox is wired, another charger controlling it (evcc, a cloud app), a firmware update you remember.

> **DE** Alles Ungewöhnliche an der Installation: wie die Wallbox angeschlossen ist, ein anderes Programm, das sie steuert (evcc, eine Cloud-App), ein Firmware-Update, an das du dich erinnerst.

### `options.step.ihomemanager.title`

> **EN** iHomeManager settings

> **DE** iHomeManager-Einstellungen

### `options.step.ihomemanager.description`

> **EN** An iHomeManager read at its own address. If it moves to a new address or port, **Reconfigure** on the entry points it there.

> **DE** Ein iHomeManager, gelesen an seiner eigenen Adresse. Zieht er auf eine neue Adresse oder einen neuen Port um, richtet **Neu konfigurieren** am Eintrag ihn darauf aus.

### `options.step.ihomemanager.sections.capability_test.name`

> **EN** What the iHomeManager capability test may do

> **DE** Was der Funktionstest des iHomeManagers darf

### `options.step.ihomemanager.sections.capability_test.description`

> **EN** An extended test, started on the device page with "Diagnosis: start", writes the iHomeManager's limitations, reads each one back and puts your value back. It never writes a limitation that is already on: that is your grid setting.

> **DE** Ein erweiterter Test, gestartet auf der Geräteseite mit „Diagnose: starten“, schreibt die Begrenzungen des iHomeManagers, liest jede zurück und setzt deinen Wert zurück. Eine Begrenzung, die schon an ist, schreibt er nie: Das ist deine Netzeinstellung.

### `options.step.ihomemanager.sections.capability_test.data.capability_test_ihm_readback`

> **EN** Switch the feed-in and active power limitation on at 100 % and read them back

> **DE** Einspeise- und Wirkleistungsbegrenzung bei 100 % einschalten und zurücklesen

### `options.step.ihomemanager.sections.capability_test.data.capability_test_ihm_feed_in`

> **EN** Cap export for half a minute while the house exports

> **DE** Die Einspeisung eine halbe Minute begrenzen, während das Haus einspeist

### `options.step.ihomemanager.sections.capability_test.data.capability_test_ihm_forced`

> **EN** Force the battery to charge and to discharge for a minute each

> **DE** Die Batterie je eine Minute zum Laden und zum Entladen zwingen

### `options.step.ihomemanager.sections.capability_test.data.capability_test_ihm_charger`

> **EN** Experimental: switch the charger's mode between fast and eco and read it back

> **DE** Experimentell: den Lademodus der Wallbox zwischen schnell und eco umschalten und zurücklesen

### `options.step.ihomemanager.sections.capability_test.data_description.capability_test_ihm_readback`

> **EN** On unless you switch it off. Each limitation is set to 100 %, switched on and read back; the feed-in limitation once more switched on first, then set. Each is put back, the ratio first. At 100 % it limits nothing; for the moment the switch is on before the ratio is set, your own ratio applies.

> **DE** An, bis du es ausschaltest. Jede Begrenzung wird auf 100 % gesetzt, eingeschaltet und zurückgelesen; die Einspeisebegrenzung ein zweites Mal zuerst eingeschaltet, dann gesetzt. Jede wird zurückgesetzt, der Wert zuerst. Bei 100 % begrenzt sie nichts; in dem Moment, in dem der Schalter an ist, bevor der Wert gesetzt ist, gilt dein eigener Wert.

### `options.step.ihomemanager.sections.capability_test.data_description.capability_test_ihm_feed_in`

> **EN** On unless you switch it off. Only while the house exports over 1 kW: the feed-in limitation is set to about half of what it exports, for half a minute, and the export is watched following it. Your setting is put back afterwards. It costs half a minute's export. With the forced charge on too, the battery is held so that the house exports when it does not.

> **DE** An, bis du es ausschaltest. Nur während das Haus mehr als 1 kW einspeist: Die Einspeisebegrenzung wird für eine halbe Minute auf etwa die Hälfte der Einspeisung gesetzt, und es wird beobachtet, ob die Einspeisung folgt. Deine Einstellung wird danach zurückgesetzt. Es kostet eine halbe Minute Einspeisung. Ist auch das Zwangsladen an, wird die Batterie so gehalten, dass das Haus einspeist, wenn es das nicht tut.

### `options.step.ihomemanager.sections.capability_test.data_description.capability_test_ihm_forced`

> **EN** On unless you switch it off. Only from self-consumption, with the battery at 20-90 %: the iHomeManager is told to charge the battery at up to 2 kW for a minute, then to discharge it, and the battery is watched following. With the export cap on too, and the house not exporting, the battery is paused where it charges, else discharged the house's load and 2 kW more, so the cap can be tried. During that time it steers nothing else in the house. The energy management mode is put back first, then the command and the power. No iHomeManager has run this yet.

> **DE** An, bis du es ausschaltest. Nur aus dem Eigenverbrauch heraus und mit der Batterie bei 20-90 %: Der iHomeManager bekommt den Befehl, die Batterie eine Minute lang mit bis zu 2 kW zu laden und dann zu entladen, und es wird beobachtet, ob sie folgt. Ist auch die Einspeisebegrenzung an und speist das Haus nicht ein, wird die Batterie angehalten, wenn sie lädt, sonst mit dem Hausverbrauch und 2 kW mehr entladen, damit die Begrenzung geprüft werden kann. In dieser Zeit steuert er sonst nichts im Haus. Zurückgesetzt wird zuerst der Modus des Energiemanagements, dann Befehl und Leistung. Noch kein iHomeManager hat das ausgeführt.

### `options.step.ihomemanager.sections.capability_test.data_description.capability_test_ihm_charger`

> **EN** Off unless you switch it on. Only while the charger reports no car plugged in: its mode is set from fast charging to eco charging, or back, read back and put back at once. A charge is never started or interrupted. Nothing is written where the mode reads something other than fast or eco. No iHomeManager has run this yet.

> **DE** Aus, bis du es einschaltest. Nur während die Wallbox meldet, dass kein Auto angesteckt ist: Ihr Lademodus wird von Schnellladen auf Eco-Laden gesetzt oder zurück, zurückgelesen und sofort zurückgesetzt. Ein Ladevorgang wird nie gestartet oder unterbrochen. Liest der Modus etwas anderes als schnell oder eco, wird nichts geschrieben. Noch kein iHomeManager hat das ausgeführt.

### `options.step.ihomemanager.sections.diagnosis.name`

> **EN** Contribute an iHomeManager diagnosis

> **DE** Eine iHomeManager-Diagnose beisteuern

### `options.step.ihomemanager.sections.diagnosis.description`

> **EN** Everything below is optional. To run the diagnosis, choose "Read-only" in "Diagnosis: mode" on the device page and press "Diagnosis: start": it reads and never writes, and replaces the serial number with a stand-in.

> **DE** Alles unten ist optional. Um die Diagnose auszuführen, wähle auf der Geräteseite in „Diagnose: Modus“ „Nur lesend“ und drücke „Diagnose: starten“: Sie liest nur, schreibt nie und ersetzt die Seriennummer durch einen Platzhalter.

### `options.step.ihomemanager.sections.diagnosis.data.reporter`

> **EN** Your name or handle

> **DE** Dein Name oder Pseudonym

### `options.step.ihomemanager.sections.diagnosis.data.diagnosis_comment`

> **EN** Anything else worth knowing

> **DE** Sonst noch etwas Wissenswertes

### `options.step.ihomemanager.sections.diagnosis.data_description.reporter`

> **EN** Credited in the published reading, and who gets asked if a row raises a question. Leave empty to contribute anonymously.

> **DE** Wird in der veröffentlichten Messung genannt und gefragt, wenn eine Zeile Fragen aufwirft. Leer lassen, um anonym beizutragen.

### `options.step.ihomemanager.sections.diagnosis.data_description.diagnosis_comment`

> **EN** Anything unusual about the installation: the inverters and battery it manages, another program controlling it (evcc, a cloud app), a firmware update you remember.

> **DE** Alles Ungewöhnliche an der Installation: die Wechselrichter und Batterien, die er verwaltet, ein anderes Programm, das ihn steuert (evcc, eine Cloud-App), ein Firmware-Update, an das du dich erinnerst.

### `options.step.site.title`

> **EN** Site

> **DE** Anlage

### `options.step.site.description`

> **EN** This *Site* adds up every inverter behind one grid meter. If the meter moves to another inverter, or one joins or leaves, change it here: the sensors and their history stay.
>
> **Other inverters in this house** are those this integration does not read as a Sungrow hybrid: one of another make, or a Sungrow string inverter (SG). Without them here the house load reads too low. Add only those behind the same grid meter: one with a grid meter of its own would make it read too high. Give each its energy sensors too, or the sums in kWh leave it out.
>
> To stop adding them up, delete the *Site*. The inverters and their own entities are not affected.

> **DE** Diese *Anlage* zählt alle Wechselrichter hinter einem Netzzähler zusammen. Wandert der Zähler an einen anderen Wechselrichter, kommt einer dazu oder fällt einer weg, ändere es hier: Die Sensoren und ihr Verlauf bleiben.
>
> **Andere Wechselrichter in diesem Haus** sind solche, die diese Integration nicht als Sungrow-Hybrid ausliest: einer von einem anderen Hersteller oder ein Sungrow-String-Wechselrichter (SG). Ohne sie ist die Hauslast zu niedrig. Füge nur solche hinter demselben Netzzähler hinzu: Einer mit eigenem Netzzähler würde sie zu hoch erscheinen lassen. Gib jedem auch seine Energiesensoren, sonst fehlt er in den Summen in kWh.
>
> Sollen sie nicht mehr zusammengezählt werden, lösche die *Anlage*. Die Wechselrichter und ihre eigenen Entitäten betrifft das nicht.

### `options.step.site.data.other_inverters`

> **EN** Other inverters in this house

> **DE** Andere Wechselrichter in diesem Haus

### `options.step.site.data.meter_channel_2`

> **EN** What is on the meter's channel 2?

> **DE** Was hängt an Kanal 2 des Zählers?

### `options.step.site.data_description.meter_channel_2`

> **EN** The meter's second clamp measures power, and nothing the inverter reports says what it is on. An inverter picked above: it is counted from its own readings, so the clamp adds nothing. Another inverter: one that is named nowhere on this page; what the clamp reads is added to the PV power and the house load, but not to the sums in kWh. A load in the house: the house load already holds it.

> **DE** Die zweite Messzange des Zählers misst Leistung, und nichts, was der Wechselrichter meldet, sagt, woran sie hängt. Ein oben ausgewählter Wechselrichter: Er zählt mit seinen eigenen Werten, die Messzange fügt nichts hinzu. Ein anderer Wechselrichter: einer, der auf dieser Seite nirgends genannt ist; was die Messzange misst, kommt zur PV-Leistung und zur Hauslast, aber nicht zu den Summen in kWh. Ein Verbraucher im Haus: Die Hauslast enthält ihn schon.

### `options.error.nothing_left_to_poll`

> **EN** Every group is set to never, which would leave the integration with nothing to read and no entities at all. Leave at least one group with an interval.

> **DE** Jede Gruppe steht auf „nie“, was der Integration nichts zu lesen und überhaupt keine Entitäten ließe. Lass mindestens eine Gruppe mit einem Intervall.

### `options.error.legacy_package_still_loaded`

> **EN** The YAML package is still running, so its entities still hold their IDs. Remove `modbus_sungrow.yaml` from your configuration, restart Home Assistant and try again.

> **DE** Das YAML-Paket läuft noch, daher belegen seine Entitäten weiterhin ihre IDs. Entferne `modbus_sungrow.yaml` aus deiner Konfiguration, starte Home Assistant neu und versuche es erneut.

### `options.error.legacy_slot_unknown`

> **EN** Home Assistant cannot tell that the old IDs were this inverter's: another inverter here has them already, the YAML package ran for more than one, or this one is a slave and they were its master's. Put the YAML package back for one restart, so this inverter's serial is recorded, then remove it, restart again and come back here.

> **DE** Home Assistant kann nicht erkennen, dass die alten IDs zu diesem Wechselrichter gehörten: Ein anderer Wechselrichter hier hat sie schon, das YAML-Paket lief für mehr als einen, oder dieser ist ein Slave und sie gehörten seinem Master. Aktiviere das YAML-Paket für einen Neustart wieder, damit die Seriennummer dieses Wechselrichters aufgezeichnet wird, entferne es dann, starte erneut und komm hierher zurück.

### `options.error.wallbox_standalone_and_managed`

> **EN** This wallbox is declared as one no inverter manages, and an inverter is named as managing it. Answer one of the two.

> **DE** Diese Wallbox ist als eine angegeben, die kein Wechselrichter verwaltet, und zugleich ist ein Wechselrichter genannt, der sie verwaltet. Beantworte nur eine der beiden Fragen.

### `options.error.cluster_no_master`

> **EN** Other inverters are picked, but not the one with the grid meter. Pick it.

> **DE** Es sind andere Wechselrichter ausgewählt, aber nicht der mit dem Netzzähler. Wähle ihn aus.

### `options.error.cluster_no_slave`

> **EN** Only the inverter with the grid meter is picked. Pick at least one more; with it alone there is nothing to add up.

> **DE** Es ist nur der Wechselrichter mit dem Netzzähler ausgewählt. Wähle mindestens einen weiteren; mit ihm allein gibt es nichts zusammenzuzählen.

### `options.error.site_needs_generator`

> **EN** A Site needs another inverter to add up. Name its power sensor, or say that it is on the meter's channel 2.

> **DE** Eine Anlage braucht einen weiteren Wechselrichter zum Zusammenzählen. Gib seinen Leistungssensor an oder sage, dass er an Kanal 2 des Zählers hängt.

### `options.error.wallbox_manager_inverter`

> **EN** {manager} has a wallbox at its *Charger access port*, and none is linked to it here, so it probably controls this one. It would then overwrite this wallbox's own settings within seconds, and a test of them would measure nothing. If it does, switch *No inverter manages this wallbox* off and name it under *Which inverter manages this wallbox?*. If its wallbox is another one, you can ignore this.

> **DE** {manager} hat eine Wallbox an seinem *Charger access port*, und hier ist keine mit ihm verknüpft; wahrscheinlich steuert er also diese. Dann überschreibt er die eigenen Einstellungen dieser Wallbox innerhalb von Sekunden, und ein Test davon würde nichts messen. Trifft das zu, schalte *Kein Wechselrichter verwaltet diese Wallbox* aus und gib ihn unter *Welcher Wechselrichter verwaltet diese Wallbox?* an. Gehört ihm eine andere Wallbox, kannst du das ignorieren.

### `options.error.wallbox_manager_ihomemanager`

> **EN** {manager} reports a charger, so it probably controls this wallbox. It may then overwrite this wallbox's own settings, and a test of them would measure nothing. If it does, leave *No inverter manages this wallbox* off. If its charger is another one, you can ignore this.

> **DE** {manager} meldet ein Ladegerät und steuert daher wahrscheinlich diese Wallbox. Dann überschreibt er womöglich ihre eigenen Einstellungen, und ein Test davon würde nichts messen. Trifft das zu, lass *Kein Wechselrichter verwaltet diese Wallbox* ausgeschaltet. Ist es ein anderes Ladegerät, kannst du das ignorieren.

### `options.error.wallbox_manager_ihomemanager_proven`

> **EN** {manager} controls this wallbox: while a car charged, its charger power matched this wallbox's own. It overwrites this wallbox's own settings, so a test of them would measure nothing: switch *No inverter manages this wallbox* off.

> **DE** {manager} steuert diese Wallbox: Während ein Auto lud, stimmte seine Ladeleistung mit der eigenen dieser Wallbox überein. Er überschreibt ihre eigenen Einstellungen, ein Test davon würde also nichts messen: Schalte *Kein Wechselrichter verwaltet diese Wallbox* aus.

### `options.error.wallbox_manager_detached`

> **EN** {manager} is linked to this wallbox as the inverter that manages it, but its *Charger access port* is Off, so it controls no wallbox. If the wallbox was detached on purpose, clear *Which inverter manages this wallbox?*, and switch *No inverter manages this wallbox* on if nothing else controls it. To attach it again, set the port back in iSolarCloud (installer account, *Energy management parameters*).

> **DE** {manager} ist mit dieser Wallbox als der Wechselrichter verknüpft, der sie verwaltet, aber sein *Charger access port* steht auf Aus: Er steuert keine Wallbox. Wurde die Wallbox absichtlich getrennt, leere *Welcher Wechselrichter verwaltet diese Wallbox?* und schalte *Kein Wechselrichter verwaltet diese Wallbox* ein, wenn nichts anderes sie steuert. Um sie wieder zu koppeln, stelle den Port in iSolarCloud zurück (Installateurskonto, *Energy management parameters*).

### `options.abort.micro_inverter_entry`

> **EN** This entry shows a Sungrow microinverter's readings and its diagnosis, and has no settings. The device is offline at night, and its readings are unavailable then. If it moves to another address, **Reconfigure** on the entry points it there.

> **DE** Dieser Eintrag zeigt die Werte und die Diagnose eines Sungrow-Mikrowechselrichters und hat keine Einstellungen. Nachts ist das Gerät offline, und seine Werte sind dann nicht verfügbar. Zieht er auf eine andere Adresse um, richtet **Neu konfigurieren** am Eintrag ihn darauf aus.

### `options.abort.unit_247_entry`

> **EN** This entry shows a Sungrow Logger's diagnosis and has no settings. If the device moves to another address or port, **Reconfigure** on the entry points it there.

> **DE** Dieser Eintrag zeigt die Diagnose eines Sungrow-Loggers und hat keine Einstellungen. Zieht das Gerät auf eine andere Adresse oder einen anderen Port um, richtet **Neu konfigurieren** am Eintrag ihn darauf aus.

### `options.abort.recorder_silent`

> **EN** Home Assistant's recorder did not answer, so the change of entity IDs could not be planned. Nothing was changed. Try again in a moment.

> **DE** Der Recorder von Home Assistant hat nicht geantwortet, deshalb ließ sich die Änderung der Entitäts-IDs nicht planen. Es wurde nichts geändert. Versuche es gleich noch einmal.


## Actions (18)

### `services.run_capability_test.name`

> **EN** Run extended diagnosis

> **DE** Erweiterte Diagnose ausführen

### `services.run_capability_test.description`

> **EN** Writes to every control this integration can write to, checks each one three ways and puts it back. Unlike the capability diagnosis, this CHANGES SETTINGS on the inverter: it limits the battery and the export, and it briefly forces a charge and a discharge. Everything is recorded before the first write and restored afterwards, and the run reports anything it could not put back. It exists because a wrong scale is invisible to a readback -- write 700 W, get 700 W back -- and only writing can find it. What it may do -- the restart, the export limit, the PV cut and the rest -- is set in the integration's options, each allowed until it is switched off there. On any other device it runs that device's own test: a string inverter's, a wallbox's, an iHomeManager's, and on a Site every inverter's, one after another. A Logger has none.

> **DE** Schreibt in jede Steuerung, in die diese Integration schreiben kann, prüft jede auf drei Arten und setzt sie zurück. Anders als die Diagnose ÄNDERT dies EINSTELLUNGEN am Wechselrichter: Es begrenzt die Batterie und die Einspeisung und erzwingt kurz ein Laden und ein Entladen. Alles wird vor dem ersten Schreiben festgehalten und danach wiederhergestellt, und der Lauf meldet alles, was er nicht zurücksetzen konnte. Es gibt sie, weil ein falscher Skalierungsfaktor für ein Zurücklesen unsichtbar ist – 700 W schreiben, 700 W zurückbekommen – und nur Schreiben ihn finden kann. Was er tun darf – den Neustart, die Einspeisebegrenzung, das Abschalten der PV und den Rest – wird in den Optionen der Integration festgelegt, und jedes ist erlaubt, bis es dort ausgeschaltet wird. An jedem anderen Gerät läuft dessen eigener Test: der eines String-Wechselrichters, einer Wallbox, eines iHomeManagers, und an einer Anlage der jedes Wechselrichters, einer nach dem anderen. Ein Logger hat keinen.

### `services.run_capability_test.fields.device_id.name`

> **EN** Device

> **DE** Gerät

### `services.run_capability_test.fields.device_id.description`

> **EN** The Sungrow device to write to, and put back.

> **DE** Das Sungrow-Gerät, in das geschrieben wird und das zurückgesetzt wird.

### `services.run_capability_test.fields.forced_startup.name`

> **EN** Forced startup only

> **DE** Nur Zwangsstart

### `services.run_capability_test.fields.forced_startup.description`

> **EN** Instead of the capability test, test forced startup under low SoC: with the inverter in standby because its battery is at the minimum and there is no PV, write 0xAA to register 13017, watch the inverter start, write 0x55, watch it go back to standby, and restore the register. Refused in any other state. A string inverter has none.

> **DE** Statt des Funktionstests den Zwangsstart bei niedrigem Ladezustand testen: Steht der Wechselrichter im Standby, weil die Batterie am Minimum ist und kein PV anliegt, wird 0xAA in Register 13017 geschrieben, der Start beobachtet, 0x55 geschrieben, die Rückkehr in den Standby beobachtet und das Register zurückgesetzt. In jedem anderen Zustand verweigert. Ein String-Wechselrichter hat keinen.

### `services.run_diagnosis.name`

> **EN** Run read-only diagnosis

> **DE** Diagnose ausführen (nur lesend)

### `services.run_diagnosis.description`

> **EN** Reads this installation's registers and produces a document describing what answered, so support for it can be measured rather than guessed. Reads only; nothing is written to the inverter, and the serial number is replaced by a stand-in. The finished document arrives as a notification with a download link. Any device can be chosen; on a Site it reads every inverter at once.

> **DE** Liest die Register dieser Installation und erzeugt ein Dokument, das beschreibt, was geantwortet hat, damit die Unterstützung dafür gemessen statt geraten werden kann. Nur Lesen; es wird nichts in den Wechselrichter geschrieben, und die Seriennummer wird durch einen Platzhalter ersetzt. Das fertige Dokument kommt als Benachrichtigung mit Download-Link. Jedes Gerät kann gewählt werden; an einer Anlage liest sie alle Wechselrichter gleichzeitig.

### `services.run_diagnosis.fields.device_id.name`

> **EN** Device

> **DE** Gerät

### `services.run_diagnosis.fields.device_id.description`

> **EN** The Sungrow device to diagnose.

> **DE** Das Sungrow-Gerät, das diagnostiziert wird.

### `services.start_inverter.name`

> **EN** Start inverter

> **DE** Wechselrichter starten

### `services.start_inverter.description`

> **EN** Boots an inverter that has been shut down. Deliberately an action rather than a button: Home Assistant has no confirmation dialog for a button press, and only an administrator may call this unless the integration's options allow every user.

> **DE** Fährt einen heruntergefahrenen Wechselrichter hoch. Bewusst eine Aktion statt einer Schaltfläche: Home Assistant hat keinen Bestätigungsdialog für einen Tastendruck, und nur ein Administrator darf sie aufrufen, sofern die Optionen der Integration es nicht jedem Benutzer erlauben.

### `services.start_inverter.fields.device_id.name`

> **EN** Inverter

> **DE** Wechselrichter

### `services.start_inverter.fields.device_id.description`

> **EN** Which inverter to start.

> **DE** Welcher Wechselrichter gestartet werden soll.

### `services.stop_inverter.name`

> **EN** Stop inverter

> **DE** Wechselrichter stoppen

### `services.stop_inverter.description`

> **EN** Shuts the inverter down. It stops generating, stops charging and stops discharging until it is started again. Deliberately an action rather than a button, and only an administrator may call this unless the integration's options allow every user — a dashboard card cannot do this by accident.

> **DE** Fährt den Wechselrichter herunter. Er hört auf zu erzeugen, zu laden und zu entladen, bis er wieder gestartet wird. Bewusst eine Aktion statt einer Schaltfläche, und nur ein Administrator darf sie aufrufen, sofern die Optionen der Integration es nicht jedem Benutzer erlauben – eine Dashboard-Karte kann das nicht versehentlich tun.

### `services.stop_inverter.fields.device_id.name`

> **EN** Inverter

> **DE** Wechselrichter

### `services.stop_inverter.fields.device_id.description`

> **EN** Which inverter to stop.

> **DE** Welcher Wechselrichter gestoppt werden soll.


## Error messages (48)

### `exceptions.device_not_found.message`

> **EN** No device with ID {device_id} exists. If this call came from a script, the device may have been removed and re-added since it was written.

> **DE** Es gibt kein Gerät mit der ID {device_id}. Stammt dieser Aufruf aus einem Skript, wurde das Gerät möglicherweise seit dessen Erstellung entfernt und neu hinzugefügt.

### `exceptions.entry_not_loaded.message`

> **EN** {title} is not loaded, so it cannot be started or stopped. Check the integration page for a setup error.

> **DE** {title} ist nicht geladen und kann daher nicht gestartet oder gestoppt werden. Prüfe die Integrationsseite auf einen Einrichtungsfehler.

### `exceptions.not_a_sungrow_device.message`

> **EN** {name} is not a Sungrow Modbus device.

> **DE** {name} ist kein Sungrow-Modbus-Gerät.

### `exceptions.skip_completed_tests_during_auto_repeat.message`

> **EN** Continuous mode always skips completed tests. Switch Diagnosis: mode, continuous off first, then this switch can be turned off.

> **DE** Der kontinuierliche Modus überspringt abgeschlossene Tests immer. Erst Diagnose: Modus, kontinuierlich ausschalten, dann lässt sich dieser Schalter ausschalten.

### `exceptions.cluster_under_test.message`

> **EN** {other} is in the same master/slave cluster as {title} and its capability test is running. Test a cluster's inverters one at a time: a slave follows its master's EMS mode, so a second test could not put its own settings back.

> **DE** {other} gehört zum selben Master/Slave-Verbund wie {title}, und dort läuft gerade der Funktionstest. Die Wechselrichter eines Verbunds werden nacheinander getestet: Ein Slave folgt dem EMS-Modus seines Masters, ein zweiter Test könnte seine eigenen Einstellungen also nicht zurückstellen.

### `exceptions.diagnosis_already_running.message`

> **EN** A diagnosis is already running on this inverter. Two at once would compete for one of its very few Modbus connections.

> **DE** Auf diesem Wechselrichter läuft bereits eine Diagnose. Zwei gleichzeitig würden um eine seiner sehr wenigen Modbus-Verbindungen konkurrieren.

### `exceptions.site_diagnosis_running.message`

> **EN** A diagnosis is already running on an inverter of this Site. Stop it first, or wait until it has ended.

> **DE** Auf einem Wechselrichter dieser Anlage läuft bereits eine Diagnose. Zuerst stoppen oder warten, bis sie beendet ist.

### `exceptions.site_no_inverter_loaded.message`

> **EN** No inverter of {title} is loaded, so there is nothing to start. Check that each inverter's own entry is set up.

> **DE** Kein Wechselrichter von {title} ist geladen, es gibt also nichts zu starten. Prüfen, ob der eigene Eintrag jedes Wechselrichters eingerichtet ist.

### `exceptions.not_on_string_inverter.message`

> **EN** {title} is a string inverter. Starting, stopping and forced startup write to registers only a hybrid inverter has. A string inverter's own capability test is **Run extended diagnosis** without *Forced startup only*.

> **DE** {title} ist ein String-Wechselrichter. Starten, Stoppen und der Zwangsstart schreiben in Register, die nur ein Hybrid-Wechselrichter hat. Den eigenen Funktionstest eines String-Wechselrichters startet **Erweiterte Diagnose ausführen** ohne *Nur Zwangsstart*.

### `exceptions.ev_charger_window_mode.message`

> **EN** The wallbox window is taken only in the user-defined charge mode; the inverter refuses it in any other. Set {mode_entity} to User defined first.

> **DE** Das Wallbox-Zeitfenster wird nur im Lademodus „Benutzerdefiniert“ übernommen; der Wechselrichter lehnt es in jedem anderen ab. Stellen Sie zuerst {mode_entity} auf „Benutzerdefiniert“.

### `exceptions.ev_charger_window_invalid.message`

> **EN** A window of {start} to {end} cannot be set: the inverter's app sets the window in steps of 10 minutes, with the end at least an hour after the start and no later than midnight (00:00 as the end means midnight at the day's end). Only such a window has been watched to work.

> **DE** Ein Zeitfenster von {start} bis {end} lässt sich nicht setzen: Die App des Wechselrichters stellt das Zeitfenster in Schritten von 10 Minuten ein, mit dem Ende mindestens eine Stunde nach dem Beginn und spätestens um Mitternacht (00:00 als Ende heißt Mitternacht am Ende des Tages). Nur ein solches Zeitfenster wurde beim Funktionieren beobachtet.

### `exceptions.ems_heartbeat_mode.message`

> **EN** The External EMS heartbeat counts only in the External EMS and VPP modes; in any other the inverter drops it. Set {mode_entity} to External EMS first.

> **DE** Der Heartbeat des externen EMS zählt nur in den Modi „Externes EMS“ und „VPP“; in jedem anderen verwirft ihn der Wechselrichter. Stellen Sie zuerst {mode_entity} auf „Externes EMS“.

### `exceptions.ev_charger_user_current_mode.message`

> **EN** The user-defined current is taken only in the user-defined charge mode; the inverter refuses it in any other. Set {mode_entity} to User defined first.

> **DE** Der benutzerdefinierte Ladestrom wird nur im Lademodus „Benutzerdefiniert“ übernommen; der Wechselrichter lehnt ihn in jedem anderen ab. Stellen Sie zuerst {mode_entity} auf „Benutzerdefiniert“.

### `exceptions.write_failed.message`

> **EN** Could not write {entity_id}: {error}

> **DE** {entity_id} konnte nicht geschrieben werden: {error}

### `exceptions.test_has_link.message`

> **EN** {target} was not written: a capability test run by {by} has held the controls since {since}. It puts everything back when it ends, and the controls work again then. Where that device has Diagnosis: stop, it ends the run sooner.

> **DE** {target} wurde nicht geschrieben: Ein Funktionstest von {by} belegt die Steuerung seit {since}. Er setzt am Ende alles zurück, danach funktioniert die Steuerung wieder. Wo dieses Gerät Diagnose: stoppen hat, beendet das den Lauf früher.

### `exceptions.firmware_not_read_yet.message`

> **EN** Could not write {entity_id}: the firmware has not been read yet, try again in a moment

> **DE** {entity_id} konnte nicht geschrieben werden: Die Firmware wurde noch nicht gelesen, versuche es gleich noch einmal

### `exceptions.write_scale_undetermined.message`

> **EN** Could not write {entity_id}: this firmware's write scale is not known yet, and asking the inverter now would change its limit ({reason}). Set a limit above a tenth of the maximum once, or run the extended test from the Diagnosis tab

> **DE** {entity_id} konnte nicht geschrieben werden: Der Schreibfaktor dieser Firmware ist noch nicht bekannt, und den Wechselrichter jetzt zu fragen würde seine Grenze ändern ({reason}). Setze einmal eine Grenze über einem Zehntel des Maximums, oder starte den erweiterten Test im Tab Diagnose

### `exceptions.write_scale_unread.message`

> **EN** Could not write {entity_id}: could not read the export limit's bounds to work out this inverter's write scale: {error}

> **DE** {entity_id} konnte nicht geschrieben werden: Die Grenzen der Einspeisebegrenzung konnten nicht gelesen werden, um den Schreibfaktor dieses Wechselrichters zu ermitteln: {error}

### `exceptions.start_failed.message`

> **EN** Could not start {device}: {error}

> **DE** {device} konnte nicht gestartet werden: {error}

### `exceptions.stop_failed.message`

> **EN** Could not stop {device}: {error}

> **DE** {device} konnte nicht gestoppt werden: {error}

### `exceptions.setup_unreachable.message`

> **EN** Could not reach {title}: {error}. A Sungrow inverter accepts very few Modbus connections at once, so check whether something else is polling it -- the modbus_sungrow.yaml package, another Home Assistant, or another tool.

> **DE** {title} konnte nicht erreicht werden: {error}. Ein Sungrow-Wechselrichter nimmt nur sehr wenige Modbus-Verbindungen gleichzeitig an, prüfe daher, ob etwas anderes ihn abfragt – das Paket modbus_sungrow.yaml, ein anderes Home Assistant oder ein anderes Werkzeug.

### `exceptions.identity_unread.message`

> **EN** Could not read the identity of {title}: {error}

> **DE** Die Identität von {title} konnte nicht gelesen werden: {error}

### `exceptions.another_device_answers.message`

> **EN** A different device answers at the address of {title} ({answering}, not {expected}), so nothing was set up. Home Assistant tries again: the entry loads once its device answers here again, or once the entry has moved to the device's new address.

> **DE** An der Adresse von {title} antwortet ein anderes Gerät ({answering}, nicht {expected}), deshalb wurde nichts eingerichtet. Home Assistant versucht es erneut: Der Eintrag lädt, sobald sein Gerät hier wieder antwortet oder der Eintrag zur neuen Adresse des Geräts umgezogen ist.

### `exceptions.no_serial.message`

> **EN** {title} answered but reported no serial number, so its entities cannot be identified. Please open an issue with the model and firmware version.

> **DE** {title} hat geantwortet, aber keine Seriennummer gemeldet, daher können seine Entitäten nicht identifiziert werden. Bitte eröffne ein Issue mit Modell und Firmware-Version.

### `exceptions.firmware_unread.message`

> **EN** Could not read the firmware of {title}: {error}

> **DE** Die Firmware von {title} konnte nicht gelesen werden: {error}

### `exceptions.nothing_to_poll.message`

> **EN** Every poll tier of {title} is set to never, so there is nothing to read. Set at least one interval in the integration's options.

> **DE** Jede Abfragestufe von {title} steht auf „nie“, es gibt also nichts zu lesen. Setze in den Optionen der Integration mindestens ein Intervall.

### `exceptions.connection_lost.message`

> **EN** Lost the connection to the inverter: {error}. A Sungrow inverter accepts very few Modbus connections at once, so check whether something else is polling it -- the modbus_sungrow.yaml package, another Home Assistant, or another tool.

> **DE** Die Verbindung zum Wechselrichter ging verloren: {error}. Ein Sungrow-Wechselrichter nimmt nur sehr wenige Modbus-Verbindungen gleichzeitig an, prüfe daher, ob etwas anderes ihn abfragt – das Paket modbus_sungrow.yaml, ein anderes Home Assistant oder ein anderes Werkzeug.

### `exceptions.communication_error.message`

> **EN** Error communicating with the inverter: {error}

> **DE** Fehler bei der Kommunikation mit dem Wechselrichter: {error}

### `exceptions.no_block_answered.message`

> **EN** No register block answered

> **DE** Kein Registerblock hat geantwortet

### `exceptions.device_connection_lost.message`

> **EN** Lost the connection while reading the {device}: {error}

> **DE** Die Verbindung ging beim Lesen von {device} verloren: {error}

### `exceptions.device_read_error.message`

> **EN** Error reading the {device}: {error}

> **DE** Fehler beim Lesen von {device}: {error}

### `exceptions.not_on_wallbox.message`

> **EN** {title} is not an inverter. Starting and stopping write to a register only an inverter has.

> **DE** {title} ist kein Wechselrichter. Starten und Stoppen schreiben in ein Register, das nur ein Wechselrichter hat.

### `exceptions.no_capability_test.message`

> **EN** {title} has no capability test of its own yet. **Run read-only diagnosis** reads it.

> **DE** {title} hat noch keinen eigenen Funktionstest. **Diagnose ausführen (nur lesend)** liest es aus.

### `exceptions.forced_startup_hybrid_only.message`

> **EN** Forced startup writes to a register only a hybrid inverter has, so it runs on one hybrid inverter and not on {title}. Leave *Forced startup only* off to run {title}'s own test.

> **DE** Der Zwangsstart schreibt in ein Register, das nur ein Hybrid-Wechselrichter hat, und läuft deshalb an einem Hybrid-Wechselrichter, nicht an {title}. Lass *Nur Zwangsstart* aus, um den eigenen Test von {title} zu starten.

### `exceptions.testimony_missing.message`

> **EN** {title}: answer the diagnosis's questions before an extended test. An extended test writes settings and reads them back, and what it finds can only be understood together with the house it ran in — no register reports any of this. On Settings → Devices & services → Sungrow Modbus → Configure, under "Contribute a capability diagnosis", answer: "How this inverter is connected", "Is a Modbus proxy in the path?" and "Is there another inverter here that is not a Sungrow?". Each has an answer for every house — "not sure", "I do not know", "no" — so none of them asks you to guess. A read-only diagnosis runs without them.

> **DE** {title}: Beantworte die Fragen der Diagnose, bevor ein erweiterter Test läuft. Ein erweiterter Test schreibt Einstellungen und liest sie zurück, und was er findet, lässt sich nur zusammen mit dem Haus verstehen, in dem er lief — kein Register meldet davon etwas. Unter Einstellungen → Geräte & Dienste → Sungrow Modbus → Konfigurieren, im Abschnitt „Eine Funktionsdiagnose beisteuern“, beantworte: „Wie dieser Wechselrichter angebunden ist“, „Befindet sich ein Modbus-Proxy im Pfad?“ und „Gibt es hier einen weiteren Wechselrichter, der kein Sungrow ist?“. Jede davon hat für jedes Haus eine Antwort — „nicht sicher“, „weiß ich nicht“, „nein“ — keine verlangt also zu raten. Eine rein lesende Diagnose läuft auch ohne sie.

### `exceptions.not_on_site.message`

> **EN** {title} adds up several inverters and is not one itself. Choose the inverter this action is meant for.

> **DE** {title} zählt mehrere Wechselrichter zusammen und ist selbst keiner. Wähle den Wechselrichter, für den diese Aktion gedacht ist.

### `exceptions.nothing_to_stop.message`

> **EN** No diagnosis is running on this inverter, and no further run is waiting, so there is nothing to stop.

> **DE** Auf diesem Wechselrichter läuft keine Diagnose, und es wartet kein weiterer Lauf: Es gibt nichts zu stoppen.

### `exceptions.site_nothing_to_stop.message`

> **EN** No diagnosis is running on an inverter of this Site, so there is nothing to stop.

> **DE** Auf keinem Wechselrichter dieser Anlage läuft eine Diagnose: Es gibt nichts zu stoppen.

### `exceptions.clear_while_running.message`

> **EN** A diagnosis is running on this inverter and is about to add to what this would clear. Wait until it has ended, or stop it first.

> **DE** Auf diesem Wechselrichter läuft eine Diagnose und wird gleich ergänzen, was dies löschen würde. Warte, bis sie beendet ist, oder stoppe sie zuerst.

### `exceptions.restore_in_progress.message`

> **EN** {title}: a capability test is still putting this device's settings back. Home Assistant sets it up again when that is done.

> **DE** {title}: Ein Funktionstest stellt noch die Einstellungen dieses Geräts wieder her. Home Assistant richtet es danach erneut ein.

### `exceptions.recorder_silent_at_claim.message`

> **EN** {title}: the recorder has not answered yet, and without it the legacy YAML package's history cannot be found. Home Assistant tries again shortly.

> **DE** {title}: Der Recorder hat noch nicht geantwortet, und ohne ihn lässt sich der Verlauf des alten YAML-Pakets nicht finden. Home Assistant versucht es gleich erneut.

### `exceptions.dashboard_device_not_loaded.message`

> **EN** This is not a loaded Sungrow Modbus device. Check the integration page for a setup error.

> **DE** Das ist kein geladenes Sungrow-Modbus-Gerät. Prüfe die Integrationsseite auf einen Einrichtungsfehler.

### `exceptions.settings_during_diagnosis.message`

> **EN** A diagnosis is running and has read these settings already. Save them when it has finished.

> **DE** Eine Diagnose läuft und hat diese Einstellungen schon gelesen. Speichere sie, wenn sie beendet ist.

### `exceptions.setting_not_valid.message`

> **EN** This is not a value for {setting}.

> **DE** Das ist kein Wert für {setting}.

### `exceptions.no_interactive_steps.message`

> **EN** This device has no interactive diagnosis steps.

> **DE** Dieses Gerät hat keine Schritte der interaktiven Diagnose.

### `exceptions.interactive_step_running.message`

> **EN** An interactive diagnosis step is running. End it first.

> **DE** Ein Schritt der interaktiven Diagnose läuft. Beende ihn zuerst.

### `exceptions.interactive_step_during_diagnosis.message`

> **EN** A diagnosis is running, and its writes would be taken for yours. Start the step when it has finished.

> **DE** Eine Diagnose läuft, und ihre Schreibzugriffe würden für deine gehalten. Starte den Schritt, wenn sie beendet ist.

### `exceptions.interactive_step_during_write.message`

> **EN** A test is writing to this device, and its writes would be taken for yours. Start the step when it has finished.

> **DE** Ein Test schreibt gerade auf dieses Gerät, und seine Schreibzugriffe würden für deine gehalten. Starte den Schritt, wenn er beendet ist.
