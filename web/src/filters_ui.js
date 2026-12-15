/**
 * The filter bar: one chip per kind of filter, each opening a small glass
 * popover (a bottom sheet on phones). Chosen filters show in the chip label
 * with a button that removes them. The matching itself is in filters.js and
 * the chip texts in filter_chips.js.
 */
import { CONTINENTS, continentOf } from "./continents.js";
import { FILTER_CHIPS, chipSummary, clearChip, toggleType } from "./filter_chips.js";
import {
  ONLINE, UNKNOWN, UNRANKED, countValues, countryKey, defaultFilters, foldText, publisherKey, rankValues, topicsOf,
} from "./filters.js";
import { countryName, t } from "./i18n.js";
import { MILESTONE_TYPES, isWorkshop } from "./model.js";
import { isPhone } from "./sidebar_state.js";

/**
 * Make an element with a class and text.
 *
 * Parameters
 * ----------
 * tag
 *     Tag name.
 * className
 *     Class names, or empty.
 * text
 *     Text content, or empty.
 *
 * Returns
 * -------
 * The new element.
 */
function make(tag, className = "", text = "") {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text) element.textContent = text;
  return element;
}

let idCounter = 0;

/**
 * A new id that is unique on the page.
 *
 * Parameters
 * ----------
 * prefix
 *     Start of the id.
 *
 * Returns
 * -------
 * The id.
 */
function newId(prefix) {
  idCounter += 1;
  return `${prefix}-${idCounter}`;
}

const CHEVRON = '<svg class="chev" viewBox="0 0 24 24" aria-hidden="true"><path d="M7 10l5 5 5-5" /></svg>';
const CROSS = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 8l8 8M16 8l-8 8" /></svg>';

/**
 * A titled part of a popover.
 *
 * Parameters
 * ----------
 * title
 *     Title text, or empty for none.
 *
 * Returns
 * -------
 * ``{ element, id }``: the part and the id of its title.
 */
function part(title) {
  const element = make("div", "pop-part");
  const id = newId("pp");
  if (title) {
    const heading = make("p", "pop-label", title);
    heading.id = id;
    element.append(heading);
  }
  return { element, id };
}

/**
 * A group of toggle chips.
 *
 * Parameters
 * ----------
 * options
 *     List of ``{ value, label, count }``.
 * labelledBy
 *     Id of the title of the group.
 * onToggle
 *     Called with the value that was pressed.
 *
 * Returns
 * -------
 * ``{ element, sync(selected) }``.
 */
function chipGroup(options, labelledBy, onToggle) {
  const element = make("div", "chips");
  element.setAttribute("role", "group");
  if (labelledBy) element.setAttribute("aria-labelledby", labelledBy);
  const buttons = new Map();
  for (const option of options) {
    const button = make("button", "chip");
    button.type = "button";
    button.setAttribute("aria-pressed", "false");
    button.append(make("span", "", option.label));
    if (option.count !== undefined) {
      button.append(make("span", "chip-count", String(option.count)));
      button.setAttribute("aria-label", t("filter.option_count", { name: option.label, count: option.count }));
    }
    button.addEventListener("click", () => onToggle(option.value));
    buttons.set(option.value, button);
    element.append(button);
  }
  return {
    element,
    sync(selected) {
      const chosen = new Set(selected);
      for (const [value, button] of buttons) button.setAttribute("aria-pressed", String(chosen.has(value)));
    },
  };
}

/**
 * A list of check boxes, with a search field over a long one.
 *
 * Parameters
 * ----------
 * name
 *     Name of the filter, for labels.
 * options
 *     List of ``{ value, label, count }``.
 * onChange
 *     Called with the new list of chosen values.
 *
 * Returns
 * -------
 * ``{ element, sync(selected) }``.
 */
function checkList(name, options, onChange) {
  const element = make("div", "check-list");
  const search = make("input", "field");
  search.type = "search";
  search.placeholder = t("filter.option_search", { name: name.toLowerCase() });
  search.setAttribute("aria-label", t("filter.option_search", { name }));
  const list = make("div", "check-options");
  list.setAttribute("role", "group");
  list.setAttribute("aria-label", name);
  const empty = make("p", "check-empty", t("filter.no_options"));
  empty.hidden = true;
  if (options.length > 8) element.append(search);
  element.append(list, empty);

  let selected = new Set();
  const rows = [];
  for (const option of options) {
    const row = make("label", "check-option");
    const box = make("input");
    box.type = "checkbox";
    box.value = option.value;
    box.addEventListener("change", () => {
      if (box.checked) selected.add(option.value);
      else selected.delete(option.value);
      onChange([...selected]);
    });
    row.append(box, make("span", "check-text", option.label));
    if (option.count !== undefined) row.append(make("span", "count", String(option.count)));
    list.append(row);
    rows.push({ row, box, text: foldText(`${option.label} ${option.value}`), option });
  }
  search.addEventListener("input", () => {
    const words = foldText(search.value).split(/\s+/).filter(Boolean);
    let shown = 0;
    for (const { row, text } of rows) {
      const visible = words.every((word) => text.includes(word));
      row.hidden = !visible;
      if (visible) shown += 1;
    }
    empty.hidden = shown > 0;
  });
  return {
    element,
    sync(values) {
      selected = new Set(values);
      for (const { box, option } of rows) box.checked = selected.has(option.value);
    },
  };
}

/**
 * Options for a list filter from the values present in the data.
 *
 * Parameters
 * ----------
 * counts
 *     ``Map`` from value to count.
 * labelOf
 *     Function from value to its display name.
 *
 * Returns
 * -------
 * Options sorted by name, with online and "not known" last.
 */
function optionsFrom(counts, labelOf) {
  const options = [...counts].map(([value, count]) => ({ value, label: labelOf(value), count }));
  const rank = (option) => (option.value === UNKNOWN ? 2 : option.value === ONLINE ? 1 : 0);
  return options.sort((a, b) => rank(a) - rank(b) || a.label.localeCompare(b.label));
}

/**
 * An iOS switch row.
 *
 * Parameters
 * ----------
 * label
 *     Text of the row.
 * onChange
 *     Called with the new checked state.
 *
 * Returns
 * -------
 * ``{ row, input }``.
 */
function switchRow(label, onChange) {
  const row = make("label", "switch-row");
  const input = make("input", "switch");
  input.type = "checkbox";
  input.setAttribute("role", "switch");
  input.addEventListener("change", () => onChange(input.checked));
  row.append(make("span", "", label), input);
  return { row, input };
}

/**
 * Build the filter bar.
 *
 * Parameters
 * ----------
 * bar
 *     Element that takes the chips.
 * popover
 *     Element used as the popover of every chip.
 * data
 *     Object with ``editions``, ``topics`` (list of ``{id, en}``),
 *     ``rankSources`` (list of ``{id, label}``) and ``rankings``.
 * onChange
 *     Called with a new filter state after each change.
 *
 * Returns
 * -------
 * An object with ``sync(state)``, ``close()`` and ``sourceLabel(id)``.
 */
export function createFilterBar(bar, popover, data, onChange) {
  let state = defaultFilters(data.rankSources[0] ? data.rankSources[0].id : null);
  const update = (changes) => {
    state = { ...state, ...changes };
    syncAll();
    onChange(state);
  };
  const toggle = (key, value) => {
    const values = new Set(state[key]);
    if (values.has(value)) values.delete(value);
    else values.add(value);
    update({ [key]: [...values] });
  };

  const topicNames = new Map(data.topics.map((topic) => [topic.id, topic.en]));
  const sourceLabels = new Map(data.rankSources.map((source) => [source.id, source.label || source.id]));
  const labelOf = (key, value) => {
    if (value === UNKNOWN) return t("filter.unknown");
    if (key === "ranks") return value === UNRANKED ? t("rank.unranked") : value;
    if (key === "topics") return topicNames.get(value) || value;
    if (key === "countries") return countryName(value);
    if (key === "continents") return value === ONLINE ? t("filter.online") : t(`continent.${value}`);
    if (key === "kinds") return t(`kind.${value}`);
    if (key === "types") return t(`type.${value}`);
    return value;
  };

  // Popover bodies are built once and kept, so their controls keep focus
  // while the state changes.
  const bodies = new Map();
  const syncers = [];

  // Rank: the table, then the ranks that table uses
  {
    const body = make("div", "pop-body");
    const sourcePart = part(t("filter.rank_source"));
    const select = make("select", "field");
    select.setAttribute("aria-labelledby", sourcePart.id);
    for (const source of data.rankSources) {
      const option = make("option", "", source.label || source.id);
      option.value = source.id;
      select.append(option);
    }
    sourcePart.element.append(select);
    const ranksPart = part(t("filter.rank"));
    let chips = null;
    let chipsSource;
    const drawChips = () => {
      const values = rankValues(data.editions, state.rankSource, data.rankings);
      const next = chipGroup(values.map(({ value, count }) => ({ value, count, label: labelOf("ranks", value) })),
        ranksPart.id, (value) => toggle("ranks", value));
      if (chips) chips.element.replaceWith(next.element);
      else ranksPart.element.append(next.element);
      chips = next;
      chipsSource = state.rankSource;
    };
    select.addEventListener("change", () => {
      // Keep only the ranks that the new table has.
      const known = new Set(rankValues(data.editions, select.value, data.rankings).map((item) => item.value));
      update({ rankSource: select.value, ranks: state.ranks.filter((rank) => known.has(rank)) });
    });
    if (data.rankSources.length) body.append(sourcePart.element);
    body.append(ranksPart.element);
    bodies.set("rank", body);
    syncers.push(() => {
      if (state.rankSource && [...select.options].some((option) => option.value === state.rankSource)) select.value = state.rankSource;
      if (!chips || chipsSource !== state.rankSource) drawChips();
      chips.sync(state.ranks);
    });
  }

  // Topic
  {
    const body = make("div", "pop-body");
    const list = checkList(t("filter.topic"), optionsFrom(countValues(data.editions, topicsOf), (value) => labelOf("topics", value)),
      (values) => update({ topics: values }));
    body.append(list.element);
    bodies.set("topic", body);
    syncers.push(() => list.sync(state.topics));
  }

  // Place: continents, then countries
  {
    const body = make("div", "pop-body");
    const continentCounts = countValues(data.editions, (edition) => {
      const country = countryKey(edition);
      return country === UNKNOWN || country === ONLINE ? country : continentOf(country) || UNKNOWN;
    });
    const continentPart = part(t("filter.continent"));
    const continents = chipGroup([...CONTINENTS, ONLINE, UNKNOWN]
      .filter((code) => continentCounts.has(code))
      .map((code) => ({ value: code, label: labelOf("continents", code), count: continentCounts.get(code) })),
    continentPart.id, (value) => toggle("continents", value));
    continentPart.element.append(continents.element);
    const countryPart = part(t("filter.country"));
    const countries = checkList(t("filter.country"), optionsFrom(countValues(data.editions, countryKey), countryName),
      (values) => update({ countries: values }));
    countryPart.element.append(countries.element);
    body.append(continentPart.element, countryPart.element);
    bodies.set("place", body);
    syncers.push(() => {
      continents.sync(state.continents);
      countries.sync(state.countries);
    });
  }

  // Kind and publisher
  {
    const body = make("div", "pop-body");
    const kindPart = part(t("filter.kind"));
    const kindCounts = countValues(data.editions, (edition) => (isWorkshop(edition) ? "workshop" : "conference"));
    const kinds = chipGroup(["conference", "workshop"].map((value) => ({ value, label: labelOf("kinds", value), count: kindCounts.get(value) || 0 })),
      kindPart.id, (value) => toggle("kinds", value));
    kindPart.element.append(kinds.element);
    const publisherPart = part(t("filter.publisher"));
    const publishers = checkList(t("filter.publisher"),
      optionsFrom(countValues(data.editions, publisherKey), (value) => labelOf("publishers", value)),
      (values) => update({ publishers: values }));
    publisherPart.element.append(publishers.element);
    body.append(kindPart.element, publisherPart.element);
    bodies.set("kind", body);
    syncers.push(() => {
      kinds.sync(state.kinds);
      publishers.sync(state.publishers);
    });
  }

  // Status and deadline period
  {
    const body = make("div", "pop-body");
    const switches = part("");
    const open = switchRow(t("filter.open"), (value) => update({ open: value }));
    const extended = switchRow(t("filter.extended"), (value) => update({ extended: value }));
    const flagged = switchRow(t("filter.hide_flagged"), (value) => update({ hideFlagged: value }));
    switches.element.append(open.row, extended.row, flagged.row);
    const periodPart = part(t("filter.period"));
    const row = make("div", "field-row");
    row.setAttribute("role", "group");
    row.setAttribute("aria-labelledby", periodPart.id);
    const dateField = (key, label) => {
      const wrap = make("label", "", label);
      const input = make("input", "field");
      input.type = "date";
      input.addEventListener("change", () => update({ [key]: input.value }));
      wrap.append(input);
      row.append(wrap);
      return input;
    };
    const from = dateField("from", t("filter.from"));
    const to = dateField("to", t("filter.to"));
    periodPart.element.append(row);
    body.append(switches.element, periodPart.element);
    bodies.set("status", body);
    syncers.push(() => {
      open.input.checked = state.open;
      extended.input.checked = state.extended;
      flagged.input.checked = state.hideFlagged;
      from.value = state.from;
      to.value = state.to;
    });
  }

  // Milestone types: the legend of the colors, and what the calendar shows
  {
    const body = make("div", "pop-body");
    const legend = part(t("filter.types"));
    const list = make("div", "legend-list");
    list.setAttribute("role", "group");
    list.setAttribute("aria-labelledby", legend.id);
    const boxes = new Map();
    for (const type of MILESTONE_TYPES) {
      const row = make("label", "legend-row");
      row.style.setProperty("--ev", `var(--c-${type})`);
      const box = make("input", "legend-box");
      box.type = "checkbox";
      box.addEventListener("change", () => update({ types: toggleType(state.types, MILESTONE_TYPES, type, box.checked) }));
      const swatch = make("span", type === "conference" ? "legend-swatch bar" : "legend-swatch");
      swatch.setAttribute("aria-hidden", "true");
      row.append(box, swatch, make("span", "", t(`type.${type}`)));
      boxes.set(type, box);
      list.append(row);
    }
    legend.element.append(list, make("p", "pop-note", t("filter.types_note")));
    body.append(legend.element);
    bodies.set("types", body);
    syncers.push(() => {
      const shown = new Set(state.types.length ? state.types : MILESTONE_TYPES);
      for (const [type, box] of boxes) box.checked = shown.has(type);
    });
  }

  // The chips
  bar.replaceChildren();
  const list = make("div", "fchips");
  list.setAttribute("role", "group");
  list.setAttribute("aria-label", t("filter.title"));
  const queryChip = make("span", "fchip fchip-query active");
  const queryText = make("span", "fchip-text");
  const queryRemove = make("button", "fchip-remove");
  queryRemove.type = "button";
  queryRemove.innerHTML = CROSS;
  queryRemove.addEventListener("click", () => update({ q: "" }));
  queryChip.append(queryText, queryRemove);
  list.append(queryChip);

  const chips = new Map();
  for (const { id } of FILTER_CHIPS) {
    const wrap = make("span", "fchip");
    const main = make("button", "fchip-main");
    main.type = "button";
    main.setAttribute("aria-haspopup", "dialog");
    main.setAttribute("aria-expanded", "false");
    main.setAttribute("aria-controls", popover.id);
    main.dataset.chip = id;
    const text = make("span", "fchip-text");
    main.append(text);
    main.insertAdjacentHTML("beforeend", CHEVRON);
    main.addEventListener("click", () => (openId === id ? close() : openChip(id)));
    const remove = make("button", "fchip-remove");
    remove.type = "button";
    remove.innerHTML = CROSS;
    remove.setAttribute("aria-label", t("filter.remove", { name: t(`chip.${id}`) }));
    remove.addEventListener("click", () => {
      update(clearChip(id, state));
      main.focus();
    });
    wrap.append(main, remove);
    chips.set(id, { wrap, main, text, remove });
    list.append(wrap);
  }
  bar.prepend(list);

  // The popover
  const head = make("div", "pop-head");
  const title = make("h2", "pop-title");
  title.id = newId("pop-title");
  const done = make("button", "btn plain pop-done", t("filter.done"));
  done.type = "button";
  done.addEventListener("click", () => close());
  head.append(title, done);
  popover.setAttribute("role", "dialog");
  popover.setAttribute("aria-labelledby", title.id);
  const scrim = make("div", "pop-scrim");
  scrim.hidden = true;
  popover.before(scrim);
  scrim.addEventListener("click", () => close());
  let openId = "";

  function place() {
    if (!openId) return;
    const sheet = isPhone(window.innerWidth);
    popover.classList.toggle("sheet", sheet);
    scrim.hidden = !sheet;
    if (sheet) {
      popover.style.left = "";
      popover.style.top = "";
      return;
    }
    const anchor = chips.get(openId).wrap.getBoundingClientRect();
    const width = popover.offsetWidth;
    const left = Math.max(8, Math.min(anchor.left, window.innerWidth - width - 8));
    popover.style.left = `${Math.round(left)}px`;
    popover.style.top = `${Math.round(anchor.bottom + 8)}px`;
  }

  function openChip(id) {
    if (openId) chips.get(openId).main.setAttribute("aria-expanded", "false");
    openId = id;
    title.textContent = t(`chip.${id}`);
    popover.replaceChildren(head, bodies.get(id));
    popover.hidden = false;
    chips.get(id).main.setAttribute("aria-expanded", "true");
    place();
    const first = bodies.get(id).querySelector("input, select, button");
    (first || done).focus();
  }

  function close(returnFocus = true) {
    if (!openId) return;
    const chip = chips.get(openId);
    openId = "";
    popover.hidden = true;
    scrim.hidden = true;
    chip.main.setAttribute("aria-expanded", "false");
    if (returnFocus) chip.main.focus();
  }

  popover.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      event.stopPropagation();
      close();
    }
  });
  document.addEventListener("pointerdown", (event) => {
    if (!openId || popover.contains(event.target) || event.target === scrim) return;
    if (chips.get(openId).wrap.contains(event.target)) return;
    close(false);
  });
  window.addEventListener("resize", place);

  function syncAll() {
    for (const sync of syncers) sync();
    const query = state.q.trim();
    queryChip.hidden = !query;
    queryText.textContent = t("filter.query_chip", { query });
    queryRemove.setAttribute("aria-label", t("filter.remove_query", { query }));
    for (const [id, chip] of chips) {
      const summary = chipSummary(id, state, labelOf);
      chip.text.textContent = summary.label;
      chip.wrap.classList.toggle("active", summary.active);
      chip.remove.hidden = !summary.active;
    }
    if (openId) place();
  }

  syncAll();
  return {
    sync(next) {
      state = { ...next };
      syncAll();
    },
    close,
    sourceLabel: (id) => sourceLabels.get(id) || id,
  };
}
