# Capability diagnoses

Which registers a Sungrow installation actually answers varies by model,
wiring, transport and firmware, so the integration's capability model is
built from diagnoses of real machines. Published diagnoses are in
[`results/`](results/); [devices-wanted.md](devices-wanted.md) says which
devices are missing and what each would settle.

## Contributing your device diagnosis

Any model is welcome, an RS, MG, T-series, wallbox, SBR or Logger above all.
Send the result in
[a diagnosis issue](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/new?template=1-diagnosis.yml),
one for each installation (a later file is a comment there);
only where the integration gets something wrong, attach it to a bug report instead.
Three ways to run it:

### 1. In Home Assistant, with the integration

1. On Home Assistant 2026.11 or later, in *Settings → Marketplace → Add from
   link*, add
   `https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant`
   as type *Integration*, download it and restart Home Assistant
   ([the whole guide](../doc/installing.md)).

2. *Settings → Devices & services → Add integration*, search for
   *Sungrow Modbus*.

   <img src="../doc/images/HACS-add-integration-sungrow-modbus.png" width="400" alt="Add integration searching for Sungrow modbus, showing Sungrow Modbus">

3. Choose **Search my network for it**, or **I know the address** (behind a
   WiNet-S, the dongle's).

4. Add the Sungrow dashboard (*Settings → Dashboards → Add dashboard →
   Sungrow Modbus*) and open its **Diagnosis** tab
   ([step by step, with screenshots](../doc/dashboard_diagnosis.md)).

5. Answer *About your installation*, hold the bar under *Start* to unlock,
   choose the *Mode* and press **Start**:

   <img src="../doc/images/HA-dashboard-diagnosis-start.png" width="350" alt="The Start card on the Diagnosis tab, unlocked, with the mode and the Start button">

   - *Read-only* only reads;
   - *Extended test* adds the
     [capability test](#two-modes-read-only-or-with-capability-tests), which writes
     each setting and puts your original value back, checked by reading it
     again;
   - *Continuous mode*, on unless you switch it off, repeats the capability
     test on its own whenever the house can answer a check still missing.
     *What follows* says whether another run comes; switched off during a run,
     that run is the last.

   The run is in the background: you can leave the page, and a notification
   tells you when it has finished. Please do not restart Home Assistant while
   it runs. **Stop** ends a run early and still puts everything back.

6. When it has finished, press **Download the last diagnosis** under
   *Results*, and send that file.

   <img src="../doc/images/HA-dashboard-diagnosis-download.png" width="550" alt="Results on the Diagnosis tab, with Download the last diagnosis at its foot">

**Without the dashboard**, the device page has the same: choose what to run in
**Diagnosis: mode**, press **Diagnosis: start**, and when it has finished
**Download diagnostics**.

<img src="../doc/images/HA-settings-device-start-diagnosis.png" width="300" alt="Device page with the diagnosis mode, Start and Stop">

### 2. From a terminal

1. Get this folder, either with git, which fetches only `device-diagnosis/`:

   ```bash
   git clone --depth 1 --filter=blob:none --sparse --branch main https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant.git
   cd Sungrow-SHx-Inverter-Modbus-Home-Assistant
   git sparse-checkout set device-diagnosis
   cd device-diagnosis
   ```

   or without git: *Code → Download ZIP* on the repository page, unpack it
   and open the `device-diagnosis/` folder inside.

2. Run, from inside it, and follow the questions:

   ```bash
   scripts/diagnosis.sh            # Linux, macOS
   scripts\diagnosis.cmd           # Windows, or double-click it
   ```

Add the address if you know it: `scripts/diagnosis.sh 192.168.1.50`. The
launcher fetches Python and the library through
[uv](https://docs.astral.sh/uv/) (asking before it installs uv) and changes
nothing else; after that the diagnosis talks only to your network and publishes
nothing. It finds the devices, a wallbox on its own address included, asks a
few questions no register can answer, reads for 5 to 40 minutes, and prints
which file to send.

**On Windows, choose *Allow access* if the firewall asks.** The diagnosis
listens for the announcements your devices make on the network, and Windows
asks the first time a program does that. Declining does not stop the run; it
quietly thins what the diagnosis hears, so a device that is there can come out
missing.

**Stop anything else polling the inverter first**, if you can: a Sungrow
accepts very few connections, and a second reader makes registers look
broken. Dropped connections in the output are normal; the diagnosis reconnects.

### 3. With an AI coding agent, in the dev container

If you have VS Code, Docker and an AI coding agent (Claude Code, OpenAI
Codex, GitHub Copilot's agent mode or similar), the agent can do the whole
thing with you. It searches your network, asks you the questions, runs the
diagnosis, compares what it found with what is already known, and then
opens a pull request or gives you the file for the issue. It writes to your
inverter only if you say yes to the capability test. The procedure it
follows is
[`.agents/skills/run-diagnosis/SKILL.md`](../.agents/skills/run-diagnosis/SKILL.md).

1. Clone the repository, open it in VS Code and choose *Dev Containers:
   Reopen in Container*. The first build takes a few minutes.
2. Start your agent in the container and paste:

   ```text
   Follow .agents/skills/run-diagnosis/SKILL.md to run the device diagnosis
   on my Sungrow inverter. My home network is 192.168.1.0/24 (or: my
   inverter is at 192.168.1.50). Ask me about the capability test.
   ```

   Put in your own network or address; leave that line out and the agent
   asks. In Claude Code, `/run-diagnosis` at the start of the prompt does
   the same.
3. Answer its questions. Pause Home Assistant's Sungrow polling while it
   reads, if you can.

### Two modes: read-only, or with capability tests

A **read-only diagnosis** reads your inverter and writes nothing to it. A
**diagnosis with capability tests** reads the same, then runs the capability
test. Both end with a table of **feature sets** (forced charging, the feed-in
limit, cutting PV, the schedules, the battery limits, backup, stop and start),
each with how far this run tested it: *confirmed*, *wrong scale*, *write
refused*, *inconclusive*, *readable* (it answered, and nothing wrote to it),
*not available* or *not read*. A read-only diagnosis can say no more than
*readable*.
[What the diagnosis can test](../doc/capability_tests.md) lists every
capability, what each mode does with it, and what is still untested.

The **capability test** is what the project needs most: a control appears on a
firmware only once a test watched it work there. In Home Assistant, what it
watched work appears on your own inverter at once; sent, on everyone's with
that firmware. It runs only with your leave:
in Home Assistant by pressing **Start** in an *Extended test* mode, the mode a
new installation is set to; in a terminal at the last question, which reads out
every effect first and where Enter is yes (`--capability-test no`, or a run with
no terminal, writes nothing). That test
checks that the integration writes each setting at the right scale, and to do
it, after the reading is finished, it:

* forces the battery to charge and to discharge, for less than a minute;
* switches feed-in limitation on briefly, where it is off;
* cuts PV generation for about half a minute, where the inverter has the
  register for it (31211), and lets it run again;
* sets a forced-charging window around now, and moves the discharge windows
  away from now, each for a minute or two, where the inverter has them;
* caps grid import for about two minutes during a forced charge, where the
  inverter has the site import limit;
* charges the battery in External EMS mode for about 40 seconds, and watches
  the inverter end the charge by itself when its heartbeat runs out;
* stops the inverter and starts it again: 3 to 4 minutes without PV
  production in daylight, over 6 at night, and anything on the backup output
  loses power.

Every setting it touches is saved to a snapshot file first, and put back and
read back at the end, whatever happens. If something cannot be put back the
run says so, keeps the file, exits 5 and prints the one command that
restores it:

```bash
scripts/diagnosis.sh tests 192.168.1.50 --restore <the file it names>
```

#### In Home Assistant, opt out of what you do not want

The button is your yes. The restart, the feed-in limitation, the PV cut,
the two timed windows, the import limit and the EMS heartbeat are each **on
unless you switch them off**, under *Allowed
tests* on the dashboard's Diagnosis tab, or under *Settings → Devices &
services → Sungrow Modbus → Configure → What the capability test
may do* ([every option there](../doc/integration_options.md)). Switch them
off **before** pressing the button; what you switch off stays off. With all
seven off, the test still forces the battery and checks every setting's
scale, and the document records which checks it skipped because you said
no.

Leaving them on answers the open questions: the PV cut is how your firmware
gets the **Cut PV generation** switch (it needs 500 W of PV, so it skips
itself at night), the restart puts your model's recovery time on record, and
the timed windows show whether your firmware obeys a forced-charging window
and the discharge schedules (they need the battery able to charge, or
discharging, so they too skip themselves when there is nothing to watch), and
the import limit whether it holds a grid charge to the cap. The EMS heartbeat
is how your firmware gets the **External EMS heartbeat** as a setting (it needs
the battery under 85 % and not charging already).

#### In a terminal, it is the last question

At the keyboard Enter is yes, after the question has read out every effect.
With nobody there — no terminal, or input that ends at the question — the
answer is no and nothing is written. A diagnosis that ran without it prints the
command that runs it later, into the document just written:

```bash
scripts/diagnosis.sh tests <host> --port 502 --unit 1 --merge-into <diagnosis-file>.json
```

Take `--port` from the printed line: 516 means the inverter was reached
inside TLS, as behind a WiNet-S whose port 502 is off, and a `--restore`
needs the same port.

Run it again into the same file at another moment of the day, and both runs
are kept: some checks need sun, some need the dark (the site import limit,
for one), and one document then carries them all, each dated. `--replace`
puts a run in place of the ones already there; a run through the WiNet-S is
never kept beside one over the cable, so moving to the other path asks for it.

`diagnosis.sh tests ...` hands everything after `tests` to
`sungrow_capability_test.py`: `--dry-run` resolves the whole plan and writes
nothing, `--restore <snapshot>` puts back a run that died halfway,
`--start-only` starts a stopped inverter, `--export-scale` asks how this
firmware writes register 13074 with one write that changes nothing, and
`--forced-startup` tests register 13017: run it with the inverter in standby
because its battery is at the minimum and there is no PV, usually at night,
and it writes 0xAA, watches the inverter start, writes 0x55, watches it go
back to standby, and restores the register.

### What a run writes, and what to send

Two files, both in `device-diagnosis/` — the folder above the launchers,
whichever way the diagnosis was started. Inside a checkout `.gitignore` covers
both by name.

| File | What is in it |
| --- | --- |
| `<label>.json` — **send this one** | What your inverter is and what it answered. The serial is replaced by a stand-in starting `anon-`, and the address is left out unless it is a home-network one (such as `192.168.1.20`), which says nothing about where you live. It does carry the date and time of the reading and the live values read at that moment — power, battery, meter |
| `sungrow-scan-<date>-<time>.log` — **keep this one** | The transcript: everything the run printed, including the **real** serial and addresses. Useful to send *privately* if something went wrong. Never published |

A wallbox at its own address adds a third, `<model>-<reporter>-<stand-in>-wallbox-tls.json`,
to send as well, and an iHomeManager, a Logger or an SG string inverter one of
its own each. A capability test that could not put everything back leaves a
`<time>-snapshot.json`, which `--restore` takes and removes.

No un-redacted copy of the document is written, so `--save
device-diagnosis` cannot put a real serial here whatever it is asked.
Look at the file, then attach it to [a diagnosis issue](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/new?template=1-diagnosis.yml) if you are
happy to.

### What the last line means

The last line of the run is the exit code and its sentence, because a pasted
transcript loses `$?`. Over several devices the worst one wins.

| Code | Means |
| --- | --- |
| 0 | the scan completed and every device produced a whole document |
| 1 | nothing was collected — no device found, or the link went before the first read. Try giving the address; port 502 is usual, a Logger uses 503, and a WiNet-S with 502 off answers on 516, which is tried by itself |
| 2 | this cannot run here — an address or `--address-tail` that cannot be used |
| 3 | collected, but something the filename is built from did not read (the device type, the output type, the serial or the readings), so the name under-claims. Worth a second run, and worth sending anyway |
| 4 | collected, but the reported transport contradicts the measurement. Settle that before publishing |
| 5 | the capability test left something changed. Run the `--restore` line it printed; it is safe to repeat |

Without the capability test nothing here changes anything on your inverter, so
re-running is always safe.

### The questions, and the command that repeats them

In order: whether anything else is polling the inverter, its unit id (only
where it matters), how the reading reaches it, whether a Modbus proxy is in
the path, whether a non-Sungrow inverter shares the meter, who to credit, a comment, the
battery (only where the registers cannot settle it), and last the capability
test. A wallbox at its own address is asked two: who to credit, and a comment.

Every question has a flag, and a flag given is a question not asked
(`scripts/diagnosis.sh --help` lists them). Before it starts reading, the diagnosis
prints the line that repeats the run with every answer and asks nothing —
with the real host on screen, and with `<host>` in the document's
`command_line`, beside `--address-tail` where the address is a home-network
one:

```
python/sungrow_diagnosis.py <host> --address-tail 001.050 --unit 1 --pollers no
  --transport direct_lan --proxy no --other-inverter no
  --reporter mkaiser --comment '' --battery 'Pylontech Force H1, 14.4 kWh'
  --capability-test no
```

An empty answer is still written (`--comment ''`), because an absent flag
means "ask". The line is rebuilt from the answers rather than copied from
`sys.argv`, since most of them were typed at prompts. `--port`, `--timeout`
and `--passes` appear only where they differ from the defaults. On a later
run `--address-tail` combines the published tail with the first two octets
of the local IPv4 route. Documents read before the diagnosis existed
carry the equivalent `probe.sh capabilities <host> ...` line, which repeats
the reading but not the block read test.

### What is in `scripts/`

| File | What it is |
| --- | --- |
| `diagnosis.sh` | the launcher on Linux and macOS |
| `diagnosis.cmd`, `diagnosis.ps1` | the launcher on Windows; the `.cmd` only starts the `.ps1` |
| `python/sungrow_diagnosis.py` | the diagnosis, start to finish. Its PEP 723 header names the library version it runs on. Its parts are `python/diagnosis_*.py`: what it finds (`_finding`), one reading per device (`_devices`), the closing summary (`_summary`), and the line that repeats a run (`_replay`) |
| `python/sungrow_capability_test.py` | the inverter's capability test, which writes. The diagnosis runs it only with your yes; `diagnosis.sh tests ...` runs it on its own |
| `python/sungrow_wallbox_capability_test.py` | the wallbox's capability test, the other file here that writes: a wallbox at its own address, over TLS on port 516. Without `--leave` it is a dry run, and `--leave` writes only with `--standalone`: a wallbox a hybrid inverter manages ignores writes to its own registers (the inverter drives them) |
| `python/sungrow_managed_wallbox_test.py` | the capability test of a wallbox a hybrid inverter manages: it writes the **inverter's** EV charger settings (mode, user current, charging on/off) and judges each by what the car draws; the wallbox is only read. Without `--leave` it is a dry run, and with it nothing is written until a car charges |
| `python/probe.py` | the individual steps — `mdns`, `sweep`, `units`, `capabilities`, `dump` |
| `python/probe_link.py`, `probe_asking.py`, `probe_reading.py` | what both of those share: the connection to a device, the questions, and the reads |
| `python/blocks.py` | the block read test from a terminal: which grouped read a device fails. `--client raw` uses the library's strict raw socket, which names the count a padded frame needs |
| `python/wallbox_direct.py` | finds and reads a wallbox at its own address, over TLS on port 516 |
| `python/string_inverter_direct.py` | reads an SG string inverter by its own map, read only: the identity, PV, AC, meter and tracker blocks raw, the serial masked. The capability test and the block read test never run on one |
| `python/ihomemanager_direct.py` | reads an iHomeManager or a Logger at unit 247, over Modbus TCP or inside TLS on port 516: its documented registers and the gaps between them; any text outside a documented string is published only as a stand-in |

`probe.py capabilities <host>` is the reading on its own, for a maintainer
who wants only that. It writes the document to the current directory, or to
`device-diagnosis/` with a bare `--save`.

What each part of a document means, how the filename is built, and the
library the scripts run on: [reference.md](reference.md).
