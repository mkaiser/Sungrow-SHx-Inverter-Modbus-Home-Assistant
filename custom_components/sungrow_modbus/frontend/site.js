// Sungrow Modbus: which inverter is wired where, as the owner said.
//
// Part of the integration's dashboard module, loaded by sungrow-modbus.js.
// From github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant (MIT).
// Keep this line with any copy -- doc/attribution.md.

// A wiring plan, not a map: the grid, the master's meter, and behind it the
// house and the inverters; below, whatever has a meter of its own. The strategy
// hands over the devices and sensors; nothing here is measured, the places are
// the answers given in the Site's Configure. A tap opens the device, or the
// sensor of an inverter that has none.

const { el, language, say } = await import(new URL(`shared.js${new URL(import.meta.url).search}`, import.meta.url));

const GONE = ["unavailable", "unknown"];

export class SungrowModbusSiteCard extends HTMLElement {
  setConfig(config) {
    if (!Array.isArray(config?.members)) throw new Error("`members` is required");
    this._config = { others: [], ...config };
    this._seen = undefined;
  }

  set hass(hass) {
    this._hass = hass;
    const { members, others, home, import: bought, export: sold } = this._config;
    const watched = [home, bought, sold, ...members.flatMap((one) => [one.power, one.level]), ...others.map((one) => one.power)];
    const seen = `${language(hass)} ${hass.locale?.number_format} ${watched.map((id) => hass.states[id]?.state).join()}`;
    if (seen === this._seen) return;
    this._seen = seen;
    this._render();
  }

  getCardSize() {
    return 5;
  }

  getGridOptions() {
    return { columns: "full", rows: "auto" };
  }

  // The reading as Home Assistant writes it, or null where there is none.
  _reading(entity) {
    const state = this._hass.states[entity];
    return state && !GONE.includes(state.state) ? this._hass.formatEntityState(state) : null;
  }

  _open({ device, entity }) {
    if (device) {
      history.pushState(null, "", `/config/devices/device/${device}`);
      window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
    } else {
      this.dispatchEvent(new CustomEvent("hass-more-info", { bubbles: true, composed: true, detail: { entityId: entity } }));
    }
  }

  // One box. `entity` is what it shows; without a reading it is greyed.
  _node({ icon, color, name, about, entity, device, missing = "–" }) {
    const shown = entity ? this._reading(entity) : "";
    const silent = shown === null;
    const node = el(entity || device ? "button" : "div", `node${silent ? " silent" : ""}`);
    const symbol = el("ha-icon");
    symbol.setAttribute("icon", icon);
    if (!silent) symbol.style.color = `var(--${color}-color, var(--secondary-text-color))`;
    const words = el("span", "words");
    words.append(el("span", "name", name));
    if (about) words.append(el("span", "about", about));
    node.append(symbol, words, el("span", "value", silent ? missing : shown));
    if (entity || device) {
      node.type = "button";
      // Only an administrator has the device's page.
      node.addEventListener("click", () => this._open({ device: this._hass.user?.is_admin ? device : undefined, entity }));
    }
    return node;
  }

  _inverter(one, role) {
    const known = this._hass.devices?.[one.device_id];
    const charge = one.level ? this._reading(one.level) : null;
    const lang = language(this._hass);
    const about = [known?.model, role, charge && `${say("battery", lang)} ${charge}`].filter((part) => part && part !== one.name);
    return this._node({
      icon: "mdi:solar-power-variant", color: "amber", name: one.name, about: about.join(" · "), entity: one.power, device: one.device_id, missing: say("not_answering", lang),
    });
  }

  // A meter with what is behind it, each on a branch of the line below it.
  _meter(name, grid, branches) {
    const supply = el("div", "supply");
    const behind = el("ul");
    for (const nodes of branches) {
      const branch = el("li");
      branch.append(...nodes);
      behind.append(branch);
    }
    supply.append(grid, this._node({ icon: "mdi:meter-electric-outline", color: "secondary-text", name }), behind);
    return supply;
  }

  _grid() {
    const lang = language(this._hass);
    const { import: bought, export: sold } = this._config;
    const selling = Number(this._hass.states[sold]?.state) > 0;
    const entity = selling ? sold : bought;
    return this._node({
      icon: "mdi:transmission-tower", color: "blue-grey", name: say("grid", lang),
      about: entity && this._reading(entity) ? say(selling ? "export" : "import", lang) : "", entity,
    });
  }

  _render() {
    this._root ??= this.attachShadow({ mode: "open" });
    const lang = language(this._hass);
    const style = el("style");
    style.textContent = `
      .content { padding: 16px; }
      .supply + .supply { margin-top: 20px; }
      .node { display: flex; align-items: center; gap: 12px; width: 100%; box-sizing: border-box; padding: 8px 12px; font: inherit; text-align: start;
        color: var(--primary-text-color); background: none; border: 1px solid var(--divider-color); border-radius: var(--ha-card-border-radius, 12px); }
      button.node { cursor: pointer; }
      button.node:hover, button.node:focus-visible { border-color: var(--primary-color); outline: none; }
      .words { flex: 1 1 auto; min-width: 0; }
      .name { display: block; font-weight: 500; overflow-wrap: anywhere; }
      .about { display: block; font-size: 12px; color: var(--secondary-text-color); }
      .value { white-space: nowrap; }
      .silent { border-style: dashed; }
      .silent, .silent .about { color: var(--disabled-text-color); }
      .silent .value { font-size: 12px; }
      .supply > .node + .node { margin-top: 12px; position: relative; }
      .supply > .node + .node::before { content: ""; position: absolute; top: -13px; inset-inline-start: 23px; height: 12px; border-inline-start: 2px solid var(--divider-color); }
      ul { list-style: none; margin: 0; padding: 0; padding-inline-start: 23px; }
      li { position: relative; padding-top: 12px; padding-inline-start: 24px; }
      li::before { content: ""; position: absolute; inset-inline-start: 0; top: 0; bottom: 0; border-inline-start: 2px solid var(--divider-color); }
      li:last-child::before { bottom: auto; height: 34px; }
      li::after { content: ""; position: absolute; inset-inline-start: 0; top: 33px; width: 24px; border-top: 2px solid var(--divider-color); }
      .note { margin-top: 16px; font-size: 12px; color: var(--secondary-text-color); }
    `;
    const { members, others, home } = this._config;
    const several = members.length > 2;
    const house = this._node({ icon: "mdi:home", color: "blue", name: say("home", lang), entity: home });
    const behind = [
      [house],
      ...members.map((one, index) => [this._inverter(one, index ? `${say("slave", lang)}${several ? ` ${index}` : ""}` : say("master", lang))]),
      ...others.filter((one) => !one.own_meter).map((one) => [this._inverter(one)]),
    ];
    const content = el("div", "content");
    content.append(this._meter(say("master_meter", lang, { name: members[0].name }), this._grid(), behind));
    const apart = others.filter((one) => one.own_meter);
    for (const one of apart) {
      const grid = this._node({ icon: "mdi:transmission-tower", color: "blue-grey", name: say("grid", lang) });
      content.append(this._meter(say("own_meter", lang), grid, [[this._inverter(one)]]));
    }
    if (this._hass.user?.is_admin) content.append(el("div", "note", say("site_note", lang)));
    const card = el("ha-card");
    card.append(content);
    this._root.replaceChildren(style, card);
  }
}
