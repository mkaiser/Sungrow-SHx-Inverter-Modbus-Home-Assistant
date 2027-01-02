# Developing the Home Assistant integration

This is about the **new custom integration** (`custom_components/sungrow_modbus`)
and its device library (`src/sungrow_modbus`), not the YAML package, which lives on
branch `archive/2026-legacy` and is unaffected by anything here.

## Getting a dev environment

> [doc/development.yaml](development.yaml) is the copy-paste companion to this
> page: every command in order, the optional secrets, the dev instance's login,
> and how to get the web UI to your desktop and onto the LAN. This page
> explains why; that one is what you paste.


Open the repo in the devcontainer (VS Code: *Dev Containers: Reopen in
Container*). It pins Python 3.14 - Home Assistant 2026.11 requires 3.14.2 or
newer - installs Home Assistant and the tooling via
`scripts/dev/setup.sh`, and forwards ports 8123 (Home Assistant), 5020 (the
simulator), 8125 (`make dev-real`, the same tree against real hardware) and
8126 (the Marketplace testbed).

The devcontainer is this project's own, on Microsoft's Python image. The one
copier-agent-workflow can manage is not used here (`own_devcontainer` in
`.copier-answers.yml`): its base is a slim Python image without the build tools.

On Windows, clone into a **named container volume** (*Dev Containers: Clone
Repository in Container Volume*) rather than bind-mounting the Windows
filesystem. A bind mount works but makes Home Assistant startup and pytest
noticeably slower.

No devcontainer CLI? The devcontainer is Microsoft's Python image plus `gh`,
so the same environment, without `gh`, is one command:

```bash
docker run --rm -it -p 8123:8123 -p 5020:5020 -v "$PWD:/workspace" -w /workspace \
  mcr.microsoft.com/devcontainers/python:3.14-bookworm bash -lc \
  'scripts/dev/setup.sh && bash'
```

## Continuing a Claude Code session inside the container

The devcontainer bind-mounts the host's `~/.claude` to `/home/vscode/.claude`,
so Claude Code's auth, settings, transcripts and plan files are the same on
the host and in the container. Start a session on either side and it picks up
where the other left off; a container rebuild loses nothing.

The mount source is written as `${localEnv:HOME}${localEnv:USERPROFILE}`.
Exactly one of those is set on any given host, so the same line works on
Windows and on Linux/macOS. `initializeCommand` creates the folder on the
host first (`.agents/tools/init-host.ps1` on Windows, `init-host.sh`
elsewhere), because a missing mount source stops the container from starting.
`CLAUDE_CONFIG_DIR` points Claude Code at the bind, so `.claude.json`
(onboarding, project trust, MCP approvals), which otherwise sits beside
`~/.claude` and goes with a rebuild, is kept as well.

VS Code's file tree shows this folder and the container's other host mounts
(OpenCode's and Kilo's data and config) under `.host-mounts/`, one symlink each, e.g.
`.host-mounts/claude`. `.agents/tools/setup.sh` makes them at every container
start; run it again if they are missing. The folder ignores itself in git.
What is behind a link is the host's own folder, logins included: deleting the
link is harmless, deleting a file inside it deletes it on the host. The links
resolve only inside the container.

One thing does *not* follow automatically: Claude Code keys project memory by
workspace path, and the workspace is `C:\...` on the host but
`/workspaces/...` in the container, so the two resolve to different project
directories. That is why the durable repo context lives in `AGENTS.md`, the
wiki in `.wiki/` and the backlog in `backlog/` instead - all committed and
path-independent. `CLAUDE.md`, which includes `AGENTS.md`, is loaded
automatically wherever the repo is opened, and `AGENTS.md` points into the
wiki.

`.claude/settings.json` turns off what this project never uses, about a third
of what a session sends before its first word: Artifacts (`enableArtifact`),
the claude.ai connectors (`disableClaudeAiConnectors`; GitHub goes through
`gh`) and the bundled document and browser skills (`skillOverrides`). A
project or local settings file can only turn these off, so to use one here,
change the project file rather than `settings.local.json`.
`.agents/tools/sessionCost.py` measures what a session start costs.

## A diagnosis of your own inverter, with an AI agent

[`.agents/skills/run-diagnosis/SKILL.md`](../.agents/skills/run-diagnosis/SKILL.md)
is a procedure any coding agent can follow (Claude Code loads it as the
`run-diagnosis` skill; Codex, Copilot and others read it when told to). It
runs the device diagnosis against real hardware from this container: it
sweeps the LAN you name (mDNS does not reach the container), asks the
diagnosis's questions and passes them as flags, runs it, ingests the result
on a scratch branch, and opens a PR or hands over the file for a diagnosis issue. It
writes to the inverter only after an explicit yes to the capability test.
Paste:

```text
Follow .agents/skills/run-diagnosis/SKILL.md: run the device diagnosis on my
inverter at 192.168.x.y, read-only. Ingest what it finds and tell me
whether it is news.
```

In Claude Code, `/run-diagnosis` in place of the first line does the same.
Without an address the agent asks for the network to search. It runs on the
tree's library; `make scan-local` is the launcher's equivalent by hand.

## The GitHub CLI

The devcontainer installs `gh` and sets `GH_CONFIG_DIR` to
`/home/vscode/.claude/gh-devcontainer`, inside the `~/.claude` bind above, so
one `gh auth login` in the container's terminal (GitHub.com, HTTPS, log in
with a web browser) survives every rebuild, and the host needs no folder made
by hand. It is the container's own login: gh on Windows keeps the host's in
`%AppData%\GitHub CLI`. The token sits in the host's `~/.claude`, so treat
that folder as holding a credential.

Rewriting the pinned issue with the wanted devices (#786), for one, is then
`gh workflow run diagnosis-issue.yml`.

## Day-to-day

| Command | What it does |
| --- | --- |
| `make help` | The shortcuts for everything below; `make check` is the CI gate |
| `scripts/dev/setup.sh` (`make setup`) | Install Home Assistant, the device library (editable) and tooling |
| `scripts/dev/develop.sh` (`make dev`) | Boot Home Assistant on <http://localhost:8123> against `config/`, onboarded as `dev` / `dev` |
| `scripts/dev/simulate.sh` (`make sim`) | Regenerate the register seed and serve it on port 5020 |
| `make dev-real` | Another instance on :8125 against `config-real/`, so a day on real hardware leaves the simulator's history and entity ids alone |
| `make dev-bg`, `make sim-bg`, `make stop` | The same two in the background, logging to `/tmp/ha.log` and `/tmp/sim.log`, and stopping them |
| `make forget` | Drop the stored Sungrow config entry, so the next boot starts at *Add integration* |
| `scripts/dev/fetch_references.sh` (`make refs`) | Clone upstream sources into `.reference/` for reading, hassfest included |
| `scripts/dev/hassfest.sh` (`make hassfest`) | Run hassfest on the integration in `.venv-marketplace/`, against the clone from `make refs` |
| `scripts/dev/ha_watch.py` | The helper a one-off hardware watch presses through, so its restore does not depend on a token that expires; `--restore <note>` finishes a dead watch's |
| `make test` | The whole suite in parallel, one worker a CPU thread, an idle worker taking tests over from a busy one: about 4.5 minutes on 4 cores with 8 threads. On a bind-mounted Windows drive it syncs the working tree, uncommitted files included, to the container's disk and tests that copy (`scripts/dev/run_tests.py`); `pytest` called directly runs in the checkout, at less than half the speed there. `pytest -q` runs the suite in one process. Without coverage: the floor (`fail_under` in `pyproject.toml`) is enforced only by `validate.yml` and `release.yml`; `pytest -q -n logical --dist worksteal --cov` checks it locally |
| `pytest` | Library and integration tests (no network needed) |
| `ruff check . && ruff format .` | Lint and format |
| `mypy` | `--strict` over the library and the integration |
| `make quick` | `make check` without the test suite, its checks side by side, in about 15 seconds; every check runs even after one fails |
| `make hooks` | Run the method's checks, the privacy check and `make quick` before every commit (`.githooks/pre-commit`, `commit-msg`; `setup.sh` enables it too) |

Add the integration from *Settings → Devices & Services → Add Integration →
Sungrow Modbus*. It offers a network search or an address typed by hand; for
the second, point it at either:

- the simulator: host `localhost`, port `5020`, device address `1`
- a real inverter: its IP, port `502`, and the device address from
  `secrets.yaml` (`sungrow_modbus_device_address`, normally `1`)

The flow identifies what answers rather than trusting the address: it sweeps
units 1-5 for the inverter and finds a battery or wallbox behind it. Every
new entry is an ordinary one: entities, controls, and the diagnosis and
capability test beside them under *Diagnostic* on the device page. The one
question the setup puts is whether to take over the YAML package's entity ids,
and only where there is something to take over (see
[Reviewing the migration by hand](#reviewing-the-migration-by-hand)).

**A real inverter on your LAN is reachable from the container without any
setup.** The Docker bridge NATs outbound, so the container follows the host's
routing — which is how the reference inverter's register dumps were read. What
does *not* cross the bridge is multicast, so mDNS discovery has to run on the
host; and inbound, which is the web UI's problem rather than the inverter's.
`real_hardware` in [development.yaml](development.yaml) has the details, the
contention warning, and the network-search caveat.

## The simulator

`scripts/generate/generate_simulator_registers.py` reads every field of the
library's inverter map, `sungrow_modbus.hybrid_inverter.registers`, but the
inverter-managed wallbox's, and writes a register seed to
`scripts/dev/simulator_registers.json`. `scripts/dev/simulator.py`
serves that seed over Modbus TCP, unit 1, input and holding spaces apart.
Seeding from committed records means the simulator cannot drift away from the
register map; the seed is committed because tests decode it, and `make
gen-check` fails when it is stale.

A few registers carry hand-picked values so the simulator looks like an
SH10RT on a sunny afternoon rather than zeroes everywhere: `STRINGS` for the
text fields, `OVERRIDES` for identity, power and bounds, `HOLDING_ONLY` for
the Start/Stop word the capability test's restart needs, and `FAULT_WORDS` with
no fault set.

A simulator stores raw words with no scale, so it can exercise the diagnosis
(`make scan-sim`) and the capability test (`make controltest-sim`) end to end
but never produce a finding about a real register. An extended test started
from the dev instance is stamped as simulated by itself, because the simulator
answers the placeholder serial (`sungrow_modbus.simulated`); `simulator.py
--serial` offers no other, since a real serial counts as a device on any host: it leaves out the behavioural checks, is kept
apart from a device's runs and unlocks no control.

**An iHomeManager** has its own seed, `scripts/dev/simulator_ihomemanager.json`,
hand-written from Sungrow's V1.0.2 document because no reading of one exists
to generate it from. `make sim-ihm-bg` serves it as unit 247 on :5021, and
`make scan-sim-ihm` runs the diagnosis against it. It plants the placeholder
serial in an undocumented gap, so the masking runs end to end;
`tests/test_ihomemanager.py` holds the seed to the map. **A Logger1000**
likewise: `scripts/dev/simulator_logger.json`, `make sim-logger-bg` on :5022
and `make scan-sim-logger`, held by `tests/test_logger.py`. **An SG5.0RS**
is the one seed taken from a real reading: `scripts/dev/simulator_sg.json`
is bleughb's SG diagnosis word for word, with the placeholder serial where the
diagnosis masked the real one. `make sim-sg-bg` serves it as unit 1 on :5023,
`make scan-sim-sg` diagnoses it, and `tests/test_string_inverter.py` holds it
to the diagnosis.

## Layout

```
custom_components/sungrow_modbus/   Home Assistant integration
src/sungrow_modbus/                 device library (no Home Assistant imports)
  hybrid_inverter/, string_inverter/, one subpackage per device: registers, device
  battery/, wallbox/, ihomemanager/,
  energybridge/, micro_inverter/
  logger/                             registers and document only: read by the diagnosis
  capability_test/                    the capability test's engine
  cards/                              the dashboard's card bundles, fetched at release
  addresses, const, device, identity, what spans devices
  model, discovery, prober,
  network_names, dump, diagnosis,
  diagnosis_document, document_*,
  features, block_test, raw_client,
  recording, shield, energy_integral
tests/                              library and integration tests
scripts/dev/                        dev loop: setup, boot, simulator, Marketplace testbed
scripts/generate/                   everything that writes a committed file
scripts/release/                    version lockstep and the pinned-library gate
scripts/helpers/                    one-off tools
skills/                             user-facing skills for an assistant helping one owner (install, migration, InfluxDB); linked by raw URL from README and llms.txt, nothing to install
device-diagnosis/                      published diagnosis documents, and the diagnosis itself
```

[architecture.md](architecture.md) has the reasoning. `make version
VERSION=X.Y.Z` moves the version everywhere it must agree (see Pitfalls).

## Every script

`make help` lists the shortcuts; this is what each script behind them does.

| Script | What it does |
| --- | --- |
| **`scripts/dev/`** | **The dev loop** |
| `setup.sh` | Install HA, the device library (editable) and tooling, and a headless browser for screenshots in a venv of its own; first, repair CRLF line endings (`check_line_endings.py --fix`) |
| `check_line_endings.py` | List tracked files checked out with CRLF where the repository has LF (`make line-endings`, part of `make quick`); `--fix` strips the CRs and refreshes their index entries, nothing staged. See Pitfalls |
| `check_commit_email.sh` | Refuse an author or committer address that is not GitHub's noreply one: before every commit (`.githooks/pre-commit`, the identity git is about to use) and before every push (`.githooks/pre-push`, each commit the remote has not got and an annotated tag's tagger). Set `git config --global user.email <id>+<login>@users.noreply.github.com` on every machine you commit from |
| `check_privacy.py` | Refuse a device serial (by shape, also as register words), a stand-in as long as a serial (`anon-` and seven or more digits, in a file's content or name) not on `SYNTHETIC_STAND_INS`, and what could name a house (an IPv4 address outside the LAN ranges, an IPv6 or MAC address, a DynDNS name), unless it is on the script's lists with a reason; and an image nobody has looked at, until `--reviewed IMAGE` records it in `reviewed_images.txt`. It reads the staged files (`.githooks/pre-commit`), the commit message (`.githooks/commit-msg`) and every commit and annotated tag message a push adds (`.githooks/pre-push`; of a pushed file only what its commit adds, and no long stand-in, which history keeps); `--all` reads the tracked tree, as `tests/test_no_real_serials.py` and `tests/test_no_real_addresses.py` do in the gate |
| `reviewed_images.txt` | The images somebody has looked at for a serial, an address or a name, by hash; `check_privacy.py --reviewed` writes it |
| `run_tests.py` | pytest for `make test`: on a bind-mounted Windows drive in a synced copy under `~/.cache/sungrow-modbus-tests` (one per parallel run, safe to delete), elsewhere in the checkout. Ignored files are not copied, and a test that writes into the repository writes into the copy |
| `develop.sh` | Boot HA on <http://localhost:8123> against `config/` |
| `ha_onboard.py` | Walk a fresh instance through onboarding over the API, so nobody types `dev`/`dev` into a wizard. Both boot scripts run it in the background; idempotent, and it refuses a non-loopback URL |
| `marketplace_testbed.sh` | Boot a **second** HA (`make marketplace`) on :8126 against `config-marketplace/`, the install a user gets; see [Testing the install a user actually gets](#testing-the-install-a-user-actually-gets) |
| `ha_venv.sh` | Build `.venv-marketplace/` with the Home Assistant of the reference clone's month, and rebuild it when the clone moved on. Sourced by `marketplace_testbed.sh` and `hassfest.sh` |
| `ha_http_port.py` | Write a scripted instance's HTTP port where Home Assistant reads it (since 2026.9), the `stable` config in `.storage/http`. `http:` in `configuration.yaml` only becomes a pending config that reverts after five minutes unless somebody promotes it. `marketplace_testbed.sh` and `develop.sh` call it |
| `simulate.sh` | Regenerate the register seed and serve it on :5020 (`simulator.py`, seed in `simulator_registers.json`) |
| `simulator.py` | Serve a seed over Modbus TCP, each run of registers as one dense block; `--port`, `--unit-id` and `--seed` pick the device, which is how `make sim-ihm-bg`, `sim-logger-bg` and `sim-sg-bg` serve the other seeds |
| `simulator_house.py` | The simulator with a house behind it: PV by the clock, a load, and a battery that obeys EMS mode, forced power and the limits. `--refuse <file>` refuses writes while the file exists, all or the protocol addresses in it. What [emhass.md](emhass.md) was tried against |
| `hassfest.sh` | Run hassfest the way CI does (`make hassfest`), in `.venv-marketplace/` (the clone's own Home Assistant month, `ha_venv.sh`), with core's hassfest from the `make refs` clone |
| `fetch_references.sh` | Clone HA core + libs into `.reference/` (gitignored) |
| `screenshot.py` | Retake a documentation screenshot from a scratch instance, on the screenshot venv's Python; see [Screenshots for the docs](#screenshots-for-the-docs) |
| `seed_migration_testbed.py` | Make the dev instance look like a house that ran the YAML package for years; refuses while it runs, or a second time without `--reset`; see [Reviewing the migration by hand](#reviewing-the-migration-by-hand) |
| `ha_watch.py` | The helper a one-off hardware watch imports: presses through a dev instance on loopback only, with a note on disk before the first write and a restore that reads back, newest press first; `--restore <note>` finishes a dead watch's, `--quiet` says whether a diagnosis run is in flight |
| `managed_wallbox_field.py` | Watch a wallbox an inverter manages, on this tree's library: its block, energy, a session, a phase switch, a scan of the inverter's 33501-33600. Read only: the managed wallbox test switches a charge. Addresses as arguments; see doc-001 (Wallbox plan) in `backlog/docs/` |
| **`scripts/generate/`** | **Everything that writes a committed file; each has `--check`, which `make gen-check` and CI run** |
| `descriptions.py` | The entity descriptions and names: `derived`, `numbers`, `switches`, `selects`, `times`, `buttons`, `strings`, `german`, `shipped`, or all nine with no argument (the last three in that order, since they read the others). `shipped` writes `shipped_names.py`, every name an entity with a YAML id has had, and only adds to it: a renamed entity keeps the ids built from its earlier name, and the switch to the YAML package's ids has to know them |
| `tables/writes.py` | **Input table**: which registers the integration may write and within what bounds. Feeds the number/switch/select/time/button descriptions |
| `tables/legacy_entities.py` | **Input table**: every entity the YAML package defines, plus the specification registers it never read: entity id, unique id, name, unit, state class, address. Feeds the legacy ids, units and state classes of the generated descriptions, `review_names.py` and `scripts/dev/seed_migration_testbed.py`; a row is added, never changed |
| `tables/naming.py` | **Input table**: the entity-name convention, and the German name for every key (`GERMAN`). Feeds `strings.json`, `translations/de.json`, `review_names.py` and the Influx helper |
| `tables/german_texts.json` | **Input table**: German for every `strings.json` text that is not an entity name, by path; read through `naming.GERMAN_TEXTS`. Feeds `translations/de.json` and `review_names.py --texts` (`doc/text_translation_review.md`) |
| `tables/datasheet_names.json` | **Input table**: Sungrow's own name for every register an entity reads, as the hybrid's V1.1.11 and the SG's V1.1.58 datasheets print it, by `space:register`. Feeds the **Datasheet** column of `review_names.py` |
| `tables/schema_releases.py` | **Input table**: the integration releases that wrote each diagnosis schema, for a document older than its `library_version` field. Feeds the **Integration** column of `doc/firmware_support.md`; held to the git tags by `tests/test_firmware_support_versions.py` |
| `generate_compatibility.py` | Build `doc/compatibility.md` from the committed diagnoses |
| `document_route.py` | Part of the generators: the route a diagnosis took to its device, measured before reported |
| `generated.py` | Part of the generators: the end every generator of one file shares, write it or `--check` the committed one |
| `generate_devices_wanted.py` | Rewrite the coverage table of `device-diagnosis/devices-wanted.md` from the committed diagnoses, each device counted once by its stand-in serial; the wanted list above it stays hand-written |
| `generate_contributors.py` | Rewrite the README's list of everyone who sent a diagnosis, between its markers, from the name each typed into it (`user_inputs.reporter`): anonymous ones and the maintainer's left out, names differing only in case or sharing a device's stand-in serial merged |
| `generate_firmware_support.py` | Build `doc/firmware_support.md`: every inverter entity, with its registers, against every platform and firmware the diagnoses cover, the settings first (offered, confirmed, or only a reading: `CONFIRMED_ON_FIRMWARE` and the capability tests), each diagnosis's register dump replayed through the integration's decoding and capability probe; then every SBR/SBH pack entity against every BCU firmware, from the diagnoses' decoded pack readings |
| `firmware_readings.py` | Part of `generate_firmware_support.py`: what each diagnosis answered, one `Reading` each |
| `firmware_cells.py` | Part of it: what a cell of the page says, its marks and how firmwares split |
| `firmware_packs.py` | Part of it: the battery packs' table, by BCU firmware |
| `firmware_measured.py` | Part of it: the table of what the capability tests measured |
| `generate_seen_firmware.py` | Write `src/sungrow_modbus/hybrid_inverter/seen_firmware.py`: both firmware strings (2582, 13250) of every committed inverter diagnosis, which the notice after a run reads to say a firmware is new to the project |
| `generate_simulator_registers.py` | The simulator's seed, from the library's inverter map |
| **`scripts/release/`** | **Release gates** |
| `sync_version.py` | Single source of truth for the version: moves it into `manifest.json` and into the PEP 723 header of every script that pins the library (found by its pin); `--check` in CI, `--set X.Y.Z` to release |
| `fetch_cards.py` | Put the pinned power and energy flow cards into `src/sungrow_modbus/cards/` (not committed) for the wheel; `--check dist/*` says whether a build carries it. `make build` and the release run both. A new upstream version is a new version and digest there (`POWER`, `ENERGY`), which Renovate proposes ([maintainer setup](maintainer_setup.md#10-the-dashboard-cards-updates)) |
| `check_published_files.py` | Before a release uploads: where PyPI already has the version, its files must be the ones just built, by SHA-256; exit 1 on a difference, 2 when PyPI gave no answer (`release.yml`) |
| `check_pinned_library.py` | Do the integration's `sungrow_modbus` imports resolve against the library version `manifest.json` pins? `--wheel <the wheel>` asks it of a local build (`make build` does) and gates CI; with no argument it asks it of **PyPI**, which is legitimately red between releases. It reads the **working tree**, so another agent's uncommitted library change fails it too; to judge a release, run it in a clean `git worktree` of the tag |
| **`scripts/helpers/`** | **One-off tools** |
| `influx_migration.py` | Print the Grafana regexes, or the table of old and new ids, for InfluxDB users; connects to nothing |
| `influx_copy.py` | Copy InfluxDB history from changed entity ids to their new ones (1.x and 2.x, HTTP API, standard library only); read-only without `--write`, only points older than the new series' first point |
| `review_names.py` | Lay the entity names out for review -- grouped by subject, each with the entity id it produces and its legacy name. `--markdown` prints the name table (redirect it into `doc/entity_names.md`), `--texts` the other texts of `strings.json` in English and German (into `doc/text_translation_review.md`), `--ids` each new entity id beside the YAML package's, for migrating users (into `doc/entity_ids.md`); `--check` fails when any of the three has drifted |
| `diagnosis_issue_body.py` | Build the body of the pinned issue that says which diagnoses are wanted (#786) from `device-diagnosis/diagnosis-issue.md` and `devices-wanted.md`, links made absolute; `.github/workflows/diagnosis-issue.yml` runs it. Prints to stdout |
| `shorten_stand_ins.py` | Cut the stand-ins of a diagnosis from an older version to six digits, in its text and file name; the ingest runs it before committing such a file |
| `make_brand_icon.py` | Regenerate the integration's `brand/` icons and wide logos, light and dark (`--preview` also renders a check sheet of the icons, at the sizes they are shown at and on both backgrounds, to `build/brand_preview.png`) |

What a contributor is handed, `device-diagnosis/scripts/`, is described in
[device-diagnosis/README.md](../device-diagnosis/README.md#what-is-in-scripts).
`make scan HOST=...`, `make scan-sim`, `make scan-local`, `make scan-wheel`,
`make controltest-dry HOST=...` and `make controltest-local` drive it from this
tree.

## Pitfalls

- **Right after a Home Assistant beta is cut, core's `dev` is a month past PyPI.** The clone from `make refs` then names a
  month with not even a pre-release, and `ha_venv.sh` builds `.venv-marketplace/` with the newest pre-release instead
  and keeps it, and says so. Building it from scratch can take over 20 minutes: give `make hassfest` the time.
- **"Cannot find integration" can mean recovery mode.** A Home Assistant that cannot set up the frontend, for one because
  `--skip-pip` left `home-assistant-frontend` uninstalled, starts in recovery mode, which loads no custom integration. The
  log says *recovery mode* once, far above the error. Install what the configured components require, or boot without
  `--skip-pip`.
- **A button press on an entity that does not exist reports success.** `button.press` through the API returns `success: true`
  and only logs a warning, so a script that guessed the entity id (it differs by house: *Diagnosis: tests, clear history* is
  `..._clear_capability_test_history` at an entry made before the rename) did nothing and said so nowhere. Resolve ids from
  the entity registry by `unique_id`, and read a counter afterwards.
- **CI does not install every Home Assistant component's libraries.** A test that imports
  `homeassistant.components.dhcp` passes here and fails in CI (0.1.0a52). Fake such a module
  in `sys.modules`, as `tests/test_network_records.py` does, and import it in the code only
  where Home Assistant has loaded it.
- **`hass.async_block_till_done()` does not wait for an entry's background task**, and every
  diagnosis and capability test run is one. A test that asserts on the run's result after it
  passes here and fails on CI's slower runner: one did, and failed the 0.1.63 release run.
  Await the run's task first, as `_finished` in `tests/test_diagnosis_device_page.py` does.
- **A bus listener without `@callback` hears events out of order.** Home Assistant runs a plain function in worker
  threads, so a test that records a sequence with one passes here and can fail on CI. Decorate the listener.
- **CI installs the newest Home Assistant; this container keeps the one it was built with.**
  `requirements_dev.txt` pins only a floor, so a Home Assistant release can turn CI red with
  nothing changed here: 2026.12.0's new type hints failed mypy and stopped the 0.1.64 release.
  Before a release, `pip install -U -r requirements_dev.txt` and run the gate on what CI will get.
  That upgrades only what the file names, never what those packages bring: a new habluetooth broke
  every test at setup in CI and passed here. Only a fresh venv shows it: create one, install the
  same file there, and run `make ci` in it.

Each of these is verified in a container or against hardware.

- **No handshake on a tunnel that worked an hour ago** usually means the host took the same config up. Take the
  container's down and use the host's route, but prove the host first: sites share address ranges, so check its SSH
  host key (`StrictHostKeyChecking=yes`) before any token is sent to that address.
- **`pkill -f` matches the shell that runs it** when the pattern stands anywhere in its command line, a heredoc
  included. Put the script in a file, or bracket a letter and keep the plain word out of the rest.
- **The gate tests the tree as it is while it runs.** A file changed under it makes its result worthless, so batch the
  edits; what it does not read (`backlog/`) is safe.
- **A remote owner's WireGuard tunnel runs in here, or on the host, never in
  both.** The container has `wg` and `wg-quick` and the NET_ADMIN that
  `runArgs` grants, so `sudo wg-quick up <copy>.conf` brings a site's tunnel
  up inside the container alone. Use a copy of the owner's config with
  `AllowedIPs` cut to the site's `/24` and its `DNS` line removed: as handed
  out (`0.0.0.0/0`, the site's DNS) it would send all of the container's
  traffic through the owner's router. The configs and a script that makes
  that copy live in the `~/.claude` bind mount, never here (devcontainer.json,
  `runArgs`); the maintainer's script switches sites with `sudo <script> up <site>`
  and `down`, and `status` names the routes and the last handshake. **Two tunnels with one key -- this one
  and the host's -- steal each other's handshake**, and the site's devices
  time out at random (gerd's cable, 2026-11-20); take the host's down first.
  A tunnel does not recover by itself
  ([remote link loss](../.wiki/wiki/concepts/remote-link-loss.md)): down,
  then up. Read the failure, not the silence -- a TCP connect that **times
  out** means packets left and nothing answered, where *connection refused*
  means something did; and `sudo wg show` names the last handshake. Refused
  on every port of a site's address, with `ip route get <address>` naming
  `eth0`, means no tunnel is up in here: the packets left by the Docker
  bridge, not the site.

- **`All checks passed!` is *ruff's* line, not the gate's.** `make check`
  runs ruff beside mypy and `gen-check`, before pytest, and ruff prints that
  on its own success whatever the others do -- so a scrollback ending in it
  says nothing about whether the gate passed. Read the exit code and pytest's own
  summary instead.
- **`ruff format` reformats Python inside Markdown.** A fenced ```python
  block in any tracked `.md` -- a wiki page, a note, a task -- is formatted
  like a source file, so a snippet with an elision (`...` standing for omitted
  arguments) fails `make quick` with "File would be reformatted" pointing at
  the Markdown file. Either paste a snippet that is genuinely formatted, or
  fence it as ```text when it is an extract rather than code.
- **A dev instance runs in UTC unless you say otherwise.** `config/configuration.yaml`
  sets no `homeassistant: time_zone:`, so Home Assistant reports `UTC` while
  the container and the house are on local time. Every time the integration
  displays is then offset: *Diagnosis: test summary* said "the next run not
  before 08:37" when the quiet window ended at 09:37 CET. Nothing is written
  wrongly -- the inverter's schedule registers carry raw hour and minute -- but
  a clock read off a dev instance is not the house's clock, and the slot
  schedule looks broken when it is not. Add `homeassistant: time_zone: ...`
  when testing anything that shows a time.
- **`homeassistant.restart` kills a `make dev` instance for good.** The action
  makes Home Assistant exit with a restart code and waits for a supervisor to
  start it again; `scripts/dev/develop.sh` runs `hass` in the foreground with
  nothing supervising it, so the process simply ends and the port goes quiet.
  Verified on `make dev-real` 2026-11-17. Restart by stopping the script and
  running it again. This matters because a few things need a real restart
  rather than a reload -- adding a component to `configuration.yaml`
  (`scene:`, `automation:`) is one -- and because **auto repeat never survives
  a restart**: it is the owner's leave to write, and it is deliberately never
  restored on, so press *Diagnosis: start* again afterwards.

- **`core.fileMode` is off in a clone made on Windows**, so `chmod +x` on a
  new script changes the disk, not what Git records:
  `test_the_shell_scripts_are_executable` reads the disk and passes, CI reads
  100644 and fails; `test_git_records_the_shell_scripts_as_executable` reads
  what Git recorded and fails here too. `.agents/tools/commit.py` adds a path
  from disk, so commit such a file with the setting on for that one call:
  `GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.filemode GIT_CONFIG_VALUE_0=true
  python3 .agents/tools/commit.py ... -- <path>`, and check `git ls-files -s
  <path>` shows 100755.
- **A file moved or deleted but not yet staged fails the gate.** Several tests
  walk `git ls-files` and open each path, so `backlog task archive` before the
  commit reads as `FileNotFoundError` in `test_one_rule_one_home.py`. Run the
  gate against a temporary index holding the change, built as
  `AGENTS.workflow.md`, *Git*, builds one for a commit (with `git add -A --
  <paths>`), and `make check` in the same shell; the real index stays as it
  was.
- **Only :8123 reliably reaches the host's browser.** `devcontainer.json`
  forwards 8125 and 8126 too, but an instance on :8125 was refused from the
  Windows browser while :8123 worked. For a walkthrough someone clicks
  through, stop the simulator instance and run the other on 8123
  (`scripts/dev/ha_http_port.py <config> 8123`, then `SUNGROW_DEV_CONFIG=<config>
  SUNGROW_DEV_PORT=8123 scripts/dev/develop.sh`). A fresh `config-real/` may hold
  Home Assistant's stock `configuration.yaml`, whose `default_config:` fails on
  go2rtc here and takes the Settings pages with it: copy `config/configuration.yaml`
  over it.
- **An access token from the login flow expires after 30 minutes**, so a
  long-running watcher that logged in once reads 401s as state. Log in per poll,
  or use a long-lived token.
- **A clone made on Windows and opened in the devcontainer** has CRLF line
  endings: Git for Windows' `core.autocrlf=true` writes them on checkout.
  In the container every file then shows as modified, a shell script's first
  line breaks and a test comparing bytes fails. `.gitattributes` asks for LF everywhere (`* text=auto eol=lf`),
  which a fresh checkout honours; `setup.sh` repairs an older one, and
  `python3 scripts/dev/check_line_endings.py --fix` does it by hand. The raw
  diagnoses in `device-diagnosis/results/` are kept byte for byte (`-text`),
  some of them with CRLF.
- **Nothing the container installs is pinned, and that is accepted.** The
  image is a floating tag, and `scripts/dev/setup.sh` installs pip packages,
  Playwright and apt packages at whatever is current, as
  `.agents/tools/setup.sh` installs the agent tooling at its newest release by
  design. The container holds credentials and has NET_ADMIN, so a bad
  upstream release would reach them; against that stands that a pinned
  container goes stale silently and nobody reviews its bumps. What is
  *shipped* is pinned where it matters: the library's pin in `manifest.json`,
  the cards' digests (`scripts/release/fetch_cards.py`), the workflows'
  actions by commit.
- **Python lives in `/usr/local/python/current`**, not `/usr/local/bin`, in
  the devcontainer image (`mcr.microsoft.com/devcontainers/python:3.14-bookworm`).
  Its `bin/` comes first on the image's `PATH`, ahead of the image's own pipx
  tools, so `requirements_dev.txt`'s pytest, mypy and ruff are the ones that run.
- **The tooling lives in the user site** (`~/.local/lib/python3.14/site-packages`):
  `setup.sh` pip-installs there, and plain `python` finds it. `python -I`
  (isolated mode, right for reading an untrusted file) drops the user site,
  so the library then fails on `import modbus_connection`. A `.venv/` in the
  checkout is not the environment; nothing here creates or uses one. `uv run`
  does: it syncs a `.venv/` without `serialx`, so `modbus_connection.tmodbus` fails
  to import, and it leaves an untracked `uv.lock`. Run scripts with plain `python3`.
- **Core's `modbus` drives `modbus-connection` with the _tmodbus_ backend,
  not pymodbus.** `import homeassistant.components.modbus` fails outright
  without `modbus-connection[tmodbus]`. `requirements_dev.txt` mirrors the
  exact pins from `homeassistant/components/modbus/manifest.json`; bump them
  together.
- **The version in `pyproject.toml` must equal the `requirements` entry in
  `manifest.json`.** HA checks the installed version on every start and will
  try to pip-install the package if they differ. `sync_version.py --set`
  moves both, and the scripts' PEP 723 pins, **and re-installs the editable
  library** -- HA compares the pin against what is *installed*, and a stale
  install sends pip after a version not on PyPI (`RequirementsNotFound` on
  Add integration).
- **The integration's domain is also the library's import name.** Both are
  `sungrow_modbus`, so `config/custom_components` is a **symlink** to the
  repo's `custom_components/`, the way a real install looks. Putting
  `custom_components/` on `PYTHONPATH` exposes the *integration* as top-level
  `sungrow_modbus`, shadowing the library, and HA reports a circular import
  while loading the config flow, a long way from the cause.
- **The pin is a promise about a published wheel, and an editable install
  cannot test it.** `check_pinned_library.py` checks that every
  `sungrow_modbus` import *and* every device attribute the integration uses
  exists in the pinned version. It only inspects variables it can **prove**
  hold a device -- constructed from `SungrowInverter` and friends, annotated
  as one, or assigned from a `.device` -- because `device` also names
  registry entries and probe dicts, and a gate that cries wolf gets switched
  off. It knows what a device gains from `self.x =` in `__init__` and from
  the keys of a `COMPONENTS` map.
- **A workflow that installs its own tools hides its dependencies.** Anything
  CI needs -- `build` and `twine` included -- is declared in
  `requirements_dev.txt`, so `make ci` runs to the end in a fresh devcontainer.
- **A check nobody runs and a check that cannot run look identical.** The
  library ships a `py.typed` marker, without which mypy refuses the package
  and every consumer silently gets no checking; `mypy` is in `make check` and
  in CI rather than in a target somebody has to remember. It is `--strict`
  over the library and the integration, as Home Assistant core checks its
  strict-typing integrations. The integration is checked as
  `custom_components.sungrow_modbus` (`explicit_package_bases`), because
  under its own import name mypy confuses it with the library; and
  `homeassistant.*` may re-export, because core integrations import
  `recorder.get_instance` and the like from the package and so does this one.

## Porting registers

The YAML package's `modbus_sungrow.yaml` translates to `Component` fields
almost one for one:

| YAML | Library field |
| --- | --- |
| `input_type: input` | `register_space = "input"` on the component |
| `data_type: uint16`, `scale: 0.1` | `gauge(reg(n), 0.1, signed=False, unit=...)` |
| `data_type: int16` unscaled | `integer(reg(n))` |
| `data_type: uint32`, `swap: word` | `uint32(reg(n), word_order="little")` |
| `data_type: string`, `count: 10` | `string(reg(n), 10)` |
| `nan_value: 0xFFFF` | `nan=0xFFFF` |
| state code decoded in a template | `integer(reg(n))`, decoded in `hybrid_inverter/derived.py` |
| register written by a template | `writable=True`, plus a row in `scripts/generate/tables/writes.py` |

Fields are declared by the register number in Sungrow's document, through
`addresses.reg()`, which subtracts one for the protocol address the YAML
writes (`address: 4989 # reg 4990`); `tests/test_addresses.py` fails on any
other spelling. Each component is one poll interval in one register space,
and neighbouring fields inside it are pooled into block reads, so grouping
fields by how often they should be polled matters more than grouping them by
address.

## Reviewing the migration by hand

The migration is the one feature a unit test cannot fully judge. Whether the
setup dialog explains the choice well enough to make it, and whether the
history graph really is continuous afterwards, are things you have to look at.
`scripts/dev/seed_migration_testbed.py` fabricates the starting state — the
registry entries the YAML package leaves behind, plus a month of
recorded readings and hourly statistics under the ids it used:

```console
$ scripts/dev/develop.sh                            # once, to create config/
# stop it
$ python scripts/dev/seed_migration_testbed.py
Registry:   198 entities added (198 in the source)
History:    2880 states over 30 days
Statistics: 2880 hourly rows
$ scripts/dev/simulate.sh &                         # an inverter to talk to
$ scripts/dev/develop.sh
```

Home Assistant must be **stopped** while it runs: it writes the entity
registry and the recorder database directly, and refuses while the instance's
run lock names a live process. `--reset` undoes it, so the same instance can
be used to try the other answer; a second seed without it is refused. `--from <snapshot>` uses a
registry exported from a real instance instead of `scripts/generate/tables/legacy_entities.py` —
more faithful, but such a file belongs in `.testdata/`, never in the repo.

## Testing the install a user actually gets

Everything above runs the working tree: `scripts/dev/develop.sh` symlinks
`config/custom_components` to this repository, so the instance on :8123 is
your editor with a UI attached. That is the wrong instrument for one class of
question — *does this install?* A manifest pinning a library version whose
wheel lacks a module the integration imports passes every test, ruff,
hassfest and the release, and fails only in a real install. The Marketplace
refusing a repository whose default branch has no `custom_components/` is
invisible from here entirely.

`make marketplace` (`scripts/dev/marketplace_testbed.sh`) is the other
instrument: a **second** Home Assistant from a venv of its own,
`.venv-marketplace/` (apart from the dev environment, so a testbed's installs
never reach it; the reference clone's month, `ha_venv.sh`), against `config-marketplace/` on :8126. Nothing in it is
symlinked. The built-in **Marketplace** installs this integration from this
repository, over the network, so what runs there is what was
*published*.

```console
$ make marketplace                         # sets up if needed, then boots
$ make marketplace ARGS=--reset            # delete config-marketplace/ and start over
```

It onboards itself (`dev` / `dev`, same as the other instance) and refuses to
run while an instance is already serving that directory, printing the pid to
kill — everything after that check writes to the directory, and one of the
things it writes is a store a running Home Assistant holds in memory.

The installation is yours, and the script prints it before it boots:
**Settings → Marketplace**, search for *Sungrow Modbus*, **Download**, restart.
Only adding a repository from a link (the preview, a fork) needs **Connect
GitHub** first, a device code at <https://github.com/login/device>; any account
works.

What it shows that :8123 cannot: the **commit hash** the Marketplace reports
(what a bug report quotes), the library **pip-installed from PyPI** against
the pin (`RequirementsNotFound` surfaces here). It gets its own config
directory because the Marketplace downloads into
`<config>/custom_components/`, which on the dev instance is a symlink into
this repository.

## Screenshots for the docs

The images in `doc/images/` are taken headless, against the simulator, from a **second**
Home Assistant. Never the one on :8123 or :8125: their entries
may point at real hardware, and a screenshot session clicks through flows.

1. **The browser.** `scripts/dev/setup.sh` installs it with the container:
   Playwright in a venv of its own (`~/.local/share/sungrow-screenshots`, so
   its dependencies never meet Home Assistant's pins) and Chromium's headless
   shell, whose system libraries `playwright install --with-deps` takes from
   apt. Its Python is `~/.local/share/sungrow-screenshots/bin/python`. Where
   that venv is missing, run the `SCREENSHOT_VENV` lines of `setup.sh`.
2. **A scratch instance on :8127**, `screenshot.py`'s default and no `make`
   target's. Copy `config/configuration.yaml` into a new directory outside
   the repository and symlink `custom_components` into it as `develop.sh`
   does. Boot `hass --config <dir>` once and stop it;
   `scripts/dev/ha_http_port.py <dir> 8127` then moves it off :8123 for good
   (it needs the first boot's `.storage/http`). Start the simulator
   (`make sim-bg`), boot the instance again, and run
   `scripts/dev/ha_onboard.py --url http://127.0.0.1:8127`.
3. **An entry on the simulator.** Add the integration with host `127.0.0.1`,
   port `5020`, in the browser or through the config flow's REST API
   (`POST /api/config/config_entries/flow`, then each step's form).
   A slave beside it is a second simulator: `scripts/dev/simulator.py
   --port 5031 --unit-id 2 --serial A987654321`.
4. **The shot.** `scripts/dev/screenshot.py` logs in as `dev` / `dev`, clicks
   to the page and writes the PNG into `doc/images/`:

   ```bash
   ~/.local/share/sungrow-screenshots/bin/python scripts/dev/screenshot.py \
       options-capability-test
   ```

   Each shot is one function in its `SHOTS` table; a new one is a new
   function. Look at the result before committing it. The `dashboard-*`
   shots create the strategy dashboard on the scratch instance if it is
   missing. `diagnosis-running` starts an extended run, which writes, so it
   refuses unless every Sungrow entry answers the simulator's serial.

Of the dashboard's module (`custom_components/sungrow_modbus/frontend/`),
`tests/test_dashboard_layout.py` guards the layout and
`tests/test_dashboard_strategy.py` runs the strategy in Node.js, so which
views and cards a house gets is tested. What the cards draw is checked on this
scratch instance, in the browser, as above.

What the frontend needs, for a new shot:

- log in through the form, `input[name=username]` and `input[name=password]`;
- `locale="en-US"`, since the docs are English;
- buttons by role, `get_by_role("button", name="Configure")`: an
  `ha-icon-button` has no label of its own, but the `button` inside it does,
  and `get_by_text` matches substrings a field's help text can contain;
- an open `ha-dialog` reads as hidden to Playwright (its host has no box), so
  wait for something inside it, `ha-dialog ha-form`;
- screenshot an element (`locator.screenshot`) rather than cropping a page;
- a flow left half-done blocks the next with "already being configured".
  Restarting the scratch instance clears it.

The *Add integration* screenshot (`HACS-add-integration-sungrow-modbus.png`,
named for where it was first taken) is Home Assistant's own dialog, so any
instance with the integration installed retakes it (`add-integration`). The
*Add from link* one (`marketplace-add-from-link`) and the *Include pre-releases* one
(`marketplace-pre-release`, which needs the integration downloaded there)
need the Marketplace: `make marketplace`, then `--url http://127.0.0.1:8126`.

On the scratch instance's first boot, wait until it has installed its
requirements before adding the entry: a config flow request that times out
meanwhile leaves the integration's load cancelled, and every later request
for that flow gets an empty reply with nothing logged. Restart it.
While a release is being prepared, start it with
`hass --skip-pip-packages sungrow-modbus --config <dir>`, on a copy of
`custom_components` instead of the symlink, or it may fetch the pinned
library over the editable install.

**Looking is also a test.** A screenshot session is where these were found:
a description placeholder missing on a step's first showing renders as
`Translation [formatjs Error: MISSING_VALUE]`, and a section's description is
plain text, so markdown in it arrives as literal asterisks and pipes. Both
are tests (`tests/test_config_flow_connection.py`,
`tests/test_polling_options.py`).

## The diagnosis on the device page

A capability diagnosis is what this project learns from. A tester with the
integration runs it from a mode select and a Start and a Stop button on the
device page, with the diagnostic sensors beside them, every name starting *Diagnosis:* so the
*Diagnostic* card, sorted by name, keeps them together; a contributor without it runs
`device-diagnosis/scripts/diagnosis.sh` instead:

| Entity | What it is for |
| --- | --- |
| `select.<name>_diagnosis_mode` | What Start runs: `read_only` or `extended` (part B: it **writes** to every control and puts each one back, see below). Restored; choosing starts nothing |
| `switch.<name>_diagnosis_mode_continuous` | On (the default), Start in `extended` arms auto repeat (`continuous.py`) rather than one run (`diagnosis_entities.to_start`). A choice, restored; switched off it disarms auto repeat and lets a run in flight finish, switched on in an extended run it arms it, under Start's permission |
| `sensor.<name>_diagnosis_mode_what_follows` | `repeats`, `last_run`, `waiting`, `watching` or `nothing` (`diagnosis_entities.follows`) |
| `button.<name>_diagnosis_start` | Starts the chosen mode and posts a notice saying what to expect. A press while a run is in flight or auto repeat is on is refused (`diagnosis_already_running`). Like every diagnosis button it stays available whatever the run does, because Home Assistant's health check counts an unavailable entity as a fault; the dashboard's run card greys it out from `sensor.<name>_diagnosis_current_step` |
| `button.<name>_diagnosis_stop` | Ends auto repeat and the run in flight. Part A is cancelled; part B ends the check under way without a verdict (`CapabilityTest.request_stop`), keeps what it measured before, restores in full and starts no restart. With nothing to stop, a press is refused (`nothing_to_stop`) |
| `sensor.<name>_diagnosis_progress` | Percent complete. Counted reads, not elapsed time — the same diagnosis is under a second on a cable and minutes over a VPN |
| `sensor.<name>_diagnosis_current_step` | What is being read right now. **Its recorded history is the point**: 19 probes, the block read test's reads and one assembly step in order — plus 78 band reads when a dump was asked for (`dump.block_count`) — which is what says *where* a slow link stalls rather than that it did |
| `sensor.<name>_diagnosis_last_finished` | When the last run ended, with `fields_read` and `has_document` as attributes |
| `sensor.<name>_diagnosis_next_attempt` | When auto repeat may start its next run, where the clock decides (`continuous.next_start`): 5 minutes after a run that settled something, 30 then 60 after one that did not, and the earlier start a newly possible check allows while it is due; unknown while a run is in progress or the house decides, which is looked at every minute, with `waiting_for` |
| `sensor.<name>_diagnosis_test_runs` | How many capability test runs are kept, with `runs_started` (auto repeat's, since *Diagnosis: start*) |
| `sensor.<name>_diagnosis_test_summary` | The capability test runs kept for this firmware, folded: `running 12 min · 41/58 established · 3 runs · waiting for: …`. The time counts from the press of an extended run and moves on every minute (`running_since` as an attribute) |
| `sensor.<name>_diagnosis_tests_passed`, `_failed`, `_not_supported`, `_inconclusive`, `_not_run_yet` | The summary's checks by outcome (`ledger.BUCKETS`), each `n/total`; the five add up to the total, which differs by model and firmware. `checks` names them |
| `binary_sensor.<name>_diagnosis_controls_held_by_test` | On every entry with controls: on while a capability test holds them, from before its snapshot until its restore is checked, with `held_by` and `since`; an owner's write is refused meanwhile (`write_owner.py`) |
| `button.<name>_diagnosis_tests_clear_history` | Forgets the kept runs. They are kept with no cap, so a long collection grows the store and the diagnostics download (19 runs were 265 kB): press it between collections |
| `button.<name>_diagnosis_readings_clear_history` | Forgets what the plausibility checks gathered, which takes days to get back |
| `switch.<name>_diagnosis_skip_completed_tests` | On (the default), a single extended run and the action leave out the checks the kept runs established (`ledger.established`, the restart included) and write only for what is missing; a check two runs contradict is never left out. Off, the full test. Auto repeat always leaves them out, and switches it on. A check whose `CHECK_REVISIONS` number rose since the run that established it is not established. Kept over a restart: it narrows writes, it grants none |
| `switch.<name>_diagnosis_record`, `button.<name>_diagnosis_recording_clear` | The entry's own recording (`recording.py`): its readings every minute and its raw words now and then, into `.storage/sungrow_modbus/recording.<entry_id>.jsonl`, carried by the diagnosis document as `recording`. It writes to no device, so unlike auto repeat it resumes after a restart; the button deletes the file |

They exist on every entry. Setup no longer offers a *Diagnostics only* entry
(`MODE_DIAGNOSTICS` in `const.py`); one made while it did still loads, has no
readings at all, and these are the entirety of its device page — which is
also why it has one: Home Assistant registers a device only as a side effect
of an entity carrying its `device_info`. The capability test is there too.

### Part B, which writes

The capability test writes each control and checks it against the raw word,
with a scale typed by hand from the specification, and against what the
inverter does. How and why: the wiki's [capability test](../.wiki/wiki/concepts/capability-test.md)
and [restore](../.wiki/wiki/concepts/capability-test-restore.md) pages; the rules
are in `AGENTS.md`; `doc/development.yaml`'s `capability_test` section is the
terminal runbook (`make controltest-dry HOST=…` writes nothing).

`diagnosis.py` owns both parts and holds the state; `diagnosis_document.py` reads
and reports progress; `capability_test.py` writes into the tail of the same
progress bar; `diagnosis_entities.py` turns that into states over one dispatcher
signal per entry. Nothing in `diagnosis.py` talks Modbus.

**Three things that are easy to get wrong here.**

The progress sensor has **no `state_class`**, deliberately and with a comment
saying so. A measurement state class makes the recorder keep long-term
statistics, and those are the one thing that outlives the entity: deleting
the config entry takes the entities, the device and their states with it, but
statistics rows survive and become an "entity no longer exists" repair for
somebody who uninstalled weeks ago. Hourly averages of a progress bar are
worth nothing anyway.

Who may download: an admin, or the link Home Assistant signed itself for the
notification (by its content user's token); a non-admin's own login, or a
link a non-admin signed for themselves, gets 401, as core's diagnostics
download refuses it (`download.py`, `_allowed`). The notification is shown to
every user, so its link works for whoever sees it, for its hour.

The download link is **signed and short-lived** — an hour — and the
notification that carries it is not. Left alone, an hour later there is a
notification in the sidebar pointing at a URL that now 401s, which reads as a
broken integration. So the message names the time, a timer rewrites it when
that passes, and starting a new run cancels the old timer; both notifications
share one `notification_id`, so a stale timer would otherwise stamp
"expired" on a link minutes old. The timer is dropped on unload, or the test
harness calls it a lingering timer and is right to.

The route that does not expire is **Download diagnostics** on the same page.
`diagnostics.py` builds the same document through the same `async_build`,
reading the saved testimony from `entry.options`. Treat the notification as
the convenience and that button as the guarantee.

The raw band sweep is gated **twice, on purpose**. `diagnosis_register_dump` in
the options says the owner is willing to spend the time; `allow_dump=True` on
`async_build` says the caller can afford to wait for it. Only the diagnosis
runner behind the two buttons passes the second, because only it is a
background task with a progress bar. `diagnostics.py` builds the same document and
leaves it off — five minutes of reading behind a download button reads as a
hang, and an owner who enabled the option was answering a question about
diagnoses. Reading the option directly inside `async_build` would be the
obvious simplification and would break exactly that.

Two options are called a register dump: `CONF_REGISTER_DUMP` re-reads the
mapped addresses into diagnostics, in seconds; `CONF_DIAGNOSIS_DUMP` sweeps
`sungrow_modbus.dump.DUMP_BANDS` (2197 addresses) into the diagnosis, in about
five minutes, and only it can discover a register.

To see any of this against a real run, the recorder is the fastest way in —
the dev instance keeps it:

```console
$ sqlite3 config/home-assistant_v2.db \
    "select m.entity_id, s.state, datetime(s.last_updated_ts,'unixepoch','localtime')
     from states s join states_meta m on s.metadata_id = m.metadata_id
     where m.entity_id like '%diagnosis%' order by s.last_updated_ts"
```

Persistent notifications are **not** states — they live in memory behind the
websocket command
`persistent_notification/get`, so a diagnosis that "produced no notification" is
worth checking there before believing it.

## Naming entities

Entity names are entity ids. With `has_entity_name` set, Home Assistant
slugifies the object id **from the name**, so "Sungrow inverter serial" gives
`sensor.sh10rt_sungrow_inverter_serial` and "Serial number" gives
`sensor.sh10rt_serial_number`. A name is cheap to get right before release and
impossible to change afterwards.

The convention is in [scripts/generate/tables/naming.py](../scripts/generate/tables/naming.py) — sentence case,
a fixed acronym list, no device name at the front, no guessable abbreviations,
and `_raw` entities under `EntityCategory.DIAGNOSTIC`. Do not write a name into
`strings.json` by hand:

```console
$ python scripts/generate/descriptions.py strings
```

`tests/test_naming_convention.py` checks the committed `strings.json` against
the convention rather than against the generator, so an override has to obey
the rules like everything else. If a name genuinely needs to break them, add it
to `OVERRIDES` **with the reason** — the table is short on purpose.

`legacy_name` on each description is the exception and must never be
normalised: legacy mode reproduces a user's existing entity_ids byte for byte,
so the YAML's inconsistency is preserved there deliberately.

## First boot

`config/configuration.yaml` avoids `default_config:`, so the dev instance
installs only what a Modbus integration needs. The very first boot in a
container still takes minutes, logs ~20 setup errors and 404s; the next is
clean in seconds. Not a bug.

## Superseding the YAML package

History and dashboards are keyed by `entity_id`, so the migration is the
riskiest thing here. The rules are in `AGENTS.md`, the mechanism in the
wiki's [adopting the legacy entity ids](../.wiki/wiki/concepts/legacy-id-adoption.md)
and [legacy slot](../.wiki/wiki/concepts/legacy-slot.md) pages, the tests in
[tests/test_migration.py](../tests/test_migration.py) (the integration's claim)
and [tests/test_recorder_migration.py](../tests/test_recorder_migration.py)
(what Home Assistant's recorder does with a renamed id), and
the user's guide in [integration_migration.md](integration_migration.md).
Read them before touching entity ids.
