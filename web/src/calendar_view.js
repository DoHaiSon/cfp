/**
 * Which view to draw for a site view and a screen width. Pure functions,
 * no DOM.
 */
import { isPhone } from "./sidebar_state.js";

/** FullCalendar view name for each calendar view of the site. */
export const FC_VIEWS = { month: "dayGridMonth", week: "dayGridWeek", list: "listMonth" };

/** Views offered on a phone. The week has no room there. */
export const PHONE_VIEWS = ["month", "list", "table"];

/**
 * Site view that is drawn.
 *
 * Parameters
 * ----------
 * view
 *     Site view asked for, as in the address.
 * width
 *     Width of the window in CSS pixels.
 *
 * Returns
 * -------
 * The view itself, or ``month`` for the week on a phone and for an unknown
 * view.
 */
export function shownView(view, width) {
  if (!["month", "week", "list", "table"].includes(view)) return "month";
  if (isPhone(width) && !PHONE_VIEWS.includes(view)) return "month";
  return view;
}

/**
 * FullCalendar view for a site view.
 *
 * Parameters
 * ----------
 * view
 *     Site view: ``month``, ``week``, ``list`` or ``table``.
 * width
 *     Width of the window in CSS pixels.
 *
 * Returns
 * -------
 * The FullCalendar view name. The table and unknown views keep the month,
 * so the calendar is ready when the user comes back to it. Phones show the
 * week as a month.
 */
export function fcViewFor(view, width = Infinity) {
  return FC_VIEWS[shownView(view, width)] || FC_VIEWS.month;
}

/**
 * Site view whose button shows as pressed.
 *
 * Parameters
 * ----------
 * view
 *     Site view: ``month``, ``week``, ``list`` or ``table``.
 * width
 *     Width of the window in CSS pixels.
 *
 * Returns
 * -------
 * The view that is drawn, see ``shownView``.
 */
export function pressedView(view, width) {
  return shownView(view, width);
}

/**
 * Parts of the main area to show.
 *
 * Parameters
 * ----------
 * view
 *     Site view asked for.
 * width
 *     Width of the window in CSS pixels.
 *
 * Returns
 * -------
 * An object with ``calendar`` (FullCalendar shown), ``phoneMonth`` (the
 * phone month grid and the day agenda shown) and ``table``.
 */
export function mainParts(view, width) {
  const shown = shownView(view, width);
  const phoneMonth = shown === "month" && isPhone(width);
  return { calendar: shown !== "table" && !phoneMonth, phoneMonth, table: shown === "table" };
}
