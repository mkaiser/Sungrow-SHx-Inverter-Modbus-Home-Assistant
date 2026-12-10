// Sungrow Modbus: the second row of tabs.
//
// Part of the integration's dashboard module, loaded by sungrow-modbus.js.
// From github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant (MIT).
// Keep this line with any copy -- doc/attribution.md.

// A view that shows other views of the same dashboard, one at a time, under a
// row of tabs. Each is an ordinary view the dashboard leaves out of its own row
// (a subview), and Home Assistant draws it, so on a dashboard taken over it is
// edited like any other. Which one is shown stands behind the # of the address.

const { el } = await import(new URL(`shared.js${new URL(import.meta.url).search}`, import.meta.url));

// Home Assistant's requests to edit a card, which the view inside answers. The
// view around it must not answer them a second time.
const EDITS = [
  "ll-edit-card", "ll-delete-card", "ll-duplicate-card", "ll-copy-card", "ll-cut-card", "ll-paste-card",
  "ll-create-badge", "ll-edit-badge", "ll-delete-badge", "ll-copy-badge", "ll-cut-badge",
];

export class SungrowModbusTabsView extends HTMLElement {
  constructor() {
    super();
    this._follow = () => this._isShown() && this._show(location.hash.slice(1));
    for (const name of EDITS) this.addEventListener(name, (event) => event.stopPropagation());
    // This one the view around has answered already, on its way in.
    this.addEventListener("ll-create-card", (event) => event.stopPropagation(), { capture: true });
  }

  setConfig(config) {
    if (!Array.isArray(config?.tabs)) throw new Error("`tabs` is required");
    this._config = config;
    this._draw();
  }

  set hass(hass) {
    this._hass = hass;
    if (this._view) this._view.hass = hass;
    else this._draw();
  }

  set lovelace(lovelace) {
    this._lovelace = lovelace;
    if (this._view) this._view.lovelace = lovelace;
    this._draw();
  }

  set narrow(narrow) {
    this._narrow = narrow;
    if (this._view) this._view.narrow = narrow;
  }

  connectedCallback() {
    window.addEventListener("location-changed", this._follow);
    window.addEventListener("popstate", this._follow);
    this._follow();
  }

  disconnectedCallback() {
    window.removeEventListener("location-changed", this._follow);
    window.removeEventListener("popstate", this._follow);
  }

  // Home Assistant keeps the views it has left, and the address may be another's.
  _isShown() {
    const path = location.pathname.split("/")[2];
    return this.isConnected && (!path || path === this._config?.path);
  }

  // The tabs this viewer may open, each with where its view is in the dashboard.
  _tabs() {
    const views = this._lovelace?.config.views ?? [];
    const allowed = ({ visible }) => !Array.isArray(visible) || visible.some(({ user }) => user === this._hass.user?.id);
    return this._config.tabs
      .map((tab) => ({ ...tab, index: views.findIndex((view) => view.path === tab.view) }))
      .filter(({ index }) => index >= 0 && allowed(views[index]));
  }

  _show(id) {
    if (id && id !== this._chosen && this._config?.tabs.some((tab) => tab.id === id)) {
      this._chosen = id;
      this._draw();
    }
  }

  _draw() {
    if (!this._config || !this._hass || !this._lovelace) return;
    if (!this._root) {
      this._root = this.attachShadow({ mode: "open" });
      const style = el("style");
      style.textContent = `
        :host { display: block; }
        .row { display: flex; gap: 4px; overflow-x: auto; scrollbar-width: none; padding: 8px 16px 0; justify-content: safe center; }
        button { display: flex; align-items: center; gap: 8px; flex: none; padding: 8px 14px; font: inherit; font-size: 14px; font-weight: 500; cursor: pointer;
          color: var(--secondary-text-color); background: none; border: none; border-radius: 18px; --mdc-icon-size: 20px; }
        button:hover, button:focus-visible { background: var(--secondary-background-color); outline: none; }
        button[aria-selected="true"] { color: var(--primary-color); background: color-mix(in srgb, var(--primary-color) 14%, transparent); }
        hui-view { display: block; }
      `;
      this._row = el("div", "row");
      this._row.setAttribute("role", "tablist");
      this._root.append(style, this._row);
      if (this._isShown()) this._chosen ??= location.hash.slice(1);
    }
    const tabs = this._tabs();
    const shown = tabs.find((tab) => tab.id === this._chosen) ?? tabs[0];
    if (!shown) return;
    const drawn = JSON.stringify([tabs, shown.id]);
    if (drawn !== this._drawn) {
      this._drawn = drawn;
      this._row.replaceChildren(...tabs.map((tab) => {
        const button = el("button");
        button.type = "button";
        button.setAttribute("role", "tab");
        button.setAttribute("aria-selected", String(tab === shown));
        const icon = el("ha-icon");
        icon.setAttribute("icon", tab.icon);
        button.append(icon, el("span", "", tab.title));
        button.addEventListener("click", () => {
          history.replaceState(history.state, "", `${location.pathname}#${tab.id}`);
          this._show(tab.id);
        });
        return button;
      }));
      this._row.querySelector('[aria-selected="true"]').scrollIntoView({ block: "nearest", inline: "nearest" });
    }
    if (this._view?.index === shown.index) return;
    const view = document.createElement("hui-view");
    Object.assign(view, { hass: this._hass, lovelace: this._lovelace, narrow: this._narrow ?? false, index: shown.index });
    if (this._view) this._view.replaceWith(view);
    else this._root.append(view);
    this._view = view;
  }
}
