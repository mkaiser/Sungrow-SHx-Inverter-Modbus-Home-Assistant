// Sungrow Modbus: interactive diagnosis steps -- the owner changes one thing in the app, the
// card shows which registers follow.
//
// Part of the integration's dashboard module, loaded by sungrow-modbus.js.
// From github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant (MIT).
// Keep this line with any copy -- doc/attribution.md.

// The server runs the step and keeps it (`interactive_diagnosis.py`); this subscribes
// to its view, asks for the typed values and says what came of it. A device
// whose kind has no steps shows nothing.

const { el, errorText, language, numberLocale, say, text } = await import(
  new URL(`shared.js${new URL(import.meta.url).search}`, import.meta.url)
);

const DOMAIN = "sungrow_modbus";

export class SungrowModbusInteractiveCard extends HTMLElement {
  static getStubConfig() {
    return { device_id: "" };
  }

  setConfig(config) {
    if (!config?.device_id) throw new Error("`device_id` is required");
    this._config = config;
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first) this._subscribe();
    else if (this._lang !== language(hass)) this._render();
  }

  connectedCallback() {
    if (this._hass && !this._unsubscribe) this._subscribe();
  }

  disconnectedCallback() {
    this._unsubscribe?.then((unsubscribe) => unsubscribe()).catch(() => {});
    this._unsubscribe = undefined;
  }

  getCardSize() {
    return 3;
  }

  getGridOptions() {
    return { columns: "full", rows: "auto" };
  }

  _subscribe() {
    this._unsubscribe = this._hass.connection.subscribeMessage(
      (view) => {
        this._view = view;
        this._render();
      },
      { type: `${DOMAIN}/interactive_diagnosis/subscribe`, device_id: this._config.device_id },
    );
    this._unsubscribe.catch((err) => console.warn("sungrow-modbus: no interactive diagnosis steps", err));
  }

  _root_() {
    if (this._root) return this._root;
    this._root = this.attachShadow({ mode: "open" });
    const style = el("style");
    style.textContent = `
      .content { padding: 12px 16px; display: grid; gap: 12px; }
      [hidden] { display: none !important; }
      .step { display: grid; gap: 8px; }
      .step + .step { border-top: 1px solid var(--divider-color); padding-top: 12px; }
      .head { display: flex; justify-content: space-between; gap: 12px; font-weight: 500; }
      .status { color: var(--secondary-text-color); font-weight: normal; font-size: 13px; }
      .note { color: var(--secondary-text-color); font-size: 13px; overflow-wrap: anywhere; }
      .error { color: var(--error-color); font-size: 13px; }
      .row { display: grid; grid-template-columns: 1fr auto auto; gap: 4px 12px; font-size: 13px; }
      .row .moved { color: var(--primary-color); font-weight: 500; }
      .yes { color: var(--success-color, #43a047); }
      .no { color: var(--error-color); }
      .buttons { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
      label { display: flex; gap: 8px; align-items: center; font-size: 14px; }
      input { font: inherit; width: 7em; padding: 4px 6px; border-radius: 6px; border: 1px solid var(--divider-color);
        background: var(--card-background-color); color: var(--primary-text-color); }
      button {
        font: inherit; border: 1px solid var(--primary-color); border-radius: 12px; padding: 6px 14px; cursor: pointer;
        background: none; color: var(--primary-color);
      }
      button:disabled { opacity: 0.5; cursor: default; }
      button.main { background: var(--primary-color); color: var(--text-primary-color, #fff); }
      .bar { height: 6px; border-radius: 3px; overflow: hidden; background: var(--divider-color); }
      .bar div { height: 100%; background: var(--primary-color); }
    `;
    this._card = el("ha-card");
    const card = this._card;
    this._content = el("div", "content");
    card.append(this._content);
    this._root.append(style, card);
    return this._root;
  }

  _render() {
    const lang = (this._lang = language(this._hass));
    const steps = this._view?.steps ?? [];
    // Nothing to guide on this device: no card at all.
    this.hidden = !steps.length;
    if (!steps.length) return;
    this._root_();
    this._card.header = say("steps_title", lang);
    const running = this._view.running;
    this._content.replaceChildren(...steps.map((step) => this._step(step, running, lang)));
  }

  _step(step, running, lang) {
    const box = el("div", "step");
    const head = el("div", "head");
    const mine = running?.id === step.id;
    const last = step.runs.at(-1);
    let status = say("steps_wanted", lang);
    if (mine) status = say("steps_running", lang);
    else if (last) status = say("steps_done", lang, { when: this._time(last.ended) });
    head.append(el("span", "", text(step.title, lang)), el("span", "status", status));
    box.append(head, el("div", "note", text(step.instruction, lang)));
    if (mine) this._running(box, step, running, lang);
    else {
      if (last) this._result(box, step, last, lang);
      if (!running) this._form(box, step, last, lang);
    }
    return box;
  }

  _number(value) {
    if (value === null || value === undefined) return "–";
    return typeof value === "number" ? value.toLocaleString(numberLocale(this._hass)) : String(value);
  }

  _time(iso) {
    if (!iso) return "";
    return new Date(iso).toLocaleTimeString(this._hass.locale?.language, {
      timeStyle: "short",
      ...(this._hass.locale?.time_zone === "server" ? { timeZone: this._hass.config.time_zone } : {}),
    });
  }

  // The values the step asks for, and Start (or Run again).
  _form(box, step, last, lang) {
    const inputs = step.asks.map((ask) => {
      const input = el("input");
      input.type = "number";
      input.min = ask.minimum;
      input.max = ask.maximum;
      input.step = "any";
      input.required = true;
      if (last?.typed?.[ask.key] !== undefined) input.value = last.typed[ask.key];
      const row = el("label", "", text(ask.label, lang));
      row.append(input, el("span", "note", ask.unit));
      box.append(row);
      return [ask.key, input];
    });
    const said = el("div", "error");
    said.setAttribute("role", "status");
    const start = el("button", "main", say(last ? "steps_again" : "steps_start", lang));
    start.type = "button";
    start.addEventListener("click", async () => {
      const values = {};
      for (const [key, input] of inputs) {
        if (!input.reportValidity()) return;
        values[key] = Number(input.value);
      }
      start.disabled = true;
      said.textContent = "";
      try {
        await this._hass.callWS({ type: `${DOMAIN}/interactive_diagnosis/start`, device_id: this._config.device_id, step: step.id, values });
      } catch (err) {
        said.textContent = say("steps_refused", lang, { error: await errorText(this._hass, err) });
        start.disabled = false;
      }
    });
    const buttons = el("div", "buttons");
    buttons.append(start);
    box.append(buttons, said);
  }

  // Each watched register, its first and its latest reading, and the time
  // left; Done when the change arrived, Cancel to drop it.
  _running(box, step, running, lang) {
    const readings = running.samples.filter((sample) => sample.values);
    const first = readings[0]?.values ?? {};
    const latest = readings.at(-1)?.values ?? {};
    const table = el("div", "row");
    for (const watch of step.watches) {
      const moved = readings.length > 1 && first[watch.field] !== latest[watch.field];
      const when = running.changes.filter((change) => change.field === watch.field).at(-1);
      table.append(
        el("span", "", `${text(watch.label, lang)} (${watch.register})`),
        el("span", moved ? "moved" : "", readings.length
          ? `${moved ? `${this._number(first[watch.field])} → ` : ""}${this._number(latest[watch.field])}${watch.unit ? ` ${watch.unit}` : ""}`
          : say("steps_no_reading", lang)),
        el("span", "note", when ? `+${this._clock(when.t_s)}` : ""),
      );
    }
    box.append(table);
    const gaps = running.samples.filter((sample) => sample.error).length;
    if (gaps) box.append(el("div", "note", say("steps_gaps", lang, { n: gaps })));
    const bar = el("div", "bar");
    const part = el("div");
    part.style.width = `${Math.min(100, (100 * running.elapsed_s) / step.limit_s)}%`;
    bar.append(part);
    box.append(bar, el("div", "note", say("steps_elapsed", lang, { elapsed: this._clock(running.elapsed_s), limit: this._clock(step.limit_s) })));
    const buttons = el("div", "buttons");
    for (const [how, key, className] of [["done", "steps_finish", "main"], ["cancelled", "steps_cancel", ""]]) {
      const button = el("button", className, say(key, lang));
      button.type = "button";
      button.addEventListener("click", () => {
        button.disabled = true;
        this._hass.callWS({ type: `${DOMAIN}/interactive_diagnosis/end`, device_id: this._config.device_id, how })
          .catch((err) => console.warn("sungrow-modbus: could not end the step", err));
      });
      buttons.append(button);
    }
    box.append(buttons);
  }

  _clock(seconds) {
    const s = Math.max(0, Math.round(seconds));
    return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
  }

  // The last run's verdict, each line named by the step.
  _result(box, step, last, lang) {
    const table = el("div", "row");
    for (const [key, label] of Object.entries(step.verdicts)) {
      const value = last.verdict?.[key];
      let shown = this._number(value);
      let className = "";
      if (value === true || value === false) {
        shown = say(value ? "steps_yes" : "steps_no", lang);
        className = value ? "yes" : "no";
      }
      table.append(el("span", "", text(label, lang)), el("span", className, shown), el("span"));
    }
    box.append(table);
    if (last.ended_by !== "done") box.append(el("div", "note", say(`steps_ended_${last.ended_by}`, lang)));
    box.append(el("div", "note", say("steps_document", lang)));
  }
}
