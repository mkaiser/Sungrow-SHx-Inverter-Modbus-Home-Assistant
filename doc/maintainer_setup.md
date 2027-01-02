# Maintainer setup

Things only the maintainer can do, because they need an account, a credential,
or physical access to hardware. Everything else in the backlog can proceed
without them.

Applies to the **integration** track only. The YAML package needs none of it.

## 1. Releasing

### Branches

- **`main`** is what users have: the latest release, plus patches waiting
  for the next patch release. A patch is a control a diagnosis proved on a
  firmware (an entry in a `*_ON_FIRMWARE` table), a small fix, an ingest, a
  doc. Every full release is tagged on `main` (`release.yml` refuses one that
  is not on it), and its diagnosis launchers pin that release.
- **`dev`** takes new features, larger fixes and anything that makes a
  release minor (what the diagnosis asks or how it judges). Betas are tagged
  there; `main`'s launchers keep their pin meanwhile.
- After each patch release, `main` is merged into `dev`; in the version files
  `sync_version.py` writes, take `dev`'s side. For a minor release, `dev` is
  merged into `main` and the release is made there.
- Every session shares one worktree on `main`, so a `git checkout dev` there
  moves every other session too. Work on `dev` in a worktree of its own:
  `git worktree add ../sungrow-dev dev`, committing there through
  `.agents/tools/commit.py` like anywhere else.

`custom_components/sungrow_modbus/manifest.json` pins
`sungrow-modbus==<version>`, and Home Assistant pip-installs a custom
integration's requirements exactly as it does a built-in one. So every
release of the integration is also a release of the library to PyPI, and an
install works only once that upload exists. In the devcontainer the library
is installed editable from `src/`, which no user has.

PyPI shows `README.md` as the project page, but would resolve its relative
paths against pypi.org. The build (`hatch-fancy-pypi-readme` in
`pyproject.toml`) rewrites them to absolute GitHub URLs on `main`, so keep the
README's paths relative to the repository root. PyPI shows no download count:
pypistats.org and pepy.tech read PyPI's public BigQuery dataset.

A release is a tag:

```bash
make check && make hassfest        # hassfest is not in make check; release.yml runs it
make version VERSION=0.1.58         # pyproject, manifest, the scripts' PEP 723 pins
git commit -m "Release 0.1.58" -- pyproject.toml custom_components/sungrow_modbus/manifest.json device-diagnosis/scripts/python
git tag -a v0.1.58                 # the tag message is the published release note
git push --follow-tags
```

Then, with `gh` (the devcontainer has it; [development.md](development.md)):

```bash
gh run watch $(gh run list -w release.yml -L 1 --json databaseId -q '.[0].databaseId') --exit-status
make pin-check                     # the published wheel serves this integration
```

Nothing goes to the preview channel: its sync is disabled and it gets no
updates (section 5).
uv caches the index: run `uv cache clean sungrow-modbus` before trying
`diagnosis.sh` on the new version, or it reports the version as missing.

`.github/workflows/release.yml` then checks the tag against the files, runs
`make ci` (the whole gate, with the coverage floor, and the build: the sdist
and wheel, `twine check --strict` and the wheel gate), hassfest and the HACS
check, all before anything is published. It builds once: the `pypi` job
uploads exactly the files `make ci` checked, through Trusted Publishing --
the `pypi` environment and a publisher configured on PyPI for this
repository and workflow, so **no API token is stored in secrets** -- and only
then does the last job create the GitHub release (marked pre-release by PEP
440's rule), so HACS never offers a release whose pin is not on PyPI. It waits
eleven minutes first: PyPI lets a client keep its index for ten, and a Home
Assistant holding an older one finds no such version. A pre-release does not wait:
only testers are offered it, and they can try again. A
failed run is re-run from the Actions page: the upload skips the files PyPI
already has. Two checks stand before the upload: a full release's tagged
commit must be on `main` (a pre-release may come from any branch), and where PyPI already has the version, the files built must be
PyPI's byte for byte (`scripts/release/check_published_files.py`), so a moved
tag cannot end in a GitHub release of code PyPI does not serve.

**The integration ships as a zip on the release**, `sungrow_modbus.zip`: the
directory `custom_components/sungrow_modbus` as the tag has it. `hacs.json`
names it (`zip_release`, `filename`), so the Marketplace and HACS install that
file instead of the source archive, and GitHub counts its downloads, which it
does not do for the archive. Installs and updates both count, so the number of
one release after some weeks is close to the installations that follow the
releases. A release from before the zip (older than 1.0.12) installs only over
an installed version: as the very first installation the Marketplace looks for
a zip that release does not have, and fails (seen on 2026.12.3). Whoever wants
an old version installs the newest first, then picks the old one. Never delete
or replace the zip of a release: every install of that version fails without
it, and the count starts again. `tests/test_release_zip.py` holds the workflow to
`hacs.json`. The counts:

```bash
gh api repos/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/releases \
  -q '.[] | "\(.tag_name) \([.assets[].download_count] | add // 0)"'
```

**The upload waits for an approval.** The `pypi` job stops at *Waiting for
review* (the run reads *Queued*): open the run on the Actions page, and in
the box *Deployment protection rules* press *Start all waiting jobs* (tick
`pypi` and approve if it asks). Look at the tag and the commit it names first: this
click is the last thing between a tag and an upload PyPI never takes back.
A run started by hand must start from the tag, or the environment refuses it:

```bash
gh workflow run release.yml --ref v0.1.58 -f tag=v0.1.58
```

**The settings that guard a release** live on GitHub, and nothing in the
repository holds them: read them back after any change there.

- *Settings, Rules, Rulesets*: a tag ruleset on `refs/tags/v*`, active,
  restricting creation, update and deletion and blocking force pushes, with
  the repository admin as the only bypass. A collaborator with write access
  can then not push a release tag.
  `gh api repos/{owner}/{repo}/rulesets`
- *Settings, Environments, `pypi`*: the maintainer as required reviewer
  (self-review allowed: there is one maintainer), and under *Deployment
  branches and tags* one rule, `v*`, of type **tag**. A rule of type branch
  refuses every tag push and lets a branch named `v...` through.
  `gh api repos/{owner}/{repo}/environments/pypi` and
  `.../environments/pypi/deployment-branch-policies`
- *Settings, Actions, General, Workflow permissions*: read only, and not
  allowed to approve pull requests; `release.yml` asks for what each job needs.
  `gh api repos/{owner}/{repo}/actions/permissions/workflow`
- On PyPI, the project's publisher names this repository, `release.yml` and
  the environment `pypi`.

Write the tag message for users: it is the release note, and
GitHub's own generator would list every commit since 2022. While the flow
cards ship in the wheel, every note ends by naming their author and versions
(the line is in `.agents/skills/release/SKILL.md`, step 3).

hassfest and the HACS action are pinned to commit SHAs, the branch named in
a comment beside each, in `release.yml` and `validate.yml` alike. The pin
fixes the action's wrapper, not what it runs: both pull a container image by
a moving tag, so `release.yml` hands the verified build on before either
starts. Every other action is pinned the same way, the tag
beside it, in a job that holds a credential (a write permission, `id-token`,
an environment or a secret) or builds what such a job publishes: all of
`release.yml`, the diagnosis issue's and the stale issues' jobs. An action in
a read-only job without secrets, GitHub's own in `validate.yml`, keeps its
tag. `tests/test_workflow_pins.py` holds the workflows to this. Renovate does
not move the pins (`.github/renovate.json5` is for the cards alone): the
copier-agent-workflow-update review
(`.agents/skills/copier-agent-workflow-update/`) bumps all of them by hand,
to the commit their tag or branch names then, every file in one commit.

Before tagging:

- `make ci` runs what CI runs, including the build and the gate that the
  built wheel provides every import the integration and the diagnosis
  scripts make.
- Run hassfest locally: `make refs`, then `make hassfest`
  (`scripts/dev/hassfest.sh`). Current core's hassfest needs the Home Assistant
  of the same month, so it runs in `.venv-marketplace/` (the clone's month,
  `scripts/dev/ha_venv.sh`, created on first use), not in the dev environment. The clone's `homeassistant` is a
  partial tree, so the script appends it to `sys.path` and the **installed**
  Home Assistant wins. Without core's strings in the clone an unknown
  `categories` or `connectivity` value is not reported at all.
  The finding it most often makes: a repair issue is `title` + `description`
  *or* `title` + `fix_flow`, never both (*"two or more values in the same
  group of exclusion 'fixable'"*). For a fixable issue the text belongs in
  the fix flow's step.
- After the upload, `make pin-check` asks PyPI the same question of the
  published wheel. It is legitimately red between releases, and it must be
  green before anyone is told to install something.

**Versioning.** One version, in `pyproject.toml`, mirrored into the
manifest and the diagnosis scripts by `scripts/release/sync_version.py` and
checked in CI, pytest and at release. It accepts only the normalised PEP 440
spellings (`0.1.0a1`, `b1`, `rc1`) and plain numbers. `release.yml` marks
every 0.x version, and every PEP 440 pre-release, as a GitHub pre-release;
from 1.0.0 a release is a full one, which the Marketplace offers as the
update. `v*` tags are the integration; the YAML package keeps its dated scheme.

A developer preview is a pre-release through the same workflow: tag
`vX.Y.ZbN`. It goes to the real PyPI, where `pip` skips it unless asked, and
becomes a GitHub pre-release, which the Marketplace offers only where
pre-releases are switched on for the integration. There is no other channel
and no rehearsal upload.

A beta is tagged on `dev` (*Branches*; `release.yml` refuses only a full
release whose commit is not on `main`). There:
`make check` (validate.yml runs only on `main`; the release job still
runs `make ci`, hassfest and HACS on the tagged commit), then
`make version VERSION=X.Y.ZbN`, commit, tag `vX.Y.ZbN` on that commit, push
the branch and the tag, and approve PyPI. Three traps:

- Version numbers are one line for everyone: a patch release `X.Y.Z+1` on
  `main` while `dev` is at `X.Y+1.0bN` is fine, but a number is never used
  on both branches.
- Merging conflicts in the version files `sync_version.py` wrote
  (`pyproject.toml`, `manifest.json`, the diagnosis launchers' pins): `main`
  into `dev` takes `dev`'s side; `dev` into `main` for the release is
  followed by `make version` anyway.
- `main`'s diagnosis launchers keep their pin, so the command-line diagnosis
  does not run a beta; the dashboard's diagnosis runs whatever version that
  Home Assistant installed.

Testers either choose *Include pre-releases* in the Marketplace's menu for
the integration, or pick the version under *Install another version*, which
lists every GitHub release, pre-releases included, with that switch off too
([installing.md](installing.md#testing-a-pre-release)); the final release
`X.Y.Z` is newer than every `X.Y.ZbN`, so it reaches them without a switch.

Uploads are immutable -- a version number can never be reused -- and PyPI
treats `sungrow-modbus` and `sungrow_modbus` as the same project.

## 2. Running things from the host instead of the container

Most work belongs in the devcontainer, because that is where Home Assistant,
the device library and the test suite are — Home Assistant needs Python 3.14.2
or newer and a specific set of pinned dependencies, none of which exist on the
host. Reopening the folder natively would mean rebuilding all of that, which is
what the container exists to avoid.

The host is genuinely better for two things:

- **Multicast**, which a Docker bridge does not carry — so mDNS discovery can
  only be answered from the host.
- **Any site the container cannot route to**, though in practice it follows the
  host's routing already.

[device-diagnosis/scripts/diagnosis.sh](../device-diagnosis/scripts/diagnosis.sh)
(`diagnosis.cmd` or `diagnosis.ps1` on Windows) is built for this: it runs the diagnosis through `uv`,
which fetches Python and the pinned library itself, so it runs on the host
with nothing set up. It writes its document and transcript beside itself, in
`device-diagnosis/`; when the workspace is a bind mount from the host
folder, that is visible on both sides.

### The mDNS question

Does a WiNet-S advertise itself over mDNS? It needs a house with a dongle,
and a run **on the host**, not in the container:

```bash
pip install "sungrow-modbus[discovery]"       # zeroconf, for the browse
pip install "modbus-connection[tmodbus]"      # probe.py imports it to start
python device-diagnosis/scripts/python/probe.py mdns
```

The second line is not optional on a fresh interpreter, even though the browse
never speaks Modbus: `probe.py` imports `modbus_connection.tmodbus` at module
level, and its `serialx` arrives only with that extra, so without it the probe
stops at `ModuleNotFoundError` before it reaches the mDNS command.

If the dongle advertises its serial and model, host discovery becomes free and
exact. A negative answer is just as useful — it settles the question. An
inverter's own LAN port announces nothing, so a house without a dongle cannot
answer it.

### Which command runs where

| Command | Runs | Because |
| --- | --- | --- |
| `python device-diagnosis/scripts/python/probe.py mdns` | **host only** | Multicast does not cross the Docker bridge; needs the `discovery` extra |
| `make scan HOST=…`, `probe.py sweep/units/capabilities/dump`, `blocks.py` | either | They run on the device library: the editable install in the container, or the version `diagnosis.sh` fetches through uv on the host |

## 3. Capturing a system

```bash
make scan HOST=<host>          # or device-diagnosis/scripts/diagnosis.sh <host>
make scan-local HOST=<host>    # the same on this tree's library
```

What the diagnosis does and writes is in
[device-diagnosis/README.md](../device-diagnosis/README.md). To publish a
document, move it into `device-diagnosis/results/inverter/` (or
`string_inverter/`, `wallbox/`, `ihomemanager/`), run `make gen` for the
generated pages that read the diagnoses, and ingest it into the wiki
(`.wiki/schema/ingest.md`). Never the `sungrow-scan-*.log` transcript: it carries
the real serial and addresses. **Ask an owner before publishing their
readings**; a stand-in serial is not consent.

## 4. Reaching the remote systems

The devcontainer reaches the LAN through the Docker bridge. Remote sites work
the same way once they are routable from the host — the container follows the
host's routing without needing to know anything about it, so the only thing it
needs is an address.

Two things to check:

- **Overlapping subnets.** If two sites are both on the FRITZ!Box default
  range, they cannot both be reachable at once, and worse, a
  probe would silently reach the wrong inverter. Give each site a distinct
  subnet, or make one reachable at a time and say which is live.
- **The Docker bridge is `172.17.0.0/16`**, so a site on that range would
  collide with the container itself.

Over a VPN, slow a sweep down (`probe.py sweep` with a longer `--timeout` and
a lower `--concurrency`): its defaults are tuned for a LAN and rule live hosts
out before a tunnel answers.

## 5. HACS and brands

HACS validates a repository's brand: `custom_components/<domain>/brand/icon.png`
inside the repository is enough. The icons are at
`custom_components/sungrow_modbus/brand/` (`scripts/helpers/make_brand_icon.py`
draws them). Home Assistant shows them once the integration is installed, and
the Marketplace before that, from the latest release. Nothing is submitted to the
[brands repository](https://github.com/home-assistant/brands), which asks custom
integrations to ship their own.

HACS reads a repository's *default branch* unless there is a stable release
(`version_to_download()` in HACS's `repositories/base.py`). This repository's
default branch is `main`, with stable releases, so the Marketplace offers the
latest release tag. Before the first stable release the integration reached
Marketplace users through the preview channel: a second repository whose
default branch *is* the integration. Its sync workflow is disabled now, and it
waits to be archived (below). The repository is in the Marketplace's catalog
(`hacs/default`), so `make marketplace` finds and installs it by search, the way
a user does, without a GitHub account; only adding a repository from a link
requires one.

The Marketplace reads the catalog at its start and every six hours; a
repository added from a link is refreshed only every 48 hours, and only while
GitHub is connected. One that was added from a link before the catalog listed
it is taken over by the catalog's entry (`_async_take_over_catalog_entry` in
`base.py`). *Refresh information* in the integration's menu shows a release at
once, without a GitHub account too.

A Home Assistant that already has a repository added from a link can keep
showing its previous commit for over an hour after a new one, and the entity's
`homeassistant.update_entity` does not change that. Reloading the Marketplace
config entry makes it fetch again (measured on 2026.11.1).

From Home Assistant 2026.11, the integration's minimum, HACS is built in as
the **Marketplace** (Settings → Marketplace) and its installer stops there. It keeps the
`hacs.json` contract: a repository without one stays installed but gets no
updates. It offers stable releases only, unless the user turns on that
repository's *Pre-release* switch, an entity disabled by default. Whether that
changes what the preview channel delivers: checked on 2026.11.0 with a
copy of a HACS install, the Marketplace
took it over and offered and installed the channel's newer commit without a
GitHub connection. Adding the channel from a link (*Add from link*, the
preview repository's URL) needs the connection: checked on
2026.11.0 from a fresh `make marketplace ARGS=--reset`, it added and
downloaded the channel at its HEAD commit with no *Pre-release* switch turned
on, and Home Assistant then installed the pinned library from PyPI.

### Handing the channel's users over to a release

Read in core 2026.11.0's Marketplace source (`.venv-marketplace`,
`components/marketplace`), 2026-11-07; nothing tried on the testbed yet.

There is no one-click switch. The Marketplace refuses to install an
integration whose domain another installed repository owns ("The
sungrow_modbus directory belongs to ...-preview", `async_pre_install` in
`repositories/integration.py`), and refuses to remove one while a config
entry of its domain exists ("still set up ... Delete it under Settings >
Devices & services before uninstalling it", `repository_in_use` in
`websocket/repository.py`). So a user takes five steps: delete the entry,
**Remove** the preview, **Download** from the main repository, restart, and
set the integration up again. Home Assistant restores a deleted entity's id
when the same platform and unique id come back within 30 days
(`ORPHANED_ENTITY_KEEP_SECONDS` in `entity_registry.py`), so the ids, and
with them the history, should come back; the options are asked again.
Before the five steps the preview is updated to its last commit: entry
migrations (`entry_migration.py`, which renames unique ids and options) run
only on an entry that exists, so a deleted older entry's entities would
otherwise come back under unique ids the new entry no longer asks for.

Two routes that do not help:

- The catalog's `removed` feed raises a repair for an installed repository
  it lists (`async_handle_removed_repositories` in `base.py`), but that
  repair is not fixable: it only links the repository's page. Whether
  `hacs/default` takes a removal entry for a repository that was never in
  the catalog is unknown.
- A GitHub rename carries over by repository id
  (`_async_take_over_catalog_entry`), but two repositories cannot be merged
  into one, so no rename moves the mirror's users.

So its users take the five steps, which
[installing.md](installing.md#coming-from-the-preview-channel) lists and a
repair on the preview's last commit links, and the preview is archived once
they have had time to install that commit. **Archiving ends its updates**: the
Marketplace marks an archived repository unusable at its refresh and stops
before checking for a new version (`_raise_when_unusable()`, called in
`common_update_data`, `repositories/base.py`), and it refreshes a repository
added from a link only every 48 hours
(`async_update_installed_custom_repositories` in `base.py`). A user who had not updated to the
repair's commit by then never gets it. The repository's description and
README, set before archiving, still reach them.

## 6. Keeping data out of the cloud

Worth being precise, because "cloud" means two different things here and the
answers differ.

**Anthropic's API.** Everything in a Claude Code session — prompts, tool calls
and their output — is sent to the API to produce the next response. So the
rule is not about where a file sits, it is about whether anything **prints**
it. A key in a file that is never read never leaves the machine; the same key
`cat`ed into a terminal has been transmitted. That is why the Home Assistant
token belongs in an environment file that gets *sourced*, never displayed:

```bash
printf 'HA_URL=http://<ip>:8123\nHA_TOKEN=<paste>\n' > ~/.claude/sungrow-ha.env
chmod 600 ~/.claude/sungrow-ha.env
```

and why it should not be pasted into the chat either. Session transcripts are
themselves stored under `~/.claude/projects/`, so anything shown in a session
is also on disk in the clear.

**GitHub, and this public repository.** A different axis, and permanent:
anything committed is public and stays in the history even if deleted later.
The protections in place:

- `.testdata/` is gitignored and holds the production database copy and
  anything else from a real installation. The diagnosis and the capability test
  write beside themselves instead, and `.gitignore` names each file they
  write.
- Every published document carries a hashed stand-in for the serial, and the
  real one reaches only the transcript; `tests/test_no_real_serials.py`
  fails on anything serial-shaped in a tracked file that is not on its list
  of invented ones.
- Connection details for the maintainer's own inverter are deliberately not in
  the repo; they live in the maintainer's own `secrets.yaml`.

**The shortest version:** keep credentials out of the container where you can.
Where one must be inside, keep it outside the repo, `chmod 600`, and never
print it.

## 7. Repository settings the catalog needs

The Marketplace's catalog is the `hacs/default` repository, run by the HACS
team, and this repository is in its `integration` file. Its requirements keep
applying: a repository **description**, **topics**, **issues enabled**, the
brand icon, `hacs.json`, and at least one full GitHub release (the guide is at
contributors.home-assistant.io/marketplace). A rename of the repository is
followed by its id; archiving it ends the updates.

## 8. The production database, when there is time

The migration cannot be verified at real scale without it. The
maintainer's instance has run the YAML package for years, and is the only
way to show history and statistics survive at scale. Collect from it
`home-assistant_v2.db`, `.storage/core.entity_registry`,
`core.device_registry`, `core.restore_state`, `.storage/lovelace*` and the
`modbus_sungrow.yaml` in use, into the gitignored `.testdata/`: real
household data, never in the repo or CI. Run the migration against a copy and
assert a known sensor's history and statistics are continuous, and diff the
entity map against the real `unique_id` → `entity_id` map: any divergence is a
silent history-loss case. `scripts/dev/seed_migration_testbed.py` builds the
same situation on the dev instance for review in the GUI.

A long-lived token as in item 6 answers a useful part of it read-only in the
meantime, but only a copy lets a migration actually be run and rolled back.

## 9. Test systems

| Setup | What only this one proves |
| --- | --- |
| Reference: SH10RT, third-party battery, cable | The default development target |
| fwitten: two SH10RT-V112 (master/slave), SBR, cables and dongles | Multi-device, unit 2 slaves, a firmware upgrade read before and after |
| gerd: SH8.0RT-V112, SBR, wallbox, cable and dongle | The wallbox; cable against dongle on one inverter |
| bar12: SH10RT-20, SBR, cable and dongle | A second cable/dongle pair; writes allowed |

Two sites on the same subnet cannot both be routed; check before trusting an
address. Section 4 has the access details.

## 10. The dashboard cards' updates

The two cards in the library's wheel are pinned by version and SHA-256 in
`scripts/release/fetch_cards.py`. [Renovate](https://docs.renovatebot.com/), a
GitHub app, looks for a new stable release every Monday morning and opens one
pull request that moves both lines, with upstream's release notes in it
(`.github/renovate.json5`). It waits until a release is a week old, proposes no
betas, touches no other version here and merges nothing.

It needs two things: the app installed on this repository
(https://github.com/apps/renovate), and its file on the default branch, the only
one it reads it from.

What the pull request needs from you:

- **The check *Dashboard cards* is green.** Red on `expected exactly one ...`
  means upstream's minified code moved: read the new file, correct the card's
  `picker` text or `Card.patches`, and push that to the pull request.
- **The cards draw**: `make build`, then the power flow on *Home* and the day's
  energy flow on a test instance, with no error in the browser console.

By hand it is the same two lines, then `python scripts/release/fetch_cards.py`.
Upstream develops both cards in `flixlix/flixlix-cards` and releases them in the
repository of each card. Should the releases there stop, Renovate stays silent.
