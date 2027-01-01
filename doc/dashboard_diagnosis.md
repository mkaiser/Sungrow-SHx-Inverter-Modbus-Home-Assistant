# Run the diagnosis from the Sungrow dashboard

The dashboard comes with the integration: add it once, and its **Diagnosis**
view starts a run, shows the results and gives you the file to send. You need
the [integration](installing.md) set up, and an
administrator account in Home Assistant.

1. [Add the dashboard](#1-add-the-dashboard)
2. [Open the Diagnosis view](#2-open-the-diagnosis-view)
3. [Answer the questions](#3-answer-the-questions)
4. [Start the diagnosis](#4-start-the-diagnosis)
5. [Wait for the run](#5-wait-for-the-run)
6. [Download the result and send it](#6-download-the-result-and-send-it)

## 1. Add the dashboard

Go to **Settings → Dashboards → Add dashboard**. Scroll to *Community
dashboards* and choose **Sungrow Modbus**.

<img src="images/HA-dashboard-add.png" width="600" alt="The Add dashboard dialog, with Sungrow Modbus under Community dashboards">

Give it a title, *Sungrow* for example, leave **Add to sidebar** on, and press
**Create**.

<img src="images/HA-dashboard-create.png" width="350" alt="The Add new dashboard dialog, with the title Sungrow and the Create button">

It is now in the sidebar. If *Sungrow Modbus* is not in the list, or the new
dashboard reports a *Timeout waiting for strategy element*, reload the page
(Ctrl+F5; in the app, close it and open it again): the browser still holds the
page from before the integration was installed.

## 2. Open the Diagnosis view

Open **Sungrow** in the sidebar and choose the **Diagnosis** tab, the last one:
a clipboard with a pulse line. It is there for administrators only. With more
than one inverter there is one Diagnosis tab for each.

<img src="images/HA-dashboard-diagnosis-tab.png" width="700" alt="The Sungrow dashboard with its last tab, Diagnosis, open">

## 3. Answer the questions

Under *Settings* at the bottom of the view is **About your installation**. No
register can answer these, and a result is worth more with them. The three
marked \* are needed before an extended test; each has an answer for every
house, *not sure* included. Each answer is saved when you leave its field.
Above the questions, *Where it answers* shows the address, port and unit
of each device the integration reads: the inverter, a wallbox and an
EnergyBridge. It is for you: crop it out of a screenshot you share. The
results card shows *the device* instead, and the document carries it only
as you allowed (section 6).

<img src="images/HA-dashboard-diagnosis-questions.png" width="350" alt="About your installation, with the three required questions answered">

Beside it, **Allowed tests** says what an extended test may do. Switch off what
you do not want before you start
([every test](capability_tests.md)). Hold the bar to unlock it, as with the
other settings. These are the switches *Configure* shows, so either place works.
Two are off until you switch them on, and say *Experimental*: the inverter clock
and the wallbox's writes. Each has been watched on very few devices, so a run
with one of them on is worth sending.

The tests card names every test that is switched off at the top, with a link
to *Allowed tests*. A run that had one switched off says so in its finished
notification, and its feature list shows the test as *switched off* rather
than *readable*.

## 4. Start the diagnosis

Under *Run → Start*:

1. **Hold the grey bar for 1.5 seconds** to unlock. It locks itself again after
   60 seconds.
2. Choose the **Mode**. A new installation is set to *Extended test* with
   **Continuous mode** on, so look before you press. The extended test is the one worth
   sending: a control appears on your firmware only once a test watched it work
   there. What yours watched appears on your inverter at once, and once sent,
   for everyone on your firmware. *Read-only* is for when
   nothing may be written.
3. Press **Start**.

<img src="images/HA-dashboard-diagnosis-start.png" width="350" alt="The Start card unlocked, with the mode Extended test, the switch Continuous mode, what follows, and the Start button">

| Mode | What it does |
| --- | --- |
| *Read-only* | Only reads. Changes nothing on your inverter |
| *Extended test* | Reads, then tests the controls once: writes each setting, checks it and puts your value back. [What that does to your house](../device-diagnosis/README.md#two-modes-read-only-or-with-capability-tests) |

**Continuous mode** lets the extended test go on: further runs start on their
own whenever the house can answer a check still missing (sun, a load, a battery
level), and end when none is left. **What follows** says how it stands: another
run follows, or this is the last one. Switch *Continuous mode* off while a test
runs and that run finishes as the last; **Stop** breaks it off at once.

If answers are missing, Start lists them and leads to them.

Stop anything else that polls the inverter first (the YAML package, another
Home Assistant, evcc): a Sungrow accepts very few connections.

## 5. Wait for the run

*Run → Now* shows how far it is and what it measures, and the tests card
underneath says when the run started, and since when *continuous* has been
starting runs. The run is in the
background: you can leave the page, and a notification tells you when it has
finished. Please do not restart Home Assistant while it runs.

<img src="images/HA-dashboard-diagnosis-running.png" width="350" alt="Now, while a run is going: its progress, what it measures, and the Stop button">

**Stop** ends a run early and needs no unlocking. What was measured is kept,
and everything the test changed is put back.

### Interactive diagnosis (an SG, an iHomeManager or a microinverter)

Some answers are in no register: which unit an SG's export limit is held in,
which register a microinverter keeps its power limit in (set it back
afterwards), or how an iHomeManager turns the app's feed-in percentage into kilowatts.
*Run → Start → Interactive diagnosis* asks you to change one setting in iSolarCloud
while the card watches the registers it should move: type the value it asks
for, press **Start**, make the change in the app, and press **Done** once the
values in the card have moved (the cloud can take a few minutes). Nothing is
written to the device. The result is kept for this firmware and this minor
version of the integration (a patch keeps it), and goes into the
next diagnosis document; **Run again** adds another run. An SH hybrid has no
interactive diagnosis steps, and the card does not show.

## A master and its slaves

The *Site* tab has a **Diagnosis** tab of its own, with one **Start all** for
every inverter of the Site. It takes the *Mode* chosen there:

<img src="images/HA-dashboard-site-diagnosis.png" width="650" alt="The Site's Diagnosis tab: what every inverter is doing, Stop all, the Mode, the switch Continuous mode and Start all, and below it each inverter's state and last result">

| Mode | How it runs the inverters |
| --- | --- |
| *Read-only* | All at once |
| *Extended test*, *Continuous mode* off | One after another, the master first, so that one test's charging does not move what another measures |
| *Extended test*, *Continuous mode* on | Further runs follow on each; they take turns by themselves |

Each inverter's own questions and *Allowed tests* still apply, so answer them
on each inverter's own Diagnosis tab first. If one inverter is missing an
answer, or the permission to write, nothing is started. **Stop all** stops
every inverter's run.

Below, *Inverters* shows what each one is doing and its last result. Tap one to
open its own Diagnosis tab: its results, and its download are there. Each
inverter gives a file of its own; please send each.

## 6. Download the result and send it

When a run has finished, press **Download the last diagnosis** at the foot of
*Results*. Between two runs in continuous mode the link is there too.

<img src="images/HA-dashboard-diagnosis-download.png" width="650" alt="Results, with Download the last diagnosis at its foot">

You get one `.json` file. Your serial number is replaced by a stand-in starting
`anon-`, and the address is left out unless it is
a home-network one (such as `192.168.1.20`), which says nothing about where you live. It does hold the time of the reading and the values at that moment
([what is in it](../device-diagnosis/README.md#what-a-run-writes-and-what-to-send)).
Look at it, then attach it to
[a diagnosis issue](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/new?template=1-diagnosis.yml).
**Send it on GitHub**, beside the download, opens the form with your model and
firmware in the title; drag the file into its first box. Each installation has
one issue: if you have yours already, add the new file there as a comment.

<img src="images/HA-dashboard-diagnosis-send.png" width="466" alt="The red box at the top of the tests card: Please send us this diagnosis data, and why">

**Whether it is worth sending** is said at the top of the tests card, in red
when it is, one bullet a reason, and in the notification at the end of a run:
controls your tests watched work where no release had, a firmware the project
has no diagnosis of, or a finding. Where
none of those holds, the tab says there is no need to send it (the link then reads
**Send it anyway**), and after a
read-only run that left controls hidden, that an extended test would tell the
project more. The advice is
shown as long as the document can be downloaded, so until a restart.

Above the links, *Results* names any control hidden on your firmware because
no test has yet watched it work there. The extended test can unlock it, best
run in daylight with export. A control it watched work appears once no test
is running and continuous mode has ended (the entry reloads for it), and says
*confirmed on this inverter* in its attributes. A later run that sees it fail
takes it away again.

**No link there?** The file is kept until Home Assistant restarts. Press
**Device page** under *Run → Info*, then **Download diagnostics** on that
page: it gives you the results too.

*Failed* or *Waiting* checks are no reason to hold the file back: they are what
the diagnosis is for. The images here are from a simulator, so your counts will
differ.

What else the view shows, *Results*, *Log* and *Clear* included:
[the dashboard guide](dashboard.md#diagnosis).
