/**
 * Whether the sidebar is shown. Pure functions, no DOM.
 *
 * On wide screens the sidebar sits beside the calendar and the menu button
 * folds it away. That choice is kept in ``localStorage`` under
 * ``cfp.sidebar``. On phones the sidebar is a sheet that opens over the
 * page and always starts closed.
 */

export const SIDEBAR_KEY = "cfp.sidebar";

/** Widest screen, in CSS pixels, that gets the phone layout. */
export const PHONE_WIDTH = 768;

/**
 * Whether a window width gets the phone layout.
 *
 * Parameters
 * ----------
 * width
 *     Width of the window in CSS pixels.
 *
 * Returns
 * -------
 * ``true`` at ``PHONE_WIDTH`` and below.
 */
export function isPhone(width) {
  return width <= PHONE_WIDTH;
}

/**
 * Sidebar choice stored by the user.
 *
 * Parameters
 * ----------
 * storage
 *     Object with ``getItem``, usually ``window.localStorage``.
 *
 * Returns
 * -------
 * ``"open"`` or ``"closed"``, ``"open"`` when nothing valid is stored.
 */
export function storedSidebar(storage) {
  try {
    return storage && storage.getItem(SIDEBAR_KEY) === "closed" ? "closed" : "open";
  } catch {
    return "open";
  }
}

/**
 * Remember the sidebar choice.
 *
 * Parameters
 * ----------
 * storage
 *     Object with ``setItem`` and ``removeItem``, or ``null`` to not store.
 * state
 *     ``"open"`` or ``"closed"``. Open is the default, so it removes the key.
 */
export function saveSidebar(storage, state) {
  if (!storage) return;
  try {
    if (state === "closed") storage.setItem(SIDEBAR_KEY, "closed");
    else storage.removeItem(SIDEBAR_KEY);
  } catch {
    // Storage can be blocked. The choice still holds for this visit.
  }
}

/**
 * How the sidebar is drawn.
 *
 * Parameters
 * ----------
 * width
 *     Width of the window in CSS pixels.
 * docked
 *     The stored choice for wide screens, ``"open"`` or ``"closed"``.
 * sheetOpen
 *     Whether the phone sheet is open.
 *
 * Returns
 * -------
 * An object with ``mode`` (``"docked"`` beside the calendar or ``"sheet"``
 * over it) and ``visible``.
 */
export function sidebarLayout(width, docked, sheetOpen) {
  if (isPhone(width)) return { mode: "sheet", visible: Boolean(sheetOpen) };
  return { mode: "docked", visible: docked !== "closed" };
}
