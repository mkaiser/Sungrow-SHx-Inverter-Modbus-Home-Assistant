// Run the dashboard strategy outside a browser: a house as JSON on stdin, the
// views it builds on stdout. `test_dashboard_strategy.py` writes the houses.
//
// Only what `generate` touches is here; the cards are defined and never drawn.
import { readFile } from "node:fs/promises";
import { pathToFileURL } from "node:url";

const frontend = pathToFileURL(`${process.argv[2]}/`);

const defined = new Map();
globalThis.HTMLElement = class {};
globalThis.customElements = { define: (name, cls) => defined.set(name, cls), get: (name) => defined.get(name) };
globalThis.window = globalThis;
globalThis.document = { querySelector: () => null };
globalThis.location = { pathname: "/sungrow/home" };
globalThis.fetch = async (url) => {
  const content = await readFile(new URL(url), "utf-8");
  return { ok: true, json: async () => JSON.parse(content) };
};

const chunks = [];
for await (const chunk of process.stdin) chunks.push(chunk);
const { config, hass, answers } = JSON.parse(Buffer.concat(chunks));
hass.callWS = async ({ type }) => {
  if (type in answers) return answers[type];
  throw Object.assign(new Error(type), { code: "unknown_command" });
};
console.warn = () => {};
await import(new URL("sungrow-modbus.js", frontend));
const strategy = defined.get("ll-strategy-dashboard-sungrow-modbus");
console.log(JSON.stringify(await strategy.generate(config, hass)));
