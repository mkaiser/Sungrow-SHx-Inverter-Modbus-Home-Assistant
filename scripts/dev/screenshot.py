#!/usr/bin/env python3
r"""Retake a documentation screenshot from a scratch Home Assistant, headless.

Runs on the Playwright venv `scripts/dev/setup.sh` makes, not on the dev
environment's Python, so its pins never meet Home Assistant's:

    ~/.local/share/sungrow-screenshots/bin/python scripts/dev/screenshot.py \
        options-capability-test

The instance must be a **scratch** one with a Sungrow entry on the simulator
(`doc/development.md`, "Screenshots for the docs"): a shot clicks through
flows, and never belongs on an instance whose entry reaches real hardware.
So, like `ha_onboard.py`, this refuses a non-loopback URL and logs in as the
public `dev` / `dev`. Its default port, :8127, is its own: :8123 is `make
dev`'s and :8125 `make dev-real`'s, whose entry is real hardware. A shot that
starts a run that writes refuses, too, unless every Sungrow entry is on the
simulator.

Each shot writes its file into `doc/images/`; look at it before committing it.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable
from pathlib import Path
import sys
from urllib.parse import urlparse

from playwright.sync_api import Locator, Page, sync_playwright

REPO = Path(__file__).resolve().parents[2]
IMAGES = REPO / "doc" / "images"
#: The strategy dashboard the dashboard shots create if it is missing.
DASHBOARD = "dashboard-sungrow"
LOOPBACK = {"127.0.0.1", "localhost", "::1"}
#: The scratch instance's port, which no `make` target boots.
PORT = 8127
#: The serial the simulator answers, `generate_simulator_registers.STRINGS`'
#: stand-in, which `tests/test_screenshot.py` holds this to. An inverter that
#: answers any other is a real one.
SIMULATOR_SERIAL = "A123456789"
#: This repository, as a person types it into the Marketplace's Add from link.
REPOSITORY = "https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant"


def log_in(page: Page, url: str, username: str, password: str) -> None:
    """Log in through the form, as a person would."""
    page.goto(url)
    page.locator("input[name=username]").fill(username)
    page.locator("input[name=password]").fill(password)
    page.keyboard.press("Enter")
    page.wait_for_url(lambda now: "/auth/" not in now, timeout=30_000)


def settle(page: Page) -> None:
    """Let the login finish storing its session before navigating away.

    The session is stored once the first page after the login has loaded; a
    navigation before that lands back on the login form.
    """
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(2_000)


def open_options(page: Page, url: str) -> None:
    """Open the Sungrow entry's options dialog from its integration page.

    The entry's cog is an `ha-icon-button` with no label of its own; the
    `button` inside it carries "Configure", which is what the role finds.
    """
    settle(page)
    page.goto(f"{url}/config/integrations/integration/sungrow_modbus")
    page.wait_for_load_state("networkidle")
    page.locator("ha-config-entry-row").get_by_role("button", name="Configure").click()
    # The dialog's host element has no box of its own, so Playwright calls it
    # hidden even when open: wait for the form inside it instead.
    page.locator("ha-dialog ha-form").first.wait_for()
    page.wait_for_timeout(1_000)


def options_capability_test(page: Page, url: str) -> Path:
    """Shoot the options dialog's capability test section, expanded."""
    open_options(page, url)
    section = page.locator("ha-expansion-panel").filter(
        has_text="What the capability test may do"
    )
    section.locator("[slot=header], .summary, .top").first.click()
    page.wait_for_timeout(1_000)
    target = IMAGES / "HA-settings-configure-capability-test.png"
    section.screenshot(path=str(target))
    return target


def options_cluster(page: Page, url: str) -> Path:
    """Shoot an inverter's options dialog, its master and slave section.

    Needs two inverters set up (`setup_cluster` says how to get the second) and
    the question never answered: the section is then unfolded and filled in,
    and once there is a Site it is gone.
    """
    settle(page)
    page.goto(f"{url}/config/integrations/integration/sungrow_modbus")
    page.wait_for_load_state("networkidle")
    entry = page.locator("ha-config-entry-row").first
    entry.get_by_role("button", name="Configure").click()
    page.locator("ha-dialog ha-form").first.wait_for()
    page.wait_for_timeout(1_000)
    # The first: the section on other makes names this one in its help.
    section = (
        page.locator("ha-expansion-panel")
        .filter(has_text="Inverters that belong together")
        .first
    )
    target = IMAGES / "HA-settings-configure-cluster.png"
    section.screenshot(path=str(target))
    return target


def setup_cluster(page: Page, url: str) -> Path:
    """Shoot setup's master and slave question, without answering it.

    Needs the entry on the simulator, and a second simulator beside it that
    is not set up yet: `simulator.py --port 5031 --unit-id 2 --serial
    A987654321`.
    """
    page.set_viewport_size({"width": 1280, "height": 1000})
    settle(page)
    page.goto(f"{url}/config/integrations/dashboard")
    page.wait_for_load_state("networkidle")
    page.get_by_role("button", name="Add integration").click()
    page.wait_for_timeout(2_000)
    page.keyboard.type("Sungrow")
    page.wait_for_timeout(2_000)
    page.locator("dialog-add-integration").get_by_text("Sungrow Modbus").first.click()
    page.get_by_text("I know the address").first.click()
    fields = page.locator("ha-form input")
    fields.nth(2).wait_for()
    for index, value in enumerate(("127.0.0.1", "5031", "2")):
        fields.nth(index).fill(value)
    page.get_by_role("button", name="Submit").last.click()
    heading = page.get_by_text("Do these inverters belong together?").last
    heading.wait_for()
    page.wait_for_timeout(1_000)
    box = dialog_surface(page.get_by_text("Every inverter that follows").last)
    # The climb ends at the body; the title and the button are around it.
    top = heading.bounding_box()
    button = page.get_by_role("button", name="Next", exact=True).last.bounding_box()
    if top is None or button is None:
        raise RuntimeError("the dialog's title or button was not found")
    box["x"], box["width"] = box["x"] - 24, box["width"] + 48
    box["height"] = button["y"] + button["height"] + 16 - (top["y"] - 16)
    box["y"] = top["y"] - 16
    target = IMAGES / "HA-settings-setup-cluster.png"
    page.screenshot(path=str(target), clip=box)
    return target


def device_diagnosis(page: Page, url: str) -> Path:
    """Shoot the diagnosis's rows on the device page: mode, Start, Stop and the rest.

    The card lists every diagnostic entity by name, so the shot is clipped to
    the run of rows whose name starts "Diagnosis:".
    """
    page.set_viewport_size({"width": 1280, "height": 9000})
    settle(page)
    page.goto(f"{url}/config/devices/dashboard")
    page.wait_for_load_state("networkidle")
    page.get_by_text("SH10RT", exact=True).first.click()
    page.wait_for_url(lambda now: "/config/devices/device/" in now, timeout=30_000)
    page.wait_for_load_state("networkidle")
    card = page.locator("ha-card").filter(has_text="Diagnosis: start").last
    card.wait_for()
    page.wait_for_timeout(1_000)
    target = IMAGES / "HA-settings-device-start-diagnosis.png"
    rows = card.locator("hui-generic-entity-row").filter(has_text="Diagnosis:")
    selects = card.locator("hui-select-entity-row").filter(has_text="Diagnosis:")
    page.screenshot(path=str(target), clip=union_box([*rows.all(), *selects.all()]))
    return target


def dialog_surface(item: Locator) -> dict[str, float]:
    """Return the box of the dialog surface around `item`.

    A dialog's host has no box of its own, so this climbs from an element
    inside it to the first ancestor the size of a dialog's surface.
    """
    box = item.evaluate(
        """item => {
            let node = item;
            while (node && node.nodeType !== 9) {
                if (node.nodeType === 11) {
                    node = node.host;
                    continue;
                }
                const r = node.getBoundingClientRect();
                const wide = r.width >= 500 && r.width <= 1100;
                if (wide && r.height >= 350 && r.height <= 900) {
                    return {x: r.x, y: r.y, width: r.width, height: r.height};
                }
                // Slotted content climbs through its slot, into the shadow
                // tree that draws the surface, not straight to its host.
                node = node.assignedSlot || node.parentNode;
            }
            return null;
        }"""
    )
    if box is None:
        raise RuntimeError("the dialog's surface was not found")
    return box


def setup_menu(page: Page, url: str) -> Path:
    """Shoot the first screen of Add integration, clipped to the dialog.

    That screen is the choice of how to find the inverter.
    """
    settle(page)
    page.goto(f"{url}/config/integrations/dashboard")
    page.wait_for_load_state("networkidle")
    page.get_by_role("button", name="Add integration").click()
    page.wait_for_timeout(2_000)
    page.keyboard.type("Sungrow")
    page.wait_for_timeout(2_000)
    page.locator("dialog-add-integration").get_by_text("Sungrow Modbus").first.click()
    item = page.get_by_text("Search my network for it").first
    item.wait_for()
    page.wait_for_timeout(1_000)
    box = dialog_surface(item)
    target = IMAGES / "HA-settings-configure-integration.png"
    page.screenshot(path=str(target), clip=box)
    return target


def add_integration(page: Page, url: str) -> Path:
    """Shoot Add integration's search finding Sungrow Modbus, clipped to the dialog.

    No entry is needed: it is Home Assistant's own dialog listing the
    installed integration under the name `manifest.json` gives it.
    """
    settle(page)
    page.goto(f"{url}/config/integrations/dashboard")
    page.wait_for_load_state("networkidle")
    page.get_by_role("button", name="Add integration").click()
    page.wait_for_timeout(2_000)
    page.keyboard.type("Sungrow modbus")
    item = page.locator("dialog-add-integration").get_by_text("Sungrow Modbus").first
    item.wait_for()
    page.wait_for_timeout(1_000)
    # From the dialog's top, title and search field included, to just below
    # the one result: the rest of the surface is an empty list.
    box = item.evaluate(
        """item => {
            let node = item;
            while (node && node.tagName !== "DIALOG") {
                node = node.nodeType === 11
                    ? node.host
                    : node.assignedSlot || node.parentNode;
            }
            const surface = node.getBoundingClientRect();
            const row = item.getBoundingClientRect();
            return {x: surface.x, y: surface.y, width: surface.width,
                    height: row.bottom + 16 - surface.y};
        }"""
    )
    target = IMAGES / "HACS-add-integration-sungrow-modbus.png"
    page.screenshot(path=str(target), clip=box)
    return target


def marketplace_add_from_link(page: Page, url: str) -> Path:
    """Shoot the Marketplace's Add from link with this repository typed in.

    The Marketplace is built into Home Assistant from 2026.11, so this runs
    on `make marketplace`'s instance (`--url http://127.0.0.1:8126`), not the
    scratch one. Nothing is added: the dialog is shot before Add.
    """
    settle(page)
    page.goto(f"{url}/marketplace")
    page.wait_for_load_state("networkidle")
    page.get_by_role("button", name="Add from link").click()
    field = page.locator("input[name=repository]")
    field.wait_for()
    field.fill(REPOSITORY)
    page.wait_for_timeout(1_000)
    box = field.evaluate(
        """item => {
            let node = item;
            while (node && node.tagName !== "DIALOG") {
                node = node.nodeType === 11
                    ? node.host
                    : node.assignedSlot || node.parentNode;
            }
            const r = node.getBoundingClientRect();
            return {x: r.x, y: r.y, width: r.width, height: r.height};
        }"""
    )
    target = IMAGES / "HA-marketplace-add-from-link.png"
    page.screenshot(path=str(target), clip=box)
    return target


def marketplace_pre_release(page: Page, url: str) -> Path:
    """Shoot the Marketplace's page for this repository, its menu open.

    `make marketplace`'s instance, with the integration downloaded through
    the Marketplace: the menu offers *Include pre-releases* only for a
    repository it installed. The page is found by the repository's id, which
    the Marketplace's device for it carries.
    """
    settle(page)
    repository = page.evaluate(
        """() => Object.values(document.querySelector("home-assistant").hass.devices)
            .find(d => d.name === "Sungrow Modbus")
            ?.identifiers.find(i => i[0] === "marketplace")?.[1]"""
    )
    if repository is None:
        sys.exit("the Marketplace has no Sungrow Modbus: download it first")
    page.goto(f"{url}/marketplace/repository/{repository}")
    page.wait_for_load_state("networkidle")
    page.set_viewport_size({"width": 1280, "height": 800})
    page.get_by_role("button", name="Menu").last.click()
    entry = page.get_by_role("menuitem", name="Include pre-releases")
    entry.wait_for()
    page.wait_for_timeout(1_000)
    # A red frame around the entry, set on the entry itself: the open menu
    # sits in the browser's top layer, above anything drawn on the page.
    entry.evaluate(
        """item => Object.assign(item.style, {
            outline: "3px solid #d32f2f", outlineOffset: "-3px",
            borderRadius: "6px",
        })"""
    )
    target = IMAGES / "HA-marketplace-pre-release.png"
    # The integration's card and the menu, without the sidebar.
    page.screenshot(
        path=str(target), clip={"x": 256, "y": 0, "width": 1024, "height": 340}
    )
    return target


def open_dashboard(page: Page, url: str, view: str) -> None:
    """Open a view of the strategy dashboard, creating the dashboard if missing.

    Created through the logged-in frontend's own connection, so the shot
    needs no token. A scratch instance is the only place this runs.
    """
    settle(page)
    page.evaluate(
        """async (path) => {
            const hass = document.querySelector("home-assistant").hass;
            const all = await hass.callWS({type: "lovelace/dashboards/list"});
            if (all.some((d) => d.url_path === path)) return;
            await hass.callWS({type: "lovelace/dashboards/create", url_path: path,
                title: "Sungrow", mode: "storage", show_in_sidebar: true,
                require_admin: false});
            await hass.callWS({type: "lovelace/config/save", url_path: path,
                config: {strategy: {type: "custom:sungrow-modbus"}}});
        }""",
        DASHBOARD,
    )
    page.goto(f"{url}/{DASHBOARD}/{view}")
    page.wait_for_load_state("networkidle")
    page.locator("hui-section").first.wait_for()
    page.wait_for_timeout(5_000)


def sections_box(page: Page, count: int, first: int = 0) -> dict[str, float]:
    """Return the box around `count` of a view's sections, from `first` on."""
    boxes = [
        page.locator("hui-section").nth(i).bounding_box()
        for i in range(first, first + count)
    ]
    if any(box is None for box in boxes):
        raise RuntimeError("the view has fewer sections than the shot wants")
    left = min(b["x"] for b in boxes)
    top = min(b["y"] for b in boxes)
    right = max(b["x"] + b["width"] for b in boxes)
    bottom = max(b["y"] + b["height"] for b in boxes)
    pad = 12
    return {
        "x": left - pad,
        "y": top - pad,
        "width": right - left + 2 * pad,
        "height": bottom - top + 2 * pad,
    }


def dashboard_add(page: Page, url: str) -> Path:
    """Shoot the Add dashboard dialog, which lists the integration's strategy.

    At a normal height: this dialog grows with the window, and in the
    context's tall one it would be mostly empty.
    """
    page.set_viewport_size({"width": 1280, "height": 1000})
    settle(page)
    page.goto(f"{url}/config/lovelace/dashboards")
    page.wait_for_load_state("networkidle")
    page.get_by_role("button", name="Add dashboard").first.click()
    item = page.get_by_text("Sungrow Modbus").first
    item.wait_for()
    page.wait_for_timeout(1_000)
    target = IMAGES / "HA-dashboard-add.png"
    page.screenshot(path=str(target), clip=dialog_surface(item))
    return target


def dashboard_home(page: Page, url: str) -> Path:
    """Shoot the dashboard's Home: power flow, battery and today."""
    open_dashboard(page, url, "home")
    target = IMAGES / "HA-dashboard-home.png"
    page.screenshot(path=str(target), clip=sections_box(page, 3))
    return target


def dashboard_cluster(page: Page, url: str) -> Path:
    """Shoot the Site of a master and its slave: both rows of tabs, and Home.

    Needs both set up and the question answered (`setup_cluster`). A little
    wider than the others, so that its three sections are beside each other.
    """
    page.set_viewport_size({"width": 1380, "height": 2000})
    open_dashboard(page, url, "site")
    target = IMAGES / "HA-dashboard-home-cluster.png"
    box = sections_box(page, 3)
    page.screenshot(
        path=str(target), clip=box | {"y": 0, "height": box["y"] + box["height"]}
    )
    return target


def dashboard_site(page: Page, url: str) -> Path:
    """Shoot the Site's power flow.

    Needs a Site with one inverter named as *Other inverters in this house*.
    """
    open_dashboard(page, url, "site")
    target = IMAGES / "HA-dashboard-site.png"
    page.locator("sungrow-modbus-site-card").first.screenshot(path=str(target))
    return target


def dashboard_site_retrofit(page: Page, url: str) -> Path:
    """Shoot the power flow of two hybrids that work without Sungrow's cable.

    Needs a Site with the second inverter under *Other Sungrow hybrids on their
    own*, and channel 2 of the meter set to an inverter picked above.
    """
    open_dashboard(page, url, "site")
    target = IMAGES / "HA-dashboard-site-retrofit.png"
    page.locator("sungrow-modbus-site-card").first.screenshot(path=str(target))
    return target


def options_site_retrofit(page: Page, url: str) -> Path:
    """Shoot that Site's options (`dashboard_site_retrofit` says what it needs)."""
    page.set_viewport_size({"width": 1280, "height": 2000})
    settle(page)
    page.goto(f"{url}/config/integrations/integration/sungrow_modbus")
    page.wait_for_load_state("networkidle")
    entry = page.locator("ha-config-entry-row").filter(has_text="Site").first
    entry.get_by_role("button", name="Configure").click()
    page.locator("ha-dialog ha-form").first.wait_for()
    page.wait_for_timeout(1_000)
    target = IMAGES / "HA-settings-configure-site-retrofit.png"
    label = page.get_by_text("Other Sungrow hybrids on their own").last
    page.screenshot(path=str(target), clip=dialog_surface(label))
    return target


def dashboard_site_diagnosis(page: Page, url: str) -> Path:
    """Shoot the Site's Diagnosis tab: one start for all, and each inverter's state.

    Needs a master and its slave set up as a cluster (`setup_cluster`).
    """
    open_dashboard(page, url, "site")
    page.goto(f"{url}/{DASHBOARD}/site#diagnosis")
    page.wait_for_load_state("networkidle")
    page.get_by_text("Start all").first.wait_for()
    page.wait_for_timeout(3_000)
    target = IMAGES / "HA-dashboard-site-diagnosis.png"
    box = sections_box(page, 2)
    page.screenshot(
        path=str(target), clip=box | {"y": 0, "height": box["y"] + box["height"]}
    )
    return target


def dashboard_controls(page: Page, url: str) -> Path:
    """Shoot the dashboard's Controls, locked: the battery's section."""
    open_dashboard(page, url, "controls")
    target = IMAGES / "HA-dashboard-controls.png"
    page.screenshot(path=str(target), clip=sections_box(page, 1, first=1))
    return target


def dashboard_modes(page: Page, url: str) -> Path:
    """Shoot Controls' first section, the modes: needs them added before."""
    open_dashboard(page, url, "controls")
    target = IMAGES / "HA-dashboard-modes.png"
    page.screenshot(path=str(target), clip=sections_box(page, 1))
    return target


def dashboard_create(page: Page, url: str) -> Path:
    """Shoot the dialog that names the new dashboard, filled in but not created."""
    page.set_viewport_size({"width": 1280, "height": 1000})
    settle(page)
    page.goto(f"{url}/config/lovelace/dashboards")
    page.wait_for_load_state("networkidle")
    page.get_by_role("button", name="Add dashboard").first.click()
    page.get_by_text("Sungrow Modbus").first.click()
    title = page.locator("ha-form input").first
    title.wait_for()
    title.fill("Sungrow")
    # The scratch instance may hold one already, and would suggest a "-2".
    page.locator("ha-form input").nth(1).fill(DASHBOARD)
    page.wait_for_timeout(1_000)
    target = IMAGES / "HA-dashboard-create.png"
    heading = page.get_by_text("Add new dashboard").last
    box = dialog_surface(heading)
    # The climb ends at the body; the buttons are below it.
    create = page.get_by_role("button", name="Create", exact=True).bounding_box()
    if create is None:
        raise RuntimeError("the Create button was not found")
    box["height"] = create["y"] + create["height"] + 16 - box["y"]
    page.screenshot(path=str(target), clip=box)
    return target


def union_box(locators: list[Locator]) -> dict[str, float]:
    """Return the box around some elements, with a little air."""
    boxes = [locator.bounding_box() for locator in locators]
    found = [box for box in boxes if box is not None]
    if len(found) != len(locators):
        raise RuntimeError("an element the shot wants has no box")
    left = min(b["x"] for b in found)
    top = min(b["y"] for b in found)
    right = max(b["x"] + b["width"] for b in found)
    bottom = max(b["y"] + b["height"] for b in found)
    # Less than the gap to the next card, so none of it shows.
    pad = 4
    return {
        "x": left - pad,
        "y": top - pad,
        "width": right - left + 2 * pad,
        "height": bottom - top + 2 * pad,
    }


def run_card(page: Page, part: str) -> Locator:
    """Return the Diagnosis view's run card of one part: now, start or clear."""
    index = {"now": 0, "start": 1, "clear": 2}[part]
    return page.locator("sungrow-modbus-run-card").nth(index)


def answer_questions(page: Page) -> None:
    """Answer the three required questions as a plain house on a cable would."""
    card = page.locator("sungrow-modbus-settings-card").last
    for key in ("diagnosis_transport", "diagnosis_proxy", "diagnosis_other_inverter"):
        field = card.locator(f"select#{key}")
        field.wait_for()
        wanted = "direct_lan" if key.endswith("transport") else "no"
        if field.input_value() != wanted:
            field.select_option(wanted)
            page.wait_for_timeout(1_500)


def unlock(page: Page) -> None:
    """Hold the Start card's lock open, as a person does."""
    lock = page.locator("sungrow-modbus-lock-card").first
    box = lock.bounding_box()
    if box is None:
        raise RuntimeError("the lock has no box")
    page.mouse.move(box["x"] + 60, box["y"] + 16)
    page.mouse.down()
    page.wait_for_timeout(2_200)
    page.mouse.up()
    page.wait_for_timeout(500)


def choose_mode(page: Page, option: str) -> None:
    """Choose a diagnosis mode through the frontend's own connection."""
    page.evaluate(
        """async (option) => {
            const hass = document.querySelector("home-assistant").hass;
            const id = Object.keys(hass.states).find(
                (one) => /^select\\..*diagnosis_mode$/.test(one));
            await hass.callService("select", "select_option", {entity_id: id, option});
        }""",
        option,
    )
    page.wait_for_timeout(1_500)


def diagnosis_tab(page: Page, url: str) -> Path:
    """Shoot the dashboard's tabs, with Diagnosis open."""
    open_dashboard(page, url, "diagnosis")
    target = IMAGES / "HA-dashboard-diagnosis-tab.png"
    page.screenshot(
        path=str(target), clip={"x": 0, "y": 0, "width": 1280, "height": 510}
    )
    return target


def diagnosis_questions(page: Page, url: str) -> Path:
    """Shoot About your installation, with the required questions answered."""
    page.set_viewport_size({"width": 1280, "height": 5000})
    open_dashboard(page, url, "diagnosis")
    answer_questions(page)
    target = IMAGES / "HA-dashboard-diagnosis-questions.png"
    page.locator("sungrow-modbus-settings-card").last.screenshot(path=str(target))
    return target


def diagnosis_start(page: Page, url: str) -> Path:
    """Shoot the Start card, unlocked, as a new entry has it."""
    open_dashboard(page, url, "diagnosis")
    unlock(page)
    target = IMAGES / "HA-dashboard-diagnosis-start.png"
    locks = page.locator("sungrow-modbus-lock-card")
    start = run_card(page, "start")
    page.screenshot(path=str(target), clip=union_box([locks.first, start]))
    return target


def refuse_unless_simulator(page: Page) -> None:
    """Stop unless every Sungrow entry has a device answering the simulator's serial.

    An extended run writes to the inverter, and the instance's URL says
    nothing about where its entry points.
    """
    serials = page.evaluate(
        """async () => {
            const hass = document.querySelector("home-assistant").hass;
            const entries = await hass.callWS(
                {type: "config_entries/get", domain: "sungrow_modbus"});
            const devices = await hass.callWS({type: "config/device_registry/list"});
            return entries.map((entry) => devices
                .filter((device) => device.config_entries.includes(entry.entry_id))
                .map((device) => device.serial_number));
        }"""
    )
    if not serials or not all(SIMULATOR_SERIAL in each for each in serials):
        raise SystemExit(
            "A Sungrow entry here is not on the simulator, and this shot starts a "
            "run that writes: refused"
        )


def diagnosis_running(page: Page, url: str) -> Path:
    """Shoot Now while an extended run is going. It takes some minutes to end.

    The run writes, so it starts only where every entry is on the simulator.
    """
    page.set_viewport_size({"width": 1280, "height": 5000})
    open_dashboard(page, url, "diagnosis")
    refuse_unless_simulator(page)
    answer_questions(page)
    choose_mode(page, "extended")
    unlock(page)
    run_card(page, "start").get_by_role("button", name="Start", exact=True).click()
    page.wait_for_timeout(20_000)
    target = IMAGES / "HA-dashboard-diagnosis-running.png"
    stop = page.locator("hui-tile-card").filter(has_text="Stop").first
    page.screenshot(path=str(target), clip=union_box([run_card(page, "now"), stop]))
    return target


def diagnosis_download(page: Page, url: str) -> Path:
    """Shoot the foot of Results, where a finished run's download link is."""
    page.set_viewport_size({"width": 1280, "height": 5000})
    open_dashboard(page, url, "diagnosis")
    card = page.locator("sungrow-modbus-tests-card")
    card.get_by_text("Download the last diagnosis").wait_for(timeout=600_000)
    for group in card.locator("details.group[open] > summary").all()[::-1]:
        group.click()
    page.wait_for_timeout(1_000)
    target = IMAGES / "HA-dashboard-diagnosis-download.png"
    card.screenshot(path=str(target))
    return target


def diagnosis_send(page: Page, url: str) -> Path:
    """Shoot the red box that asks for the document, after a read-only run.

    It asks only where the run found news: give the simulator a `--seed` whose
    firmware (input 2582 and 13250) no committed diagnosis has.
    """
    page.set_viewport_size({"width": 720, "height": 5000})
    open_dashboard(page, url, "diagnosis")
    answer_questions(page)
    choose_mode(page, "read_only")
    unlock(page)
    run_card(page, "start").get_by_role("button", name="Start", exact=True).click()
    box = page.locator("sungrow-modbus-tests-card .advice.send")
    box.wait_for(timeout=600_000)
    page.wait_for_timeout(1_000)
    target = IMAGES / "HA-dashboard-diagnosis-send.png"
    box.screenshot(path=str(target))
    return target


SHOTS: dict[str, Callable[[Page, str], Path]] = {
    "add-integration": add_integration,
    "dashboard-add": dashboard_add,
    "dashboard-cluster": dashboard_cluster,
    "dashboard-site": dashboard_site,
    "dashboard-site-diagnosis": dashboard_site_diagnosis,
    "dashboard-site-retrofit": dashboard_site_retrofit,
    "dashboard-controls": dashboard_controls,
    "dashboard-modes": dashboard_modes,
    "dashboard-create": dashboard_create,
    "dashboard-home": dashboard_home,
    "diagnosis-download": diagnosis_download,
    "diagnosis-questions": diagnosis_questions,
    "diagnosis-running": diagnosis_running,
    "diagnosis-send": diagnosis_send,
    "diagnosis-start": diagnosis_start,
    "diagnosis-tab": diagnosis_tab,
    "setup-cluster": setup_cluster,
    "setup-menu": setup_menu,
    "device-diagnosis": device_diagnosis,
    "marketplace-add-from-link": marketplace_add_from_link,
    "marketplace-pre-release": marketplace_pre_release,
    "options-capability-test": options_capability_test,
    "options-cluster": options_cluster,
    "options-site-retrofit": options_site_retrofit,
}


def main() -> int:
    """Take the chosen shot."""
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("shot", choices=sorted(SHOTS))
    parser.add_argument("--url", default=f"http://127.0.0.1:{PORT}")
    parser.add_argument("--username", default="dev")
    parser.add_argument("--password", default="dev")
    args = parser.parse_args()
    url = args.url.rstrip("/")
    if urlparse(url).hostname not in LOOPBACK:
        print(f"{url} is not loopback: shots run on a scratch instance only")
        return 2

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        # English, because the docs are; tall, so a dialog is not scrolled.
        context = browser.new_context(
            locale="en-US", viewport={"width": 1280, "height": 2000}
        )
        page = context.new_page()
        log_in(page, url, args.username, args.password)
        target = SHOTS[args.shot](page, url)
        browser.close()
    print(f"Wrote {target.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
