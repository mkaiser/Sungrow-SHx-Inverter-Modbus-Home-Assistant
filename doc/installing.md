# Installing

**The integration sets your inverter up properly**: sensors, controls, and the
diagnosis and capability test on the same device page. Setup asks one real
question — what happens to `modbus_sungrow.yaml`'s sensors, which decides
where years of history attach — and only where you have ids to take
over. If you would rather not decide yet, answer *Start fresh*: your YAML
package keeps its ids and its history, and the options page can switch this
entry onto them later. [Moving from the YAML package to the
integration](integration_migration.md) describes the answers and the way
back.

With an AI assistant: ask it to follow
[the install skill](https://raw.githubusercontent.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/main/skills/sungrow-install/SKILL.md).

It needs **Home Assistant 2026.11 or later**, and installs through
**Settings → Marketplace**. Five steps; the third is the one people forget.
Installed the preview channel before? [Coming from the preview
channel](#coming-from-the-preview-channel) comes first.

## 1. Find it in the Marketplace

Open **Settings → Marketplace** and search for **Sungrow Modbus**, by mkaiser.
Several integrations have Sungrow in their name; this is the one. No GitHub
account is needed.

[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=mkaiser&repository=Sungrow-SHx-Inverter-Modbus-Home-Assistant&category=integration)

The badge opens the same page in your own instance. If your browser has never
been told where your instance is, it asks once and remembers.

**If the search does not find it**, use **Settings → Marketplace → Add from
link**:

| Field | Value |
| --- | --- |
| GitHub link | `https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant` |

<img src="images/HA-marketplace-add-from-link.png" width="450" alt="The Add from a GitHub link dialog, with this repository's address typed in">

The dialog asks for the link first. Adding a repository from a link needs a
read-only GitHub connection, which the Marketplace asks for when you select
**Add**; any account works.

## 2. Download it

Open the repository and press **Download**. The version shown is the
release you get; quote it in bug reports.

## 3. Restart, with internet access

The register knowledge is a separate Python package,
[`sungrow-modbus`](https://pypi.org/project/sungrow-modbus/), pinned in the
integration's `manifest.json`. On the first start Home Assistant
pip-installs it, so that start is slower and needs to reach PyPI. Without it,
setup fails with `RequirementsNotFound` and the integration does not appear:
a network problem, not a bug.

## 4. Add the integration

[![Open your Home Assistant instance and start setting up Sungrow Modbus.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=sungrow_modbus)

The badge opens the setup in your own instance. By hand it is
**Settings → Devices & services → Add integration →** search for
**Sungrow Modbus**.

![Add integration searching for Sungrow modbus, showing Sungrow Modbus](images/HACS-add-integration-sungrow-modbus.png)

The first screen asks *Where is the inverter?*. **Search my network for it**
probes the range you confirm and identifies what answers; **I know the
address** takes the address (behind a WiNet-S, the dongle's), an
iHomeManager's, a Logger's or a wallbox's too. Where more than
one device answers, it lists them with each inverter's part in a cluster.
With more than one inverter it asks which of them belong together
([step by step](master_slave.md)) and what to call this one, and only where the YAML package's ids are there to take over, which entity
ids to use. The diagnosis's questions
are under **Configure** ([every option](integration_options.md)).

Typing the address asks for three things:

| Field | Default | What to give |
| --- | --- | --- |
| *IP address or hostname* | none | The inverter's address as your router lists it; behind a WiNet-S, the dongle's. Reserve it in the router first. If it moves anyway, **Reconfigure** on the entry points it at the new one. A wallbox with an address of its own needs only that address. One on LAN and WLAN has two: give the LAN one, and the entry stays there whichever the wallbox announces |
| *Port* | 502 | 502 unless somebody changed it; a Sungrow Logger uses 503; an iHomeManager answers on 502, 503 or 504, with one connection per port. If nothing answers on the port given, the other ports a Sungrow device uses are tried, so the address alone is enough |
| *Device address* | 1 | 1 for a single inverter; leave it for an iHomeManager or a Logger. The second inverter of a master/slave cluster answers on 2: give its own address, and add each inverter as its own entry. Setup then asks which belong together ([step by step](master_slave.md)) |

A Sungrow accepts very few Modbus connections at once. Stop anything else
that polls it (the YAML package, another Home Assistant, another tool)
before adding the integration, or the first read fails with *could not
reach*.

## 5. The dashboards

**The Sungrow dashboard**: **Settings → Dashboards → Add dashboard**, then
*Sungrow Modbus* under *Community dashboards* ([the guide](dashboard.md)).

**Home Assistant's Energy dashboard** is not filled in by itself; no
integration can do that during setup. Two ways:

- The Sungrow dashboard's **Energy** view lists, field by field, which of your
  sensors to pick. With one inverter and an empty Energy dashboard, **Add
  these for me** enters them after asking; it never changes one that is set up.
- By hand, **Settings → Dashboards → Energy**:

  | In the dashboard | Pick |
  | --- | --- |
  | **Grid consumption** | *Total imported energy* |
  | **Return to grid** | *Total exported energy* |
  | **Solar production energy** | *Total PV generation* |
  | **Energy charged into the battery** | *Total battery charge energy* |
  | **Energy discharged from the battery** | *Total battery discharge energy* |

  [The Energy dashboard guide](energy_dashboard.md) has the entity ids, the
  power sensors, the wallbox and several inverters.

Coming from the YAML package with its entity ids taken over, your Energy
dashboard keeps working as it is.

## Running the diagnosis

The easiest place is the Sungrow dashboard's **Diagnosis** view (administrators
only): answer *About your installation* at the bottom, hold the lock open,
choose the *Mode* and press **Start**. *Results* fills as it runs, and
**Download the last diagnosis** is the file to send
([step by step, with screenshots](dashboard_diagnosis.md)).

Without the dashboard, on the device page (Settings → Devices & services → Sungrow Modbus → the
device):

![Device page with the diagnosis mode, Start and Stop](images/HA-settings-device-start-diagnosis.png)

Choose what to run in **Diagnosis: mode**, then press **Diagnosis: start**.
A new entry sits at *Extended test* with **Diagnosis: mode, continuous** on:
that tells us the most. A press therefore writes settings and puts them back,
unless you choose *Read-only* first.
The run is in the background: you can leave the page, a notification says
when it has finished, and **Download diagnostics** then carries the document.
Please do not restart Home Assistant while a run is going.

- *Read-only* reads and never writes. The sensors beside it show progress.
- *Extended test* adds the capability test, which writes
  settings and puts every one back, checked by reading it again. Read
  [what it does, and how to opt out](../device-diagnosis/README.md#two-modes-read-only-or-with-capability-tests)
  first. On an SG string inverter it is the SG's own test
  ([its switches](integration_options.md#an-sg-string-inverters-entry)).
- **Diagnosis: mode, continuous** lets further tests follow on their own,
  whenever the inverter is running and the house can answer a check still
  missing. The next one waits 5 minutes after a run that settled something,
  and 30 to 60 minutes after one that did not, unless another check becomes
  possible. It leaves out what earlier runs established, the
  inverter restart included. **Diagnosis: current step** says what it waits
  for, **Diagnosis: next attempt** when it looks again and **Diagnosis:
  mode, what follows** whether another run comes at all. Switched off during a
  run, that run finishes as the last. It also ends with **Diagnosis: stop**,
  when nothing is left to wait for, or at a restart.
- **Diagnosis: stop** ends a run early. What it measured is kept, and every
  value it changed is still put back; no restart is started.
- **Diagnosis: skip completed tests** decides what a single extended run
  does: on (the default), it tests only what earlier runs have not answered
  yet; off, it is the full test again. Continuous mode switches it on. A test
  whose logic an update changed counts as not answered, and runs again.

An extended test is refused until *How this inverter is connected*, the Modbus
proxy question and the other-inverter question are answered, in the Diagnosis
view or under **Configure**. Each has an answer for every house, *not sure*
included.

Send the document in
[a diagnosis issue](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/new?template=1-diagnosis.yml).
For a bug, see [troubleshooting](integration_help.md#troubleshooting) first,
then open an issue with **Download diagnostics** (serial and address removed)
and the version the Marketplace shows.

## Updating

The Marketplace offers each new release as an update. Press **Update**,
then restart: Home
Assistant installs the library version the new pin names. The entry, its
entities and their history survive.

**A new release can take some hours to show up.** The Marketplace reads its
catalog every six hours, and the catalog itself notices a release with a
delay. To see it at once: **Settings → Marketplace →** the integration
**→ ⋮ → Refresh information**.

## Testing a pre-release

A pre-release (a version such as `1.0.13b1`) is offered only to those who ask
for it, so a change can be tried on a few installations before everyone gets
it:

1. **Settings → Marketplace → Sungrow Modbus → ⋮ → Include pre-releases**.

   <img src="images/HA-marketplace-pre-release.png" width="600" alt="The Marketplace's page for Sungrow Modbus with its menu open: Repository, Refresh information, Reinstall, Install another version, Include pre-releases, Issue tracker, Uninstall">

2. **⋮ → Refresh information**; the update is then offered like a release.
   **Update**, then restart.

To try one particular pre-release instead, without being offered every
later one: **⋮ → Install another version**, which lists every release,
pre-releases included, whether or not they are switched on; pick the version
you were asked to test, then restart. The same list takes you back to a
release.

After *Include pre-releases*, the menu reads *Exclude pre-releases*, which switches it back. Until you
do, every later pre-release is offered too; the next full release is newer
than its pre-releases, so it reaches you either way. The same setting is the
*Pre-release* switch on the Marketplace's device for Sungrow Modbus (disabled
until you enable it).

## Going back

1. **Settings → Devices & services → Sungrow Modbus →** delete the entry.
2. **Settings → Marketplace →** the integration **→ ⋮ → Remove**.
3. Restart.

If you took over the YAML package's entity ids, returning to the package needs
the reverse migration in [integration_migration.md](integration_migration.md).

## Coming from the preview channel

The preview channel (the `…-preview` repository) is archived and gets no
updates. The Marketplace cannot switch an installed integration from one
repository to another: it refuses to download one whose domain another
repository already installs, and refuses to remove one that is still set
up. So the switch is five steps, after one update:

0. **Update the preview to its last version first**, if the Marketplace
   still offers one, and restart. That update brings your entries' stored
   settings and entity unique ids up to the current form, which only
   happens while the entries exist; afterwards the ids the new entries ask
   for match the ones you have. Then **note each entry's address, port and
   device address** (its menu → *Reconfigure* shows them; *Download
   diagnostics* hides the address) and its options under *Configure*.
1. **Settings → Devices & services → Sungrow Modbus (preview) →** delete
   every entry.
2. **Settings → Marketplace →** the preview **→ ⋮ → Remove**.
3. Add this repository and download it ([steps 1 and 2](#1-add-the-repository-to-the-marketplace)).
4. Restart, with internet access.
5. Add the integration again, with the same answers as before.

Your entity ids and their history come back: Home Assistant keeps a
deleted entity's id for 30 days and gives it to the same entity when it
returns, and the devices get their areas back. The options are asked
again. What the integration kept for each entry starts empty: the
diagnosis's test history and recordings, and the list of changed ids.
