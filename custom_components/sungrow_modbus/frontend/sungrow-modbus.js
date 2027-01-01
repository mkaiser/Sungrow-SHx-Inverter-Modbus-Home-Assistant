// Sungrow Modbus: the integration's dashboard strategy and its cards.
//
// Served by the integration itself (dashboard.py), so nothing comes from HACS.
// doc/architecture.md (Decisions) is the design; layout.json is the layout,
// and tests/test_dashboard_layout.py holds its keys to the integration's.
//
// The strategy finds entities by what the integration owns -- platform,
// translation key and device -- never by entity id, so a room prefix, a
// legacy id or a `_2` changes nothing. A card whose entities a house lacks is
// left out, and so is a section or view left empty.
//
// From github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant (MIT).
// Keep this line with any copy -- doc/attribution.md.

const STRATEGY = "sungrow-modbus";
const LOCK_CARD = "sungrow-modbus-lock-card";
const FLOW_CARD = "sungrow-modbus-flow-card";
const TESTS_CARD = "sungrow-modbus-tests-card";
const UPDATE_CARD = "sungrow-modbus-update-card";
const SETTINGS_CARD = "sungrow-modbus-settings-card";
const RUN_CARD = "sungrow-modbus-run-card";
const INTERACTIVE_CARD = "sungrow-modbus-interactive-card";
const ENERGY_SETUP_CARD = "sungrow-modbus-energy-setup-card";
const HISTORY_CARD = "sungrow-modbus-history-card";
const SITE_CARD = "sungrow-modbus-site-card";
const MODES_CARD = "sungrow-modbus-modes-card";
const TABS_VIEW = "sungrow-modbus-tabs-view";
const HERE = new URL(import.meta.url);
// The views were named `overview` before; an option that still says so is read as `home`.
const RENAMED = { overview: "home" };
const VIEW_ORDER = ["home", "energy", "history", "battery", "inverter", "wallbox", "manager", "micro", "controls", "diagnosis"];

const MAX_COLUMNS = 3;

// A cluster's views that are about the whole house, and its diagnosis, which
// starts every inverter's. Its inverters have the others each, and of these
// the energy and diagnosis views, with what is in them of their own.
const HOUSE_VIEWS = ["home", "energy", "diagnosis"];
// The further inverters' colours where a chart shows the same value of each.
const EACH_COLORS = ["deep-orange", "yellow", "brown"];

// What this module can build. A tab open over an update still runs the old
// module, but the server hands it the new layout, whose `module` says what it needs.
const BUILDS = 12;

const { DOCS, DOMAIN, language, say, text } = await import(new URL(`shared.js${HERE.search}`, HERE));

// ---------------------------------------------------------------- layout

let layoutPromise;
const loadLayout = () => {
  layoutPromise ??= fetch(new URL(`layout.json${HERE.search}`, HERE)).then((response) => {
    if (!response.ok) throw new Error(`layout.json: HTTP ${response.status}`);
    return response.json();
  });
  // A failed fetch is not remembered: the next generate asks again.
  layoutPromise.catch(() => (layoutPromise = undefined));
  return layoutPromise;
};

// ---------------------------------------------------------------- the house

// Group the integration's entities by device family: an inverter and the
// devices that hang off it (battery, wallbox). A wallbox entry of
// its own is a family of its own, which `guests` then takes into the inverter's
// views.
const indexHouse = (hass) => {
  const own = Object.values(hass.entities ?? {}).filter(
    (entity) => entity.platform === DOMAIN && entity.device_id && entity.translation_key && !entity.hidden,
  );
  const devices = new Set(own.map((entity) => entity.device_id));
  const rootOf = (deviceId) => {
    let current = deviceId;
    for (let hops = 0; hops < 8; hops += 1) {
      const via = hass.devices?.[current]?.via_device_id;
      if (!via || !devices.has(via)) return current;
      current = via;
    }
    return current;
  };
  // A further battery stack has the first one's translation keys; its number in
  // the key (`battery_2_pack_level`) keeps it out of the first one's tiles.
  const stackOf = (deviceId) => (hass.devices?.[deviceId]?.identifiers ?? [])
    .map(([, id]) => /-battery_(\d+)$/.exec(id)?.[1]).find(Boolean);
  const keyOf = ({ device_id, translation_key }) => {
    const stack = stackOf(device_id);
    return stack ? translation_key.replace(/^battery_/, `battery_${stack}_`) : translation_key;
  };
  const families = new Map();
  const everywhere = new Map();
  for (const entity of own) {
    const ref = `${entity.entity_id.split(".")[0]}.${keyOf(entity)}`;
    const root = rootOf(entity.device_id);
    if (!families.has(root)) families.set(root, new Map());
    const family = families.get(root);
    if (!family.has(ref)) family.set(ref, []);
    family.get(ref).push(entity.entity_id);
    if (!everywhere.has(ref)) everywhere.set(ref, []);
    everywhere.get(ref).push(entity.entity_id);
  }
  const deviceName = (id) => hass.devices?.[id]?.name_by_user || hass.devices?.[id]?.name || id;
  const roots = [...families.keys()].sort((a, b) => deviceName(a).localeCompare(deviceName(b)));
  return { families, everywhere, roots, rootOf, deviceName };
};

// Which inverters each Site adds up, as the owner said (`cluster.py`),
// and the devices of a pair that looks like one and was not asked about. A
// server that does not know the command yet (an update without a restart) has
// no clusters, and the inverters then stand alone as before.
const askClusters = async (hass) => {
  try {
    return await hass.callWS({ type: `${DOMAIN}/clusters` });
  } catch (err) {
    console.warn("sungrow-modbus: could not read the clusters", err);
    return { clusters: [], unanswered: false };
  }
};

// The inverters of a Site, the one with the grid meter first, and the family its
// house views are built from: that one's, with the site device's sums, and
// another's battery where it has none. Master and slaves go by their role; one
// that works on its own, and the meter's where nothing follows it, by its name.
const buildCluster = ({ master, slaves, independent = [], site, others = [], channel_2 }, house, lang) => {
  const roles = new Map(slaves.map((root, index) => [root, `${say("slave", lang)}${slaves.length > 1 ? ` ${index + 1}` : ""}`]));
  if (slaves.length) roles.set(master, say("master", lang));
  const members = [master, ...slaves, ...independent].filter((root) => house.families.has(root)).map((root) => ({
    root,
    family: house.families.get(root),
    paths: {},
    role: roles.get(root) ?? null,
    name: roles.get(root) ?? house.deviceName(root),
  }));
  const whole = new Map(house.families.get(master));
  for (const [ref, ids] of house.families.get(site) ?? []) whole.set(ref, ids);
  if (!whole.has("sensor.battery_level")) {
    const owner = members.find(({ family }) => family.has("sensor.battery_level"));
    for (const [ref, ids] of owner?.family ?? []) if (ref.includes("battery") && !whole.has(ref)) whole.set(ref, ids);
  }
  // The meter's second clamp reads what a generator makes as negative.
  const clamp = channel_2 ? [{ name: say("channel_2", lang), power: channel_2, negated: true }] : [];
  return { members, whole, others: [...others, ...clamp] };
};

// `a|b` takes the first that exists; `~a` may come from anywhere in the
// integration if it is unique there, and does not on its own keep a card.
const resolve = (ref, family, everywhere) => {
  for (const alternative of ref.split("|")) {
    const context = alternative.startsWith("~");
    const key = context ? alternative.slice(1) : alternative;
    const ids = family.get(key) ?? (context && everywhere.get(key)?.length === 1 ? everywhere.get(key) : null);
    if (ids?.length) return { entity: ids[0], anchor: !context };
  }
  return null;
};

// ---------------------------------------------------------------- cards

const numbered = (value, n) => JSON.parse(JSON.stringify(value).replaceAll("{n}", String(n)));

const expand = (card) => {
  if (!card.repeat) return [card];
  const { repeat, ...one } = card;
  const numbers = Array.from({ length: repeat[1] - repeat[0] + 1 }, (_, i) => repeat[0] + i);
  // A tile becomes one card per number; a list keeps one card with every row.
  if (card.entity) return numbers.map((n) => numbered(one, n));
  return [{ ...one, entities: numbers.flatMap((n) => numbered(card.entities, n)) }];
};

const PASSED_ON = ["hours_to_show", "days_to_show", "period", "chart_type", "stat_types", "min_y_axis", "max_y_axis"];

const navigate = (path) => ({ action: "navigate", navigation_path: path });
const linkButton = (name, icon, path) => ({
  type: "shortcut", label: name, icon, tap_action: navigate(path), grid_options: { columns: 6 },
});

// The energy flow is Home Assistant's own card, which shows what the user's
// Energy dashboard is set up with; without one, which sensors it takes.
const energyCards = (card, ctx) => {
  const found = Object.entries(card.roles).map(([role, ref]) => [role, resolve(ref, ctx.family, ctx.everywhere)]);
  const entities = Object.fromEntries(found.filter(([, f]) => f).map(([role, f]) => [role, f.entity]));
  // The panels of the other inverters in a cluster, each a source of its own.
  const solar = (ctx.members ?? []).slice(1).map(({ family, name }) => ({
    name, solar: resolve(card.roles.solar, family, ctx.everywhere)?.entity,
    solar_power: resolve(card.roles.solar_power, family, ctx.everywhere)?.entity,
  })).filter((source) => source.solar);
  const setup = {
    anchor: false,
    config: { type: `custom:${ENERGY_SETUP_CARD}`, entities, solar, several: ctx.several, done: ctx.energy, grid_options: { columns: "full" } },
  };
  if (ctx.energy) {
    return [...["energy-date-selection", "energy-distribution", "energy-usage-graph", "energy-sources-table"].map((type) => ({
      anchor: false,
      config: { type, grid_options: { columns: type === "energy-distribution" || type === "energy-usage-graph" ? 18 : "full" } },
    })), setup];
  }
  return [setup];
};

// Whether a section, card or entity belongs in this view, by its `in`.
const belongs = (item, ctx) => !item.in || item.in.includes(ctx.members ? "site" : ctx.member ? "member" : "alone");

// One layout card to zero or more Lovelace cards, each with `anchor`: whether
// it shows something of this family, which is what keeps a section.
const buildCard = (card, ctx) => {
  const { family, everywhere, lang, root } = ctx;
  if (card.type === "energy") return energyCards(card, ctx);
  if (card.type === "markdown") return [{ anchor: false, config: { type: "markdown", content: text(card.content, lang), ...(card.columns ? { grid_options: { columns: card.columns } } : {}) } }];
  if (card.type === "device-link") {
    return [{ anchor: false, config: linkButton(say("device_page", lang), "mdi:chip", `/config/devices/device/${root}`) }];
  }
  if (card.type === "credit-link") {
    // Only where the author's cards can be drawn: an inverter in the family.
    if (!resolve(card.needs, family, everywhere)?.anchor) return [];
    return [{
      anchor: false,
      config: {
        ...linkButton(say("flow_credit", lang), "mdi:heart-outline", ""),
        tap_action: { action: "url", url_path: "https://cards.flixlix.com" },
      },
    }];
  }
  if (card.type === "integration-link") {
    const label = [say("integration_page", lang), ctx.version].filter(Boolean).join(" ");
    return [{
      anchor: false,
      config: linkButton(label, "mdi:puzzle", `/config/integrations/integration/${DOMAIN}`),
    }];
  }
  if (card.type === "tests") {
    const status = resolve(card.status, family, everywhere);
    if (!status?.anchor) return [];
    const step = resolve(card.step, family, everywhere);
    return [{
      anchor: true,
      config: {
        type: `custom:${TESTS_CARD}`, device_id: ctx.hass.entities[status.entity].device_id,
        status: status.entity, step: step?.entity, grid_options: { columns: "full" },
      },
    }];
  }
  if (card.type === "settings") {
    const status = resolve(card.status, family, everywhere);
    if (!status?.anchor) return [];
    const progress = resolve(card.progress, family, everywhere);
    return [{
      anchor: true,
      config: {
        type: `custom:${SETTINGS_CARD}`, device_id: ctx.hass.entities[status.entity].device_id, part: card.part,
        watch: [progress?.entity].filter(Boolean), grid_options: { columns: "full" },
      },
    }];
  }
  if (card.type === "run") {
    const found = Object.entries(card.roles).map(([role, ref]) => [role, resolve(ref, family, everywhere)]).filter(([, f]) => f);
    if (!found.some(([, f]) => f.anchor)) return [];
    const entities = Object.fromEntries(found.map(([role, f]) => [role, f.entity]));
    const anchor = found.find(([, f]) => f.anchor)[1];
    return [{
      anchor: true,
      config: {
        type: `custom:${RUN_CARD}`, part: card.part, device_id: ctx.hass.entities[anchor.entity].device_id, entities,
        grid_options: { columns: "full" },
      },
    }];
  }
  if (card.type === "interactive") {
    const anchor = resolve(card.anchor, family, everywhere);
    if (!anchor?.anchor) return [];
    return [{
      anchor: true,
      config: { type: `custom:${INTERACTIVE_CARD}`, device_id: ctx.hass.entities[anchor.entity].device_id, grid_options: { columns: "full" } },
    }];
  }
  if (card.type === "modes") {
    const found = Object.entries(card.roles).map(([role, ref]) => [role, resolve(ref, family, everywhere)?.entity]).filter(([, entity]) => entity);
    const entities = Object.fromEntries(found);
    // The battery's, or the feed-in limit's: neither is no mode at all.
    if (!["discharge_limit", "feed_in_limit"].some((role) => entities[role])) return [];
    return [{
      anchor: true,
      config: {
        type: `custom:${MODES_CARD}`, device_id: ctx.hass.entities[found[0][1]].device_id, entities,
        several: Boolean(ctx.several || ctx.member), grid_options: { columns: "full" },
      },
    }];
  }
  if (card.type === "site") {
    const of = (refs, within) => Object.fromEntries(
      Object.entries(refs).map(([role, ref]) => [role, resolve(ref, within, everywhere)?.entity]).filter(([, entity]) => entity),
    );
    return [{
      anchor: true,
      config: {
        type: `custom:${SITE_CARD}`, kind: card.kind, entities: of(card.roles, family),
        members: ctx.members.map((member) => ({ name: ctx.deviceName(member.root), role: member.role, device_id: member.root, entities: of(card.each, member.family) })),
        others: ctx.others.map(({ name, power, daily_energy, device, negated }) => {
          // Its one sensor is what it makes of its panels, as the Site counts it.
          const entities = card.kind === "power" ? { solar: power, output: power } : daily_energy ? { solar: daily_energy } : {};
          return { name, device_id: device ?? undefined, entities, ...(negated ? { negated } : {}) };
        }),
        grid_options: { columns: "full" },
      },
    }];
  }
  if (card.type === "flow" || card.type === "energy-flow") {
    const found = Object.entries(card.roles).map(([role, ref]) => [role, resolve(ref, family, everywhere)]).filter(([, f]) => f);
    if (!found.some(([, f]) => f.anchor)) return [];
    const entities = Object.fromEntries(found.map(([role, f]) => [role, f.entity]));
    return [{
      anchor: true,
      config: {
        type: `custom:${FLOW_CARD}`, kind: card.type === "energy-flow" ? "energy" : "power", entities,
        style: ctx.options.power_flow, grid_options: { columns: "full" },
      },
    }];
  }
  const grid = card.columns ? { grid_options: { columns: card.columns } } : {};
  if (card.type === "history") {
    const bars = card.entities.map((item) => ({ item, found: resolve(item.entity, family, everywhere) })).filter(({ found }) => found?.anchor);
    if (!bars.length) return [];
    return [{
      anchor: true,
      config: {
        type: `custom:${HISTORY_CARD}`, period: card.period, ...grid,
        bars: bars.map(({ item, found }) => ({ entity: found.entity, label: item.label, name: text(item.name, lang), color: item.color })),
      },
    }];
  }
  if (card.entity && card.each && ctx.members) {
    // One card for each inverter that has the sensor, opening its own view.
    return ctx.members.flatMap((member, index) => buildCard({
      ...card, each: false, name: `${text(card.name, lang)} ${member.name}`, color: index ? EACH_COLORS[(index - 1) % EACH_COLORS.length] : card.color,
    }, { ...ctx, family: member.family, paths: member.paths ?? ctx.paths }).filter(({ anchor }) => anchor));
  }
  if (card.entity) {
    const found = resolve(card.entity, family, everywhere);
    if (!found) return [];
    const config = { type: card.type, entity: found.entity, name: card.name ? text(card.name, lang) : { type: "entity" }, ...grid };
    for (const key of ["color", "icon", "features", "vertical", "hide_state"]) if (key in card) config[key] = card[key];
    if (card.below) config.features_position = "bottom";
    if (card.view && ctx.paths[card.view]) config.tap_action = navigate(ctx.paths[card.view]);
    // A setting shown for reading: its dialog could change it past the lock.
    if (card.more_info === false) {
      const action = ctx.paths.controls ? navigate(ctx.paths.controls) : { action: "none" };
      Object.assign(config, { tap_action: action, icon_tap_action: action, hold_action: { action: "none" } });
    }
    return [{ anchor: found.anchor, config }];
  }
  const seen = new Set();
  const rows = card.entities
    .filter((item) => belongs(item, ctx))
    .flatMap((item) => (item.each && ctx.members ? ctx.members : [null]).map((member, index) => ({
      item: member ? { ...item, name: `${text(item.name, lang)} ${member.name}`, color: index ? EACH_COLORS[(index - 1) % EACH_COLORS.length] : item.color } : item,
      found: resolve(item.entity ?? item, member?.family ?? family, everywhere),
      // A row of one inverter opens that inverter's view.
      paths: member?.paths ?? ctx.paths,
    })))
    .filter(({ found }) => found && !seen.has(found.entity) && seen.add(found.entity));
  if (!rows.some(({ found }) => found.anchor)) return [];
  const config = {
    type: card.type,
    entities: rows.map(({ item, found, paths }) => ({
      entity: found.entity,
      name: typeof item.name === "string" ? item.name : item.name ? text(item.name, lang) : { type: "entity" },
      ...(item.color ? { color: item.color } : {}),
      ...(item.view && paths[item.view] ? { tap_action: navigate(paths[item.view]) } : {}),
    })),
    ...grid,
  };
  for (const key of PASSED_ON) if (key in card) config[key] = card[key];
  if (card.type === "entities") {
    config.show_header_toggle = false;
    // A small heading above the list, instead of the card's own large title.
    if (card.title) {
      const heading = { type: "heading", heading: text(card.title, lang), heading_style: "subtitle" };
      return [{ anchor: true, config: heading }, { anchor: true, config }];
    }
  } else if (card.title) config.title = text(card.title, lang);
  return [{ anchor: true, config }];
};

// Inside the lock the section's grid is gone, so the tiles are stacked, each
// with its input beside the name.
const lockCard = (cards, options, group) => ({
  type: `custom:${LOCK_CARD}`,
  group,
  hold_seconds: options.hold_seconds,
  unlock_seconds: options.unlock_seconds,
  grid_options: { columns: "full" },
  card: {
    type: "vertical-stack",
    cards: cards.map((card) => (card.type === "tile" ? { features_position: "inline", ...card } : card)),
  },
});

// The cards of a section, or of one group of it, and whether they show
// something of this family; null where they name entities and found none.
const buildCards = (layoutCards, ctx, locked, lent = false) => {
  const built = layoutCards.filter((card) => belongs(card, ctx)).flatMap(expand).flatMap((card) => buildCard(card, ctx));
  const anchor = built.some((card) => card.anchor);
  // Cards without any entity (the energy flow) stay, but do not make a view.
  if (lent && !built.length) return null;
  if (!anchor && !lent && layoutCards.some((card) => card.entity || card.entities || (card.roles && card.type !== "energy") || card.status)) return null;
  let cards = built.map((card) => card.config);
  if (locked && ctx.options.controls !== "admin") cards = [lockCard(cards, ctx.options, ctx.part ? `${ctx.view}-${ctx.part}` : ctx.view)];
  else if (locked) {
    cards = cards.map((card) =>
      card.type === "tile" ? { features_position: "inline", ...card, grid_options: { columns: "full" } } : card);
  }
  return { cards, anchor };
};

const buildSection = (section, ctx, locked) => {
  // Controls in a view everyone sees: for administrators, locked, and of the
  // inverter's where the view is the wallbox's, so they do not make the view.
  if (section.control && (ctx.options.controls === "hidden" || !ctx.hass.user?.is_admin)) return null;
  if (!belongs(section, ctx)) return null;
  let cards;
  let anchor;
  if (section.groups) {
    // Side by side where there is room, one column each.
    cards = section.groups.flatMap((group) => {
      const built = buildCards(group.cards, ctx, locked || Boolean(group.locked));
      if (!built) return [];
      const title = { type: "heading", heading: text(group.heading, ctx.lang), heading_style: "subtitle" };
      return [{ type: "vertical-stack", grid_options: { columns: 12 }, cards: [title, ...built.cards] }];
    });
    anchor = cards.length > 0;
    if (!anchor) return null;
  } else {
    const built = buildCards(section.cards, ctx, locked || Boolean(section.control), Boolean(section.control));
    if (!built) return null;
    ({ cards, anchor } = built);
  }
  const heading = { type: "heading", heading: text(section.heading, ctx.lang), heading_style: "title", icon: section.icon };
  if (section.view && ctx.paths[section.view]) heading.tap_action = navigate(ctx.paths[section.view]);
  const grid = { type: "grid", cards: [heading, ...cards] };
  if (section.column_span) grid.column_span = section.column_span; // "fill" is settled by buildView
  // For a copy taken over, which everyone then loads as it was saved.
  if (section.control && ctx.admins) grid.visibility = [{ condition: "user", users: ctx.admins.map(({ user }) => user) }];
  return { grid, anchor };
};

const buildBadge = (badge, ctx) => {
  if (badge.each && ctx.members) {
    return ctx.members.flatMap((member) => buildBadge(
      { ...badge, each: false, label: badge.only ? `${text(badge.name, ctx.lang)} ${member.name}` : member.name },
      { ...ctx, family: member.family, paths: member.paths },
    ));
  }
  const found = resolve(badge.entity, ctx.family, ctx.everywhere);
  if (!found) return [];
  const config = {
    type: "entity", entity: found.entity, name: badge.label ?? text(badge.name, ctx.lang), show_name: true, show_state: !badge.only, show_icon: true,
  };
  for (const key of ["icon", "color"]) if (key in badge) config[key] = badge[key];
  if (badge.only) config.visibility = [{ condition: "state", entity: found.entity, state: badge.only }];
  if (badge.view && ctx.paths[badge.view]) config.tap_action = navigate(ctx.paths[badge.view]);
  return [config];
};

const buildView = (view, ctx) => {
  const locked = Boolean(view.locked);
  const here = { ...ctx, view: view.id };
  const sections = view.sections.map((section) => buildSection(section, here, locked)).filter(Boolean);
  if (!sections.some((section) => section.anchor)) return null;
  // A "fill" section takes what its row has left beside the ones before it.
  let column = 0;
  for (const { grid } of sections) {
    if (grid.column_span === "fill") grid.column_span = MAX_COLUMNS - (column % MAX_COLUMNS);
    column += grid.column_span ?? 1;
  }
  return {
    title: text(view.title, ctx.lang),
    path: view.id,
    icon: view.icon,
    type: "sections",
    max_columns: MAX_COLUMNS,
    badges: (view.badges ?? []).flatMap((badge) => buildBadge(badge, ctx)),
    sections: sections.map((section) => section.grid),
    ...(view.admin && ctx.admins ? { visible: ctx.admins } : {}),
  };
};

// Who may see the controls. The strategy runs in the viewer's browser, so a
// plain user simply does not get the view; the user list is for a dashboard
// an administrator takes over, which everyone then loads as it was saved.
const adminVisibility = async (hass) => {
  try {
    const users = await hass.callWS({ type: "config/auth/list" });
    const admins = users.filter(
      (user) => user.is_active && !user.system_generated && user.group_ids?.includes("system-admin"),
    );
    return admins.length ? admins.map((user) => ({ user: user.id })) : null;
  } catch (err) {
    console.warn("sungrow-modbus: could not list the administrators", err);
    return null;
  }
};

// Whether the Energy dashboard has any source, which its cards need.
const energyIsSetUp = async (hass) => {
  if (!hass.config.components.includes("energy")) return false;
  try {
    return Boolean((await hass.callWS({ type: "energy/get_prefs" })).energy_sources?.length);
  } catch {
    // Home Assistant answers an error while nothing is set up.
    return false;
  }
};

// A wallbox entry beside inverters: which families are wallboxes of their own,
// which inverter they are the guests of -- the only one, or none, since nothing
// says which of several a wallbox belongs to -- and that inverter's family with
// the first wallbox's entities lent to it. An iHomeManager and a microinverter are
// guests too: a tab of its own each, and its diagnosis beside the inverter's.
const guests = (layout, roots, context, families) => {
  const fills = (id, root) => Boolean(buildView(layout.views.find((view) => view.id === id), context(root, {})));
  const inverters = roots.filter((root) => fills("inverter", root));
  const wallboxes = roots.filter((root) => !inverters.includes(root) && fills("wallbox", root));
  const managers = roots.filter((root) => !inverters.includes(root) && fills("manager", root));
  const micros = roots.filter((root) => !inverters.includes(root) && fills("micro", root));
  const host = inverters.length === 1 ? inverters[0] : null;
  const lent = new Map(host ? families.get(host) : []);
  // A wallbox whose entities the inverter already shows keeps its own controls.
  const merged = new Set();
  for (const root of host ? wallboxes : []) {
    const own = [...families.get(root)].filter(([ref]) => ref.split(".")[1].startsWith("wallbox_"));
    if (own.some(([ref]) => lent.has(ref))) continue;
    for (const [ref, ids] of own) lent.set(ref, ids);
    merged.add(root);
  }
  return { inverters, wallboxes, managers, micros, host, lent, merged };
};

// The sections of several devices under each other, each named by its device.
const joinViews = (parts, names) => ({
  ...parts[0],
  sections: parts.flatMap((part, index) => part.sections.map((section) => {
    const [heading, ...cards] = section.cards;
    return { ...section, cards: [{ ...heading, heading: `${heading.heading} · ${names[index]}` }, ...cards] };
  })),
});

// The installed integration's version, for the Diagnosis view's integration
// button. Home Assistant's own manifest lookup, so a development build shows
// the version it carries; a failed ask shows the button without one.
const integrationVersion = async (hass) => {
  try {
    return (await hass.callWS({ type: "manifest/get", integration: DOMAIN })).version;
  } catch (error) {
    console.warn("Sungrow Modbus: could not read the integration's version", error);
    return undefined;
  }
};

// The views of one inverter, beside each other. A wallbox entry beside it lends
// it its entities; what they do not cover has a tab with the device's name.
const flatViews = ({ views, roots, context, house, host, lent, merged, wallboxes, managers, micros, dashboard }) => {
  const familyFor = (view, root) => (root === host && ["home", "controls"].includes(view.id) ? lent : house.families.get(root));
  const viewOf = (view, root, paths) => buildView(view, context(root, paths, familyFor(view, root)));
  // What a wallbox entry gives to the inverter's view instead of a tab of its own.
  const isGuest = (view, root) =>
    host && wallboxes.includes(root) && (view.id === "home" || (view.id === "controls" && merged.has(root)));

  // Which views each family fills, first, so that a tap can name another
  // view by its path; a wallbox entry of its own lends its view to the rest.
  const plan = [];
  for (const view of views) {
    let filled = roots.filter((root) => !isGuest(view, root) && viewOf(view, root, {}));
    let joined = [];
    if (view.id === "diagnosis" && filled.includes(host)) {
      joined = filled.filter((root) => [wallboxes, managers, micros].some((guest) => guest.includes(root)));
      filled = filled.filter((root) => !joined.includes(root));
    }
    for (const [index, root] of filled.entries()) {
      plan.push({ view, root, joined: root === host ? joined : [], many: filled.length > 1, path: filled.length > 1 ? `${view.id}-${index + 1}` : view.id });
    }
  }
  return plan.map(({ view, root, joined, many, path }) => {
    const paths = {};
    for (const other of plan) {
      if (other.root === root || !other.many) paths[other.view.id] = `/${dashboard}/${other.path}`;
    }
    let result = viewOf(view, root, paths);
    if (joined.length) {
      const guest = joined.map((other) => buildView(view, context(other, paths)));
      result = joinViews([result, ...guest], [root, ...joined].map(house.deviceName));
    }
    // The name beside the icon: two tabs with one icon say nothing apart.
    return { ...result, path, ...(many ? { title: `${result.title} · ${house.deviceName(root)}`, show_icon_and_title: true } : {}) };
  });
};

// A tab for the Site and for each inverter and wallbox, and what there is of
// each in a second row below it (tabs.js). Home Assistant has one row only, so
// each entry of the second is a view of its own, left out of the first.
const groupedViews = ({ views, roots, context, house, host, lent, wallboxes, managers, micros, clusters, dashboard, lang }) => {
  const groups = [];
  const add = (group) => groups.push({ paths: {}, ...group });
  const own = (root, extra = {}) => (paths, part) => ({ ...context(root, paths), part, ...extra });
  for (const root of roots) {
    const cluster = clusters.get(root);
    if (!cluster) {
      const wallbox = wallboxes.includes(root);
      const manager = managers.includes(root);
      const micro = micros.includes(root);
      // Its part of Home is on the Site's, where there is one.
      const shown = views.filter((view) => !(wallbox || manager || micro) || view.id !== "home");
      const icon = wallbox ? "mdi:ev-station" : manager ? "mdi:home-lightning-bolt-outline" : micro ? "mdi:solar-panel" : "mdi:solar-power-variant";
      add({ root, wallbox, title: house.deviceName(root), icon, views: shown, ctx: own(root) });
      continue;
    }
    const { members, others, whole } = cluster;
    // A wallbox lent to the master is added; what the Site has of its own,
    // its sums and its diagnosis, stays the Site's and not the master's.
    const family = root === host ? new Map([...lent, ...whole]) : whole;
    add({
      site: members, title: say("site", lang), icon: "mdi:sitemap", views: views.filter(({ id }) => HOUSE_VIEWS.includes(id)),
      ctx: (paths) => ({ ...context(root, paths, family), members, others, deviceName: house.deviceName }),
    });
    // The inverter itself first: its own Home would show a house it does not have.
    const order = [...views.filter(({ id }) => id === "inverter"), ...views.filter(({ id }) => !["home", "inverter"].includes(id))];
    for (const member of members) {
      const name = house.deviceName(member.root);
      const known = name.toLowerCase().includes(member.name.toLowerCase());
      add({
        root: member.root, title: known ? name : `${name} · ${member.name}`, icon: "mdi:solar-power-variant",
        views: order, paths: member.paths, ctx: own(member.root, { member: true }),
      });
    }
  }
  const sites = groups.filter((group) => group.site);
  groups.forEach((group, index) => {
    group.path = !group.site ? `device-${index + 1 - sites.length}` : sites.length > 1 ? `site-${sites.indexOf(group) + 1}` : "site";
    group.views = group.views.filter((view) => buildView(view, group.ctx({}, index)));
    for (const { id } of group.views) group.paths[id] = `/${dashboard}/${group.path}#${id}`;
  });
  // What a group has no view of opens in the one that has: the Site's battery
  // is an inverter's, and the only wallbox everyone's.
  const chargers = groups.filter((group) => group.paths.wallbox);
  for (const group of groups) {
    const near = (group.site ?? []).map(({ paths }) => paths);
    if (chargers.length === 1 && !group.wallbox) near.push({ wallbox: chargers[0].paths.wallbox });
    for (const paths of near) for (const [id, path] of Object.entries(paths)) group.paths[id] ??= path;
  }
  return groups.filter((group) => group.views.length).flatMap((group) => {
    const pages = group.views.map((view) => {
      const page = buildView(view, group.ctx(group.paths, groups.indexOf(group)));
      return { ...page, path: `${group.path}-${view.id}`, title: `${group.title} · ${page.title}`, subview: true, back_path: group.paths[view.id] };
    });
    const tabs = group.views.map((view, index) => ({ id: view.id, view: pages[index].path, title: text(view.title, lang), icon: view.icon }));
    return [{ type: `custom:${TABS_VIEW}`, title: group.title, path: group.path, icon: group.icon, show_icon_and_title: true, tabs }, ...pages];
  });
};

const messageView = (content) => ({
  views: [{ title: "Sungrow", path: "sungrow", type: "sections",
    sections: [{ type: "grid", cards: [{ type: "markdown", content }] }] }],
});

class SungrowModbusDashboardStrategy extends HTMLElement {
  static registryDependencies = ["entities", "devices"];

  static async generate(config, hass) {
    const lang = language(hass);
    const options = {
      controls: ["hold", "admin", "hidden"].includes(config.controls) ? config.controls : "hold",
      hold_seconds: Number(config.hold_seconds) > 0 ? Number(config.hold_seconds) : 1.5,
      unlock_seconds: Number(config.unlock_seconds) > 0 ? Number(config.unlock_seconds) : 60,
      power_flow: config.power_flow === "tiles" ? "tiles" : "auto",
    };
    const asked = Array.isArray(config.views) ? config.views.map((id) => RENAMED[id] ?? id) : VIEW_ORDER;
    const wanted = asked.filter(
      (id) => VIEW_ORDER.includes(id) && !(id === "controls" && options.controls === "hidden"),
    );
    const layout = await loadLayout();
    if (layout.module > BUILDS) return messageView(say("update_reload", lang));
    const views = wanted
      .map((id) => layout.views.find((view) => view.id === id))
      .filter((view) => view && (!view.admin || hass.user?.is_admin));
    const house = indexHouse(hass);
    // `device_id` pins one family: the inverter's, or the one a named battery
    // or wallbox belongs to.
    const pinned = config.device_id ? house.rootOf(config.device_id) : null;
    const { clusters: answered, unanswered } = await askClusters(hass);
    const clusters = new Map();
    // A site device is part of its master's views and has none of its own.
    const within = new Set(house.roots.filter((root) => house.families.get(root).has("sensor.site_inverters_counted")));
    for (const answer of pinned ? [] : answered) {
      if (!house.families.has(answer.master)) continue;
      const cluster = buildCluster(answer, house, lang);
      if (cluster.members.length + cluster.others.length < 2) continue;
      clusters.set(answer.master, cluster);
      for (const { root } of cluster.members.slice(1)) within.add(root);
    }
    const roots = house.roots.filter((root) => (pinned ? root === pinned : !within.has(root)));
    const admins = views.some((view) => view.admin || view.sections.some((section) => section.control)) ? await adminVisibility(hass) : null;

    const energy = wanted.includes("energy") && (await energyIsSetUp(hass));
    const version = views.some((view) => view.id === "diagnosis") ? await integrationVersion(hass) : undefined;
    let several = false;
    const context = (root, paths, family = house.families.get(root)) => ({
      family, everywhere: house.everywhere, hass, lang, root, options, admins, energy, paths, several, version,
    });

    const { inverters, wallboxes, managers, micros, host, lent, merged } = guests(layout, roots, context, house.families);
    several = inverters.length > 1;
    // Inverters first, so that a wallbox never takes the first tab.
    roots.sort((a, b) => inverters.includes(b) - inverters.includes(a));
    const dashboard = location.pathname.split("/")[1];
    // One inverter with what hangs off it has one row of tabs; anything more has
    // a tab for each, and a second row below.
    const flat = roots.length < 2 || (inverters.length === 1 && !clusters.size);
    const built = flat && !clusters.size
      ? flatViews({ views, roots, context, house, host, lent, merged, wallboxes, managers, micros, dashboard })
      : groupedViews({ views, roots, context, house, host, lent, wallboxes, managers, micros, clusters, dashboard, lang });
    if (!built.length) {
      return messageView(say("empty", lang));
    }
    const first = built.find((view) => view.sections);
    const { type: _type, ...chosen } = config;
    if (unanswered && !pinned && hass.user?.is_admin) {
      first.sections[0].cards.splice(1, 0, {
        type: "markdown", content: say("cluster_question", lang, { link: `/config/integrations/integration/${DOMAIN}` }),
        grid_options: { columns: "full" },
      });
    }
    first.sections[0].cards.splice(1, 0, {
      type: `custom:${UPDATE_CARD}`, revision: layout.revision, options: chosen, grid_options: { columns: "full" },
    });
    return { views: [...built.filter((view) => view.tabs), ...built.filter((view) => !view.tabs)] };
  }
}

// ---------------------------------------------------------------- register

if (!customElements.get(`ll-strategy-dashboard-${STRATEGY}`)) {
  customElements.define(`ll-strategy-dashboard-${STRATEGY}`, SungrowModbusDashboardStrategy);
}

// Listed in *Add dashboard* before any card is imported: a card file that fails to
// load (a cache, a proxy, an old browser) then costs that card, said in the console
// and by Home Assistant on the dashboard, and not the dashboard's place in the list.
const lang = language(document.querySelector("home-assistant")?.hass);
window.customStrategies ??= [];
if (!window.customStrategies.some((s) => s.type === STRATEGY && s.strategyType === "dashboard")) {
  window.customStrategies.push({
    type: STRATEGY,
    strategyType: "dashboard",
    name: "Sungrow Modbus",
    description: say("strategy_description", lang),
    documentationURL: `${DOCS}/dashboard.md`,
  });
}

const load = async (file, name) => {
  try {
    return (await import(new URL(`${file}${HERE.search}`, HERE)))[name];
  } catch (error) {
    console.error(`Sungrow Modbus: ${file} did not load`, error);
    return undefined;
  }
};

const SungrowModbusLockCard = await load("lock.js", "SungrowModbusLockCard");
const SungrowModbusFlowCard = await load("flow.js", "SungrowModbusFlowCard");
const SungrowModbusTestsCard = await load("tests.js", "SungrowModbusTestsCard");
const SungrowModbusUpdateCard = await load("update.js", "SungrowModbusUpdateCard");

// For the card picker: the flow of the first family that has one.
if (SungrowModbusFlowCard) SungrowModbusFlowCard.getStubConfig = async (hass) => {
  const layout = await loadLayout();
  const house = indexHouse(hass);
  const flow = layout.views.flatMap((view) => view.sections).flatMap((section) => section.cards ?? []).find((card) => card.type === "flow");
  for (const root of house.roots) {
    const ctx = { family: house.families.get(root), everywhere: house.everywhere, lang: language(hass), root, options: {}, paths: {} };
    const [card] = buildCard(flow, ctx);
    if (card) return { entities: card.config.entities };
  }
  return { entities: {} };
};

const SungrowModbusRunCard = await load("run.js", "SungrowModbusRunCard");
const SungrowModbusInteractiveCard = await load("interactive.js", "SungrowModbusInteractiveCard");
const SungrowModbusEnergySetupCard = await load("energy-setup.js", "SungrowModbusEnergySetupCard");
const SungrowModbusHistoryCard = await load("history.js", "SungrowModbusHistoryCard");
const SungrowModbusSiteCard = await load("site.js", "SungrowModbusSiteCard");
const SungrowModbusModesCard = await load("modes.js", "SungrowModbusModesCard");
const SungrowModbusTabsView = await load("tabs.js", "SungrowModbusTabsView");
const SungrowModbusSettingsCard = await load("settings.js", "SungrowModbusSettingsCard");

const CARDS = [
  [LOCK_CARD, SungrowModbusLockCard, "lock"],
  [FLOW_CARD, SungrowModbusFlowCard, "flow"],
];
// Parts of the dashboard, of no use in the card picker.
for (const [tag, element] of [
  [TESTS_CARD, SungrowModbusTestsCard], [UPDATE_CARD, SungrowModbusUpdateCard], [SETTINGS_CARD, SungrowModbusSettingsCard],
  [RUN_CARD, SungrowModbusRunCard], [INTERACTIVE_CARD, SungrowModbusInteractiveCard], [ENERGY_SETUP_CARD, SungrowModbusEnergySetupCard],
  [HISTORY_CARD, SungrowModbusHistoryCard], [SITE_CARD, SungrowModbusSiteCard],
  [MODES_CARD, SungrowModbusModesCard],
  [TABS_VIEW, SungrowModbusTabsView],
]) {
  if (element && !customElements.get(tag)) customElements.define(tag, element);
}
window.customCards ??= [];
for (const [tag, element, key] of CARDS) {
  if (!element) continue;
  if (!customElements.get(tag)) customElements.define(tag, element);
  if (!window.customCards.some((card) => card.type === tag)) {
    window.customCards.push({ type: tag, name: say(`${key}_name`, lang), description: say(`${key}_description`, lang) });
  }
}
