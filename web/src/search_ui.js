/**
 * The search field and its results panel, in the style of Spotlight.
 *
 * Typing shows the best conferences at once, under the field on wide
 * screens and as a full screen sheet on phones. Before anything is typed,
 * the panel lists the next deadlines, so the field is also the way to see
 * what is coming. Arrow keys move through the
 * rows, Enter opens one, and Enter on the field itself filters the calendar
 * by the text. The list of known conferences from the ranking tables is
 * loaded the first time the field gets focus, not with the page.
 */
import { t } from "./i18n.js";
import { buildSearchIndex, search } from "./search.js";
import { moveActive, resultView, splitMarked } from "./search_results.js";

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

/**
 * Text with its matching parts in ``mark`` elements.
 *
 * Parameters
 * ----------
 * className
 *     Class of the outer span.
 * text
 *     Text to show.
 * ranges
 *     Ranges to mark.
 *
 * Returns
 * -------
 * The span.
 */
function marked(className, text, ranges) {
  const span = make("span", className);
  for (const piece of splitMarked(text, ranges)) {
    span.append(piece.mark ? make("mark", "", piece.text) : document.createTextNode(piece.text));
  }
  return span;
}

const SEARCH_ICON = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="6.5" /><path d="M16 16l4.5 4.5" /></svg>';

/**
 * Wire the search field.
 *
 * Parameters
 * ----------
 * parts
 *     Elements: ``box`` (holds the field and the panel), ``input``,
 *     ``panel``, ``clear`` (button that empties the field), ``cancel``
 *     (button that closes the phone sheet) and ``toggle`` (search button of
 *     the phone bar).
 * options
 *     ``editions()``: editions to search. ``loadCatalog()``: promise of the
 *     known conference list. ``rankOf(edition)``, ``placeOf(edition)`` and
 *     ``sourceLabel(id)``: text for the rows. ``countFor(query)``: how many
 *     editions the calendar would keep. ``currentQuery()``: the query that
 *     filters the calendar now. ``suggestions()``: rows to list before
 *     anything is typed, each with ``kind``, ``edition``, ``day``,
 *     ``title``, ``name`` and ``when``. ``onChoose(edition, day)``, where
 *     day is empty for a search result, and ``onApply(query)``.
 *
 * Returns
 * -------
 * An object with ``sync(query)``, which shows the calendar query in the
 * field when it changed elsewhere, ``close()`` and ``isOpen()``.
 */
export function createSearch(parts, options) {
  const { box, input, panel, clear, cancel, toggle } = parts;
  const body = document.body;
  let index = null;
  let catalogState = "idle";
  let view = { groups: [], rows: [], empty: false };
  let active = -1;
  let timer = null;
  let open = false;
  let shownQuery = null;

  input.setAttribute("role", "combobox");
  input.setAttribute("aria-autocomplete", "list");
  input.setAttribute("aria-expanded", "false");
  input.setAttribute("aria-controls", panel.id);

  const buildIndex = (catalog = []) => {
    index = buildSearchIndex(options.editions(), catalog);
  };

  /** Load the known conference list once, then search again. */
  const loadCatalog = () => {
    if (catalogState !== "idle") return;
    catalogState = "loading";
    Promise.resolve()
      .then(() => options.loadCatalog())
      .then((catalog) => {
        catalogState = "done";
        buildIndex(Array.isArray(catalog) ? catalog : []);
        if (open) render();
      }, () => {
        // Search still works on the editions alone.
        catalogState = "done";
      });
  };

  const setOpen = (value) => {
    open = value;
    panel.hidden = !value;
    input.setAttribute("aria-expanded", String(value));
    box.classList.toggle("has-results", value);
    if (!value) setActive(-1);
  };

  function setActive(next) {
    active = next;
    let current = null;
    for (const row of panel.querySelectorAll("[role=option][data-row]")) {
      const on = Number(row.dataset.row) === active;
      row.setAttribute("aria-selected", String(on));
      if (on) current = row;
    }
    if (current) {
      input.setAttribute("aria-activedescendant", current.id);
      current.scrollIntoView({ block: "nearest" });
    } else {
      input.removeAttribute("aria-activedescendant");
    }
  }

  function rowElement(row, number) {
    const element = make("div", `sr-row sr-${row.kind}`);
    element.id = `sr-${number}`;
    element.setAttribute("role", "option");
    element.setAttribute("aria-selected", "false");
    if (row.disabled) element.setAttribute("aria-disabled", "true");
    if (row.kind === "upcoming") {
      const date = make("span", "sr-date");
      date.style.setProperty("--ev", `var(--c-${row.type})`);
      date.append(make("span", "sr-date-month", row.month), make("span", "sr-date-day", row.dayNumber));
      element.append(date);
    }
    if (row.kind === "all") {
      const icon = make("span", "sr-icon");
      icon.innerHTML = SEARCH_ICON;
      element.append(icon, make("span", "sr-all-text", row.title));
      return element;
    }
    const main = make("span", "sr-main");
    const line = make("span", "sr-line");
    line.append(marked("sr-title", row.title, row.titleMarks));
    if (row.name) line.append(marked("sr-name", row.name, row.nameMarks));
    main.append(line);
    const meta = make("span", "sr-meta");
    meta.append(make("span", row.kind === "catalog" ? "sr-when muted" : "sr-when", row.when));
    if (row.place) meta.append(make("span", "sr-place", row.place));
    main.append(meta);
    element.append(main);
    if (row.rank || row.source) {
      const badge = make("span", "sr-rank");
      if (row.rank) badge.append(make("span", "rank-pill", row.rank));
      if (row.source) badge.append(make("span", "sr-source", row.source));
      element.append(badge);
    }
    return element;
  }

  function render() {
    const query = input.value.trim();
    if (!query) {
      const rows = options.suggestions ? options.suggestions() : [];
      if (!rows.length) {
        setOpen(false);
        return;
      }
      view = { groups: [{ id: "upcoming", title: t("upcoming.title"), rows }], rows, empty: false };
    } else {
      if (!index) buildIndex();
      const results = search(index, query, { limit: 8, now: new Date() });
      view = resultView(results, {
        query,
        now: new Date(),
        rankOf: options.rankOf,
        placeOf: options.placeOf,
        sourceLabel: options.sourceLabel,
        matchCount: options.countFor(query),
      });
    }
    panel.replaceChildren();
    let number = 0;
    const choosable = new Map();
    view.rows.forEach((row, at) => choosable.set(row, at));
    const list = make("div", "sr-list");
    list.setAttribute("role", "listbox");
    list.id = `${panel.id}-list`;
    list.setAttribute("aria-label", t("search.results"));
    for (const group of view.groups) {
      const section = make("div", "sr-group");
      section.setAttribute("role", "group");
      const title = make("div", "sr-group-title", group.title);
      title.id = `${panel.id}-${group.id}`;
      section.setAttribute("aria-labelledby", title.id);
      section.append(title);
      for (const row of group.rows) {
        number += 1;
        const element = rowElement(row, number);
        if (choosable.has(row)) element.dataset.row = String(choosable.get(row));
        section.append(element);
      }
      list.append(section);
    }
    const allRow = view.rows.find((row) => row.kind === "all");
    if (allRow) {
      number += 1;
      const element = rowElement(allRow, number);
      element.dataset.row = String(view.rows.indexOf(allRow));
      list.append(element);
    }
    // While the editions to search are on their way, the loading line below
    // says so instead of "Nothing matches".
    if (view.empty && catalogState !== "loading") {
      const empty = make("div", "sr-empty");
      empty.append(make("p", "sr-empty-title", t("search.empty", { query })));
      empty.append(make("p", "sr-empty-hint", t("search.empty_hint")));
      panel.append(empty);
    }
    if (list.childNodes.length) panel.append(list);
    if (catalogState === "loading") panel.append(make("p", "sr-loading", t("search.loading_catalog")));
    input.setAttribute("aria-controls", list.childNodes.length ? list.id : panel.id);
    setOpen(true);
    setActive(-1);
    // New results start at the top of the list, not where the last list
    // was scrolled to.
    if (query !== shownQuery) panel.scrollTop = 0;
    shownQuery = query;
    panel.dataset.query = query;
    fitSheet();
  }

  function choose(row) {
    if (!row || row.disabled) return;
    if (row.kind === "all") {
      const phone = body.classList.contains("searching");
      options.onApply(row.query);
      close();
      if (phone && toggle) toggle.focus();
      return;
    }
    input.value = "";
    updateClear();
    close();
    options.onChoose(row.edition, row.kind === "upcoming" ? row.day : "");
  }

  // On a phone the sheet covers the part of the screen that can be seen,
  // which is the visual viewport. With the keyboard up, iOS shrinks it and
  // may also move it down the page, for instance to show the caret, while a
  // fixed box stays where the page put it. So the sheet takes the top and
  // the height of the visual viewport each time either changes: the field
  // stays at the top of what can be seen and the results right under it.
  const viewport = window.visualViewport;
  function fitSheet() {
    if (!body.classList.contains("searching")) return;
    const top = viewport ? viewport.offsetTop : 0;
    const height = viewport ? viewport.height : window.innerHeight;
    box.style.setProperty("--sheet-top", `${Math.round(top)}px`);
    box.style.setProperty("--sheet-height", `${Math.round(height)}px`);
  }
  if (viewport) {
    viewport.addEventListener("resize", fitSheet);
    viewport.addEventListener("scroll", fitSheet);
  }
  window.addEventListener("scroll", fitSheet, { passive: true });

  function close() {
    clearTimeout(timer);
    setOpen(false);
    shownQuery = null;
    box.style.removeProperty("--sheet-top");
    box.style.removeProperty("--sheet-height");
    if (body.classList.contains("searching")) {
      body.classList.remove("searching");
      if (toggle) toggle.setAttribute("aria-expanded", "false");
    }
  }

  const updateClear = () => {
    if (clear) clear.hidden = !input.value;
  };

  input.addEventListener("focus", () => {
    loadCatalog();
    if (!open) render();
  });
  input.addEventListener("input", () => {
    updateClear();
    clearTimeout(timer);
    timer = setTimeout(render, 60);
  });
  input.addEventListener("keydown", (event) => {
    if (event.isComposing) return;
    if (event.key === "Escape") {
      if (open || body.classList.contains("searching")) {
        event.preventDefault();
        event.stopPropagation();
        const phone = body.classList.contains("searching");
        close();
        if (phone && toggle) toggle.focus();
      }
      return;
    }
    if (event.key === "Enter") {
      event.preventDefault();
      clearTimeout(timer);
      if (open && active >= 0) {
        choose(view.rows[active]);
        return;
      }
      const phone = body.classList.contains("searching");
      options.onApply(input.value.trim());
      close();
      // The phone sheet hides the field, so give the focus to its button.
      if (phone && toggle) toggle.focus();
      return;
    }
    if (!open) {
      if (event.key === "ArrowDown") {
        event.preventDefault();
        render();
      }
      return;
    }
    const next = moveActive(active, view.rows.length, event.key);
    if (next === null) return;
    event.preventDefault();
    setActive(next);
  });

  // Keep the focus in the field while a row is pressed, so the panel stays.
  panel.addEventListener("pointerdown", (event) => {
    if (event.target.closest("[role=option]")) event.preventDefault();
  });
  panel.addEventListener("click", (event) => {
    const element = event.target.closest("[role=option][data-row]");
    if (element) choose(view.rows[Number(element.dataset.row)]);
  });
  panel.addEventListener("mousemove", (event) => {
    const element = event.target.closest("[role=option][data-row]");
    if (element && Number(element.dataset.row) !== active) setActive(Number(element.dataset.row));
  });

  box.addEventListener("focusout", (event) => {
    if (body.classList.contains("searching")) return;
    if (event.relatedTarget && box.contains(event.relatedTarget)) return;
    setOpen(false);
  });

  if (clear) {
    clear.addEventListener("click", () => {
      input.value = "";
      updateClear();
      setOpen(false);
      if (options.currentQuery()) options.onApply("");
      input.focus();
    });
  }
  if (toggle) {
    toggle.addEventListener("click", () => {
      body.classList.add("searching");
      toggle.setAttribute("aria-expanded", "true");
      fitSheet();
      input.focus();
    });
  }
  if (cancel) {
    cancel.addEventListener("click", () => {
      // As on iOS, Cancel leaves search without changing the calendar.
      input.value = options.currentQuery();
      updateClear();
      close();
      if (toggle) toggle.focus();
    });
  }

  updateClear();
  return {
    sync(query) {
      if (document.activeElement === input && open) return;
      input.value = query || "";
      updateClear();
    },
    close,
    isOpen: () => open,
  };
}
