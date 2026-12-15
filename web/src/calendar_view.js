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
