/**
 * The two views of the site, month and year, and which parts of the main
 * area each one draws. Pure functions, no DOM.
 */
import { isPhone } from "./screen.js";

/** Views the site offers. The month is the default. */
export const VIEWS = ["month", "year"];

/**
 * View to draw for a view named in a link or by a button.
 *
 * Parameters
 * ----------
 * view
 *     View asked for, such as ``year``. Views the site no longer has, such
 *     as ``week``, ``list`` and ``table``, and unknown text give the month.
 *
 * Returns
 * -------
 * ``month`` or ``year``.
 */
export function shownView(view) {
  return VIEWS.includes(view) ? view : "month";
}

/**
 * Parts of the main area to show.
 *
 * Parameters
 * ----------
 * view
 *     View asked for.
 * width
 *     Width of the window in CSS pixels.
 *
 * Returns
 * -------
 * An object with ``calendar`` (the FullCalendar month grid of wide
 * screens), ``phoneMonth`` (the phone month grid with the agenda of the
 * picked day) and ``year`` (the twelve month overview).
 */
export function mainParts(view, width) {
  const shown = shownView(view);
  const phone = isPhone(width);
  return { calendar: shown === "month" && !phone, phoneMonth: shown === "month" && phone, year: shown === "year" };
}

/**
 * Key of the page a view shows: the year for the year view and the month
 * for the month view.
 *
 * Parameters
 * ----------
 * view
 *     ``month`` or ``year``.
 * day
 *     A day of the page, as ``YYYY-MM-DD``.
 *
 * Returns
 * -------
 * ``YYYY`` or ``YYYY-MM``, so two keys of one view sort in time order.
 */
export function pageKey(view, day) {
  const text = String(day || "");
  return shownView(view) === "year" ? text.slice(0, 4) : text.slice(0, 7);
}

/**
 * Which way the page moved between two drawings of the calendar.
 *
 * Parameters
 * ----------
 * before, after
 *     Objects with ``view`` and ``key`` (from ``pageKey``), or null for
 *     the first drawing.
 *
 * Returns
 * -------
 * ``"next"`` for a later page, ``"prev"`` for an earlier one, or ``null``
 * when nothing moved, there was no page before, or the view changed (that
 * change has a zoom of its own).
 */
export function pageStep(before, after) {
  if (!before || !after || before.view !== after.view) return null;
  if (!before.key || !after.key || before.key === after.key) return null;
  return after.key > before.key ? "next" : "prev";
}

/**
 * Transform that puts an element drawn at one rectangle over another, for a
 * zoom between a month tile of the year and the month view.
 *
 * Parameters
 * ----------
 * from
 *     Rectangle to start from, with ``left``, ``top``, ``width`` and
 *     ``height``.
 * to
 *     Rectangle where the element is drawn now.
 *
 * Returns
 * -------
 * A CSS transform for an origin at the top left corner, or ``"none"`` when
 * a rectangle is empty.
 */
export function zoomTransform(from, to) {
  if (!from || !to || !(to.width > 0) || !(to.height > 0) || !(from.width > 0) || !(from.height > 0)) return "none";
  const round = (value) => Math.round(value * 1000) / 1000;
  const x = round(from.left - to.left);
  const y = round(from.top - to.top);
  return `translate(${x}px, ${y}px) scale(${round(from.width / to.width)}, ${round(from.height / to.height)})`;
}
