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

/** Defaults of the wheel that turns pages. */
export const WHEEL = {
  /** Pull in CSS pixels that turns the page at once. */
  commit: 160,
  /** Pull in CSS pixels that turns the page once the wheel is still. A
      shorter pull springs back. */
  release: 60,
  /** Pause in milliseconds that ends a gesture. */
  quiet: 150,
  /** Time in milliseconds after a turn when the wheel turns nothing, the
      length of the slide and a little more. */
  lock: 450,
  /** Smallest move in CSS pixels that can start a new swipe during the
      glide of the last one. */
  rise: 6,
  /** CSS pixels in a line and in a page, for wheels that count those. */
  line: 20,
  page: 600,
};

/**
 * Distance moved by one wheel event, in CSS pixels.
 *
 * Parameters
 * ----------
 * event
 *     Object with ``deltaX``, ``deltaY``, ``deltaMode`` (0 pixels, 1 lines,
 *     2 pages) and ``shiftKey``.
 * options
 *     Object that overrides ``line`` and ``page`` of ``WHEEL``.
 *
 * Returns
 * -------
 * ``{dx, dy}``. A wheel turned with Shift held moves sideways, as browsers
 * do, when it reports no sideways move itself.
 */
export function wheelDelta(event, options = {}) {
  const { line, page } = { ...WHEEL, ...options };
  const scale = event && event.deltaMode === 1 ? line : event && event.deltaMode === 2 ? page : 1;
  let dx = (Number(event && event.deltaX) || 0) * scale;
  let dy = (Number(event && event.deltaY) || 0) * scale;
  if (event && event.shiftKey && !dx) {
    dx = dy;
    dy = 0;
  }
  return { dx, dy };
}

/**
 * Turns the wheel events of one gesture into a pull on the page and at
 * most one page turn, as a page pulled past its end in iOS.
 *
 * The moves add up into a pull that the page follows. A pull past
 * ``commit`` turns the page at once. When the wheel goes still, a pull past
 * ``release`` turns it and a shorter one springs back. The rest of the
 * gesture, as the glide of a trackpad after the fingers lift, pulls nothing
 * until the slide is over and the wheel has been still or a new swipe has
 * started, so one flick never skips pages and the next swipe never waits
 * for the glide of the last to stop.
 *
 * Parameters
 * ----------
 * options
 *     Object that overrides ``commit``, ``release``, ``quiet``, ``lock``
 *     and ``rise`` of ``WHEEL``.
 *
 * Returns
 * -------
 * Object with
 *
 * ``feed(delta, time)``
 *     Adds a move, positive down or right. Returns ``{pull, turn}``: the
 *     pull to draw, and ``"next"`` or ``"prev"`` when the page turns.
 * ``settle(time)``
 *     For a wheel gone still. Returns ``"next"``, ``"prev"`` or null, a
 *     spring back. The pull is 0 after it.
 * ``hold(time, move)``
 *     Ignores the rest of the gesture, for one spent scrolling something
 *     else. ``move`` is the move that scrolled it.
 * ``pulling()``
 *     Whether a pull is under way.
 */
export function createWheelPull(options = {}) {
  const { commit, release, quiet, lock, rise } = { ...WHEEL, ...options };
  let pull = 0;
  let last = -Infinity;
  let turned = -Infinity;
  let spent = false;
  /** Speeds of the moves since the gesture was spent, the latest last. */
  let speeds = [];
  let lastSign = 0;
  let lastTime = -Infinity;
  /** Speed of the fading glide when the moves began to grow, or 0. */
  let base = 0;

  /**
   * Speed of a move in CSS pixels per millisecond. A browser that is busy
   * sends several moves as one, so the size alone would jump.
   */
  function speedOf(move, time) {
    const gap = Math.min(Math.max(time - lastTime, 8), 100);
    return Math.abs(move) / gap;
  }

  function note(move, time) {
    if (!move) return;
    speeds.push(speedOf(move, time));
    if (speeds.length > 30) speeds.shift();
    lastSign = Math.sign(move);
  }

  /**
   * Whether a move starts a new gesture though the wheel never went still:
   * a trackpad glides on after the fingers lift, and a new swipe started
   * during that glide speeds the moves up again for two moves in a row, or
   * turns them the other way, where a glide only slows down.
   */
  function startsAnew(move, time) {
    if (Math.abs(move) < rise || speeds.length < 3) {
      base = 0;
      return false;
    }
    if (lastSign && Math.sign(move) !== lastSign) return true;
    const recent = speeds.slice(-3);
    const mean = (recent[0] + recent[1] + recent[2]) / 3;
    const speed = speedOf(move, time);
    if (base) {
      if (speed > 2 * base) return true;
      base = 0;
      return false;
    }
    if (speed > 2 * mean && mean < Math.max(...speeds) / 2) base = mean;
    return false;
  }

  function reset() {
    spent = false;
    pull = 0;
    speeds = [];
    lastSign = 0;
    base = 0;
  }

  function hold(time, move = 0) {
    spent = true;
    pull = 0;
    note(move, time);
    last = time;
    lastTime = time;
  }

  function finish(time) {
    const turn = pull > 0 ? "next" : "prev";
    const reached = pull;
    hold(time);
    speeds = [];
    lastSign = 0;
    base = 0;
    turned = time;
    return { pull: reached, turn };
  }

  function feed(delta, time) {
    const move = Number(delta) || 0;
    const free = time - turned > lock;
    // A gesture ends once the wheel is still and the slide it started is
    // over, or once a new swipe starts after the slide.
    if (free && (time - last > quiet || (spent && startsAnew(move, time)))) reset();
    if (spent) note(move, time);
    last = time;
    lastTime = time;
    if (spent || !move) return { pull, turn: null };
    // A pull taken back past its start ends at rest.
    pull = pull && Math.sign(pull + move) !== Math.sign(pull) ? 0 : pull + move;
    if (Math.abs(pull) >= commit) return finish(time);
    return { pull, turn: null };
  }

  function settle(time) {
    if (!pull) return null;
    if (Math.abs(pull) >= release) return finish(time).turn;
    spent = true;
    pull = 0;
    return null;
  }

  return { feed, settle, hold, pulling: () => pull !== 0 };
}
