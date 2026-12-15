/**
 * Start the site: load the data, build the views and keep them, the filters,
 * the search and the address bar in step.
 */
import "./styles/main.css";
import { createAgenda } from "./agenda.js";
import { createCalendar } from "./calendar.js";
import { calendarItems, exportMilestones, placeText } from "./calendar_items.js";
import { mainParts, pressedView, shownView } from "./calendar_view.js";
import { loadAll, loadCatalog, rankSources } from "./data.js";
import { createDetail, downloadText } from "./detail.js";
import { toEvents } from "./events.js";
import {
  UNKNOWN, UNRANKED, activeFilterCount, applyFilters, defaultFilters, rankBucket, rankFamily, rankIn, withKnownRankSource,
} from "./filters.js";
import { createFilterBar } from "./filters_ui.js";
import { sheetRelease } from "./gestures.js";
import { buildIcs } from "./ics.js";
import { countryName, t, typeLabels } from "./i18n.js";
import { shortName } from "./model.js";
import { createMiniCalendar, createMonthGrid, formatDayWith } from "./month_grid.js";
import { eventsByDay, localToday, nextSelection, sameMonth } from "./month_math.js";
import { createSearch } from "./search_ui.js";
import { isPhone, saveSidebar, sidebarLayout, storedSidebar } from "./sidebar_state.js";
import { createTable } from "./table.js";
import { applyTheme, nextTheme, storedTheme } from "./theme.js";
import { formatDay } from "./timefmt.js";
import { daysUntil, jumpTarget, upcomingDeadlines } from "./upcoming.js";
import { decodeState, encodeState } from "./url_state.js";

const $ = (id) => document.getElementById(id);

/** Put the interface strings into the page. */
function translatePage() {
  for (const element of document.querySelectorAll("[data-i18n]")) element.textContent = t(element.dataset.i18n);
  for (const element of document.querySelectorAll("[data-i18n-label]")) {
    element.setAttribute("aria-label", t(element.dataset.i18nLabel));
  }
  for (const element of document.querySelectorAll("[data-i18n-placeholder]")) {
    element.setAttribute("placeholder", t(element.dataset.i18nPlaceholder));
  }
  document.title = `${t("app.title")} · ${t("app.tagline")}`;
}

/** Wire the theme buttons: the one in the bar and the one in the drawer. */
function setupTheme() {
  const buttons = document.querySelectorAll(".theme-toggle");
  let theme = storedTheme(window.localStorage);
  const show = () => {
    for (const button of buttons) {
      const text = button.querySelector(".theme-row-text");
      if (text) text.textContent = t("theme.row", { name: t(`theme.${theme}`) });
      else {
        button.setAttribute("aria-label", t("theme.label", { name: t(`theme.${theme}`) }));
        button.title = t(`theme.${theme}`);
      }
    }
  };
  applyTheme(theme, document.documentElement, window.localStorage);
  show();
  for (const button of buttons) {
    button.addEventListener("click", () => {
      theme = nextTheme(theme);
      applyTheme(theme, document.documentElement, window.localStorage);
      show();
    });
  }
}

/**
 * Wire the menu button: it folds the sidebar on wide screens and opens it
 * as a drawer from the left on phones.
 *
 * Parameters
 * ----------
 * onResize
 *     Called after the sidebar was folded or shown beside the calendar.
 *
 * Returns
 * -------
 * An object with ``apply()``, to call when the window changes size, and
 * ``close()``, which closes the phone drawer.
 */
function setupSidebar(onResize) {
  const root = document.documentElement;
  const sidebar = $("sidebar");
  const toggle = $("menu-toggle");
  const scrim = $("scrim");
  let docked = storedSidebar(window.localStorage);
  let sheetOpen = false;
  let mode = "";

  const apply = () => {
    let layout = sidebarLayout(window.innerWidth, docked, sheetOpen);
    // A drawer left open on a phone should not come back after a trip
    // through the wide layout.
    if (mode && layout.mode !== mode && sheetOpen) {
      sheetOpen = false;
      layout = sidebarLayout(window.innerWidth, docked, sheetOpen);
    }
    mode = layout.mode;
    const sheet = layout.mode === "sheet";
    root.classList.toggle("sidebar-collapsed", docked === "closed");
    sidebar.classList.toggle("open", sheet && layout.visible);
    scrim.hidden = !(sheet && layout.visible);
    toggle.setAttribute("aria-expanded", String(layout.visible));
  };

  const setSheet = (open, focus = true) => {
    sheetOpen = open;
    apply();
    if (!focus) return;
    if (open) $("sidebar-close").focus();
    else toggle.focus();
  };

  toggle.addEventListener("click", () => {
    if (isPhone(window.innerWidth)) {
      setSheet(!sheetOpen);
      return;
    }
    docked = docked === "closed" ? "open" : "closed";
    saveSidebar(window.localStorage, docked);
    apply();
    onResize();
  });
  $("sidebar-close").addEventListener("click", () => setSheet(false));
  scrim.addEventListener("click", () => setSheet(false));
  sidebar.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && sheetOpen && isPhone(window.innerWidth)) setSheet(false);
  });
  apply();
  return { apply, close: (focus = false) => sheetOpen && setSheet(false, focus) };
}

/**
 * Let the detail panel be dragged down by its handle on phones, where it is
 * a bottom sheet.
 *
 * Parameters
 * ----------
 * panel
 *     The detail panel.
 * close
 *     Function that closes the panel.
 */
function setupSheetDrag(panel, close) {
  let drag = null;
  panel.addEventListener("pointerdown", (event) => {
    if (!isPhone(window.innerWidth) || event.button !== 0) return;
    if (!event.target.closest(".sheet-grabber, .detail-head") || event.target.closest("button, a")) return;
    // A running slide-up animation would override the drag transform.
    for (const animation of panel.getAnimations()) animation.finish();
    drag = { id: event.pointerId, y: event.clientY, time: Date.now(), dy: 0 };
    panel.setPointerCapture(event.pointerId);
    panel.classList.add("dragging");
  });
  panel.addEventListener("pointermove", (event) => {
    if (!drag || event.pointerId !== drag.id) return;
    drag.dy = Math.max(0, event.clientY - drag.y);
    panel.style.transform = `translateY(${drag.dy}px)`;
  });
  const end = (event) => {
    if (!drag || event.pointerId !== drag.id) return;
    const done = event.type === "pointerup"
      && sheetRelease({ dy: drag.dy, dt: Date.now() - drag.time, height: panel.offsetHeight });
    drag = null;
    panel.classList.remove("dragging");
    panel.style.transform = "";
    if (done) close();
  };
  panel.addEventListener("pointerup", end);
  panel.addEventListener("pointercancel", end);
}

/**
 * Draw the upcoming deadlines of the sidebar.
 *
 * Parameters
 * ----------
 * list
 *     The ``ol`` that takes the rows.
 * empty
 *     The note shown when there is no row.
 * rows
 *     Rows from ``upcomingDeadlines``.
 * onOpen
 *     Called with an edition and its day when a row is pressed.
 */
function drawUpcoming(list, empty, rows, onOpen) {
  const now = new Date();
  list.replaceChildren();
  empty.hidden = rows.length > 0;
  for (const row of rows) {
    const item = document.createElement("li");
    const button = document.createElement("button");
    button.type = "button";
    button.className = `up-row ev-${row.type}`;
    button.dataset.edition = row.edition.id;
    const date = document.createElement("span");
    date.className = "up-date";
    const month = document.createElement("span");
    month.className = "up-month";
    month.textContent = formatDayWith(row.day, { month: "short" });
    const day = document.createElement("span");
    day.className = "up-day";
    day.textContent = String(Number(row.day.slice(8)));
    date.append(month, day);
    const text = document.createElement("span");
    text.className = "up-text";
    const name = document.createElement("span");
    name.className = "up-name";
    name.textContent = shortName(row.edition);
    const meta = document.createElement("span");
    meta.className = "up-meta";
    const left = daysUntil(row.at, now);
    const when = left === 0 ? t("upcoming.today") : left === 1 ? t("upcoming.tomorrow") : t("upcoming.in_days", { count: left });
    meta.textContent = `${t(`type.${row.type}`)} · ${when}`;
    text.append(name, meta);
    button.append(date, text);
    button.addEventListener("click", () => onOpen(row.edition, row.day, button));
    item.append(button);
    list.append(item);
  }
}

async function start() {
  translatePage();
  setupTheme();
  // Set up the sidebar first, so the layout is right before the data comes.
  let onSidebarResize = () => {};
  const sidebar = setupSidebar(() => onSidebarResize());
  const status = $("status");
  status.textContent = t("app.loading");

  let data;
  try {
    data = await loadAll();
  } catch (error) {
    console.error(error);
    status.textContent = t("app.load_error");
    return;
  }
  status.textContent = "";

  if (data.demo) {
    const banner = $("demo-banner");
    banner.textContent = t("app.demo");
    banner.hidden = false;
  }
  const updated = data.generatedAt ? formatDay(String(data.generatedAt).slice(0, 10)) : null;
  if (updated) $("updated").textContent = ` · ${t("app.updated", { date: updated })}`;

  const sources = rankSources(data.rankings);
  const defaultRank = sources[0] ? sources[0].id : null;
  const labels = typeLabels();
  const editionsById = new Map(data.editions.map((edition) => [edition.id, edition]));
  const topicNames = new Map(data.topics.map((topic) => [topic.id, topic.en]));
  // Search leaves out journals, test listings and the like, as the calendar
  // does by default.
  const searchable = applyFilters(data.editions, defaultFilters(defaultRank), { rankings: data.rankings });

  const sourceIds = sources.map((source) => source.id);
  // A link may name a ranking that is not loaded. The bar cannot show it,
  // so use the default one, or the bar and the results would disagree.
  const readUrl = () => {
    const next = decodeState(window.location.hash, defaultRank);
    return { ...next, filters: withKnownRankSource(next.filters, sourceIds, defaultRank) };
  };

  let page = readUrl();
  let filtered = [];
  let byDay = new Map();
  let writing = false;
  let today = localToday(new Date());
  // The day picked in the phone grid or the mini calendar, and a day of the
  // period the calendar shows.
  let selected = page.date || today;
  let shown = selected;

  const context = () => ({ rankings: data.rankings, rankSource: page.filters.rankSource, now: new Date() });
  const parts = () => mainParts(page.view, window.innerWidth);

  const writeUrl = () => {
    const fragment = encodeState(page, defaultRank);
    const target = fragment ? `#${fragment}` : window.location.pathname + window.location.search;
    if (`#${fragment}` === window.location.hash || (!fragment && !window.location.hash)) return;
    writing = true;
    window.history.replaceState(null, "", target);
    writing = false;
  };

  /**
   * Keep a day in the address, except a day of the current month, where
   * the calendar opens anyway.
   *
   * Parameters
   * ----------
   * day
   *     Day as ``YYYY-MM-DD``.
   */
  const keepDate = (day) => {
    page = { ...page, date: sameMonth(day, today) ? "" : day };
    writeUrl();
  };

  const detailScrim = $("detail-scrim");
  const detail = createDetail($("detail"), {
    rankings: data.rankings,
    rankSources: sources,
    topics: topicNames,
    editionsById,
    onOpen(id) {
      detailScrim.hidden = false;
      page = { ...page, edition: id };
      writeUrl();
    },
    onClose() {
      detailScrim.hidden = true;
      page = { ...page, edition: "" };
      writeUrl();
    },
    findOpener(id) {
      const where = parts();
      const root = where.table ? $("table-view") : where.phoneMonth ? $("agenda") : $("calendar");
      const hit = id ? root.querySelector(`[data-edition="${CSS.escape(id)}"]`) : null;
      if (hit && (hit.matches("button") || hit.hasAttribute("tabindex"))) return hit;
      return (hit && hit.querySelector("button")) || $("main");
    },
  });
  detailScrim.addEventListener("click", () => detail.close());
  setupSheetDrag($("detail"), () => detail.close());

  const openEdition = (id, from) => detail.open(id, from);

  /**
   * Select a day and move the calendar to it.
   *
   * Parameters
   * ----------
   * day
   *     Day as ``YYYY-MM-DD``.
   */
  const pickDay = (day) => {
    selected = day;
    if (!sameMonth(day, shown)) shown = day;
    calendar.gotoDate(day);
    keepDate(day);
    drawDays();
  };

  /**
   * Show an edition: move the calendar to its next date and open it.
   *
   * Parameters
   * ----------
   * edition
   *     Edition summary.
   * day
   *     Day to show, or empty to use the edition's next date.
   * from
   *     Element that gets the focus back when the details close, or null.
   */
  const showEdition = (edition, day = "", from = null) => {
    const target = day || (jumpTarget(edition, new Date()) || {}).day;
    if (target && !parts().table) pickDay(target);
    sidebar.close();
    detail.open(edition.id, from);
  };

  const mini = createMiniCalendar($("mini-cal"), { onPick: pickDay });
  const phoneGrid = createMonthGrid($("phone-grid"), {
    variant: "phone",
    labelledBy: "range-title",
    weeks: "auto",
    selectOnFocus: true,
    onPick: pickDay,
    onLeave: pickDay,
    onSwipe(direction) {
      if (direction === "next") calendar.next();
      else calendar.prev();
      phoneGrid.slide(direction);
    },
  });
  const agenda = createAgenda($("agenda"), openEdition);

  /** Draw the mini calendar, and the phone grid and agenda when shown. */
  function drawDays() {
    const state = { selected, today, byDay };
    mini.sync({ ...state, shown });
    if (!parts().phoneMonth) return;
    phoneGrid.render({ ...state, month: shown });
    agenda.render(selected, byDay.get(selected) || []);
  }

  const calendar = createCalendar($("calendar"), {
    view: page.view === "table" ? "month" : page.view,
    date: page.date,
    onEventClick: openEdition,
    onDatesChange({ title, date }) {
      $("range-title").textContent = title;
      today = localToday(new Date());
      $("today-day").textContent = String(Number(today.slice(8)));
      shown = date;
      selected = nextSelection(selected, date, today);
      // A week is kept by the calendar's own day, a month by the day picked
      // in it, so a link opens on the same selection.
      keepDate(shownView(page.view, window.innerWidth) === "week" ? date : selected);
      drawDays();
    },
  });
  onSidebarResize = () => calendar.resize();
  // The calendar fills its area, so measure it again when the area changes,
  // for example when the sidebar folds or the banner shows.
  if ("ResizeObserver" in window) {
    let frame = 0;
    new ResizeObserver(() => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => calendar.resize());
    }).observe($("calendar"));
  }
  const table = createTable($("table-view"), openEdition);

  const filterBar = createFilterBar($("filterbar"), $("filter-popover"), {
    editions: data.editions,
    topics: data.topics,
    rankSources: sources,
    rankings: data.rankings,
  }, (filters) => {
    page = { ...page, filters };
    refresh();
  });

  /** Rank to show beside an edition: the chosen table, else the latest. */
  const rankText = (edition) => {
    const source = page.filters.rankSource;
    let rank = rankIn(edition, source, data.rankings);
    let family = rankFamily(source, data.rankings);
    if (!rank && edition.rank_latest && edition.rank_latest.match !== "none") {
      rank = edition.rank_latest.rank;
      family = rankFamily(edition.rank_latest.source, data.rankings);
    }
    const bucket = rankBucket(rank, family);
    return bucket === UNKNOWN || bucket === UNRANKED ? null : bucket;
  };

  const searchBox = createSearch({
    box: $("search-box"),
    input: $("search-input"),
    panel: $("search-panel"),
    clear: $("search-clear"),
    cancel: $("search-cancel"),
    toggle: $("search-toggle"),
  }, {
    editions: () => searchable,
    loadCatalog: () => loadCatalog(),
    rankOf: rankText,
    placeOf: (edition) => placeText(edition, countryName),
    sourceLabel: (id) => filterBar.sourceLabel(id),
    countFor: (query) => applyFilters(data.editions, { ...page.filters, q: query }, context()).length,
    currentQuery: () => page.filters.q,
    onApply(query) {
      page = { ...page, filters: { ...page.filters, q: query } };
      filterBar.sync(page.filters);
      refresh();
    },
    onChoose(edition) {
      // A choice shows that conference, so a text filter from before goes.
      if (page.filters.q) {
        page = { ...page, filters: { ...page.filters, q: "" } };
        filterBar.sync(page.filters);
        refresh();
      }
      showEdition(edition);
    },
  });

  const viewButtons = document.querySelectorAll("#view-switch [data-view], #drawer-views [data-view]");

  function showView() {
    const where = parts();
    $("calendar").hidden = !where.calendar;
    $("phone-month").hidden = !where.phoneMonth;
    $("table-view").hidden = !where.table;
    for (const id of ["nav-prev", "nav-today", "nav-next"]) $(id).disabled = where.table;
    $("range-title").hidden = where.table;
    document.body.dataset.view = shownView(page.view, window.innerWidth);
    const pressed = pressedView(page.view, window.innerWidth);
    for (const button of viewButtons) {
      button.setAttribute("aria-pressed", String(button.dataset.view === pressed));
    }
    if (!where.table) calendar.setView(page.view);
    drawDays();
  }

  function refresh() {
    filtered = applyFilters(data.editions, page.filters, context());
    const events = toEvents(filtered, { labels, types: page.filters.types });
    byDay = eventsByDay(events);
    calendar.setEvents(events);
    if (page.view === "table") table.render(filtered, context());
    drawDays();
    drawUpcoming($("upcoming-list"), $("upcoming-empty"), upcomingDeadlines(filtered, new Date(), 6), showEdition);
    const count = filtered.length;
    $("result-count").textContent = count === 1 ? t("filter.results_one") : t("filter.results", { count: count.toLocaleString() });
    $("clear-filters").hidden = activeFilterCount(page.filters) === 0;
    $("export-ics").disabled = count === 0;
    searchBox.sync(page.filters.q);
    writeUrl();
  }

  for (const button of viewButtons) {
    button.addEventListener("click", () => {
      page = { ...page, view: button.dataset.view };
      showView();
      refresh();
      // Back to the menu button, as the drawer closes over the new view.
      if (button.closest("#drawer-views")) sidebar.close(true);
    });
  }
  $("nav-prev").addEventListener("click", () => calendar.prev());
  $("nav-next").addEventListener("click", () => calendar.next());
  $("nav-today").addEventListener("click", () => {
    today = localToday(new Date());
    selected = today;
    shown = today;
    calendar.today();
    keepDate(today);
    drawDays();
  });
  $("clear-filters").addEventListener("click", () => {
    page = { ...page, filters: defaultFilters(defaultRank) };
    filterBar.sync(page.filters);
    refresh();
    // The button hides itself, so give focus to the next control.
    const next = $("export-ics");
    (next.disabled ? $("main") : next).focus();
  });
  $("export-ics").addEventListener("click", () => {
    const items = [];
    for (const edition of filtered) {
      const milestones = exportMilestones(edition, page.filters.types);
      items.push(...calendarItems(edition, milestones, { labels, siteUrl: window.location.href, countryName }));
    }
    if (items.length) downloadText(buildIcs(items, { name: t("app.title") }), "cfp-tracker.ics");
  });

  // "/" focuses the search, as in many web apps.
  document.addEventListener("keydown", (event) => {
    if (event.key !== "/" || event.ctrlKey || event.metaKey || event.altKey) return;
    const target = event.target;
    if (target.closest && target.closest("input, select, textarea, [contenteditable]")) return;
    event.preventDefault();
    if (isPhone(window.innerWidth)) $("search-toggle").click();
    else $("search-input").focus();
  });

  let resizeTimer = null;
  window.addEventListener("resize", () => {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(() => {
      sidebar.apply();
      calendar.resize();
      showView();
    }, 150);
  });

  window.addEventListener("hashchange", () => {
    if (writing) return;
    const next = readUrl();
    const viewChanged = next.view !== page.view;
    page = { ...next, date: next.date || page.date };
    filterBar.sync(page.filters);
    if (next.date) {
      selected = next.date;
      calendar.gotoDate(next.date);
    }
    if (viewChanged) showView();
    refresh();
    if (next.edition && next.edition !== detail.currentId()) detail.open(next.edition);
    if (!next.edition && detail.isOpen()) detail.close();
  });

  filterBar.sync(page.filters);
  showView();
  refresh();
  if (page.edition) detail.open(page.edition);
}

start();
