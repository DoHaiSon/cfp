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

/** Defaults of ``swipeSettle``. */
export const SETTLE = {
  share: 0.25,
  flickSpeed: 0.35,
  minFlick: 24,
};

/**
 * What a horizontal drag of the month or year grid does when the finger
 * lifts, as in the Calendar app: the grid either goes on to the next or the
 * previous page or springs back.
 *
 * Parameters
 * ----------
 * move
 *     Object with ``dx`` and ``dy``, the distance moved in CSS pixels,
 *     ``dt``, the time taken in milliseconds, and ``width``, the width of
 *     the grid.
 * options
 *     Object that overrides ``share``, ``flickSpeed`` and ``minFlick`` of
 *     ``SETTLE``.
 *
 * Returns
 * -------
 * ``"next"``, ``"prev"`` or ``null``. A drag past a share of the width
 * always turns the page, a quick flick turns it from a short distance, and
 * a move that is clearly vertical never does. A quick swipe that
 * ``swipeDecision`` accepts turns it too.
 */
export function swipeSettle(move, options = {}) {
  const { share, flickSpeed, minFlick } = { ...SETTLE, ...options };
  const dx = Number(move && move.dx) || 0;
  const dy = Number(move && move.dy) || 0;
  const dt = Math.max(1, Number(move && move.dt) || 0);
  const width = Math.max(1, Number(move && move.width) || 0);
  if (Math.abs(dx) < 1.2 * Math.abs(dy)) return null;
  const direction = dx < 0 ? "next" : "prev";
  if (Math.abs(dx) >= width * share) return direction;
  if (Math.abs(dx) >= minFlick && Math.abs(dx) / dt >= flickSpeed) return direction;
  return swipeDecision(move);
}

/**
 * Where the grid sits while a finger drags it sideways.
 *
 * Parameters
 * ----------
 * dx
 *     Distance the finger moved in CSS pixels, right positive.
 * width
 *     Width of the grid.
 *
 * Returns
 * -------
 * The offset to draw. It follows the finger one to one and slows down
 * softly past the width, like a rubber band.
 */
export function dragOffset(dx, width) {
  const value = Number(dx) || 0;
  const limit = Math.max(1, Number(width) || 0);
  if (Math.abs(value) <= limit) return value;
  const extra = Math.abs(value) - limit;
  return Math.sign(value) * (limit + extra / (1 + extra / limit) / 3);
}

/**
 * Whether a touch that just started moving is a sideways drag of the grid
 * or a vertical scroll of the page.
 *
 * Parameters
 * ----------
 * dx, dy
 *     Distance moved so far in CSS pixels.
 *
 * Returns
 * -------
 * ``"x"`` for a sideways drag, ``"y"`` for a scroll, or ``""`` while the
 * move is still too short to tell.
 */
export function dragAxis(dx, dy) {
  const x = Math.abs(Number(dx) || 0);
  const y = Math.abs(Number(dy) || 0);
  if (Math.max(x, y) < 8) return "";
  return x > y ? "x" : "y";
}
