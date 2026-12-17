/**
 * Moving the calendar to a day from anywhere on the page, as from a search
 * result or a date in the details of an edition.
 *
 * main.js owns the calendar and registers how to move it with
 * ``setDateHandler``. Other modules call ``goToDate`` and need not import
 * main.js.
 */

/** How long a day stays marked after a jump, in milliseconds. */
export const FLASH_MS = 1600;

let handler = null;

/**
 * Register the function that moves the calendar.
 *
 * Parameters
 * ----------
 * job
 *     ``(day) => Promise``, called with the day as ``YYYY-MM-DD``.
 */
export function setDateHandler(job) {
  handler = job;
}

/**
 * Move the calendar to a day: load its month, show it in the month view and
 * mark the day for a moment.
 *
 * Parameters
 * ----------
 * day
 *     Day as ``YYYY-MM-DD``.
 *
 * Returns
 * -------
 * A promise that resolves to ``true`` once the calendar shows the day, or
 * to ``false`` when the day is not valid or nothing moves the calendar.
 */
export function goToDate(day) {
  const text = String(day || "").slice(0, 10);
  if (!handler || !/^\d{4}-\d{2}-\d{2}$/.test(text)) return Promise.resolve(false);
  return Promise.resolve(handler(text)).then(() => true);
}

/**
 * Mark the cells of a day for a moment, so the eye finds it after a jump.
 *
 * Parameters
 * ----------
 * root
 *     Element or document to look in.
 * day
 *     Day as ``YYYY-MM-DD``.
 */
export function flashDay(root, day) {
  const cells = root.querySelectorAll(`[data-date="${day}"], [data-day="${day}"]`);
  for (const cell of cells) {
    cell.classList.remove("day-flash");
    // Read the layout so the animation starts again on a second jump.
    void cell.offsetWidth;
    cell.classList.add("day-flash");
    setTimeout(() => cell.classList.remove("day-flash"), FLASH_MS);
  }
}
