/**
 * The filter panel. It builds its controls once from the data, keeps them in
 * step with a filter state, and reports every change. The matching itself is
 * in filters.js.
 */
import { CONTINENTS, continentOf } from "./continents.js";
import {
  ONLINE, RANK_LEVELS, UNKNOWN, UNRANKED, countValues, countryKey, defaultFilters, foldText, publisherKey, topicsOf,
} from "./filters.js";
import { countryName, t } from "./i18n.js";
import { MILESTONE_TYPES } from "./model.js";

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

/**
 * A group of toggle chips for one list filter.
 *
 * Parameters
 * ----------
 * options
 *     List of ``{value, label, color}``.
 * onToggle
 *     Called with the value that was pressed.
 *
 * Returns
 * -------
 * An object with ``element`` and ``sync(selected)``.
 */
function chipGroup(options, onToggle) {
  const element = make("div", "chips");
  const buttons = new Map();
  for (const option of options) {
    const button = make("button", "chip");
    button.type = "button";
    button.setAttribute("aria-pressed", "false");
    if (option.color) {
      const dot = make("span", "dot");
      dot.style.setProperty("--dot", option.color);
      dot.setAttribute("aria-hidden", "true");
      button.append(dot);
    }
    button.append(document.createTextNode(option.label));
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
 * A searchable multi select, opened in place under its button.
 *
 * Parameters
 * ----------
 * name
 *     Name of the filter, for labels.
 * options
 *     List of ``{value, label, count}``.
 * onChange
 *     Called with the new list of selected values.
 *
 * Returns
 * -------
 * An object with ``element``, ``button``, ``summaryId`` and
 * ``sync(selected)``.
 */
function multiSelect(name, options, onChange) {
  const element = make("div", "multi");
  const panelId = newId("multi");
  const button = make("button", "btn multi-button");
  button.type = "button";
  button.setAttribute("aria-expanded", "false");
  button.setAttribute("aria-controls", panelId);
  const summary = make("span", "", t("filter.any"));
  summary.id = newId("ms");
  button.append(summary);
  button.insertAdjacentHTML("beforeend", '<svg class="chev" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6" /></svg>');
  const panel = make("div", "multi-panel");
  panel.id = panelId;
  panel.hidden = true;
  const search = make("input", "field");
  search.type = "search";
  search.placeholder = t("filter.option_search", { name: name.toLowerCase() });
  search.setAttribute("aria-label", t("filter.option_search", { name }));
  const list = make("div", "multi-options");
  list.setAttribute("role", "group");
  list.setAttribute("aria-label", name);
  const empty = make("div", "multi-empty", t("filter.no_options"));
  empty.hidden = true;
  panel.append(search, list, empty);
  element.append(button, panel);

  let selected = new Set();
  const rows = [];
  for (const option of options) {
    const row = make("label", "multi-option");
    const box = make("input");
    box.type = "checkbox";
    box.value = option.value;
    box.addEventListener("change", () => {
      if (box.checked) selected.add(option.value);
      else selected.delete(option.value);
      onChange([...selected]);
    });
    const label = make("span", "", option.label);
    row.append(box, label);
    if (option.count !== undefined) row.append(make("span", "count", String(option.count)));
    list.append(row);
    rows.push({ row, box, text: foldText(`${option.label} ${option.value}`), option });
  }

  button.addEventListener("click", () => {
    const open = panel.hidden;
    panel.hidden = !open;
    button.setAttribute("aria-expanded", String(open));
    if (open) search.focus();
  });
  panel.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      // Close only this list, not the filter drawer around it.
      event.stopPropagation();
      panel.hidden = true;
      button.setAttribute("aria-expanded", "false");
      button.focus();
    }
  });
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
    button,
    summaryId: summary.id,
    sync(values) {
      selected = new Set(values);
      for (const { box, option } of rows) box.checked = selected.has(option.value);
      const names = rows.filter(({ option }) => selected.has(option.value)).map(({ option }) => option.label);
      if (!selected.size) summary.textContent = t("filter.any");
      else if (names.length <= 2 && names.length === selected.size) summary.textContent = names.join(", ");
      else summary.textContent = t("filter.selected", { count: selected.size });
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
 * Options sorted by name, with "not known" last.
 */
function optionsFrom(counts, labelOf) {
  const options = [...counts].map(([value, count]) => ({ value, label: labelOf(value), count }));
  const rank = (option) => (option.value === UNKNOWN ? 2 : option.value === ONLINE ? 1 : 0);
  return options.sort((a, b) => rank(a) - rank(b) || a.label.localeCompare(b.label));
}

/**
 * One labelled group in the panel.
 *
 * Parameters
 * ----------
 * label
 *     Group title.
 * control
 *     Element that the title labels, or null.
 *
 * Returns
 * -------
 * An object with ``section`` (the group) and ``id`` (the id of its title).
 */
function group(label, control = null) {
  const section = make("div", "filter-group");
  const id = newId("fl");
  const title = make(control ? "label" : "span", "filter-label", label);
  title.id = id;
  if (control) {
    if (!control.id) control.id = newId("fc");
    title.htmlFor = control.id;
  }
  section.append(title);
  return { section, id };
}

/**
 * Give a set of controls the title of its group as accessible name.
 *
 * Parameters
 * ----------
 * element
 *     Element that holds the controls.
 * titleId
 *     Id of the group title.
 */
function labelGroup(element, titleId) {
  element.setAttribute("role", "group");
  element.setAttribute("aria-labelledby", titleId);
}

/**
 * Name a multi select button by its group title and what it has selected,
 * so a screen reader says "Topic, Any" and not only one of the two.
 *
 * Parameters
 * ----------
 * select
 *     Object from ``multiSelect``.
 * titleId
 *     Id of the group title.
 */
function labelSelect(select, titleId) {
  select.button.setAttribute("aria-labelledby", `${titleId} ${select.summaryId}`);
}

/**
 * A section of the panel that folds open and closed, drawn as an inset
 * grouped list.
 *
 * Parameters
 * ----------
 * title
 *     Section title, also the text of its fold button.
 *
 * Returns
 * -------
 * An object with ``section`` (the whole section) and ``body`` (the element
 * that takes the filter groups).
 */
function foldSection(title) {
  const section = make("section", "fold");
  const heading = make("h3", "fold-heading");
  const button = make("button", "fold-button");
  button.type = "button";
  const bodyId = newId("fold");
  button.setAttribute("aria-expanded", "true");
  button.setAttribute("aria-controls", bodyId);
  button.append(make("span", "", title));
  button.insertAdjacentHTML("beforeend", '<svg class="chev" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6" /></svg>');
  heading.append(button);
  const body = make("div", "fold-body inset");
  body.id = bodyId;
  button.addEventListener("click", () => {
    const open = button.getAttribute("aria-expanded") !== "true";
    button.setAttribute("aria-expanded", String(open));
    body.hidden = !open;
  });
  section.append(heading, body);
  return { section, body };
}

/**
 * Build the filter panel.
 *
 * Parameters
 * ----------
 * container
 *     The aside that holds the panel.
 * data
 *     Object with ``editions``, ``topics`` (list of ``{id, en}``),
 *     ``rankSources`` (list of ``{id, label}``) and ``searchSlot``, an
 *     element that takes the search field, or null to put it in the panel.
 * onChange
 *     Called with a new filter state after each change.
 *
 * Returns
 * -------
 * An object with ``sync(state)`` and ``search``, the search field.
 */
export function createFilterPanel(container, data, onChange) {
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

  container.replaceChildren();

  // Search
  const search = make("input", "field search-field");
  search.type = "search";
  search.placeholder = t("filter.search_placeholder");
  search.autocomplete = "off";
  search.enterKeyHint = "search";
  let searchTimer = null;
  search.addEventListener("input", () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => update({ q: search.value }), 120);
  });
  if (data.searchSlot) {
    search.setAttribute("aria-label", t("filter.search"));
    data.searchSlot.append(search);
  } else {
    const searchGroup = group(t("filter.search"), search);
    searchGroup.section.append(search);
    container.append(searchGroup.section);
  }

  const rankFold = foldSection(t("filter.section.rank"));
  const placeFold = foldSection(t("filter.section.place"));
  const eventFold = foldSection(t("filter.section.event"));
  const statusFold = foldSection(t("filter.section.status"));
  container.append(rankFold.section, placeFold.section, eventFold.section, statusFold.section);

  // Rank
  const rankGroup = group(t("filter.rank"));
  const rankSelect = make("select", "field");
  rankSelect.setAttribute("aria-label", t("filter.rank_source"));
  for (const source of data.rankSources) {
    const option = make("option", "", source.label || source.id);
    option.value = source.id;
    rankSelect.append(option);
  }
  rankSelect.addEventListener("change", () => update({ rankSource: rankSelect.value }));
  const rankChips = chipGroup(
    [...RANK_LEVELS.map((rank) => ({ value: rank, label: rank })),
      { value: UNRANKED, label: t("rank.unranked") }, { value: UNKNOWN, label: t("rank.unknown") }],
    (value) => toggle("ranks", value),
  );
  rankChips.element.classList.add("spaced");
  if (data.rankSources.length) rankGroup.section.append(rankSelect);
  labelGroup(rankChips.element, rankGroup.id);
  rankGroup.section.append(rankChips.element);
  rankFold.body.append(rankGroup.section);

  // Topic
  const topicNames = new Map(data.topics.map((topic) => [topic.id, topic.en]));
  const topicCounts = countValues(data.editions, topicsOf);
  const topicSelect = multiSelect(t("filter.topic"),
    optionsFrom(topicCounts, (value) => (value === UNKNOWN ? t("filter.unknown") : topicNames.get(value) || value)),
    (values) => update({ topics: values }));
  const topicGroup = group(t("filter.topic"), topicSelect.button);
  labelSelect(topicSelect, topicGroup.id);
  topicGroup.section.append(topicSelect.element);
  placeFold.body.append(topicGroup.section);

  // Country and continent
  const countryCounts = countValues(data.editions, countryKey);
  const countrySelect = multiSelect(t("filter.country"), optionsFrom(countryCounts, countryName),
    (values) => update({ countries: values }));
  const countryGroup = group(t("filter.country"), countrySelect.button);
  labelSelect(countrySelect, countryGroup.id);
  countryGroup.section.append(countrySelect.element);
  placeFold.body.append(countryGroup.section);

  const continentCounts = countValues(data.editions, (edition) => {
    const country = countryKey(edition);
    return country === UNKNOWN || country === ONLINE ? country : continentOf(country) || UNKNOWN;
  });
  const continentOptions = [...CONTINENTS, ONLINE, UNKNOWN]
    .filter((code) => continentCounts.has(code))
    .map((code) => ({
      value: code,
      label: code === ONLINE ? t("filter.online") : code === UNKNOWN ? t("filter.unknown") : t(`continent.${code}`),
    }));
  const continentChips = chipGroup(continentOptions, (value) => toggle("continents", value));
  const continentGroup = group(t("filter.continent"));
  labelGroup(continentChips.element, continentGroup.id);
  continentGroup.section.append(continentChips.element);
  placeFold.body.append(continentGroup.section);

  // Kind
  const kindChips = chipGroup(
    [{ value: "conference", label: t("kind.conference") }, { value: "workshop", label: t("kind.workshop") }],
    (value) => toggle("kinds", value),
  );
  const kindGroup = group(t("filter.kind"));
  labelGroup(kindChips.element, kindGroup.id);
  kindGroup.section.append(kindChips.element);
  eventFold.body.append(kindGroup.section);

  // Milestone types shown on the calendar
  const typeChips = chipGroup(
    MILESTONE_TYPES.map((type) => ({ value: type, label: t(`type.${type}`), color: `var(--c-${type})` })),
    (value) => toggle("types", value),
  );
  const typeGroup = group(t("filter.types"));
  labelGroup(typeChips.element, typeGroup.id);
  typeGroup.section.append(typeChips.element);
  eventFold.body.append(typeGroup.section);

  // Publisher
  const publisherCounts = countValues(data.editions, publisherKey);
  const publisherSelect = multiSelect(t("filter.publisher"),
    optionsFrom(publisherCounts, (value) => (value === UNKNOWN ? t("filter.unknown") : value)),
    (values) => update({ publishers: values }));
  const publisherGroup = group(t("filter.publisher"), publisherSelect.button);
  labelSelect(publisherSelect, publisherGroup.id);
  publisherGroup.section.append(publisherSelect.element);
  eventFold.body.append(publisherGroup.section);

  // Submission deadline period
  const periodGroup = group(t("filter.period"));
  const row = make("div", "field-row");
  labelGroup(row, periodGroup.id);
  const dateField = (key, label) => {
    const wrap = make("label", "", label);
    const input = make("input", "field");
    input.type = "date";
    input.addEventListener("change", () => update({ [key]: input.value }));
    wrap.append(input);
    row.append(wrap);
    return input;
  };
  const fromInput = dateField("from", t("filter.from"));
  const toInput = dateField("to", t("filter.to"));
  periodGroup.section.append(row);
  statusFold.body.append(periodGroup.section);

  // Status toggles
  const statusGroup = group(t("filter.status"));
  labelGroup(statusGroup.section, statusGroup.id);
  const checkbox = (key, label, invert = false) => {
    const wrap = make("label", "check switch-row");
    const input = make("input", "switch");
    input.type = "checkbox";
    input.setAttribute("role", "switch");
    input.addEventListener("change", () => update({ [key]: invert ? !input.checked : input.checked }));
    wrap.append(make("span", "", label), input);
    statusGroup.section.append(wrap);
    return input;
  };
  const openBox = checkbox("open", t("filter.open"));
  const extendedBox = checkbox("extended", t("filter.extended"));
  const flaggedBox = checkbox("hideFlagged", t("filter.hide_flagged"));
  statusFold.body.append(statusGroup.section);

  function syncAll() {
    if (document.activeElement !== search) search.value = state.q;
    if (state.rankSource && [...rankSelect.options].some((option) => option.value === state.rankSource)) {
      rankSelect.value = state.rankSource;
    }
    rankChips.sync(state.ranks);
    topicSelect.sync(state.topics);
    countrySelect.sync(state.countries);
    continentChips.sync(state.continents);
    kindChips.sync(state.kinds);
    typeChips.sync(state.types);
    publisherSelect.sync(state.publishers);
    fromInput.value = state.from;
    toInput.value = state.to;
    openBox.checked = state.open;
    extendedBox.checked = state.extended;
    flaggedBox.checked = state.hideFlagged;
  }

  const panel = {
    sync(next) {
      // A state from outside wins over text still waiting to be applied.
      clearTimeout(searchTimer);
      state = { ...next };
      search.value = state.q;
      syncAll();
    },
    search,
  };
  syncAll();
  return panel;
}
