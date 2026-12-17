/**
 * The month grid of the phone layout, drawn by the site itself: an ARIA
 * grid with one focusable day that the arrow keys move. The day arithmetic
 * is in month_math.js.
 */
import { lang, t } from "./i18n.js";
import { addMonths, dayMarks, monthMatrix, monthShows, monthStart, moveDay, nextSelection, sameMonth } from "./month_math.js";
import { followSwipe, whenIdle } from "./transitions.js";

/** Day the week starts on, as in the main calendar. */
const FIRST_DAY = 1;

/**
 * A ``Date`` at noon UTC of a day, for formatting without time zone shifts.
 *
 * Parameters
 * ----------
 * day
 *     Day as ``YYYY-MM-DD``.
 *
 * Returns
 * -------
 * The ``Date``.
 */
function utcDate(day) {
  const [year, month, date] = day.split("-").map(Number);
  return new Date(Date.UTC(year, month - 1, date, 12));
}

/**
 * Format a day with Intl in the interface language.
 *
 * Parameters
 * ----------
 * day
 *     Day as ``YYYY-MM-DD``.
 * options
 *     ``Intl.DateTimeFormat`` options.
 *
 * Returns
 * -------
 * The text.
 */
export function formatDayWith(day, options) {
  return formatter(options).format(utcDate(day));
}

/** Formatters made so far. Making one costs far more than using it. */
const formatters = new Map();

/**
 * Formatter for the interface language and some options, made once.
 *
 * Parameters
 * ----------
 * options
 *     ``Intl.DateTimeFormat`` options, without the time zone.
 *
 * Returns
 * -------
 * An ``Intl.DateTimeFormat`` in UTC.
 */
function formatter(options) {
  const locale = lang();
  const key = `${locale} ${JSON.stringify(options)}`;
  let format = formatters.get(key);
  if (!format) {
    format = new Intl.DateTimeFormat(locale, { ...options, timeZone: "UTC" });
    formatters.set(key, format);
  }
  return format;
}

/**
 * Accessible name of a day cell.
 *
 * Parameters
 * ----------
 * day
 *     Day as ``YYYY-MM-DD``.
 * count
 *     Events on that day.
 *
 * Returns
 * -------
 * Text such as "Tuesday, March 9, 2027, 4 events".
 */
export function dayLabel(day, count) {
  const name = formatDayWith(day, { weekday: "long", month: "long", day: "numeric", year: "numeric" });
  if (!count) return name;
  return `${name}, ${count === 1 ? t("calendar.events_one") : t("calendar.events", { count })}`;
}

/**
 * Create a month grid.
 *
 * Parameters
 * ----------
 * container
 *     Element to draw into.
 * options
 *     Object with ``labelledBy``
 *     (id of the element that names the grid), ``weeks`` (6 or ``"auto"``),
 *     ``selectOnFocus`` (the arrow keys also pick the day), ``onPick(day)``,
 *     ``onLeave(day)``, called when the keys move to a day of another month,
 *     and ``onSwipe(direction)`` for swipes, ``"next"`` or ``"prev"``. The
 *     grid follows a finger that drags it sideways.
 *
 * Returns
 * -------
 * An object with ``render(state)``, where state has ``month`` (a day of the
 * month to draw), ``selected``, ``today`` and ``byDay`` (a ``Map`` from day
 * to its events), and ``focus(day)``.
 */
export function createMonthGrid(container, options) {
  const table = document.createElement("table");
  table.className = "mgrid mgrid-phone";
  table.setAttribute("role", "grid");
  if (options.labelledBy) table.setAttribute("aria-labelledby", options.labelledBy);
  container.append(table);

  let state = null;
  let focusDay = "";
  /** What the grid shows, from ``monthShows``. */
  let drawn = "";

  function showsOf(shown, day) {
    return monthShows(shown, day, { firstDay: FIRST_DAY, weeks: options.weeks || 6, lang: lang() });
  }

  function cell(day) {
    return table.querySelector(`[data-day="${day}"]`);
  }

  function render(next) {
    state = { ...next, month: monthStart(next.month) };
    if (!focusDay || !sameMonth(focusDay, state.month)) {
      focusDay = sameMonth(state.selected, state.month) ? state.selected
        : sameMonth(state.today, state.month) ? state.today : state.month;
    }
    // Data that lands just after a slide often leaves the month as it was:
    // the grid then stays, as drawing it anew would show as a hitch while
    // it settles.
    const shows = showsOf(state, focusDay);
    if (shows === drawn) {
      if (options.onSwipe) whenIdle(prepareSides);
      return;
    }
    drawn = shows;
    const hadFocus = table.contains(document.activeElement);
    table.replaceChildren();
    fill(table, state, focusDay);
    if (options.onSwipe) whenIdle(prepareSides);
    // Drawn again under the focus: keep it there without scrolling.
    if (hadFocus) cell(focusDay)?.focus({ preventScroll: true });
  }

  /** Draw the days of the month of a state into a table. */
  function fill(target, state, focusDay) {
    const head = target.createTHead().insertRow();
    head.setAttribute("role", "row");
    const weeks = monthMatrix(state.month, { firstDay: FIRST_DAY, weeks: options.weeks || 6 });
    for (const { day } of weeks[0]) {
      const th = document.createElement("th");
      th.scope = "col";
      th.setAttribute("role", "columnheader");
      th.setAttribute("aria-label", formatDayWith(day, { weekday: "long" }));
      const letter = document.createElement("span");
      letter.setAttribute("aria-hidden", "true");
      letter.textContent = formatDayWith(day, { weekday: "narrow" });
      th.append(letter);
      head.append(th);
    }
    const body = target.createTBody();
    for (const week of weeks) {
      const row = body.insertRow();
      row.setAttribute("role", "row");
      for (const { day, inMonth } of week) {
        const td = row.insertCell();
        const list = (state.byDay && state.byDay.get(day)) || [];
        td.setAttribute("role", "gridcell");
        td.dataset.day = day;
        td.tabIndex = day === focusDay ? 0 : -1;
        td.setAttribute("aria-selected", String(day === state.selected));
        td.setAttribute("aria-label", dayLabel(day, list.length));
        if (day === state.today) td.setAttribute("aria-current", "date");
        td.className = [
          "mg-day",
          inMonth ? "" : "mg-out",
          day === state.today ? "mg-today" : "",
          day === state.selected ? "mg-selected" : "",
        ].filter(Boolean).join(" ");
        const number = document.createElement("span");
        number.className = "mg-num";
        number.setAttribute("aria-hidden", "true");
        number.textContent = String(Number(day.slice(8)));
        td.append(number);
        const marks = document.createElement("span");
        marks.className = "mg-marks";
        marks.setAttribute("aria-hidden", "true");
        const { types, more } = dayMarks(list, 3);
        for (const type of types) {
          const bar = document.createElement("span");
          bar.className = "mg-bar";
          bar.style.setProperty("--ev", `var(--c-${type})`);
          marks.append(bar);
        }
        if (more) {
          const extra = document.createElement("span");
          extra.className = "mg-more";
          extra.textContent = `+${more}`;
          marks.append(extra);
        }
        td.append(marks);
      }
    }
  }

  /**
   * Months beside the one shown, drawn ahead for a drag, by step, each with
   * what it shows, so it is drawn again only when that changes.
   */
  const sides = new Map();

  /**
   * The month before or after the one shown, drawn like the grid, for the
   * finger to drag into view.
   */
  function side(step) {
    if (!state) return null;
    const month = addMonths(state.month, step === "next" ? 1 : -1);
    const beside = { ...state, month, selected: nextSelection(state.selected, month, state.today) };
    const shows = showsOf(beside, "");
    const known = sides.get(step);
    if (known && known.shows === shows) return known.page;
    const page = document.createElement("table");
    page.className = table.className;
    fill(page, beside, "");
    sides.set(step, { shows, page });
    return page;
  }

  /**
   * Draw the pages beside ahead, one at a time, each once the browser is
   * idle, so no one task holds up the frames for long.
   */
  function prepareSides() {
    if (!state || !table.getClientRects().length) return;
    side("next");
    whenIdle(() => {
      if (state && table.getClientRects().length) side("prev");
    });
  }

  function focus(day) {
    focusDay = day;
    const target = cell(day);
    if (!target) return;
    for (const other of table.querySelectorAll('[tabindex="0"]')) other.tabIndex = -1;
    target.tabIndex = 0;
    target.focus();
  }

  table.addEventListener("click", (event) => {
    const target = event.target.closest("[data-day]");
    if (!target) return;
    focusDay = target.dataset.day;
    options.onPick(target.dataset.day);
  });

  table.addEventListener("keydown", (event) => {
    const target = event.target.closest("[data-day]");
    if (!target || !state || event.altKey || event.ctrlKey || event.metaKey) return;
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      options.onPick(target.dataset.day);
      return;
    }
    const day = moveDay(target.dataset.day, event.key, FIRST_DAY);
    if (!day) return;
    event.preventDefault();
    focusDay = day;
    if (cell(day) && sameMonth(day, state.month)) {
      focus(day);
      if (options.selectOnFocus) options.onPick(day);
    } else if (options.onLeave) {
      options.onLeave(day);
      focus(day);
    }
  });

  if (options.onSwipe) followSwipe(container, () => table, options.onSwipe, side);

  return { render, focus };
}
