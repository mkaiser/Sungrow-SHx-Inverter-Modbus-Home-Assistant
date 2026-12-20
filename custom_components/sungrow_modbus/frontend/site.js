// Sungrow Modbus: the power and the day's energy of a whole Site.
//
// Part of the integration's dashboard module, loaded by sungrow-modbus.js.
// From github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant (MIT).
// Keep this line with any copy -- doc/attribution.md.

// Every inverter in a row of its own, with its PV on the left, its battery above
// it and the line all of them feed on the right, and behind that line the grid,
// the house and the car. The strategy hands over the devices and sensors.

const { el, language, say, standIn } = await import(new URL(`shared.js${new URL(import.meta.url).search}`, import.meta.url));

const GONE = ["unavailable", "unknown"];
// The drawing's own units, which the stylesheet scales to the card's width.
const WIDTH = 360;
const LEFT = 43;
const INVERTER = 163;
const BUS = 242;
const RIGHT = 311;
const RADIUS = 41;
const BOX = 54; // half an inverter's width
const ROW = 98;
const ABOVE = 98; // what a battery above an inverter takes
const STEP = 120; // from one circle on the right to the next

const COLORS = {
  solar: "var(--energy-solar-color, #ff9800)",
  import: "var(--energy-grid-consumption-color, #488fc2)",
  export: "var(--energy-grid-return-color, #8353d1)",
  charge: "var(--energy-battery-in-color, #f06292)",
  discharge: "var(--energy-battery-out-color, #4db6ac)",
  home: "var(--primary-color, #03a9f4)",
  car: "#9c27b0",
};

const rowOf = (one) => ROW + (one.entities.level ? ABOVE : 0);

const svg = (tag, attributes) => {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
  return node;
};

export class SungrowModbusSiteCard extends HTMLElement {
  setConfig(config) {
    if (!Array.isArray(config?.members) || !config.entities) throw new Error("`members` and `entities` are required");
    this._config = { kind: "power", others: [], ...config };
    this._negated = new Set(this._config.others.filter((one) => one.negated).flatMap((one) => Object.values(one.entities)));
    this._built = undefined;
  }

  set hass(hass) {
    this._hass = hass;
    const devices = this._config.members.map((one) => hass.devices?.[one.device_id]?.model).join();
    // An energy manager's grid and house stand in where it holds the meter.
    this._entities = standIn(this._config.entities, hass, this._config.kind);
    const built = `${language(hass)} ${hass.user?.is_admin} ${devices} ${JSON.stringify(this._entities)}`;
    if (built !== this._built) {
      this._built = built;
      this._build();
    }
    const seen = `${hass.locale?.number_format} ${this._watched.map((id) => hass.states[id]?.state).join()}`;
    if (seen === this._seen) return;
    this._seen = seen;
    for (const update of this._updates) update();
  }

  getCardSize() {
    return 6;
  }

  getGridOptions() {
    return { columns: "full", rows: "auto" };
  }

  // The reading as Home Assistant writes it, or null where there is none. Of a
  // meter's clamp, which counts what is made as negative, with its sign turned.
  _reading(entity) {
    const state = this._hass.states[entity];
    if (!state || GONE.includes(state.state)) return null;
    return this._hass.formatEntityState(this._negated.has(entity) && Number(state.state) ? { ...state, state: String(-Number(state.state)) } : state);
  }

  // In W or Wh, for telling flows apart; 0 where there is no reading.
  _amount(entity) {
    const state = this._hass.states[entity];
    const factor = { k: 1000, M: 1000000 }[state?.attributes.unit_of_measurement?.[0]] ?? 1;
    return (Number(state?.state) || 0) * factor * (this._negated.has(entity) ? -1 : 1);
  }

  _open({ device, entity }) {
    if (device) {
      history.pushState(null, "", `/config/devices/device/${device}`);
      window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
    } else {
      this.dispatchEvent(new CustomEvent("hass-more-info", { bubbles: true, composed: true, detail: { entityId: entity } }));
    }
  }

  // A circle or an inverter's box at a place in the drawing. `values` are its
  // lines, each `[entity, sign, color]`; without any reading it is greyed, and
  // `always` greys one that has no sensor either. `hint` is the owner's name
  // for it, where the title is another. Of two
  // directions of a power only the one it goes in is written.
  _node({ x, y, kind = "circle", icon, color, label, title, about, hint, values, device, always = false }) {
    const entity = values.find(([id]) => id)?.[0];
    const target = this._hass.user?.is_admin ? device : undefined;
    const node = el(entity || target ? "button" : "div", `node ${kind}`);
    node.style.left = `${(x / WIDTH) * 100}%`;
    node.style.top = `${(y / this._height) * 100}%`;
    if (color) node.style.setProperty("--line", color);
    if (hint) node.title = hint;
    const symbol = el("ha-icon");
    symbol.setAttribute("icon", icon);
    node.append(symbol);
    if (title) node.append(el("span", "name", title));
    if (about) node.append(el("span", "about", about));
    const lines = values.filter(([id]) => id).map(([id, sign, tint]) => {
      const line = el("span", "value");
      if (tint) line.style.color = tint;
      node.append(line);
      return () => {
        const reading = this._reading(id);
        const other = sign && this._config.kind === "power" && values.find(([one, mark]) => mark && one && one !== id)?.[0];
        const idle = other && !this._amount(id) && (this._amount(other) || values.findIndex(([one]) => one === id) > values.findIndex(([one]) => one === other));
        line.textContent = reading === null || idle ? "" : `${sign ?? ""}${reading}`;
        return reading !== null;
      };
    });
    if (entity || target) {
      node.type = "button";
      node.addEventListener("click", () => this._open({ device: target, entity }));
    }
    const missing = el("span", "value");
    node.append(missing);
    const name = [title ?? label, about, hint].filter(Boolean).join(", ");
    this._updates.push(() => {
      const answers = lines.map((line) => line());
      const silent = (always || lines.length > 0) && !answers.some(Boolean);
      node.classList.toggle("silent", silent);
      missing.textContent = silent ? (kind === "box" ? say("not_answering", language(this._hass)) : "–") : "";
      node.setAttribute("aria-label", [name, ...[...node.querySelectorAll(".value")].map((one) => one.textContent)].filter(Boolean).join(" "));
    });
    this._nodes.append(node);
    if (label && kind === "circle" && x === RIGHT) {
      const under = el("div", "label", label);
      under.style.left = node.style.left;
      under.style.top = `${((y + RADIUS + 9) / this._height) * 100}%`;
      this._nodes.append(under);
    }
    this._watched.push(...values.map(([id]) => id).filter(Boolean));
  }

  // A line between two nodes. `flow` says how much goes along it now, negative
  // against its direction, and in which colour.
  _line(path, flow) {
    const line = svg("path", { d: path, class: "line" });
    const dot = svg("g", {});
    this._lines.append(line, dot);
    let drawn;
    this._updates.push(() => {
      const { amount, color } = flow();
      line.style.stroke = amount ? color : "";
      // Energy of a day is a sum, not something that is moving.
      const seconds = this._config.kind === "energy" || !amount ? 0 : Math.abs(amount) < 500 ? 3.5 : Math.abs(amount) < 3000 ? 2.2 : 1.4;
      const wanted = `${seconds} ${amount < 0} ${color}`;
      if (wanted === drawn) return;
      drawn = wanted;
      dot.replaceChildren();
      if (!seconds) return;
      const circle = svg("circle", { r: 3.5, class: "dot" });
      circle.style.fill = color;
      const backwards = amount < 0 ? { keyPoints: "1;0", keyTimes: "0;1", calcMode: "linear" } : {};
      circle.append(svg("animateMotion", { dur: `${seconds}s`, repeatCount: "indefinite", path, ...backwards }));
      dot.append(circle);
    });
  }

  _flow(entity, color) {
    return () => ({ amount: this._amount(entity), color });
  }

  // One inverter with what is wired to it, its row starting at `top`.
  _inverter(one, role, top) {
    const lang = language(this._hass);
    const { solar, output, charge, discharge, level } = one.entities;
    const height = rowOf(one);
    const y = top + height - ROW / 2;
    const batteryY = y - ABOVE;
    const model = this._hass.devices?.[one.device_id]?.model;
    // The role tells them apart where the names are too long for the box.
    const title = role ?? one.name;
    const about = role ? (model ?? one.name) : model && !one.name.toLowerCase().includes(model.toLowerCase()) ? model : undefined;
    this._line(`M${LEFT + RADIUS},${y} H${INVERTER - BOX}`, this._flow(solar, COLORS.solar));
    this._node({ x: LEFT, y, icon: "mdi:solar-power", color: COLORS.solar, label: `${say("solar", lang)} ${one.name}`, values: [[solar]], always: true });
    if (level) {
      this._line(`M${INVERTER},${batteryY + RADIUS} V${y - 30}`, () => {
        const net = this._amount(discharge) - this._amount(charge);
        return { amount: net, color: net < 0 ? COLORS.charge : COLORS.discharge };
      });
      this._node({
        x: INVERTER, y: batteryY, icon: "mdi:battery-high", color: COLORS.discharge, label: `${say("battery", lang)} ${one.name}`,
        // It is above its inverter: what charges it goes up.
        values: [[level], [charge, "↑ ", COLORS.charge], [discharge, "↓ ", COLORS.discharge]],
      });
    }
    this._line(`M${INVERTER + BOX},${y} H${BUS}`, () => {
      // The day has no sensor of an inverter's output: its PV says it worked.
      const entity = output ?? solar;
      return { amount: this._amount(entity), color: COLORS.solar };
    });
    this._node({
      x: INVERTER, y, kind: "box", icon: "mdi:solar-power-variant", title, about, hint: one.name, values: [[output]], device: one.device_id,
    });
    return { y, height };
  }

  _build() {
    const { members, others, kind } = this._config;
    const entities = this._entities;
    const lang = language(this._hass);
    this._updates = [];
    this._watched = [];
    this._seen = undefined;
    const behind = [
      // A dashboard taken over before inverters had a role of their own has none.
      ...members.map((one, index) => [one, "role" in one ? one.role ?? undefined : index ? `${say("slave", lang)}${members.length > 2 ? ` ${index}` : ""}` : say("master", lang)]),
      ...others.map((one) => [one]),
    ];
    const right = ["grid", "home", ...(entities.car ? ["car"] : [])];
    const rows = behind.reduce((sum, [one]) => sum + rowOf(one), 0);
    const circles = right.length * STEP;
    const main = Math.max(rows, circles);
    this._height = main + 4;

    const drawing = el("div", "drawing");
    drawing.style.aspectRatio = `${WIDTH} / ${this._height}`;
    this._lines = svg("svg", { viewBox: `0 0 ${WIDTH} ${this._height}`, "aria-hidden": "true" });
    this._nodes = el("div");
    drawing.append(this._lines, this._nodes);

    const bus = svg("path", { class: "line bus" });
    this._lines.append(bus);
    let top = (main - rows) / 2;
    const joints = behind.map(([one, role]) => {
      const { y, height } = this._inverter(one, role, top);
      top += height;
      return y;
    });
    const place = Object.fromEntries(right.map((name, index) => [name, (main - circles) / 2 + index * STEP + RADIUS + 10]));
    const edge = RIGHT - RADIUS;

    this._line(`M${BUS},${place.grid} H${edge}`, () => {
      // One signed sensor, positive on import, where an energy manager's stands in.
      const net = entities.grid ? -this._amount(entities.grid) : this._amount(entities.export) - this._amount(entities.import);
      return { amount: net, color: net < 0 ? COLORS.import : COLORS.export };
    });
    // The grid is on the right: what is imported goes left, towards the house.
    this._node({
      x: RIGHT, y: place.grid, icon: "mdi:transmission-tower", color: COLORS.import, label: say("grid", lang),
      values: entities.grid ? [[entities.grid]] : [[entities.import, "← ", COLORS.import], [entities.export, "→ ", COLORS.export]],
    });
    this._line(`M${BUS},${place.home} H${edge}`, this._flow(entities.home, COLORS.home));
    this._node({ x: RIGHT, y: place.home, icon: "mdi:home", color: COLORS.home, label: say("home", lang), values: [[entities.home]] });
    if (entities.car) {
      this._line(`M${BUS},${place.car} H${edge}`, this._flow(entities.car, COLORS.car));
      this._node({ x: RIGHT, y: place.car, icon: "mdi:car-electric", color: COLORS.car, label: say("car", lang), values: [[entities.car]] });
    }
    const ends = [...joints, ...Object.values(place)];
    bus.setAttribute("d", `M${BUS},${Math.min(...ends)} V${Math.max(...ends)}`);

    const style = el("style");
    style.textContent = `
      .content { padding: 16px 12px 12px; container-type: inline-size; }
      .drawing { --u: calc(min(100cqw, 460px) / ${WIDTH}); position: relative; width: calc(${WIDTH} * var(--u)); margin: 0 auto; }
      svg { position: absolute; inset: 0; width: 100%; height: 100%; overflow: visible; }
      .line { fill: none; stroke: var(--divider-color); stroke-width: 1.5; }
      .bus { stroke-width: 3; stroke-linecap: round; stroke: var(--disabled-color, #bdbdbd); }
      @media (prefers-reduced-motion: reduce) { .dot { display: none; } }
      .node { position: absolute; transform: translate(-50%, -50%); box-sizing: border-box; display: flex; flex-direction: column; align-items: center; justify-content: center;
        margin: 0; padding: 0; font: inherit; font-size: calc(13 * var(--u)); line-height: 1.2; color: var(--primary-text-color);
        background: var(--ha-card-background, var(--card-background-color)); border: 2px solid var(--line, var(--divider-color)); }
      .circle { width: calc(${2 * RADIUS} * var(--u)); height: calc(${2 * RADIUS} * var(--u)); border-radius: 50%; }
      .box { width: calc(${2 * BOX} * var(--u)); min-height: calc(66 * var(--u)); padding: calc(4 * var(--u)); border-width: 1px; border-radius: var(--ha-card-border-radius, 12px); }
      button.node { cursor: pointer; }
      button.node:hover, button.node:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
      ha-icon { --mdc-icon-size: calc(20 * var(--u)); }
      .circle { --mdc-icon-size: calc(18 * var(--u)); }
      .circle ha-icon { color: var(--line); }
      .box ha-icon { color: var(--secondary-text-color); }
      .name { font-weight: 500; max-width: 100%; text-align: center; overflow: hidden; overflow-wrap: anywhere; display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; }
      .about { max-width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
      .about, .label { font-size: calc(11 * var(--u)); color: var(--secondary-text-color); }
      .value { white-space: nowrap; }
      .value:empty { display: none; }
      .label { position: absolute; transform: translate(-50%, -50%); white-space: nowrap; }
      .silent { border-style: dashed; border-color: var(--divider-color); color: var(--disabled-text-color); }
      .silent ha-icon, .silent .about { color: var(--disabled-text-color); }
      .note { margin-top: 12px; font-size: 12px; color: var(--secondary-text-color); }
    `;
    const content = el("div", "content");
    content.append(drawing);
    if (kind === "power" && this._hass.user?.is_admin) content.append(el("div", "note", say("site_note", lang)));
    const card = el("ha-card");
    card.append(content);
    this._root ??= this.attachShadow({ mode: "open" });
    this._root.replaceChildren(style, card);
  }
}
