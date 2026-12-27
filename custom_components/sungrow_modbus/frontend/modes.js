// Sungrow Modbus: the modes card, scripts made from the integration's blueprints.
//
// Part of the integration's dashboard module, loaded by sungrow-modbus.js.
// From github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant (MIT).
// Keep this line with any copy -- doc/attribution.md.

// Adding them is the owner's press: the server copies the blueprints
// (modes.py) and this creates the scripts as Home Assistant's own editor does.
// After that they are the owner's; one that is there is never written again.

const { DOCS, el, errorText, language, say } = await import(
  new URL(`shared.js${new URL(import.meta.url).search}`, import.meta.url)
);

const DOMAIN = "sungrow_modbus";
const HOUR = { hours: 1, minutes: 0, seconds: 0 };
const POWER = 2000;

// In the order shown. `input` is what tells one from another in its blueprint.
export const MODES = [
  { id: "self_consumption", blueprint: "battery_mode", input: { mode: "self_consumption" }, icon: "mdi:home-battery", color: "green" },
  { id: "hold_battery", blueprint: "battery_mode", input: { mode: "hold" }, icon: "mdi:battery-lock", color: "blue" },
  { id: "charge_battery", blueprint: "battery_mode", input: { mode: "charge" }, more: { power: POWER, duration: HOUR }, icon: "mdi:battery-charging", color: "teal" },
  { id: "discharge_battery", blueprint: "battery_mode", input: { mode: "discharge" }, more: { power: POWER, duration: HOUR }, icon: "mdi:battery-arrow-down", color: "orange" },
  { id: "no_feed_in", blueprint: "feed_in_limit", input: { limit: "no_feed_in" }, icon: "mdi:transmission-tower-off", color: "red" },
  { id: "maximum_feed_in", blueprint: "feed_in_limit", input: { limit: "maximum" }, icon: "mdi:transmission-tower-export", color: "purple" },
];

// What each blueprint needs: its input for a renamed entity, our role for the
// entity, and the ids it finds by itself (the same patterns as in its file).
const NEEDS = {
  battery_mode: [
    ["ems_mode_entity", "ems_mode", /^select\.(.*_)?ems_mode(_inv)?(_\d+)?$/],
    ["command_entity", "command", /^select\.(.*_)?battery_forced_charge_discharge(_inv)?(_\d+)?$/],
    ["power_entity", "power", /^number\.(.*_)?battery_forced_charge_discharge_power(_inv)?(_\d+)?$/],
    ["discharge_limit_entity", "discharge_limit", /^number\.(.*_)?battery_max_discharg(e|ing)_power(_inv)?(_\d+)?$/],
  ],
  feed_in_limit: [
    ["limit_entity", "feed_in_limit", /^number\.(.*_)?(feed_in|export_power)_limit(_inv)?(_\d+)?$/],
    ["switch_entity", "feed_in_switch", /^switch\.(.*_)?(feed_in_limit_mode|export_power_limit)(_inv)?(_\d+)?$/],
  ],
};

// The modes whose entities this inverter has.
export const modesFor = (entities) => MODES.filter(({ blueprint }) => NEEDS[blueprint].every(([, role]) => entities[role]));

const isMode = (script, mode) =>
  script.blueprint === mode.blueprint && Object.entries(mode.input).every(([key, value]) => script.inputs[key] === value);

// The script of a mode, as Home Assistant's script editor would save it. An
// entity is named only where the blueprint would not find it: a named one does
// not follow when the entity ids are switched.
export const scriptConfig = (mode, deviceId, entities, alias) => ({
  alias,
  icon: mode.icon,
  use_blueprint: {
    path: `${DOMAIN}/${mode.blueprint}.yaml`,
    input: {
      inverter: deviceId, ...mode.input, ...mode.more,
      ...Object.fromEntries(NEEDS[mode.blueprint].filter(([, role, found]) => !found.test(entities[role])).map(([input, role]) => [input, entities[role]])),
    },
  },
});

const slug = (name) => name.toLowerCase().normalize("NFKD").replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "") || "sungrow";

export class SungrowModbusModesCard extends HTMLElement {
  setConfig(config) {
    if (!config?.device_id || !config.entities) throw new Error("`device_id` and `entities` are required");
    this._config = config;
    this._render();
  }

  set hass(hass) {
    // A new registry is what an added, renamed or deleted script brings.
    const changed = hass.entities !== this._hass?.entities || language(hass) !== this._lang;
    this._hass = hass;
    this._lang = language(hass);
    if (this._tiles) this._tiles.hass = hass;
    if (changed && !this._busy) this._load();
  }

  getCardSize() {
    return 4;
  }

  getGridOptions() {
    return { columns: "full", rows: "auto" };
  }

  _render() {
    if (this._root) return;
    this._root = this.attachShadow({ mode: "open" });
    this._root.innerHTML = `
      <style>
        :host, .modes { display: grid; gap: 8px; }
        [hidden] { display: none !important; }
        .content { padding: 12px 16px; display: grid; gap: 10px; }
        .note { color: var(--secondary-text-color); font-size: 13px; overflow-wrap: anywhere; }
        .said:empty { display: none; }
        .said { font-weight: 500; }
        .error { color: var(--error-color); }
        ul { margin: 0; padding-inline-start: 20px; }
        button {
          font: inherit; border: none; border-radius: 12px; padding: 6px 14px; cursor: pointer; justify-self: start;
          background: var(--primary-color); color: var(--text-primary-color, #fff);
        }
        button:disabled { opacity: 0.5; cursor: default; }
        a { color: var(--primary-color); }
        .links { display: flex; flex-wrap: wrap; gap: 4px 20px; }
      </style>
      <div class="modes"></div>
      <ha-card><div class="content"></div></ha-card>`;
    this._wrap = this._root.querySelector(".modes");
    this._content = this._root.querySelector(".content");
  }

  async _load() {
    const asked = (this._asked = Symbol("asked"));
    let view;
    try {
      view = await this._hass.callWS({ type: `${DOMAIN}/modes`, device_id: this._config.device_id });
    } catch (err) {
      console.warn("sungrow-modbus: could not read the modes", err);
      if (asked === this._asked) this._say(await errorText(this._hass, err), true);
      return;
    }
    if (asked === this._asked) await this._show(view);
  }

  async _show({ available, scripts }) {
    const lang = this._lang;
    this._scripts = scripts;
    const missing = available ? modesFor(this._config.entities).filter((mode) => !scripts.some((script) => isMode(script, mode))) : [];
    await this._showTiles(scripts);
    const nodes = [];
    if (!available) nodes.push(el("div", "note", say("modes_unavailable", lang)));
    if (missing.length) {
      nodes.push(el("div", "", say(scripts.length ? "modes_missing" : "modes_hint", lang)));
      const list = el("ul");
      for (const mode of missing) list.append(el("li", "", `${say(`mode_${mode.id}`, lang)}: ${say(`mode_${mode.id}_does`, lang)}`));
      const add = el("button", "", say(scripts.length ? "modes_add_missing" : "modes_add", lang));
      add.type = "button";
      add.addEventListener("click", () => this._add(missing, add));
      nodes.push(list, add);
    }
    if (scripts.length) nodes.push(el("div", "note", say("modes_edit", lang)));
    nodes.push(el("div", "note", say("modes_restart", lang)));
    this._said = el("div", "said");
    this._said.setAttribute("role", "status");
    nodes.push(this._said);
    const links = el("div", "links");
    const link = (label, href, target) => {
      const node = el("a", "", label);
      node.href = href;
      if (target) Object.assign(node, { target, rel: "noreferrer" });
      links.append(node);
    };
    // These need a number or a sensor of the owner's, so Home Assistant asks.
    if (scripts.length) link(say(this._config.entities.import_limit ? "modes_more_import" : "modes_more", lang), "/config/blueprint/dashboard");
    link(say("modes_guide", lang), `${DOCS}/scenes.md`, "_blank");
    nodes.push(links);
    this._content.replaceChildren(...nodes);
  }

  async _showTiles(scripts) {
    const place = (script) => {
      const index = MODES.findIndex((mode) => isMode(script, mode));
      return index < 0 ? MODES.length : index;
    };
    const cards = [...scripts].sort((a, b) => place(a) - place(b)).map((script) => {
      const press = { action: "perform-action", perform_action: "script.turn_on", target: { entity_id: script.entity_id } };
      return {
        type: "tile", entity: script.entity_id, color: MODES[place(script)]?.color ?? "blue",
        // Not its state: "Off" under "No feed-in" reads as the opposite.
        state_content: "last_triggered", tap_action: press, icon_tap_action: press,
        hold_action: { action: "navigate", navigation_path: `/config/script/edit/${script.id}` },
      };
    });
    const key = JSON.stringify(cards);
    if (key === this._shown) return;
    this._shown = key;
    this._tiles = undefined;
    if (!cards.length) return this._wrap.replaceChildren();
    const helpers = await window.loadCardHelpers();
    const tiles = helpers.createCardElement({ type: "grid", columns: 2, square: false, cards });
    tiles.hass = this._hass;
    this._tiles = tiles;
    this._wrap.replaceChildren(tiles);
  }

  _say(message, error = false) {
    this._said ??= this._content.appendChild(el("div", "said"));
    this._said.classList.toggle("error", error);
    this._said.textContent = message;
  }

  // An id no script has, in Home Assistant or in its file.
  async _freeId(wanted) {
    for (let n = 1; n < 100; n += 1) {
      const id = n > 1 ? `${wanted}_${n}` : wanted;
      if (this._hass.states[`script.${id}`]) continue;
      try {
        await this._hass.callApi("GET", `config/script/config/${id}`);
      } catch (err) {
        if (err?.status_code === 404) return id;
        throw err;
      }
    }
    throw new Error(`no free id for script.${wanted}`);
  }

  async _add(missing, button) {
    button.disabled = true;
    this._busy = true;
    this._say("");
    const { device_id: device, entities, several } = this._config;
    const named = this._hass.devices?.[device];
    const name = named?.name_by_user || named?.name || "Sungrow";
    let view;
    try {
      await this._hass.callWS({ type: `${DOMAIN}/modes/install`, device_id: device });
      for (const mode of missing) {
        const label = say(`mode_${mode.id}`, this._lang);
        const config = scriptConfig(mode, device, entities, several ? `${name}: ${label}` : label);
        await this._hass.callApi("POST", `config/script/config/${await this._freeId(`${slug(name)}_${mode.id}`)}`, config);
      }
      // Home Assistant reloads its scripts after it has answered.
      for (let tries = 0; tries < 20; tries += 1) {
        view = await this._hass.callWS({ type: `${DOMAIN}/modes`, device_id: device });
        if (missing.every((mode) => view.scripts.some((script) => isMode(script, mode)))) break;
        await new Promise((done) => setTimeout(done, 500));
      }
      await this._show(view);
      const there = missing.every((mode) => view.scripts.some((script) => isMode(script, mode)));
      this._say(say(there ? "modes_added" : "modes_not_loaded", this._lang), !there);
    } catch (err) {
      console.warn("sungrow-modbus: modes not added", err);
      const error = err?.body?.message ?? (await errorText(this._hass, err));
      this._say(say("modes_failed", this._lang, { error }), true);
      button.disabled = false;
    } finally {
      this._busy = false;
    }
  }
}
