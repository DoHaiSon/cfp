/**
 * Which FullCalendar view to show. Pure functions, no DOM.
 */

/** FullCalendar view name for each view of the site. */
export const FC_VIEWS = { month: "dayGridMonth", week: "dayGridWeek", list: "listMonth" };

/** Width below which the month and week views give way to the list. */
export const NARROW_WIDTH = 640;

/**
 * FullCalendar view to show for a site view and a screen width.
 *
 * Parameters
 * ----------
 * view
 *     Site view: ``month``, ``week`` or ``list``.
 * width
 *     Width of the window in CSS pixels.
 *
 * Returns
 * -------
 * The FullCalendar view name. Narrow screens get the list, because a grid
 * of seven columns has no room for titles there.
 */
export function fcViewFor(view, width) {
  if (width < NARROW_WIDTH) return FC_VIEWS.list;
  return FC_VIEWS[view] || FC_VIEWS.month;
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
 * The view itself, or ``list`` when a narrow screen shows the month or week
 * as a list. The month and week buttons are hidden there.
 */
export function pressedView(view, width) {
  if (width < NARROW_WIDTH && (view === "month" || view === "week")) return "list";
  return view;
}
