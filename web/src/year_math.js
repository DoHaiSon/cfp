/**
 * Arithmetic of the year view: the twelve months of a year and what each
 * day of it shows. Pure functions, no DOM.
 */
import { addMonths, isDay } from "./month_math.js";

/**
 * Deadline types in the order their dots are drawn, most pressing first.
 * The conference itself is not a dot, its days get a band instead.
 */
export const DOT_ORDER = ["submission", "abstract", "notification", "rebuttal", "camera_ready", "registration", "other"];

/** Most dots drawn under one day. */
export const MAX_DOTS = 3;

/**
 * Year of a day.
 *
 * Parameters
 * ----------
 * day
 *     Day as ``YYYY-MM-DD``.
 *
 * Returns
 * -------
 * The year as a number.
 */
export function yearOf(day) {
  return Number(String(day).slice(0, 4));
}

/**
 * The same day a number of years later, kept inside its month.
 *
 * Parameters
 * ----------
 * day
 *     Day as ``YYYY-MM-DD``.
 * count
 *     Years to add, negative to go back.
 *
 * Returns
 * -------
 * The new day. February 29 becomes February 28 in a year without it.
 */
export function addYears(day, count) {
  return addMonths(day, 12 * count);
}

/**
 * First day of each month of the year of a day.
 *
 * Parameters
 * ----------
 * day
 *     Any day of the year.
 *
 * Returns
 * -------
 * Twelve days, ``YYYY-01-01`` to ``YYYY-12-01``.
 */
export function yearMonths(day) {
  const year = String(day).slice(0, 4);
  return Array.from({ length: 12 }, (_, index) => `${year}-${String(index + 1).padStart(2, "0")}-01`);
}

/**
 * What a day of the year view shows.
 *
 * Parameters
 * ----------
 * list
 *     Calendar events of the day, from ``eventsByDay``.
 * max
 *     Most dots to draw.
 *
 * Returns
 * -------
 * ``{ count, conference, types, more }``: the number of events, whether a
 * conference takes place that day, the deadline types to draw as dots in
 * ``DOT_ORDER`` (each type once) and how many more types there are.
 */
export function dayDigest(list, max = MAX_DOTS) {
  const events = list || [];
  const found = new Set();
  let conference = false;
  for (const event of events) {
    const type = (event.extendedProps && event.extendedProps.type) || "other";
    if (type === "conference") conference = true;
    else found.add(DOT_ORDER.includes(type) ? type : "other");
  }
  const types = DOT_ORDER.filter((type) => found.has(type));
  return { count: events.length, conference, types: types.slice(0, max), more: Math.max(0, types.length - max) };
}

/**
 * Digest of every day of one year that has events.
 *
 * Parameters
 * ----------
 * byDay
 *     ``Map`` from day to its events, from ``eventsByDay``.
 * day
 *     Any day of the year.
 *
 * Returns
 * -------
 * A ``Map`` from day to ``dayDigest``. Days without events are left out, so
 * a year with a few thousand dates costs one pass over the map.
 */
export function yearDigest(byDay, day) {
  const prefix = `${String(day).slice(0, 4)}-`;
  const digests = new Map();
  for (const [key, list] of byDay || []) {
    if (isDay(key) && key.startsWith(prefix) && list.length) digests.set(key, dayDigest(list));
  }
  return digests;
}

/**
 * Day to keep after a move by the arrow keys in the year view.
 *
 * Parameters
 * ----------
 * from
 *     Day that had the focus.
 * to
 *     Day the key moves to, from ``moveDay``.
 *
 * Returns
 * -------
 * ``to`` when it is in the same year, else ``null``: the view shows one
 * year, so the keys stop at its edges.
 */
export function stayInYear(from, to) {
  if (!isDay(from) || !isDay(to)) return null;
  return yearOf(from) === yearOf(to) ? to : null;
}

/**
 * Months of the year view to draw again when it is drawn once more.
 *
 * Parameters
 * ----------
 * before
 *     ``{ year, months }``: the year drawn and the HTML of each month.
 * after
 *     The same for the drawing to make.
 *
 * Returns
 * -------
 * ``null`` when every month is to be drawn anew, as for another year or a
 * grid with another number of months, else the indexes of the months whose
 * HTML changed, empty when none did. The view keeps the others as they
 * are, so a month on the screen is not laid out or painted again for
 * nothing, as when data that changes nothing in the year comes after a
 * slide.
 */
export function monthsToRedraw(before, after) {
  if (!before || before.year !== after.year || before.months.length !== after.months.length) return null;
  const changed = [];
  after.months.forEach((html, index) => {
    if (html !== before.months[index]) changed.push(index);
  });
  return changed;
}
