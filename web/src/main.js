/**
 * Start the site: load the data, build the views and keep them, the filters,
 * the search and the address bar in step.
 *
 * The page has a top bar (logo, search, theme), a calendar head (title,
 * arrows, Today, Filters, Month or Year) and the calendar under it. On
 * phones the month is a compact grid with the dates of the picked day under
 * it, and Today, Filters and the view switch sit in a bar at the bottom.
 */
import "./styles/main.css";
import { createAgenda } from "./agenda.js";
import { createCalendar } from "./calendar.js";
import { placeText } from "./calendar_items.js";
import { mainParts, pageKey, shownView } from "./calendar_view.js";
import { createStore, dataUpdatedAt, loadCatalog, loadManifest, prefetchEditions, rankSources } from "./data.js";
import { addMonths } from "./data_codec.js";
import { createDayList } from "./day_list.js";
import { createDetail } from "./detail.js";
import { toEvents } from "./events.js";
import {
  UNKNOWN, UNRANKED, applyFilters, defaultFilters, rankBucket, rankFamily, rankIn, shownTypes, tierSources, withKnownRankSource,
} from "./filters.js";
import { createFilters } from "./filters_ui.js";
import { sheetRelease } from "./gestures.js";
import { countryName, t, typeLabels } from "./i18n.js";
import { shortName } from "./model.js";
import { createMonthGrid, formatDayWith } from "./month_grid.js";
import { eventsByDay, localToday, monthStart, nextSelection, sameMonth } from "./month_math.js";
import { flashDay, goToDate, setDateHandler } from "./nav.js";
import { watchPrefetch } from "./prefetch.js";
import { isPhone } from "./screen.js";
import { createSearch } from "./search_ui.js";
import { applyTheme, nextTheme, storedTheme } from "./theme.js";
import { formatDay } from "./timefmt.js";
import { afterMotion, followSwipe, followWheel, isMoving, slideOnChange, whenIdle, zoomView } from "./transitions.js";
import { daysUntil, searchTarget, upcomingDeadlines } from "./upcoming.js";
import { decodeState, encodeState } from "./url_state.js";
import { addYears, yearOf } from "./year_math.js";
import { createYearView } from "./year_view.js";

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
  document.title = t("app.title");
}

/** Wire the theme button of the bar. */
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
 * Rows of the next deadlines, listed in the search panel before anything
 * is typed.
 *
 * Parameters
 * ----------
 * rows
 *     Rows from ``upcomingDeadlines``.
 * placeOf
 *     Function from an edition to its place text.
 *
 * Returns
 * -------
 * Rows for the search panel.
 */
function upcomingRows(rows, placeOf) {
  const now = new Date();
  return rows.map((row) => {
    const left = daysUntil(row.at, now);
    const when = left === 0 ? t("upcoming.today") : left === 1 ? t("upcoming.tomorrow") : t("upcoming.in_days", { count: left });
    return {
      id: `upcoming:${row.edition.id}`,
      kind: "upcoming",
      edition: row.edition,
      day: row.day,
      type: row.type,
      month: formatDayWith(row.day, { month: "short" }),
      dayNumber: String(Number(row.day.slice(8))),
      title: shortName(row.edition),
      titleMarks: [],
      name: "",
      nameMarks: [],
      when: `${t(`type.${row.type}`)} ${when}`,
      place: placeOf(row.edition),
    };
  });
}

async function start() {
  translatePage();
  setupTheme();
  const status = $("status");
  status.textContent = t("app.loading");

  // Only a small manifest comes first. The editions come a month or a year
  // at a time as the calendar needs them, and all of them for search.
  let manifest;
  try {
    manifest = await loadManifest();
  } catch (error) {
    console.error(error);
    status.textContent = t("app.load_error");
    return;
  }
  status.textContent = "";
  const store = createStore(manifest);
  const data = {
    demo: Boolean(manifest.demo),
    generatedAt: manifest.generated_at || null,
    dataUpdatedAt: dataUpdatedAt(manifest),
    rankings: manifest.rankings,
    topics: manifest.topics,
    facets: manifest.facets,
  };

  if (data.demo) {
    const banner = $("demo-banner");
    banner.textContent = t("app.demo");
    banner.hidden = false;
  }
  const updated = data.dataUpdatedAt ? formatDay(String(data.dataUpdatedAt).slice(0, 10)) : null;
  if (updated) {
    $("updated").textContent = t("app.updated", { date: updated });
    $("updated").hidden = false;
  }

  const sources = rankSources(data.rankings);
  // The rank filter offers tier tables only. Field ratings show in the detail.
  const filterSources = tierSources(sources);
  const defaultRank = filterSources[0] ? filterSources[0].id : null;
  const labels = typeLabels();
  const editionsById = store.byId;
  const topicNames = new Map(data.topics.map((topic) => [topic.id, topic.en]));
  // Search leaves out journals, test listings and the like, as the calendar
  // does by default, but finds unranked conferences too. Choosing one opens
  // its details even when "ranked only" hides it on the calendar. It reads
  // every edition, loaded when search is first used.
  const searchFilters = () => ({ ...defaultFilters(defaultRank), rankedOnly: false });
  let searchable = [];
  const loadSearch = () => store.loadSearch().then(
    () => {
      searchable = applyFilters(store.editions(), searchFilters(), { rankings: data.rankings });
      // Every edition is known now, so the next deadlines are complete.
      refresh();
    },
    (error) => {
      // Search still works on the editions loaded so far.
      console.error(error);
      searchable = applyFilters(store.editions(), searchFilters(), { rankings: data.rankings });
    },
  );

  const sourceIds = filterSources.map((source) => source.id);
  // A link may name a ranking that is not loaded. The panel cannot show it,
  // so use the default one, or the panel and the calendar would disagree.
  const readUrl = () => {
    const next = decodeState(window.location.hash, defaultRank);
    return { ...next, filters: withKnownRankSource(next.filters, sourceIds, defaultRank) };
  };

  let page = readUrl();
  let filtered = [];
  let byDay = new Map();
  /** Events of the month calendar, and the list it was last given. */
  let calendarEvents = [];
  let calendarFed = null;
  const NO_EVENTS = [];
  let writing = false;
  let today = localToday(new Date());
  // The day picked in the phone grid, and a day of the month or year shown.
  let selected = page.date || today;
  let shown = selected;

  const context = () => ({ rankings: data.rankings, rankSource: page.filters.rankSource, now: new Date() });
  const view = () => shownView(page.view);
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
   * Keep a day in the address, except one of the month or the year that
   * opens anyway.
   *
   * Parameters
   * ----------
   * day
   *     Day as ``YYYY-MM-DD``.
   */
  const keepDate = (day) => {
    const current = view() === "year" ? yearOf(day) === yearOf(today) : sameMonth(day, today);
    page = { ...page, date: current ? "" : day };
    writeUrl();
  };

  const detailScrim = $("detail-scrim");
  const detail = createDetail($("detail"), {
    rankings: data.rankings,
    rankSources: sources,
    topics: topicNames,
    editionsById,
    onGoToDate(day) {
      goToDate(day);
      // On a phone the sheet covers the calendar, so it makes way.
      if (isPhone(window.innerWidth)) detail.close();
    },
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
      if (where.year) return $("year-view").querySelector('td[tabindex="0"]') || $("main");
      const root = where.phoneMonth ? $("agenda") : $("calendar");
      const hit = id ? root.querySelector(`[data-edition="${CSS.escape(id)}"]`) : null;
      if (hit && (hit.matches("button") || hit.hasAttribute("tabindex"))) return hit;
      return (hit && hit.querySelector("button")) || $("main");
    },
  });
  detailScrim.addEventListener("click", () => detail.close());
  // Ask for a conference's record before its details open.
  const prefetchShown = watchPrefetch(document, prefetchEditions);
  setupSheetDrag($("detail"), () => detail.close());

  /**
   * Open the details of an edition, loading its summary first when no
   * loaded part holds it, as for a link to an edition of another month.
   *
   * Parameters
   * ----------
   * id
   *     Edition id.
   * from
   *     Element to give focus back to on close, or ``null``.
   */
  const openEdition = (id, from = null) => {
    if (editionsById.has(id)) {
      detail.open(id, from);
      return;
    }
    store.findEdition(id).then(() => detail.open(id, from), () => detail.open(id, from));
  };
  const dayList = createDayList($("day-popover"), openEdition);

  /** Name of the month or the year shown, in the calendar head. */
  const drawTitle = () => {
    $("range-title").textContent = view() === "year"
      ? String(yearOf(shown))
      : formatDayWith(monthStart(shown), { month: "long", year: "numeric" });
    slideOnChange(view(), pageKey(view(), shown));
  };

  const phoneGrid = createMonthGrid($("phone-grid"), {
    labelledBy: "range-title",
    weeks: "auto",
    selectOnFocus: true,
    onPick: (day) => pickDay(day),
    onLeave: (day) => pickDay(day),
    onSwipe(direction) {
      move(direction === "next" ? 1 : -1);
    },
  });
  const agenda = createAgenda($("agenda"), openEdition);

  const yearView = createYearView($("year-view"), {
    onPickDay(day, cell) {
      dayList.open(day, byDay.get(day) || [], cell);
    },
    onPickMonth(day) {
      // The year is not drawn again for the month that opens over it.
      pickDay(sameMonth(day, today) ? today : day, false);
      setView("month");
      $("main").focus({ preventScroll: true });
    },
    onSwipe(direction) {
      move(direction === "next" ? 1 : -1);
    },
  });

  /** Draw the parts drawn by the site itself: the phone month and the year. */
  function drawDays() {
    const where = parts();
    if (where.phoneMonth) {
      phoneGrid.render({ selected, today, byDay, month: shown });
      agenda.render(selected, byDay.get(selected) || []);
    }
    if (where.year) drawYear();
    else prepareYear();
    ensureView();
  }

  /** What the year view was drawn from, to skip drawing it the same again. */
  let yearDrawn = { key: "", byDay: null };
  /**
   * Draw the year view, unless it already shows the same year from the same
   * data. The month view draws it ahead, so the zoom out to the year only
   * shows it.
   */
  function drawYear() {
    const types = shownTypes(page.filters);
    const key = `${yearOf(shown)} ${today} ${types.join(",")}`;
    if (key === yearDrawn.key && byDay === yearDrawn.byDay) return;
    yearView.render({ shown, today, byDay, types });
    yearDrawn = { key, byDay };
  }

  let preparing = false;
  /**
   * Draw the hidden year view once the browser is idle and nothing moves.
   * Safari, with no idle callback, would come back 300 ms into a slide, so
   * the wait starts again once the slide has ended.
   */
  function prepareYear() {
    if (preparing) return;
    preparing = true;
    const later = window.requestIdleCallback || ((job) => setTimeout(job, 300));
    const calm = () => later(() => {
      if (isMoving()) {
        afterMotion(calm);
        return;
      }
      preparing = false;
      if (!parts().year) drawYear();
    }, { timeout: 2000 });
    calm();
  }

  /**
   * Parts of the data the shown view needs: the shown month first and the
   * months beside it, whose first and last days the grid also shows, or the
   * shown year.
   *
   * Returns
   * -------
   * ``{ key, first, rest }``, where ``first`` and ``rest`` are needs for
   * ``store.covers``.
   */
  function viewNeed() {
    if (view() === "year") {
      const year = String(yearOf(shown));
      return { key: `y${year}`, first: { year }, rest: { months: [] } };
    }
    const month = String(shown).slice(0, 7);
    return { key: `m${month}`, first: { months: [month] }, rest: { months: [addMonths(month, -1), addMonths(month, 1)] } };
  }

  /** Show the loading note while the shown view waits for its data. */
  const setLoading = (on) => {
    status.textContent = on ? t("app.loading") : "";
    $("main").setAttribute("aria-busy", String(on));
  };

  let loadingKey = null;
  /** Day whose month the year view scrolls into sight once it is drawn. */
  let revealDay = "";
  /**
   * Load what the shown view needs, then draw again. Filters run on the
   * loaded editions, which hold every edition with a date in the view.
   */
  function ensureView() {
    const need = viewNeed();
    const covered = store.covers(need.first) && store.covers(need.rest);
    if (covered) {
      // Also clears a loading error once the view has what it needs.
      if (loadingKey !== null || status.textContent) {
        loadingKey = null;
        setLoading(false);
      }
      prefetch();
      prefetchShown([$("agenda"), $("calendar")]);
      if (revealDay) requestAnimationFrame(() => afterMotion(revealToday));
      return;
    }
    if (loadingKey === need.key) return;
    loadingKey = need.key;
    setLoading(true);
    const load = (part) => (part.year ? store.loadYear(part.year) : store.loadMonths(part.months));
    // The shown month starts first, the months beside it right after.
    const first = load(need.first);
    const rest = load(need.rest).catch((error) => console.warn(error));
    // Data that comes while a page slides or a view zooms is drawn once the
    // motion ends, so the motion never waits for it.
    first.then(() => {
      if (loadingKey === need.key) afterMotion(refresh);
      return rest;
    }).then(() => {
      if (loadingKey !== need.key) return;
      loadingKey = null;
      setLoading(false);
      afterMotion(refresh);
    }, (error) => {
      console.error(error);
      if (loadingKey !== need.key) return;
      loadingKey = null;
      $("main").setAttribute("aria-busy", "false");
      status.textContent = t("app.load_error");
    });
  }

  /** Pages being loaded ahead, as a key, so they are asked for once. */
  let prefetching = "";
  /**
   * Load ahead, once the browser is idle, what the next motion will need,
   * so it finds its data and nothing is drawn while it runs. In the month:
   * the whole shown year, for the zoom out to the year, then the months two
   * away, for the next swipe, where they fall in another year. In the year:
   * the years beside it.
   */
  function prefetch() {
    let need;
    if (view() === "year") {
      const year = yearOf(shown);
      need = [{ year: String(year + 1) }, { year: String(year - 1) }];
    } else {
      const month = String(shown).slice(0, 7);
      need = [{ year: String(yearOf(shown)) }, { months: [addMonths(month, -2), addMonths(month, 2)] }];
    }
    if (need.every((part) => store.covers(part))) return;
    const key = JSON.stringify(need);
    if (key === prefetching) return;
    prefetching = key;
    const load = (part) => (part.year ? store.loadYear(part.year) : store.loadMonths(part.months));
    const later = window.requestIdleCallback || ((job) => setTimeout(job, 300));
    // Only once the motion has ended: a part that arrives is decoded at
    // once, and Safari, with no idle callback, would start it 300 ms after
    // a swipe, in the last frames of the slide.
    later(() => afterMotion(() => {
      // One after the other, as a loaded year may already hold the months.
      need.reduce((done, part) => done.then(() => load(part)), Promise.resolve())
        .then(() => afterMotion(refresh), (error) => console.warn(error))
        .finally(() => {
          if (prefetching === key) prefetching = "";
        });
    }), { timeout: 2000 });
  }

  /**
   * Give the month calendar its events only while it shows. Hidden behind
   * the phone month or the year, it would draw hundreds of events on each
   * change of page, in the middle of the slide.
   */
  function feedCalendar() {
    const events = parts().calendar ? calendarEvents : NO_EVENTS;
    if (events === calendarFed) return;
    calendarFed = events;
    calendar.setEvents(events);
    prepareMonthSides();
  }

  /** Draw the months beside the one shown while the browser is idle. */
  function prepareMonthSides() {
    whenIdle(async () => {
      if (view() !== "year" && parts().calendar && !isPhone(window.innerWidth)) {
        // Put off while a page moves, and tried again once it is still.
        if (!(await calendar.prepareSides(() => !isMoving()))) prepareMonthSides();
      }
    });
  }

  const calendar = createCalendar($("calendar"), {
    date: page.date,
    onEventClick: openEdition,
    onDatesChange({ date }) {
      today = localToday(new Date());
      // In the year view the month calendar only follows along, hidden.
      if (view() === "year") return;
      shown = date;
      selected = nextSelection(selected, date, today);
      keepDate(selected);
      drawTitle();
      drawDays();
      prepareMonthSides();
    },
  });
  // On a touch screen wider than a phone, as an iPad, the month follows a
  // finger sideways as the phone month does.
  followSwipe($("calendar"), () => $("calendar"), (direction) => move(direction === "next" ? 1 : -1),
    (step) => calendar.side(step), { fitHeight: true });
  // The calendar fills its area, so measure it again when the area changes,
  // for example when the banner or the row of filters shows.
  if ("ResizeObserver" in window) {
    let frame = 0;
    new ResizeObserver(() => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => calendar.resize());
    }).observe($("calendar"));
  }

  /**
   * Select a day and move the calendar to it.
   *
   * Parameters
   * ----------
   * day
   *     Day as ``YYYY-MM-DD``.
   * draw
   *     Whether to draw the view now. A change of view right after draws
   *     it anyway.
   */
  function pickDay(day, draw = true) {
    selected = day;
    shown = day;
    calendar.gotoDate(day);
    keepDate(day);
    if (!draw) return;
    drawTitle();
    drawDays();
  }

  /**
   * Scroll the month of ``revealDay`` into sight in the year view. While
   * the year's data still loads it is done again once the data is drawn,
   * so a month drawn anew never leaves it half done.
   */
  function revealToday() {
    if (!revealDay) return;
    if (view() !== "year" || yearOf(shown) !== yearOf(revealDay)) {
      revealDay = "";
      return;
    }
    const tools = $("cal-tools");
    const covered = getComputedStyle(tools).position === "fixed"
      ? Math.max(0, window.innerHeight - tools.getBoundingClientRect().top)
      : 0;
    yearView.reveal(revealDay, covered);
    if (loadingKey === null) revealDay = "";
  }

  // Jump to a day from the search or the details: load its month first, so
  // its events are there when it shows, then the month view, then mark it.
  setDateHandler(async (day) => {
    const month = day.slice(0, 7);
    const missing = !store.covers({ months: [month] });
    if (missing) {
      setLoading(true);
      await store.loadMonths([month]).catch((error) => console.warn(error));
    }
    if (view() === "year") {
      pickDay(day, false);
      setView("month");
    } else {
      pickDay(day);
    }
    if (missing) refresh();
    afterMotion(() => requestAnimationFrame(() => flashDay(document, day)));
  });

  /**
   * Show an edition: move the calendar to a date of it and open it.
   *
   * Parameters
   * ----------
   * edition
   *     Edition summary.
   * day
   *     Day to show, or empty to use the edition's next date.
   */
  function showEdition(edition, day = "") {
    const target = day || searchTarget(edition, new Date(), shownTypes(page.filters));
    if (!editionsById.has(edition.id)) editionsById.set(edition.id, edition);
    if (target) goToDate(target);
    detail.open(edition.id, null);
  }

  /**
   * Go to the next or the previous month or year.
   *
   * Parameters
   * ----------
   * step
   *     1 for the next, -1 for the previous.
   */
  function move(step) {
    if (view() === "year") {
      dayList.close(false);
      shown = addYears(shown, step);
      selected = shown;
      calendar.gotoDate(shown);
      keepDate(shown);
      drawTitle();
      drawDays();
      return;
    }
    if (step > 0) calendar.next();
    else calendar.prev();
  }

  const filters = createFilters({
    button: $("filter-button"),
    badge: $("filter-badge"),
    panel: $("filter-panel"),
    chips: $("active-filters"),
  }, {
    get editions() {
      return store.editions();
    },
    topics: data.topics,
    rankSources: filterSources,
    rankings: data.rankings,
    facets: data.facets,
  }, (next) => {
    page = { ...page, filters: next };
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
  const placeOf = (edition) => placeText(edition, countryName);

  const searchBox = createSearch({
    box: $("search-box"),
    input: $("search-input"),
    panel: $("search-panel"),
    clear: $("search-clear"),
    cancel: $("search-cancel"),
    toggle: $("search-toggle"),
  }, {
    editions: () => searchable,
    loadCatalog: () => Promise.all([loadCatalog(), loadSearch()]).then(([catalog]) => catalog),
    rankOf: rankText,
    placeOf,
    sourceLabel: (id) => filters.sourceLabel(id),
    countFor: (query) => applyFilters(store.editions(), { ...page.filters, q: query }, context()).length,
    currentQuery: () => page.filters.q,
    suggestions: () => upcomingRows(upcomingDeadlines(filtered, new Date(), 6), placeOf),
    onApply(query) {
      page = { ...page, filters: { ...page.filters, q: query } };
      filters.sync(page.filters);
      refresh();
    },
    onChoose(edition, day) {
      // A choice shows that conference, so a text filter from before goes.
      if (page.filters.q) {
        page = { ...page, filters: { ...page.filters, q: "" } };
        filters.sync(page.filters);
        refresh();
      }
      showEdition(edition, day);
    },
  });

  const viewButtons = document.querySelectorAll("#view-switch [data-view]");

  /**
   * Switch between the month and the year.
   *
   * Parameters
   * ----------
   * next
   *     ``month`` or ``year``.
   */
  function setView(next) {
    zoomView(view(), shownView(next), pageKey("month", shown), () => {
      page = { ...page, view: shownView(next) };
      dayList.close(false);
      showView();
      keepDate(view() === "year" ? shown : selected);
    });
  }

  function showView() {
    const where = parts();
    $("calendar").hidden = !where.calendar;
    $("phone-month").hidden = !where.phoneMonth;
    $("year-view").hidden = !where.year;
    document.body.dataset.view = view();
    for (const button of viewButtons) {
      button.setAttribute("aria-pressed", String(button.dataset.view === view()));
    }
    feedCalendar();
    if (where.calendar) calendar.resize();
    drawTitle();
    drawDays();
  }

  function refresh() {
    filtered = applyFilters(store.editions(), page.filters, context());
    const events = toEvents(filtered, { labels, types: shownTypes(page.filters) });
    byDay = eventsByDay(events);
    calendarEvents = events;
    feedCalendar();
    drawDays();
    searchBox.sync(page.filters.q);
    writeUrl();
  }

  for (const button of viewButtons) {
    button.addEventListener("click", () => setView(button.dataset.view));
  }
  $("nav-prev").addEventListener("click", () => move(-1));
  $("nav-next").addEventListener("click", () => move(1));
  $("nav-today").addEventListener("click", () => {
    today = localToday(new Date());
    pickDay(today);
    // In the year, once the year has slid in and settled, show this month.
    // The frame lets the slide start, so the scroll waits for its end.
    if (view() === "year") {
      revealDay = today;
      requestAnimationFrame(() => afterMotion(revealToday));
    }
  });

  // The wheel or two fingers on a trackpad pull the next page in, down
  // for the next. The year coming in is drawn, a month is named.
  followWheel($("main"), (direction) => move(direction === "next" ? 1 : -1), {
    neighbour(step, box) {
      const sign = step === "next" ? 1 : -1;
      if (view() === "year") {
        const grid = yearView.side(step);
        if (!grid) return null;
        const page = box.cloneNode(false);
        page.removeAttribute("id");
        page.removeAttribute("aria-label");
        const legend = box.querySelector(":scope > .year-legend");
        if (legend) page.append(legend.cloneNode(true));
        page.append(grid);
        return page;
      }
      // The month beside, drawn like the one shown, as on a phone.
      const month = calendar.side(step);
      if (month) return month;
      const label = document.createElement("p");
      label.className = "cfp-pull-label";
      label.style.alignItems = sign > 0 ? "flex-start" : "flex-end";
      label.style.padding = "24px 0";
      label.textContent = formatDayWith(`${addMonths(shown, sign)}-01`, { month: "long", year: "numeric" });
      return label;
    },
  });

  // Page Up and Page Down turn the page, and so do the arrows while no
  // control has the focus. A grid with the focus moves its own day.
  document.addEventListener("keydown", (event) => {
    if (event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    const target = event.target;
    const idle = target === document.body || target === document.documentElement || target === $("main");
    let step = 0;
    if (event.key === "PageDown") step = 1;
    else if (event.key === "PageUp") step = -1;
    else if (idle && event.key === "ArrowRight") step = 1;
    else if (idle && event.key === "ArrowLeft") step = -1;
    if (!step) return;
    if (target.closest && target.closest("input, select, textarea, [contenteditable], [role=dialog], [role=listbox], .popover")) return;
    event.preventDefault();
    move(step);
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
  let wasPhone = isPhone(window.innerWidth);
  window.addEventListener("resize", () => {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(() => {
      // Only a change of layout needs the views drawn again.
      if (isPhone(window.innerWidth) !== wasPhone) {
        wasPhone = isPhone(window.innerWidth);
        showView();
      }
      calendar.resize();
    }, 150);
  });

  window.addEventListener("hashchange", () => {
    if (writing) return;
    const next = readUrl();
    const viewChanged = next.view !== page.view;
    page = { ...next, date: next.date || page.date };
    filters.sync(page.filters);
    if (next.date) {
      selected = next.date;
      shown = next.date;
      calendar.gotoDate(next.date);
    }
    if (viewChanged) showView();
    else drawTitle();
    refresh();
    if (next.edition && next.edition !== detail.currentId()) openEdition(next.edition);
    if (!next.edition && detail.isOpen()) detail.close();
  });

  filters.sync(page.filters);
  showView();
  refresh();
  if (page.edition) openEdition(page.edition);
}

start();
