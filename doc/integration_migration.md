# Moving from the YAML package to the integration

The integration is meant to replace `modbus_sungrow.yaml`. Your recorder
history, your long-term statistics and every dashboard card are stored against
**entity IDs**, so the only thing that decides whether they survive the switch
is which IDs the new entities continue.

You are asked once, during setup. *Move to new IDs, with their history* is what
the page recommends and has filled in. You can also change it later, under
**Configure**:

| | Move to new IDs (recommended) | Keep the old IDs | Start fresh |
| --- | --- | --- | --- |
| Entity IDs | `sensor.sh10rt_total_pv_input_power` | `sensor.total_dc_power` | `sensor.sh10rt_total_pv_input_power` |
| Recorder history | moves to the new IDs | continues, uninterrupted | old history stays under the old IDs |
| Energy dashboard | needs the new sensors selected ([which](energy_dashboard.md)); they bring the old statistics | keeps its statistics | needs the new sensors selected, which start empty |
| Your dashboards | need updating | keep working unchanged | need updating |
| Multiple inverters | each moves its own `inv <n>` IDs -- see below | each takes its own `inv <n>` IDs | works for any number |

[migration.md](migration.md) has a table for each version you can come from: the
2025 YAML file, the current one, and a pre-release of the integration.

If you have never used the YAML package, the question is not asked at all —
there is nothing to migrate, and you get new entities.

After the switch, an AI assistant can check the rest with you (history, the
entities the package left behind, InfluxDB): ask it to follow
[the migration skill](https://raw.githubusercontent.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/main/skills/sungrow-migration/SKILL.md).

**Nothing is copied and nothing is deleted, in either direction.** The
integration registers its entities on the IDs the YAML package used; Home
Assistant's recorder then simply carries on writing to the rows that are
already there. A move renames them right after, and the recorder renames the
history with them.

## Before you start

1. **Take a backup.** Settings → System → Backups. This is not because the
   migration is risky, but because it is the only way to undo a decision about
   years of data. A Home Assistant backup holds the recorder only when it is
   the default SQLite database. MariaDB, PostgreSQL and InfluxDB live outside
   it and need their own backup.
2. **Keep what you use from the package that is not an entity.** It carries
   seven scenes (`Zero Export Power`, `Battery Forced Charge`, ...) and three
   automations, and they go when the file goes.

   **Do not copy the scenes.** Five of the seven set a dropdown, and the
   integration's dropdowns hold a short code where the package's held its
   text, so they no longer do what they say. The integration's dashboard adds
   the same modes as buttons: [scenes.md](scenes.md). None of the
   automations is needed: two serve two of the scenes, and the third resets the
   package's danger-mode switch, which the dashboard's own lock replaces.
3. **Remove the YAML package.** Delete or rename `modbus_sungrow.yaml` (rename
   the extension to `.yaml.bak` — the `!include_dir_named` directive that
   older installation instructions used picks up anything ending in
   `.yaml`), then restart Home Assistant.

   This step is not optional if you want the history. Home Assistant hands out an entity
   ID only if nothing else is using it, so while the YAML package is still
   loaded its entities still hold the IDs, and the integration would silently
   get `sensor.total_dc_power_2` instead.

   **You do not have to guess whether you got this right.** The setup dialog
   checks the running instance. If the package is still running, the dialog
   opens with a warning saying so, and both answers that bring the history are
   refused until it is removed. No warning means its IDs are free to take over.
4. **The old entities can stay in the registry, or not — either works.**
   After the restart they show as unavailable, and
   [cleanup_entities.md](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/blob/archive/2026-legacy/doc/cleanup_entities.md) tells you to delete
   them. If you leave them, the integration releases each entry as it takes the
   ID over. If you already deleted them, it asks the recorder instead, which
   still has the rows. Deleting them never touches your history — the recorder
   keys on the entity ID and knows nothing about the registry.

## Setting it up

If your inverter is connected through a WiNet-S, Home Assistant may already
offer it: a **Discovered** card under Settings → Devices & Services, named
after the inverter. The dongle announces itself on the network, and
**Add** on the card connects and continues as below. A wallbox with its own
network connection is offered the same way. An inverter on its own LAN cable
announces nothing, so for it, and whenever no card appears:

Settings → Devices & Services → **Add integration** → *Sungrow Modbus*. Either choose *Search my network for it*, or choose *I know the
address* and enter what your `secrets.yaml` already has:

- `sungrow_modbus_host_ip` → IP address or hostname
- `sungrow_modbus_port` → Port
- `sungrow_modbus_device_address` → Device address

The model is detected from the inverter itself. If the search finds more than
one inverter, you are asked what to call this one, since that name goes into
every device-scoped ID. If existing entities are found, the next screen asks
the question above and tells you how many.

## More than one inverter

`modbus_sungrow_multiple_inverters_<n>.yaml` gives every entity of the
`n`th inverter ` inv <n>` in its name, so its IDs end in `_inv_<n>`. The
integration works out which slot each inverter was by **comparing serial
numbers**: each slot's `Sungrow inverter serial` sensor holds its inverter's
serial as its state, and the integration knows which serial it is talking to.
You are never asked which inverter was `inv 2`. The 2025 version's file for a
second inverter ends its names in ` 2` and its IDs in `_2`, and is told apart the
same way.

If you ran the plain `modbus_sungrow.yaml` beside two inverters, its IDs belonged
to one of them. They are offered to the master, or to the inverter you add first,
and not to its slave or to the next one.

Once the YAML package is removed, the serial is found in the recorder's
history, which keeps it for ten days unless you changed that. So:

1. Remove the YAML package and restart.
2. Within those ten days, add each inverter and give the same answer for each.
   Each one takes its own slot's history.

Where the serial is not found, setup says so and gives the inverter its own IDs, rather than
guessing and handing it another inverter's history. To fix that, put the YAML
package back for one restart, so the serial is recorded, remove it again,
restart, and switch **Entity IDs** in the options. A house that only ever
ran the plain `modbus_sungrow.yaml` has a single slot, and needs none of
this.

## Afterwards

Check a long-running energy sensor — `sensor.total_pv_generation` is a good
one — and confirm its history graph still shows last year. You will see a
single one-pixel gap where the YAML package stopped and the integration
started. That gap is one recorded "unavailable" state; long-term statistics,
which is what the Energy dashboard reads, do not see it at all.

Things that do **not** follow the entity IDs automatically:

- **InfluxDB, and anything else writing to an external store.** Those keep
  their own copy keyed by entity ID, so a move to device-scoped IDs splits the
  series there. See `scripts/helpers/influx_migration.py`, and
  [influx_migration_llm_guide.md](influx_migration_llm_guide.md) for a
  step-by-step guide you can follow yourself or give to an AI assistant.
  [entity_ids.md](entity_ids.md) lists every new id beside the YAML
  package's. When the integration changes an entity's ID -- you switch
  between the YAML package's IDs and new ones under **Configure**, move to new ones in setup, or set it
  up fresh while the YAML package's history is still recorded -- a repair
  under **Settings → Repairs** names each one, and the entry's **Download
  diagnostics** holds the full list (`id_changes`, up to date when you
  rename an entity later), which
  `influx_migration.py --pairs <download>` turns into the commands for your
  InfluxDB.
- **Hand-built Lovelace cards that hard-code an entity ID**, if you chose
  device-scoped IDs, moved or fresh.
- **The label on a card that sets no name of its own.** Home Assistant
  shows a device's entity as the device name followed by the entity name:
  the YAML package's *Battery level* reads *SH10RT Battery level*. Give the
  card a name, or rename the device, to change it.
- **The language of an entity's name.** The integration ships German. On a
  Home Assistant set to German, the names it shows are German (a card that
  shows the default name now reads, say, *Gesamte PV-Erzeugung*); the ids
  stay English on every system, so nothing keyed by id is affected, and a
  name you set yourself is kept. There is no language option: the names follow
  Settings → System → General.

## The Energy dashboard, if the gap was long

*For anyone whose YAML package stopped more than about ten days before the
integration's first start.* Your ids and your history are right, and the
Energy dashboard can still show one hour with a huge **negative** amount: on
the first house to meet it, solar read minus everything its series had built
up. Home Assistant continues a lifetime counter's running sum from its
short-term statistics, which it keeps for ten days; after a longer gap there
is nothing to continue from, so the sum starts again at 0. Home Assistant's
own statistics check does not notice.

**The integration does.** After its first hour on the YAML package's IDs --
from the first setup, a later switch under **Configure**, or an entry deleted
and added again -- it looks at each adopted energy counter, and where a sum started again it raises
*The Energy dashboard shows a negative hour* under Settings → System →
Repairs, listing each counter, the size of its jump and the hour. Submitting
the repair shifts each of those series from that hour on, with the same
adjustment as the steps below; nothing is changed before you submit, and
ignoring it leaves your statistics as they are. Once the series are
continuous the repair does not come back.

By hand, for a counter the repair did not list or where you would rather do it
yourself, each counter the Energy dashboard uses (solar, grid import and
export, battery in and out) is repaired with Home Assistant's own
`recorder/adjust_sum_statistics` command, which shifts the sum from a given
hour on:

1. Read the series with `recorder/statistics_during_period` (period `hour`,
   types `sum` and `state`): the last old row's `sum`, and the first new
   row's `sum` and start time.
2. Send `recorder/adjust_sum_statistics` with `statistic_id`, `start_time` (the
   first new hour), `adjustment` (the old final sum minus the new first sum)
   and `adjustment_unit_of_measurement` (`kWh`).

The series is then continuous. The energy produced during the gap is in no
hour, because nobody measured it. Take a backup first, either way: it holds the
recorder only if that is the default SQLite database. Developer tools →
Statistics also lists each statistic; whether its menu offers the same
adjustment was not tried here.

## Older years under an ID without `_2`

*For anyone who kept the YAML package up to date for years.* Some of its
updates gave a sensor a second entity: *Total consumed energy* became
`sensor.total_consumed_energy_2`, and the years before stayed under
`sensor.total_consumed_energy`. The integration takes over the newer one with
its history, so the older years seem to be gone. They are not.

With the YAML package's IDs taken over or moved, the integration looks for
such a pair at every start and raises *Older years of … are still under another
id* under Settings → System → Repairs, with each pair and the days it covers.
Submitting it copies the older hours into Home Assistant's long-term statistics
in front of the sensor's own:

- no hour the sensor recorded itself is replaced, and the old series stays;
- a counter's running sum is counted again from its hourly values, without
  hours no house could have used, and the newer years' sums move by one fixed
  amount to follow on, so every hour of them but the first shows what it
  showed before;
- only the long-term statistics are joined, not the detailed history of the
  last days.

Nothing is written before you submit; take a backup first. If you do not want
it, choose *Ignore* on the repair. The pairs are in the entry's **Download
diagnostics** as well (`id_changes`), so a copy inside InfluxDB joins them too.

## A reading the integration now refuses, that your history may still hold

The integration refuses a lifetime energy counter above a million kWh: no
house reaches one, so a reading past it is a broken register word and the
sensor reads unknown instead of publishing it. A string inverter's counters
may go to a hundred million, because a large SG does pass one.

It is needed because of a firmware fault. All three SH-RS measured on
`SUNSTONE-H_B000.V002.P067` have a wrong high word in *Total battery charge*
(register 13042), while the word below it counts correctly. On two of them the
counter comes out a few thousand kWh too low, which looks like an ordinary
number and only the integration's own readings check can see. On the third the
high word reads the *unavailable* code, and the sensor published
**429,494,295.3 kWh** — which is the reading this ceiling now refuses.

**The refusal only works forwards.** If your recorder took such a reading
while you were on the YAML package, that number is in your long-term
statistics, and migrating keeps the same entity ID and therefore the same
statistics. The integration will not delete it: removing years of recorded
data is not a thing an upgrade should do behind you.

So if you have ever seen an absurd value — an Energy dashboard bar in the
hundreds of millions, or a *Total battery charge* graph with a cliff in it —
clear it yourself, in **Developer tools → Statistics**. Find the entity,
and on its row:

- **Delete statistics in a time range** removes the bad stretch and leaves
  the rest of the history alone. This is usually the one you want.
- **Adjust sum** corrects a single hour, if the damage is one spike.
- **Delete selected statistics** throws away that entity's long-term
  statistics entirely, and starts over.

Deleted statistics cannot be restored, so take the backup from
[Before you start](#before-you-start) first. The states behind the graph are
separate: `recorder.purge_entities` removes those and leaves the statistics
untouched, which is why it is not the tool for this.

## What the entities look like now

Whichever answer you gave, names are consistent and translatable (English
and German ship), identity and raw values sit under **Diagnostic**, and
entities your hardware does not have are **not created**. Only the ID is
inherited, with one difference: the raw register codes (`Running state raw` and friends) exist
only with the YAML package's IDs, for the dashboards that read them. With
device-scoped IDs the decoded value stands in their place — a binary sensor
for an on/off mode, a ratio with its unit.

**The running state compares differently.** With the YAML package's IDs its
state is the package's text (`Running`, `Derating Running`), so automations keep
working. With device-scoped IDs it is a key (`running`, `derating_running`) that
Home Assistant shows in your language; an automation compares with the key, which
**Developer tools → States** shows. The states of a string inverter (SG), a
wallbox and an iHomeManager are keys too (`suspended_by_the_vehicle`), always.

**The day's consumed energy has a `last_reset`.** `sensor.daily_consumed_energy`
and its filtered twin are a `total`, as in the YAML package, and say when the
inverter's day began, so a statistics card shows the day's consumption where
the YAML package booked the reset as minus the whole day. The first
`last_reset` comes with the first reset the integration sees; what the YAML
package recorded stays as it is.

**Consumed energy never reads below zero.** `sensor.daily_consumed_energy` and
`sensor.total_consumed_energy` are the same sum of the same five registers, held at zero as a
floor. A house cannot consume a negative amount, and the one moment the sum goes negative is the
inverter's midnight reset, when a poll can catch some of the five counters zeroed and some still
holding yesterday's. On the YAML package that put a drop of about a day's export into the
history every night; here the day's figure keeps yesterday's value until all five have begun
again (ten minutes at most), and then starts near zero.

## Three entities that do not come across

Everything the YAML package reads or sets has a replacement on the same ID,
including the seven `(delay)` flags and `sensor.daily_consumed_energy_filtered`.
Three entities deliberately do not, and if your dashboard uses them the cards
will break. All three are the YAML working around things Home Assistant now
does properly.

| Was | Now |
| --- | --- |
| `button.start_inverter` | Action `sungrow_modbus.start_inverter` |
| `button.stop_inverter` | Action `sungrow_modbus.stop_inverter` |
| `switch.sungrow_dashboard_enable_danger_mode` | The dashboard's lock — see below |

**Start and stop are actions**, because Home Assistant has no confirmation
dialog for a button press, and a misclick while scrolling on a phone would
stop your inverter. Who may call them is yours to choose under **Configure →
Permissions** (administrators by default); automations and scripts are not
affected. If one of yours pressed those buttons, replace the `button.press`
with the action: the register written is the same.

**The danger-mode switch guarded the YAML's own dashboard**, not the device,
so it does not come across. The integration's [own dashboard](dashboard.md)
locks its controls instead: a section opens when held for 1.5 seconds and
locks again by itself, and the lock card can wrap the controls on your own
dashboards too. To keep using the YAML's dashboard as it is, copy its
`Sungrow dashboard enable danger mode` template switch and its auto-reset
automation into your own configuration before removing the package; the
switch keeps its unique id, so the dashboard keeps working. Beyond either,
the guard is per account: a read-only user sees every reading and can change
nothing.

## Changing your mind

Open the integration's options and change **Entity IDs**. The next page says
how many entities move and where, before anything does; nothing is copied and
nothing is deleted, and the names, areas and settings you gave the entities
go with them.
This is also the way onto the YAML package's IDs when your entities came up on
device-scoped ones although you meant to migrate -- such as
`sensor.<area>_<device>_load_power` where you had `sensor.load_power`.

On the YAML package's IDs, naming the device or giving it an area leaves them
as they are, and Home Assistant's own **Recreate entity IDs** puts an entity
you renamed back on its YAML ID. An entity the package never had follows the
device, and one you gave a name of your own gets an ID from that name.

- **To device-scoped IDs**, each entity is renamed and its history and
  statistics move with it.
- **To the YAML package's IDs**, an ID that still holds the package's old
  history continues that history, which is what choosing these IDs is for.
  What was recorded under the device-scoped ID stays under that ID. An ID
  with no old history simply takes the device-scoped history across.
- **Older history already sitting on a device-scoped target ID** -- from an
  earlier move the other way -- is renamed aside to `<id>_archive` first,
  never merged and never deleted.
- **The raw register codes** (`Running state raw` and friends), which exist
  only with the YAML package's IDs, are removed on the way to device-scoped
  IDs; their history stays under their IDs.

The YAML package must not be running when you move to its IDs: its live
entities hold them, and the options page says so rather than handing out
`_2` IDs. An entity whose ID you changed yourself is left where you put it, and
so is one whose new ID another integration's entity holds; the page names each.
An ID with a number the YAML package's own change left on it (`_2`) is not one of those, and moves.
Nor is an ID from an earlier version of the integration, or from before you
renamed the device or moved it to another area: it moves from any version.
An entity the integration starts disabled is enabled on the way if the YAML
package had it enabled; one you disabled yourself stays disabled.
After choosing the new sensors in the Energy dashboard, restart Home Assistant once, or its
cost sensors stay unavailable.
Dashboards, automations and scripts are not rewritten, so check them after a
move.

## Going back to the YAML package

Removing the integration deletes its devices and entities, and nothing in
the recorder: history and statistics stay where they are. Which way back is
clean depends on the entity IDs the integration was using.

**With the YAML package's IDs**, delete the integration (Settings → Devices &
Services → *Sungrow Modbus* → Delete), put `modbus_sungrow.yaml` back and
restart. The package's entities take their IDs again, and history and
long-term statistics continue across the whole period, the integration's
months included, because both wrote the same units to the same IDs.

**With device-scoped IDs**, first decide where their history should end up:

- If the entities once had the YAML package's IDs and you moved them, their
  history moved with them. Set **Entity IDs** back to the YAML package's IDs
  in the options first (see [Changing your mind](#changing-your-mind)), then
  go back as above.
- Otherwise the package's own history never moved, and putting the file back
  picks it up again. What the integration recorded stays under its own IDs.
  Its raw history expires with the recorder's `purge_keep_days` (10 days
  unless you changed it), or at once with the `recorder.purge_entities`
  action. Its long-term statistics stay until you delete them: Developer
  tools → Statistics lists them as no longer provided, with a button to
  remove each.

Either way, the scenes, automations and danger-mode switch of the package come
back with it, so remove what you copied out of it to avoid duplicates. The
scripts from [scenes.md](scenes.md) need the integration: delete them too. A
dashboard or automation you pointed at device-scoped IDs needs pointing back.
