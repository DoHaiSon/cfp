/**
 * The filters: one "Filters" button that opens a glass panel (a bottom
 * sheet on phones) with three switches (unranked conferences, all
 * milestones, still accepting papers), the rank, and the topic and the
 * country as combo boxes that list every choice as soon as they are
 * tapped, and a row of removable chips that shows only the filters that
 * are on. "Ranked only" is on by default, so its chip shows from the
 * start. The matching itself is in filters.js and the chip texts in
 * filter_chips.js.
 */
import { FILTER_CHIPS, activeChips, chipSummary, clearAll, clearChip } from "./filter_chips.js";
import {
  ONLINE, UNKNOWN, UNRANKED, countValues, countryKeys, defaultFilters, rankValues, topicsOf,
} from "./filters.js";
import { ALL, comboRows, listRoom, pickRow } from "./combo_rows.js";
import { countryName, t } from "./i18n.js";
import { isPhone } from "./screen.js";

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
 * A combo box with typeahead. It reads "All" while nothing is chosen and
 * lists the chosen values as removable tokens. A click, a tap or the focus
 * opens the whole list under it at once: "All" first, then every option
 * with its count, the chosen ones ticked. Typing narrows the list, a click
 * or Enter on a row picks it (or drops it if it was chosen), and Escape, Tab
 * or a press outside closes it.
 *
 * Parameters
 * ----------
 * name
 *     Name of the filter, for labels.
 * options
 *     List of ``{ value, label, count }``.
 * onChange
 *     Called with the new list of chosen values.
 * fit
 *     Called with the field and the list each time the list opens or
 *     changes, to size it and scroll it into view. May be empty.
 *
 * Returns
 * -------
 * ``{ element, sync(selected), refit() }``.
 */
function comboBox(name, options, onChange, fit = null) {
  const element = make("div", "combo");
  element.setAttribute("role", "group");
  element.setAttribute("aria-label", name);
  const box = make("div", "combo-box");
  const tokens = make("div", "combo-tokens");
  const input = make("input", "combo-input");
  input.type = "text";
  input.autocomplete = "off";
  input.spellcheck = false;
  input.setAttribute("enterkeyhint", "done");
  input.setAttribute("role", "combobox");
  input.setAttribute("aria-autocomplete", "list");
  input.setAttribute("aria-haspopup", "listbox");
  input.setAttribute("aria-expanded", "false");
  input.setAttribute("aria-label", t("filter.type_to_search", { name: name.toLowerCase() }));
  const listbox = make("ul", "combo-list");
  listbox.id = newId("cl");
  listbox.setAttribute("role", "listbox");
  listbox.setAttribute("aria-label", name);
  listbox.setAttribute("aria-multiselectable", "true");
  listbox.hidden = true;
  input.setAttribute("aria-controls", listbox.id);
  const empty = make("p", "combo-empty", t("filter.no_options"));
  empty.setAttribute("role", "status");
  empty.hidden = true;
  box.append(tokens, input);
  element.append(box, listbox, empty);

  const byValue = new Map(options.map((option) => [option.value, option]));
  let selected = [];
  let shown = [];
  let active = -1;
  // Focus that the box gives itself (after a token is removed) does not
  // open the list.
  let quiet = false;

  const isOpen = () => !listbox.hidden;

  function closeList() {
    listbox.hidden = true;
    empty.hidden = true;
    listbox.style.maxHeight = "";
    input.setAttribute("aria-expanded", "false");
    input.removeAttribute("aria-activedescendant");
    active = -1;
  }

  function setActive(index) {
    active = index;
    [...listbox.children].forEach((item, at) => item.classList.toggle("is-active", at === index));
    const item = listbox.children[index];
    if (!item) {
      input.removeAttribute("aria-activedescendant");
      return;
    }
    input.setAttribute("aria-activedescendant", item.id);
    // Scroll the list only, never the panel or the page behind it.
    if (item.offsetTop < listbox.scrollTop) listbox.scrollTop = item.offsetTop;
    else if (item.offsetTop + item.offsetHeight > listbox.scrollTop + listbox.clientHeight) {
      listbox.scrollTop = item.offsetTop + item.offsetHeight - listbox.clientHeight;
    }
  }

  function pick(value) {
    const next = pickRow(selected, value);
    input.value = "";
    closeList();
    if (document.activeElement !== input) {
      quiet = true;
      input.focus();
      quiet = false;
    }
    if (next.length !== selected.length || next.some((item, at) => item !== selected[at])) onChange(next);
  }

  /**
   * Draw the list for the text in the field.
   *
   * Parameters
   * ----------
   * typed
   *     True when the user typed, so the first match is ready for Enter.
   */
  function drawList(typed = false) {
    shown = comboRows(options, selected, input.value, t("filter.all"));
    listbox.replaceChildren();
    if (!shown.length) {
      listbox.hidden = true;
      input.setAttribute("aria-expanded", "false");
      input.removeAttribute("aria-activedescendant");
      active = -1;
      empty.hidden = false;
      return;
    }
    for (const row of shown) {
      const item = make("li", row.value === ALL ? "combo-option combo-all" : "combo-option");
      item.id = newId("co");
      item.setAttribute("role", "option");
      item.setAttribute("aria-selected", String(row.selected));
      item.append(make("span", "combo-check"), make("span", "combo-text", row.label));
      if (row.count !== undefined) item.append(make("span", "count", String(row.count)));
      // Keep the focus in the field while the pointer picks a row.
      item.addEventListener("pointerdown", (event) => event.preventDefault());
      item.addEventListener("mousedown", (event) => event.preventDefault());
      item.addEventListener("click", () => pick(row.value));
      listbox.append(item);
    }
    empty.hidden = true;
    const opening = listbox.hidden;
    listbox.hidden = false;
    input.setAttribute("aria-expanded", "true");
    if (opening) listbox.scrollTop = 0;
    setActive(typed ? 0 : -1);
    if (fit) fit(input, listbox);
  }

  function openList() {
    if (!isOpen()) drawList(false);
  }

  input.addEventListener("input", () => drawList(Boolean(input.value.trim())));
  input.addEventListener("focus", () => {
    if (quiet) return;
    // Show every choice, not the matches of what was left typed.
    input.value = "";
    drawList(false);
  });
  input.addEventListener("click", openList);
  input.addEventListener("blur", () => setTimeout(() => {
    if (document.activeElement === input) return;
    input.value = "";
    closeList();
  }, 0));
  input.addEventListener("keydown", (event) => {
    if (event.isComposing) return;
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      if (!isOpen()) {
        drawList(false);
        if (isOpen()) setActive(event.key === "ArrowDown" ? 0 : shown.length - 1);
        return;
      }
      if (event.altKey && event.key === "ArrowUp") {
        closeList();
        return;
      }
      const step = event.key === "ArrowDown" ? 1 : -1;
      const from = active < 0 ? (step > 0 ? -1 : 0) : active;
      setActive((from + step + shown.length) % shown.length);
    } else if (event.key === "Home" || event.key === "End") {
      if (!isOpen() || input.value) return;
      event.preventDefault();
      setActive(event.key === "Home" ? 0 : shown.length - 1);
    } else if (event.key === "Enter") {
      if (isOpen() && shown[active]) {
        event.preventDefault();
        pick(shown[active].value);
      } else if (isOpen()) {
        event.preventDefault();
        closeList();
      }
    } else if (event.key === "Escape") {
      if (isOpen() || !empty.hidden || input.value) {
        // Close the list first, the panel on the next Escape.
        event.stopPropagation();
        input.value = "";
        closeList();
      }
    } else if (event.key === "Backspace" && !input.value && selected.length) {
      onChange(selected.slice(0, -1));
    }
  });
  box.addEventListener("click", (event) => {
    if (event.target === box || event.target === tokens) {
      input.focus();
      openList();
    }
  });
  // A tap outside closes the list, also where it does not move the focus,
  // as on an iPhone.
  document.addEventListener("pointerdown", (event) => {
    if (isOpen() && !element.contains(event.target)) closeList();
  });

  return {
    element,
    sync(values) {
      selected = [...values];
      const hadFocus = tokens.contains(document.activeElement);
      tokens.replaceChildren();
      for (const value of selected) {
        const label = byValue.has(value) ? byValue.get(value).label : value;
        const token = make("span", "combo-token");
        token.append(make("span", "combo-token-text", label));
        const remove = make("button", "combo-token-remove");
        remove.type = "button";
        remove.innerHTML = CROSS;
        remove.setAttribute("aria-label", t("filter.remove_value", { name: label }));
        // Removing a token keeps the list as it was, open or closed.
        remove.addEventListener("pointerdown", (event) => event.preventDefault());
        remove.addEventListener("mousedown", (event) => event.preventDefault());
        remove.addEventListener("click", () => {
          quiet = true;
          input.focus();
          quiet = false;
          onChange(selected.filter((item) => item !== value));
        });
        token.append(remove);
        tokens.append(token);
      }
      input.placeholder = selected.length ? "" : t("filter.all");
      if (hadFocus) {
        quiet = true;
        input.focus();
        quiet = false;
      }
      if (isOpen()) drawList(Boolean(input.value.trim()));
    },
    refit() {
      if (isOpen() && fit) fit(input, listbox);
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
 * hint
 *     Short line under the label, or empty.
 *
 * Returns
 * -------
 * ``{ row, input }``.
 */
function switchRow(label, onChange, hint = "") {
  const row = make("label", "switch-row");
  const input = make("input", "switch");
  input.type = "checkbox";
  input.setAttribute("role", "switch");
  input.addEventListener("change", () => onChange(input.checked));
  const text = make("span", "switch-text");
  text.append(make("span", "switch-label", label));
  if (hint) {
    // The hint describes the switch but is not part of its name.
    input.setAttribute("aria-label", label);
    const note = make("span", "switch-hint", hint);
    note.id = newId("sh");
    input.setAttribute("aria-describedby", note.id);
    text.append(note);
  }
  row.append(text, input);
  return { row, input };
}

/**
 * Build the filter button, its panel and the row of active filters.
 *
 * Parameters
 * ----------
 * parts
 *     Elements: ``button`` (opens the panel), ``badge`` (number of filters
 *     on, inside the button), ``panel`` (the panel itself) and ``chips``
 *     (the row of active filters).
 * data
 *     Object with ``editions``, ``topics`` (list of ``{id, en}``),
 *     ``rankSources`` (list of ``{id, label}``), ``rankings`` and maybe
 *     ``facets`` (counts of the topics, countries and ranks over all
 *     editions, from the data manifest).
 * onChange
 *     Called with a new filter state after each change.
 *
 * Returns
 * -------
 * An object with ``sync(state)``, ``close()``, ``isOpen()`` and
 * ``sourceLabel(id)``.
 */
export function createFilters(parts, data, onChange) {
  const { button, badge, panel, chips: chipRow } = parts;
  let state = defaultFilters(data.rankSources[0] ? data.rankSources[0].id : null);
  const update = (changes) => {
    state = { ...state, ...changes };
    syncAll();
    onChange(state);
  };
  const toggle = (key, value) => {
    const values = new Set(state[key]);
    const adding = !values.has(value);
    if (adding) values.add(value);
    else values.delete(value);
    const changes = { [key]: [...values] };
    // Asking for unranked editions by rank turns "ranked only" off, or the
    // choice would show nothing.
    if (key === "ranks" && adding && (value === UNRANKED || value === UNKNOWN)) changes.rankedOnly = false;
    update(changes);
  };

  const topicNames = new Map(data.topics.map((topic) => [topic.id, topic.en]));
  // The site loads editions a part at a time, so the values each filter
  // offers come from the counts in the data manifest when it has them.
  const facets = data.facets || null;
  const facetCounts = (name, keyOf) => (facets && Array.isArray(facets[name]) ? new Map(facets[name]) : countValues(data.editions, keyOf));
  const rankValuesOf = (source) => (facets && facets.ranks && Array.isArray(facets.ranks[source])
    ? facets.ranks[source]
    : rankValues(data.editions, source, data.rankings));
  const sourceLabels = new Map(data.rankSources.map((source) => [source.id, source.label || source.id]));
  const labelOf = (key, value) => {
    if (value === UNKNOWN) return t("filter.unknown");
    if (key === "ranks") return value === UNRANKED ? t("rank.unranked") : value;
    if (key === "topics") return topicNames.get(value) || value;
    if (key === "countries") return countryName(value);
    return value;
  };

  // The panel is built once and kept, so its controls keep focus while the
  // state changes.
  const sections = new Map();
  const syncers = [];
  const body = make("div", "pop-body");
  const combos = [];
  // Both are filled in with the panel below. fitList only runs once the
  // panel is built.
  let head = null;
  let foot = null;
  const viewport = window.visualViewport;

  /**
   * Height of the on-screen keyboard over the page, or 0.
   *
   * Returns
   * -------
   * CSS pixels between the bottom of the visible screen and the bottom of
   * the window.
   */
  function keyboardInset() {
    if (!viewport) return 0;
    const inset = Math.round(window.innerHeight - viewport.height - viewport.offsetTop);
    // Small gaps are browser bars, not a keyboard.
    return inset > 80 ? inset : 0;
  }

  /** Put the sheet back at the bottom of the screen. */
  function unfitSheet() {
    panel.style.bottom = "";
    panel.style.maxHeight = "";
  }

  /**
   * Size the open list of a combo box and scroll the panel so that the
   * field and the list both show, above the keyboard on a phone.
   *
   * Parameters
   * ----------
   * input
   *     The field of the combo box.
   * listbox
   *     Its list.
   */
  function fitList(input, listbox) {
    if (panel.hidden || listbox.hidden || !head) return;
    if (panel.classList.contains("sheet")) {
      // The sheet sits on the keyboard rather than under it.
      const inset = keyboardInset();
      if (inset) {
        panel.style.bottom = `${inset}px`;
        panel.style.maxHeight = `${Math.round(viewport.height - 8)}px`;
      } else unfitSheet();
    }
    listbox.style.maxHeight = "";
    const field = input.closest(".combo-box").getBoundingClientRect();
    const shown = viewport ? viewport.offsetTop + viewport.height : window.innerHeight;
    const box = panel.getBoundingClientRect();
    const top = head.getBoundingClientRect().bottom + 4;
    const bottom = Math.min(shown, box.bottom - foot.offsetHeight) - 4;
    const { scroll, height } = listRoom({ fieldTop: field.top, fieldBottom: field.bottom, top, bottom, wanted: listbox.scrollHeight });
    listbox.style.maxHeight = `${height}px`;
    if (scroll) panel.scrollTop += scroll;
  }
  if (viewport) {
    const refit = () => {
      if (panel.hidden) return;
      if (!panel.contains(document.activeElement)) unfitSheet();
      for (const combo of combos) combo.refit();
    };
    viewport.addEventListener("resize", refit);
    viewport.addEventListener("scroll", refit);
  }
  panel.addEventListener("focusout", () => setTimeout(() => {
    if (!panel.hidden && !panel.contains(document.activeElement)) unfitSheet();
  }, 0));

  // What to show: unranked conferences, every milestone, open calls only
  {
    const section = part(t("filter.show"));
    const unranked = switchRow(t("filter.show_unranked"), (value) => update({ rankedOnly: !value }), t("filter.show_unranked_hint"));
    const milestones = switchRow(t("filter.all_milestones"), (value) => update({ allMilestones: value }), t("filter.all_milestones_hint"));
    const open = switchRow(t("filter.open"), (value) => update({ open: value }));
    const group = make("div", "switch-group");
    group.append(unranked.row, milestones.row, open.row);
    section.element.append(group);
    body.append(section.element);
    for (const id of ["ranked", "milestones", "open"]) sections.set(id, section.element);
    syncers.push(() => {
      unranked.input.checked = !state.rankedOnly;
      milestones.input.checked = Boolean(state.allMilestones);
      open.input.checked = state.open;
    });
  }

  // Rank: the table, then the ranks that table uses
  {
    const section = part(t("filter.rank"));
    const select = make("select", "field");
    select.setAttribute("aria-label", t("filter.rank_source"));
    for (const source of data.rankSources) {
      const option = make("option", "", source.label || source.id);
      option.value = source.id;
      select.append(option);
    }
    let group = null;
    let groupSource;
    const drawRanks = () => {
      const values = rankValuesOf(state.rankSource);
      const next = chipGroup(values.map(({ value, count }) => ({ value, count, label: labelOf("ranks", value) })),
        section.id, (value) => toggle("ranks", value));
      if (group) group.element.replaceWith(next.element);
      else section.element.append(next.element);
      group = next;
      groupSource = state.rankSource;
    };
    select.addEventListener("change", () => {
      // Keep only the ranks that the new table has.
      const known = new Set(rankValuesOf(select.value).map((item) => item.value));
      update({ rankSource: select.value, ranks: state.ranks.filter((rank) => known.has(rank)) });
    });
    if (data.rankSources.length) {
      const row = make("label", "select-row");
      row.append(make("span", "select-label", t("filter.rank_source")), select);
      select.removeAttribute("aria-label");
      section.element.append(row);
    }
    body.append(section.element);
    sections.set("rank", section.element);
    syncers.push(() => {
      if (state.rankSource && [...select.options].some((option) => option.value === state.rankSource)) select.value = state.rankSource;
      if (!group || groupSource !== state.rankSource) drawRanks();
      group.sync(state.ranks);
    });
  }

  // Topic
  {
    const section = part(t("filter.topic"));
    const list = comboBox(t("filter.topic"), optionsFrom(facetCounts("topics", topicsOf), (value) => labelOf("topics", value)),
      (values) => update({ topics: values }), fitList);
    section.element.append(list.element);
    body.append(section.element);
    sections.set("topic", section.element);
    combos.push(list);
    syncers.push(() => list.sync(state.topics));
  }

  // Country
  {
    const section = part(t("filter.country"));
    const list = comboBox(t("filter.country"), optionsFrom(facetCounts("countries", countryKeys), (value) => (value === ONLINE ? t("filter.online") : countryName(value))),
      (values) => update({ countries: values }), fitList);
    section.element.append(list.element);
    body.append(section.element);
    sections.set("country", section.element);
    combos.push(list);
    syncers.push(() => list.sync(state.countries));
  }

  // The panel: a title with Done, the sections, and Clear all at the end
  head = make("div", "pop-head");
  const title = make("h2", "pop-title", t("filter.title"));
  title.id = newId("pop-title");
  const done = make("button", "btn plain pop-done", t("filter.done"));
  done.type = "button";
  done.addEventListener("click", () => close());
  head.append(title, done);
  foot = make("div", "pop-foot");
  const clearButton = make("button", "btn subtle", t("filter.clear_all"));
  clearButton.type = "button";
  clearButton.addEventListener("click", () => {
    update(clearAll(state));
    done.focus();
  });
  foot.append(clearButton);
  panel.replaceChildren(head, body, foot);
  panel.setAttribute("role", "dialog");
  panel.setAttribute("aria-labelledby", title.id);
  const scrim = make("div", "pop-scrim");
  scrim.hidden = true;
  panel.before(scrim);
  scrim.addEventListener("click", () => close());
  let opener = null;

  function place() {
    if (panel.hidden) return;
    const sheet = isPhone(window.innerWidth);
    panel.classList.toggle("sheet", sheet);
    scrim.hidden = !sheet;
    if (sheet) {
      panel.style.left = "";
      panel.style.top = "";
      return;
    }
    unfitSheet();
    const anchor = button.getBoundingClientRect();
    const width = panel.offsetWidth;
    const left = Math.max(8, Math.min(anchor.right - width, window.innerWidth - width - 8));
    panel.style.left = `${Math.round(left)}px`;
    panel.style.top = `${Math.round(anchor.bottom + 8)}px`;
  }

  /**
   * Open the panel.
   *
   * Parameters
   * ----------
   * from
   *     Element that gets the focus back when the panel closes.
   * section
   *     Id of the filter to show first, or empty.
   */
  function openPanel(from = button, section = "") {
    opener = from;
    panel.hidden = false;
    button.setAttribute("aria-expanded", "true");
    place();
    const target = section && sections.get(section);
    if (target) target.scrollIntoView({ block: "nearest" });
    const first = (target || body).querySelector("input, select, button");
    (first || done).focus();
  }

  /** Control that sets one filter, to focus when its chip opens the panel. */
  const switchOf = { ranked: 0, milestones: 1, open: 2 };

  function close(returnFocus = true) {
    if (panel.hidden) return;
    panel.hidden = true;
    scrim.hidden = true;
    unfitSheet();
    button.setAttribute("aria-expanded", "false");
    const back = opener && document.contains(opener) && !opener.closest("[hidden]") ? opener : button;
    opener = null;
    if (returnFocus) back.focus();
  }

  button.addEventListener("click", () => (panel.hidden ? openPanel(button) : close()));
  panel.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      event.stopPropagation();
      close();
    }
  });
  document.addEventListener("pointerdown", (event) => {
    if (panel.hidden || panel.contains(event.target) || event.target === scrim) return;
    if (button.contains(event.target) || (opener && opener.contains(event.target))) return;
    close(false);
  });
  window.addEventListener("resize", () => {
    place();
    for (const combo of combos) combo.refit();
  });

  // The row of active filters: the search text, then each filter that is
  // on, then Clear all.
  function drawChips() {
    const hadFocus = chipRow.contains(document.activeElement);
    chipRow.replaceChildren();
    const query = state.q.trim();
    const on = activeChips(state);
    chipRow.hidden = !query && !on.length;
    if (chipRow.hidden) {
      if (hadFocus) button.focus();
      return;
    }
    const list = make("div", "fchips");
    list.setAttribute("role", "group");
    list.setAttribute("aria-label", t("filter.active"));
    if (query) {
      const chip = make("span", "fchip fchip-query");
      chip.append(make("span", "fchip-text", t("filter.query_chip", { query })));
      const remove = make("button", "fchip-remove");
      remove.type = "button";
      remove.innerHTML = CROSS;
      remove.setAttribute("aria-label", t("filter.remove_query", { query }));
      remove.addEventListener("click", () => update({ q: "" }));
      chip.append(remove);
      list.append(chip);
    }
    for (const id of on) {
      const chip = make("span", "fchip");
      const main = make("button", "fchip-main");
      main.type = "button";
      main.dataset.chip = id;
      main.setAttribute("aria-haspopup", "dialog");
      main.append(make("span", "fchip-text", chipSummary(id, state, labelOf).label));
      main.addEventListener("click", () => {
        openPanel(main, id);
        if (id in switchOf) {
          const box = sections.get(id).querySelectorAll("input.switch")[switchOf[id]];
          if (box) box.focus();
        }
      });
      const remove = make("button", "fchip-remove");
      remove.type = "button";
      remove.innerHTML = CROSS;
      remove.setAttribute("aria-label", t("filter.remove", { name: t(`chip.${id}`) }));
      remove.addEventListener("click", () => update(clearChip(id, state)));
      chip.append(main, remove);
      list.append(chip);
    }
    chipRow.append(list);
    // One chip has its own cross, so Clear all shows from two on.
    let clear = null;
    if (on.length + (query ? 1 : 0) > 1) {
      clear = make("button", "btn subtle small clear-all", t("filter.clear_all"));
      clear.type = "button";
      clear.id = "clear-filters";
      clear.addEventListener("click", () => update(clearAll(state)));
      chipRow.append(clear);
    }
    // A removed chip takes the focus with it, so give it to a neighbour.
    if (hadFocus && !chipRow.contains(document.activeElement)) {
      (chipRow.querySelector(".fchip-remove") || clear || button).focus();
    }
  }

  function syncAll() {
    for (const sync of syncers) sync();
    const count = activeChips(state).length;
    badge.hidden = count === 0;
    badge.textContent = String(count);
    button.setAttribute("aria-label", count ? t("filter.button_count", { count }) : t("filter.title"));
    button.classList.toggle("active", count > 0);
    clearButton.disabled = count === 0 && !state.q.trim();
    drawChips();
    if (!panel.hidden) place();
  }

  syncAll();
  return {
    sync(next) {
      state = { ...next };
      syncAll();
    },
    close,
    isOpen: () => !panel.hidden,
    sourceLabel: (id) => sourceLabels.get(id) || id,
  };
}
