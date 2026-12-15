/**
 * Start the site: load the data, build the views and keep them, the filters
 * and the address bar in step.
 */
import "./styles/main.css";
import { createCalendar } from "./calendar.js";
import { calendarItems, exportMilestones } from "./calendar_items.js";
import { pressedView } from "./calendar_view.js";
import { loadAll, rankSources } from "./data.js";
import { createDetail, downloadText } from "./detail.js";
import { toEvents } from "./events.js";
import { activeFilterCount, applyFilters, defaultFilters, withKnownRankSource } from "./filters.js";
import { createFilterPanel } from "./filters_ui.js";
import { buildIcs } from "./ics.js";
import { countryName, t, typeLabels } from "./i18n.js";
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

/** Open and close the filter drawer on narrow screens. */
function setupDrawer() {
  const panel = $("filters");
  const toggle = $("filters-toggle");
  const scrim = $("scrim");
  const set = (open) => {
    panel.classList.toggle("open", open);
    scrim.hidden = !open;
    toggle.setAttribute("aria-expanded", String(open));
    if (open) panel.querySelector("input, button, select")?.focus();
    else if (window.matchMedia("(max-width: 960px)").matches) toggle.focus();
  };
  toggle.addEventListener("click", () => set(!panel.classList.contains("open")));
  scrim.addEventListener("click", () => set(false));
  panel.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && panel.classList.contains("open")) set(false);
  });
  return set;
}

async function start() {
  translatePage();
  setupTheme();
  const setDrawer = setupDrawer();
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
  let writing = false;

  const context = () => ({ rankings: data.rankings, rankSource: page.filters.rankSource, now: new Date() });

  const writeUrl = () => {
    const fragment = encodeState(page, defaultRank);
    const target = fragment ? `#${fragment}` : window.location.pathname + window.location.search;
    if (`#${fragment}` === window.location.hash || (!fragment && !window.location.hash)) return;
    writing = true;
    window.history.replaceState(null, "", target);
    writing = false;
  };

  const detail = createDetail($("detail"), {
    rankings: data.rankings,
    rankSources: sources,
    topics: topicNames,
    editionsById,
    onOpen(id) {
      page = { ...page, edition: id };
      writeUrl();
    },
    onClose() {
      page = { ...page, edition: "" };
      writeUrl();
    },
    findOpener(id) {
      const root = page.view === "table" ? $("table-view") : $("calendar");
      const hit = id ? root.querySelector(`[data-edition="${CSS.escape(id)}"]`) : null;
      if (hit && hit.hasAttribute("tabindex")) return hit;
      return (hit && hit.querySelector("button")) || $("main");
    },
  });

  const openEdition = (id, from) => detail.open(id, from);

  const calendar = createCalendar($("calendar"), {
    view: page.view === "table" ? "month" : page.view,
    date: page.date,
    onEventClick: openEdition,
    onDatesChange({ title, date }) {
      $("range-title").textContent = title;
      const today = new Date();
      const thisMonth = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}`;
      page = { ...page, date: date.slice(0, 7) === thisMonth ? "" : date };
      writeUrl();
    },
  });
  const table = createTable($("table-view"), openEdition);

  const panel = createFilterPanel($("filters"), {
    editions: data.editions,
    topics: data.topics,
    rankSources: sources,
  }, (filters) => {
    page = { ...page, filters };
    refresh();
  });
  panel.onClose = () => setDrawer(false);

  function showView() {
    const isTable = page.view === "table";
    $("calendar").hidden = isTable;
    $("table-view").hidden = !isTable;
    for (const id of ["nav-prev", "nav-today", "nav-next"]) $(id).disabled = isTable;
    $("range-title").hidden = isTable;
    const pressed = pressedView(page.view, window.innerWidth);
    for (const button of $("view-switch").querySelectorAll("button")) {
      button.setAttribute("aria-pressed", String(button.dataset.view === pressed));
    }
    if (!isTable) calendar.setView(page.view);
  }

  function refresh() {
    filtered = applyFilters(data.editions, page.filters, context());
    calendar.setEvents(toEvents(filtered, { labels, types: page.filters.types }));
    if (page.view === "table") table.render(filtered, context());
    const count = filtered.length;
    $("result-count").textContent = count === 1 ? t("filter.results_one") : t("filter.results", { count: count.toLocaleString() });
    const active = activeFilterCount(page.filters);
    $("clear-filters").hidden = active === 0;
    const badge = $("filter-count");
    badge.hidden = active === 0;
    badge.textContent = String(active);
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
  $("nav-today").addEventListener("click", () => calendar.today());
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
    if (next.date) calendar.gotoDate(next.date);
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
