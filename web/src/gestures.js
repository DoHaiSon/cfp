/**
 * Decisions for touch gestures: a swipe across the month grid and a drag
 * down on the bottom sheet. Pure functions, no DOM.
 */

/** Defaults of ``swipeDecision``. */
export const SWIPE = {
  minDistance: 50,
  ratio: 1.5,
  maxTime: 800,
};

/**
 * What a finished swipe on the month grid does.
 *
 * Parameters
 * ----------
 * move
 *     Object with ``dx`` and ``dy``, the distance moved in CSS pixels
 *     (right and down positive), and ``dt``, the time taken in milliseconds.
 * options
 *     Object that overrides ``minDistance``, ``ratio`` and ``maxTime`` of
 *     ``SWIPE``.
 *
 * Returns
 * -------
 * ``"next"`` for a swipe to the left, ``"prev"`` for a swipe to the right,
 * or ``null``. A move counts only when it is long enough, quick enough and
 * clearly sideways, so a vertical scroll always wins.
 */
export function swipeDecision(move, options = {}) {
  const { minDistance, ratio, maxTime } = { ...SWIPE, ...options };
  const dx = Number(move && move.dx) || 0;
  const dy = Number(move && move.dy) || 0;
  const dt = Number(move && move.dt);
  if (Number.isFinite(dt) && dt > maxTime) return null;
  if (Math.abs(dx) < minDistance) return null;
  if (Math.abs(dx) < ratio * Math.abs(dy)) return null;
  return dx < 0 ? "next" : "prev";
}

/** Defaults of ``sheetRelease``. */
export const SHEET = {
  closeShare: 0.3,
  minDistance: 40,
  flickSpeed: 0.6,
};

/**
 * Whether a bottom sheet closes when a drag on it ends.
 *
 * Parameters
 * ----------
 * drag
 *     Object with ``dy``, the distance dragged down in CSS pixels, ``dt``,
 *     the time taken in milliseconds, and ``height``, the height of the
 *     sheet.
 * options
 *     Object that overrides ``closeShare``, ``minDistance`` and
 *     ``flickSpeed`` of ``SHEET``.
 *
 * Returns
 * -------
 * ``true`` when the sheet was dragged down past a share of its height, or
 * flicked down quickly over a short distance. Otherwise it springs back.
 */
export function sheetRelease(drag, options = {}) {
  const { closeShare, minDistance, flickSpeed } = { ...SHEET, ...options };
  const dy = Number(drag && drag.dy) || 0;
  const dt = Math.max(1, Number(drag && drag.dt) || 0);
  const height = Math.max(1, Number(drag && drag.height) || 0);
  if (dy <= 0) return false;
  if (dy >= Math.min(height * closeShare, 160)) return true;
  return dy >= minDistance && dy / dt >= flickSpeed;
}
