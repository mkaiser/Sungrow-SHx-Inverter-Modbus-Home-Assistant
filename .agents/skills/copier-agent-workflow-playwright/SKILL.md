---
name: copier-agent-workflow-playwright
description: Drive a web app in a headless browser with Playwright: setup (own npm package, pinned version, chromium and its system libraries), exploring a flow with screenshots, writing a probe, credentials, traps, and turning it into a repeatable check. Use when a check or a debugging session needs a real browser.
---

# Browser checks with Playwright

## Setup
- An npm package of its own for the browser code (e.g. `tests/browser/`: `package.json` +
  lockfile, `playwright` pinned there), apart from the project's dependencies. The pinned
  version decides the browser build: after a bump (dependency bot), `npx playwright install
  chromium` fetches the matching one (~130 MB, `~/.cache/ms-playwright`, per user).
- System libraries: the template's devcontainer has chromium's (`playwright install-deps` in its
  Dockerfile). Elsewhere: `sudo npx playwright install-deps chromium` once, or
  `npx playwright install --with-deps chromium`.
- ⚠ `playwright install chromium` succeeds without the system libraries; the browser then dies
  at launch ("Target page, context or browser has been closed", e.g. libgbm.so.1 missing). A
  setup script proves a launch, and only then falls back to `--with-deps`:
  ```bash
  cd "$(dirname "$0")"; [ -d node_modules/playwright ] || npm ci --no-audit --no-fund
  launches() { timeout 60 node -e "require('playwright').chromium.launch().then(b => b.close())"; }
  npx --no-install playwright install chromium >/dev/null && launches && exit 0
  npx --no-install playwright install --with-deps chromium && launches
  ```

## Explore first
- A throwaway script walks the flow: headless, a screenshot after every step into a log folder
  outside git, `page.url()` and the visible inputs printed
  (`page.locator("input:visible").evaluateAll(...)`). Look at the screenshots (the agent's file
  reader shows images) before writing a selector; never guess one. Delete it once the probe
  exists.

## The probe
- `<name>.mjs` (ESM), headless, one result line per check (`RESULT {"check","status","detail"}`),
  nothing in its output you would mind in a log. A wrapper in the project's tests turns the lines
  into pass/fail and fails every check it never received: a probe that dies early cannot pass.
- Wait for state, never for time: `locator.waitFor()`, `expect(...).toBeVisible()`,
  `page.waitForURL(...)`; detect an error page and fail at once instead of waiting out the timeout.
- Locators by role, label or placeholder (`getByRole`, `getByPlaceholder`), visible elements only.
  CSS selectors pierce open shadow DOM.
- A screenshot per step and on every failure; on a failed assertion, look at that step's
  screenshot before changing anything: the app may be right and the check wrong.
- Leave the app as found: undo what the run created (in `finally`), and only that.

## Credentials
- From the environment or a secret store, never in argv, a file in git or the output; unset
  after use. A login reused across runs: `storageState` in a file outside git.
- A test account made for checks, never an administrator's; an agent's permission guard
  rightly refuses an admin login. If the test account cannot do the run, stop and ask.
- A self-signed certificate: `ignoreHTTPSErrors` only for a lab host, named in the probe.

## Traps
- Forms: a hidden field of the same name (filling it succeeds silently), Enter that does not
  submit, multi-step logins (username, then password): target the visible field, click the button.
- A canvas app (remote desktop, VNC, a game) draws everything into one `<canvas>`: the DOM shows
  nothing. Give it keyboard focus by a click, send keys, and assert out of band (the app's own
  state or logs), as a diff against a baseline taken before the input.

## Turn it into a check
- The wrapper (the project's tests conventions): runs the setup script, then the probe; exit 0
  all passed, 1 a check failed, 2 not runnable (setup failed, no credentials). Logged run, README
  row, the URL from the project's configuration, never a literal host.
