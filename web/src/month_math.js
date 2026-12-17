/**
 * Day and month arithmetic for the month grids, and the events of each day.
 * Pure functions, no DOM. Days are ``YYYY-MM-DD`` strings, worked out in
 * UTC so that summer time never shifts a day.
 */

/**
 * Parts of a day.
 *
 * Parameters
 * ----------
 * day
 *     Day as ``YYYY-MM-DD``.
 *
 * Returns
 * -------
 * A list ``[year, month, date]`` with the month from 1 to 12.
 */
function parts(day) {
  return String(day).slice(0, 10).split("-").map(Number);
}

/**
 * A ``YYYY-MM-DD`` day from a UTC date.
 *
 * Parameters
 * ----------
 * date
 *     A ``Date`` read in UTC.
 *
 * Returns
 * -------
 * The day.
 */
function fromUtc(date) {
  return date.toISOString().slice(0, 10);
}

/**
 * Whether a text is a ``YYYY-MM-DD`` day.
 *
 * Parameters
 * ----------
 * value
 *     Any value.
 *
 * Returns
 * -------
 * ``true`` for a well formed day.
 */
export function isDay(value) {
  return typeof value === "string" && /^\d{4}-\d{2}-\d{2}$/.test(value);
}

/**
 * Local day of a moment, in the viewer's time zone.
 *
 * Parameters
 * ----------
 * now
 *     A ``Date``.
 *
 * Returns
 * -------
 * The day as ``YYYY-MM-DD``.
 */
export function localToday(now) {
  const pad = (value) => String(value).padStart(2, "0");
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
}

/**
 * A day moved by a number of days.
 *
 * Parameters
 * ----------
 * day
 *     Day as ``YYYY-MM-DD``.
 * count
 *     Days to add, negative to go back.
 *
 * Returns
 * -------
 * The new day.
 */
export function addDays(day, count) {
  const [year, month, date] = parts(day);
  return fromUtc(new Date(Date.UTC(year, month - 1, date + count)));
}

/**
 * First day of the month of a day.
 *
 * Parameters
 * ----------
 * day
 *     Day as ``YYYY-MM-DD``.
 *
 * Returns
 * -------
 * The first of that month.
 */
export function monthStart(day) {
  return `${String(day).slice(0, 7)}-01`;
}

/**
 * Number of days in the month of a day.
 *
 * Parameters
 * ----------
 * day
 *     Day as ``YYYY-MM-DD``.
 *
 * Returns
 * -------
 * 28 to 31.
 */
export function daysInMonth(day) {
  const [year, month] = parts(day);
  return new Date(Date.UTC(year, month, 0)).getUTCDate();
}

/**
 * A day moved by whole months, kept inside the target month.
 *
 * Parameters
 * ----------
 * day
 *     Day as ``YYYY-MM-DD``.
 * count
 *     Months to add, negative to go back.
 *
 * Returns
 * -------
 * The same day of the month, or the last day of the target month when it
 * is shorter, so January 31 plus one month is the end of February.
 */
export function addMonths(day, count) {
  const [year, month, date] = parts(day);
  const first = fromUtc(new Date(Date.UTC(year, month - 1 + count, 1)));
  const last = daysInMonth(first);
  return `${first.slice(0, 8)}${String(Math.min(date, last)).padStart(2, "0")}`;
}

/**
 * Whether two days are in the same month.
 *
 * Parameters
 * ----------
 * one
 *     Day as ``YYYY-MM-DD``.
 * two
 *     Day as ``YYYY-MM-DD``.
 *
 * Returns
 * -------
 * ``true`` when year and month match.
 */
export function sameMonth(one, two) {
  return String(one).slice(0, 7) === String(two).slice(0, 7);
}

/**
 * Day of the week.
 *
 * Parameters
 * ----------
 * day
 *     Day as ``YYYY-MM-DD``.
 *
 * Returns
 * -------
 * 0 for Sunday to 6 for Saturday.
 */
export function weekday(day) {
  const [year, month, date] = parts(day);
  return new Date(Date.UTC(year, month - 1, date)).getUTCDay();
}

/**
 * First day of the week that holds a day.
 *
 * Parameters
 * ----------
 * day
 *     Day as ``YYYY-MM-DD``.
 * firstDay
 *     Day the week starts on, 0 for Sunday, 1 for Monday.
 *
 * Returns
 * -------
 * The start of that week.
 */
export function weekStart(day, firstDay = 1) {
  return addDays(day, -((weekday(day) - firstDay + 7) % 7));
}

/**
 * The weeks of a month as drawn in a calendar grid.
 *
 * Parameters
 * ----------
 * day
 *     Any day of the month to draw.
 * options
 *     Object with ``firstDay`` (0 for Sunday, 1 for Monday, default 1) and
 *     ``weeks``, either 6 for a grid of fixed height or ``"auto"`` for only
 *     the weeks that touch the month. Default 6.
 *
 * Returns
 * -------
 * A list of weeks, each a list of seven ``{day, inMonth}``.
 */
export function monthMatrix(day, options = {}) {
  const firstDay = options.firstDay ?? 1;
  const first = monthStart(day);
  const last = `${first.slice(0, 8)}${String(daysInMonth(first)).padStart(2, "0")}`;
  let cursor = weekStart(first, firstDay);
  const weeks = [];
  const fixed = options.weeks === "auto" ? 0 : options.weeks || 6;
  while (fixed ? weeks.length < fixed : cursor <= last) {
    const week = [];
    for (let index = 0; index < 7; index += 1) {
      week.push({ day: cursor, inMonth: sameMonth(cursor, first) });
      cursor = addDays(cursor, 1);
    }
    weeks.push(week);
  }
  return weeks;
}

/**
 * Day that a key moves the focus to in a month grid.
 *
 * Parameters
 * ----------
 * day
 *     Day that has the focus.
 * key
 *     ``KeyboardEvent.key``.
 * firstDay
 *     Day the week starts on, 0 for Sunday, 1 for Monday.
 *
 * Returns
 * -------
 * The new day, or ``null`` when the key does not move the focus. Arrows move
 * by a day or a week, Home and End to the ends of the week, Page Up and
 * Page Down by a month.
 */
export function moveDay(day, key, firstDay = 1) {
  switch (key) {
    case "ArrowLeft": return addDays(day, -1);
    case "ArrowRight": return addDays(day, 1);
    case "ArrowUp": return addDays(day, -7);
    case "ArrowDown": return addDays(day, 7);
    case "Home": return weekStart(day, firstDay);
    case "End": return addDays(weekStart(day, firstDay), 6);
    case "PageUp": return addMonths(day, -1);
    case "PageDown": return addMonths(day, 1);
    default: return null;
  }
}

/**
 * Day to select after the calendar moved to another month.
 *
 * Parameters
 * ----------
 * selected
 *     Day selected so far, or empty.
 * shown
 *     A day of the month now shown.
 * today
 *     Today as ``YYYY-MM-DD``.
 *
 * Returns
 * -------
 * The selected day when it is in the shown month, else today when today is
 * in it, else the first of the shown month.
 */
export function nextSelection(selected, shown, today) {
  if (isDay(selected) && sameMonth(selected, shown)) return selected;
  if (sameMonth(today, shown)) return today;
  return monthStart(shown);
}

/** Longest event, in days, that is spread over the days it covers. */
export const MAX_SPAN_DAYS = 62;

/**
 * Days that an all day event covers.
 *
 * Parameters
 * ----------
 * event
 *     Object with ``start`` and an optional ``end``, both ``YYYY-MM-DD``,
 *     the end not included, as FullCalendar reads them.
 *
 * Returns
 * -------
 * The list of days, at least the start and at most ``MAX_SPAN_DAYS``.
 */
export function eventDays(event) {
  const start = String(event.start || "").slice(0, 10);
  if (!isDay(start)) return [];
  const end = isDay(String(event.end || "").slice(0, 10)) ? String(event.end).slice(0, 10) : null;
  const days = [start];
  let cursor = addDays(start, 1);
  while (end && cursor < end && days.length < MAX_SPAN_DAYS) {
    days.push(cursor);
    cursor = addDays(cursor, 1);
  }
  return days;
}

/**
 * Order of events within a day: earlier start first, then longer, then by
 * title, as the main calendar orders them.
 *
 * Parameters
 * ----------
 * a
 *     Event.
 * b
 *     Event.
 *
 * Returns
 * -------
 * A number for ``Array.prototype.sort``.
 */
export function compareEvents(a, b) {
  const startA = String(a.start || "");
  const startB = String(b.start || "");
  if (startA !== startB) return startA < startB ? -1 : 1;
  const length = (event) => eventDays(event).length;
  const longer = length(b) - length(a);
  if (longer) return longer;
  return String(a.title || "").localeCompare(String(b.title || ""));
}

/**
 * The events of each day.
 *
 * Parameters
 * ----------
 * events
 *     Calendar events from ``toEvents``.
 *
 * Returns
 * -------
 * A ``Map`` from day to its events, each list in calendar order.
 */
export function eventsByDay(events) {
  const byDay = new Map();
  for (const event of events || []) {
    for (const day of eventDays(event)) {
      if (!byDay.has(day)) byDay.set(day, []);
      byDay.get(day).push(event);
    }
  }
  for (const list of byDay.values()) list.sort(compareEvents);
  return byDay;
}

/**
 * The small marks drawn for a day in the phone month grid.
 *
 * Parameters
 * ----------
 * list
 *     Events of the day, in calendar order.
 * max
 *     Most marks to draw.
 *
 * Returns
 * -------
 * An object with ``types`` (milestone type of each drawn mark) and
 * ``more`` (events left out).
 */
export function dayMarks(list, max = 3) {
  const events = list || [];
  const types = events.slice(0, max).map((event) => (event.extendedProps && event.extendedProps.type) || "other");
  return { types, more: Math.max(0, events.length - max) };
}

/**
 * What a month grid shows, as a string: two states with the same string
 * draw the same grid, so a grid drawn from the first need not be drawn
 * again for the second.
 *
 * Parameters
 * ----------
 * state
 *     Object with ``month`` (a day of the month), ``selected``, ``today``
 *     and ``byDay`` (a ``Map`` from day to its events, in calendar order).
 * focusDay
 *     Day that takes the focus, or ``""``.
 * options
 *     Object with ``firstDay``, ``weeks`` and ``lang``, the language of
 *     the day names.
 *
 * Returns
 * -------
 * The string. It holds the marks of each day, not the events, so data
 * that arrives with the same marks on the same days leaves it the same.
 */
export function monthShows(state, focusDay, options = {}) {
  const weeks = monthMatrix(state.month, { firstDay: options.firstDay ?? 1, weeks: options.weeks || 6 });
  const days = weeks.flat().map(({ day, inMonth }) => {
    const list = (state.byDay && state.byDay.get(day)) || [];
    const { types, more } = dayMarks(list, 3);
    return `${day}${inMonth ? "" : "o"}:${list.length}:${types.join(",")}:${more}`;
  });
  return [options.lang || "", options.firstDay ?? 1, options.weeks || 6, state.selected, state.today, focusDay, ...days].join("|");
}
