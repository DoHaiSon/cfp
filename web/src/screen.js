/**
 * Which layout a window width gets. Pure functions, no DOM.
 */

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
