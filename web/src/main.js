/**
 * Start the site: load the data, build the views and keep them, the filters
 * and the address bar in step.
 */
import "./styles/main.css";
import { createAgenda } from "./agenda.js";
import { createCalendar } from "./calendar.js";
import { calendarItems, exportMilestones } from "./calendar_items.js";
import { mainParts, pressedView, shownView } from "./calendar_view.js";
import { loadAll, rankSources } from "./data.js";
import { createDetail, downloadText } from "./detail.js";
import { toEvents } from "./events.js";
import { activeFilterCount, applyFilters, defaultFilters, withKnownRankSource } from "./filters.js";
import { createFilterPanel } from "./filters_ui.js";
import { sheetRelease } from "./gestures.js";
import { buildIcs } from "./ics.js";
import { countryName, t, typeLabels } from "./i18n.js";
import { createMiniCalendar, createMonthGrid } from "./month_grid.js";
import { eventsByDay, localToday, nextSelection, sameMonth } from "./month_math.js";
import { isPhone, saveSidebar, sidebarLayout, storedSidebar } from "./sidebar_state.js";
import { createTable } from "./table.js";
import { applyTheme, nextTheme, storedTheme } from "./theme.js";
import { formatDay } from "./timefmt.js";
import { decodeState, encodeState } from "./url_state.js";

const $ = (id) => document.getElementById(id);

/** Put the interface strings into the page. */
function translatePage() {
  for (const element of document.querySelectorAll("[data-i18n]")) element.textContent = t(element.dataset.i18n);
  for (const element of document.querySelectorAll("[data-i18n-label]")) {
    element.setAttribute("aria-label", t(element.dataset.i18nLabel));
  }
  document.title = `${t("app.title")} · ${t("app.tagline")}`;
}

/** Wire the theme button. */
function setupTheme() {
  const button = $("theme-toggle");
  let theme = storedTheme(window.localStorage);
  const show = () => {
    button.setAttribute("aria-label", t("theme.label", { name: t(`theme.${theme}`) }));
    button.title = t(`theme.${theme}`);
  };
  applyTheme(theme, document.documentElement, window.localStorage);
  show();
  button.addEventListener("click", () => {
    theme = nextTheme(theme);
    applyTheme(theme, document.documentElement, window.localStorage);
    show();
  });
}

/**
 * Wire the menu button: it folds the sidebar on wide screens and opens it
 * as a sheet from the left on phones.
 *
 * Parameters
 * ----------
 * onResize
 *     Called after the sidebar was folded or shown beside the calendar.
 *
 * Returns
 * -------
 * An object with ``apply()``, to call when the window changes size.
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
    // A sheet left open on a phone should not come back after a trip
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

  const setSheet = (open) => {
    sheetOpen = open;
    apply();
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
  return { apply };
}

/**
 * Wire the search button of narrow top bars, which opens the search field
 * over the bar.
 *
 * Parameters
 * ----------
 * field
 *     The search input.
 */
function setupSearch(field) {
  const bar = $("topbar");
  const toggle = $("search-toggle");
  const set = (open) => {
    bar.classList.toggle("searching", open);
    toggle.setAttribute("aria-expanded", String(open));
    if (open) field.focus();
  };
  toggle.addEventListener("click", () => set(true));
  $("search-cancel").addEventListener("click", () => {
    // As on iOS, Cancel clears the search and closes the field.
    if (field.value) {
      field.value = "";
      field.dispatchEvent(new Event("input"));
    }
    set(false);
    toggle.focus();
  });
  field.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && bar.classList.contains("searching")) {
      set(false);
      toggle.focus();
    }
  });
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

  const sourceIds = sources.map((source) => source.id);
  // A link may name a ranking that is not loaded. The panel cannot show it,
  // so use the default one, or the panel and the results would disagree.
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

  const panel = createFilterPanel($("filters"), {
    editions: data.editions,
    topics: data.topics,
    rankSources: sources,
    searchSlot: $("search-box"),
  }, (filters) => {
    page = { ...page, filters };
    refresh();
  });
  $("search-box").insertBefore(panel.search, $("search-cancel"));
  setupSearch(panel.search);

  function showView() {
    const where = parts();
    $("calendar").hidden = !where.calendar;
    $("phone-month").hidden = !where.phoneMonth;
    $("table-view").hidden = !where.table;
    for (const id of ["nav-prev", "nav-today", "nav-next"]) $(id).disabled = where.table;
    $("range-title").hidden = where.table;
    const pressed = pressedView(page.view, window.innerWidth);
    for (const button of $("view-switch").querySelectorAll("button")) {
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
    const count = filtered.length;
    $("result-count").textContent = count === 1 ? t("filter.results_one") : t("filter.results", { count: count.toLocaleString() });
    const active = activeFilterCount(page.filters);
    $("clear-filters").hidden = active === 0;
    const badge = $("filter-count");
    badge.hidden = active === 0;
    badge.textContent = String(active);
    $("search-toggle").classList.toggle("has-query", Boolean(page.filters.q && page.filters.q.trim()));
    $("export-ics").disabled = count === 0;
    writeUrl();
  }

  $("view-switch").addEventListener("click", (event) => {
    const button = event.target.closest("button[data-view]");
    if (!button) return;
    page = { ...page, view: button.dataset.view };
    showView();
    refresh();
  });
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
    panel.sync(page.filters);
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
    panel.sync(page.filters);
    if (next.date) {
      selected = next.date;
      calendar.gotoDate(next.date);
    }
    if (viewChanged) showView();
    refresh();
    if (next.edition && next.edition !== detail.currentId()) detail.open(next.edition);
    if (!next.edition && detail.isOpen()) detail.close();
  });

  panel.sync(page.filters);
  showView();
  refresh();
  if (page.edition) detail.open(page.edition);
}

start();
